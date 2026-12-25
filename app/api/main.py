"""HTTP API wrapping the InvoiceAgent pipeline.

Batches (US-01) are processed in the background; poll GET /batches/{id} for status. Single
invoices (P0 scoring) are processed synchronously against a completed batch's reference data.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import datetime, timezone
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.api.schemas import (
    AuditRecord,
    BatchCreate,
    BatchSummary,
    DemoBatchCreate,
    InvoiceInput,
    PolicyOverrides,
    PolicySimulation,
    Check,
    ResultDetail,
    ResultRow,
    ReviewCreate,
)
from app import reasons
from app.api.policy import simulate
from app.shadow import ShadowReport, agrees
from app.shadow import report as shadow_report
from app.feedback import FeedbackReport, analyse
from app.api.state import Batch, BatchStatus, Registry, Source
from app.config import Settings, load_settings
from app.controls import ControllerSummary, controller_summary, summary_rows
from app.metrics import Dashboard, summarize
from app.models import (
    Action,
    ConfidenceBand,
    Decision,
    ExceptionCode,
    GoodsReceipt,
    OverrideReason,
    InvoiceResult,
    PurchaseOrder,
    Review,
    Role,
)
from app.config import RunMode

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    registry = Registry(settings)
    app = FastAPI(title="InvoiceAgent", version="0.1.0",
                  description="Agentic AP invoice exception triage. See docs/prd.md.")
    app.state.registry = registry
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])
    if settings.billback_demo_enabled:  # separate scenario, removable: scenarios/str_billback (brief 005)
        from scenarios.str_billback.api import router as billback_router
        app.include_router(billback_router(settings))

    def get_batch(batch_id: str) -> Batch:
        batch = registry.batches.get(batch_id)
        if batch is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"batch {batch_id} not found")
        return batch

    def get_result(batch: Batch, doc_id: str) -> InvoiceResult:
        if doc_id in batch.results:
            return batch.results[doc_id]
        if doc_id in batch.sources:
            raise HTTPException(status.HTTP_409_CONFLICT, f"{doc_id} has not been processed yet")
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"invoice {doc_id} not in batch {batch.id}")

    # ------------------------------------------------------------------ service

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": settings.mode.value}

    @app.get("/config")
    def config() -> dict:
        """The decision thresholds in force, so the UI can explain the agent's behaviour."""
        s = settings
        return {
            "default_mode": s.mode.value,
            # The model that actually answers: in demo mode, the one whose responses were recorded.
            "llm_model": s.model_name,
            "llm_replayed": s.mode == RunMode.DEMO,
            "live_allowed": s.mode == RunMode.LIVE,
            "analyst_approval_limit": str(s.analyst_approval_limit),
            "billback_demo_enabled": s.billback_demo_enabled,
            "tolerance": {"pct": str(s.default_tolerance.pct), "absolute_gbp": str(s.default_tolerance.absolute),
                          "rule": "whichever is smaller (D-02)"},
            "auto_approve_confidence": s.auto_approve_confidence,
            "auto_reject_duplicate_confidence": s.auto_reject_duplicate_confidence,
            "auto_resolvable": sorted(c.value for c in s.auto_resolvable),
            "min_match_score": s.min_match_score,
            "confidence_bands": {"green": f"> {s.band_green_min}", "amber": f"{s.band_amber_min}-{s.band_green_min}",
                                 "red": f"< {s.band_amber_min}"},
            "vat_rate": str(s.vat_rate),
            "duplicate_window_days": s.duplicate_date_window_days,
            "shadow_mode": s.shadow_mode,
        }

    # ------------------------------------------------------------------ batches

    @app.post("/batches", status_code=status.HTTP_201_CREATED)
    def create_batch(body: BatchCreate, background: BackgroundTasks) -> BatchSummary:
        _allowed_mode(body.mode)
        items = _items(body.invoices)
        batch = registry.create(body.name, body.mode, body.purchase_orders, body.goods_receipts, items, shared_history=True,
                                shadow_mode=body.shadow_mode)
        background.add_task(batch.run)
        return _summary(batch)

    @app.post("/batches/demo", status_code=status.HTTP_201_CREATED)
    def create_demo_batch(body: DemoBatchCreate, background: BackgroundTasks) -> BatchSummary:
        """Load a demo dataset as a batch: the 500 synthetic AP invoices, or the nine-invoice facilities sample."""
        from data.generator.dataset import Dataset, stratified_sample
        from data.generator.generate import DEFAULT_OUT

        _allowed_mode(body.mode)
        if body.dataset == "facilities":
            return _summary(_facilities_batch(body, background))

        if not (DEFAULT_OUT / "invoices.json").exists():
            raise HTTPException(status.HTTP_404_NOT_FOUND, "no synthetic dataset; run python -m data.generator.generate")
        ds = Dataset.load(DEFAULT_OUT)
        wanted = set(stratified_sample(ds, body.limit))
        docs = [d for d in ds.invoices if d.doc_id in wanted]
        if body.input == "documents":
            items = [(d.doc_id, Source("document", (DEFAULT_OUT / "documents" / f"{d.doc_id}.txt").read_text(),
                                       f"{d.doc_id}.txt")) for d in docs]
        else:
            items = [(d.doc_id, Source("invoice", d.invoice)) for d in docs]
        batch = registry.create(f"Synthetic dataset ({body.input}, {len(items)} invoices)", body.mode,
                                ds.purchase_orders, ds.goods_receipts, items, shadow_mode=body.shadow_mode)
        background.add_task(batch.run)
        return _summary(batch)

    def _allowed_mode(mode: RunMode | None) -> None:
        """Paid model calls only when the server itself runs live: a request cannot switch them on."""
        if mode == RunMode.LIVE and settings.mode != RunMode.LIVE:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "live mode is not enabled on this server")

    def _facilities_batch(body: DemoBatchCreate, background: BackgroundTasks) -> Batch:
        from data.facilities import load as load_facilities

        pos, grs, invoices, name = load_facilities()
        items = [(doc_id, Source("invoice", inv)) for doc_id, inv in invoices][: body.limit or None]
        batch = registry.create(name, body.mode or RunMode.OFFLINE, pos, grs, items, shadow_mode=body.shadow_mode)
        background.add_task(batch.run)
        return batch

    @app.get("/batches")
    def list_batches() -> list[BatchSummary]:
        return [_summary(b) for b in sorted(registry.batches.values(), key=lambda b: b.created_at, reverse=True)]

    @app.get("/batches/{batch_id}")
    def get_batch_summary(batch_id: str) -> BatchSummary:
        return _summary(get_batch(batch_id))

    # ------------------------------------------------------------------ single invoice scoring (P0)

    @app.post("/batches/{batch_id}/invoices", status_code=status.HTTP_201_CREATED)
    def score_invoice(batch_id: str, body: InvoiceInput) -> ResultDetail:
        batch = _ready_for_additions(get_batch(batch_id))
        (doc_id, source), = _items([body], start=batch.total + 1, taken=batch.sources.keys())
        return _detail(batch, doc_id, batch.add(doc_id, source))

    @app.post("/batches/{batch_id}/documents", status_code=status.HTTP_201_CREATED)
    async def upload_document(batch_id: str, file: UploadFile = File(...)) -> ResultDetail:
        """Score an uploaded invoice document (PDF or text) via LLM extraction."""
        batch = _ready_for_additions(get_batch(batch_id))
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "document exceeds 10 MB")
        content = data if data.startswith(b"%PDF") else data.decode("utf-8", errors="replace")
        doc_id = _next_doc_id(batch.total + 1, batch.sources.keys())
        return _detail(batch, doc_id, batch.add(doc_id, Source("document", content, file.filename)))

    def _ready_for_additions(batch: Batch) -> Batch:
        if batch.status != BatchStatus.COMPLETE:
            raise HTTPException(status.HTTP_409_CONFLICT, "batch is still processing; add invoices once it completes")
        return batch

    def _detail(batch: Batch, doc_id: str, result: InvoiceResult) -> ResultDetail:
        history = batch.history.get(doc_id, [])
        review = history[-1] if history else None
        reason, difference = reasons.headline(result)
        next_step, why = reasons.recommended(result, batch.agent.settings)
        return ResultDetail(recommended=next_step.value, recommended_why=why,
            result=result, review=review, history=history, status=reasons.status(result, review),
            reason=reason, difference=difference, checks=[Check(**c) for c in reasons.checks(result)],
            patterns=reasons.patterns(result), needs_approver=reasons.needs_approver(result, batch.agent.settings),
        )

    # ------------------------------------------------------------------ results (US-02)

    @app.get("/batches/{batch_id}/results")
    def list_results(
        batch_id: str,
        code: ExceptionCode | None = None,
        action: Action | None = None,
        band: ConfidenceBand | None = None,
        reviewed: bool | None = None,
        status_: str | None = Query(None, alias="status"),
        sort: Literal["order", "confidence", "due"] = "order",
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0),
    ) -> list[ResultRow]:
        """Review queue. sort=confidence puts the least certain first (trust design §7.1)."""
        batch = get_batch(batch_id)
        latest = batch.reviews
        rows = [_row(r, latest.get(doc_id)) for doc_id, r in list(batch.results.items())]
        rows = [r for r in rows
                if (code is None or r.code == code) and (action is None or r.action == action)
                and (band is None or r.band == band) and (reviewed is None or (r.review is not None) == reviewed)
                and (status_ is None or r.status in status_.split(","))]
        if sort == "confidence":
            rows.sort(key=lambda r: r.confidence)
        elif sort == "due":  # what AP works to: earliest due first, then the most money
            rows.sort(key=lambda r: (r.due_date or "9999", -(r.total_amount or 0)))
        return rows[offset: offset + limit]

    @app.get("/batches/{batch_id}/results/{doc_id}")
    def get_result_detail(batch_id: str, doc_id: str) -> ResultDetail:
        batch = get_batch(batch_id)
        return _detail(batch, doc_id, get_result(batch, doc_id))

    @app.get("/batches/{batch_id}/sources/{doc_id}")
    def get_source(batch_id: str, doc_id: str) -> Response:
        """Evidence link: the invoice as submitted."""
        source = get_batch(batch_id).sources.get(doc_id)
        if source is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"invoice {doc_id} not found")
        if source.kind == "invoice":
            return Response(source.content.model_dump_json(indent=2), media_type="application/json")
        if isinstance(source.content, bytes):
            return Response(source.content, media_type="application/pdf")
        return Response(source.content, media_type="text/plain; charset=utf-8")

    @app.get("/batches/{batch_id}/purchase-orders/{po_number}")
    def get_purchase_order(batch_id: str, po_number: str) -> PurchaseOrder:
        po = get_batch(batch_id).agent.store.pos.get(po_number)
        if po is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"PO {po_number} not found")
        return po

    @app.get("/batches/{batch_id}/purchase-orders/{po_number}/goods-receipt")
    def get_goods_receipt(batch_id: str, po_number: str) -> GoodsReceipt:
        gr = get_batch(batch_id).agent.store.goods_receipts.get(po_number)
        if gr is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"no goods receipt for PO {po_number}")
        return gr

    # ------------------------------------------------------------------ analyst review (US-03)

    @app.post("/batches/{batch_id}/results/{doc_id}/review", status_code=status.HTTP_201_CREATED)
    def review_result(batch_id: str, doc_id: str, body: ReviewCreate) -> Review:
        batch = get_batch(batch_id)
        result = get_result(batch, doc_id)
        c = result.classification
        new_code = body.new_code if body.new_code is not None else c.code
        is_override = (c.code is not None and new_code != c.code) or \
            (c.action == Action.AUTO_APPROVE and body.decision != Decision.APPROVE) or \
            (c.action == Action.AUTO_REJECT and body.decision != Decision.REJECT)
        if is_override and body.reason is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                "a reason code is required when overriding the agent (D-05)")
        if body.reason == OverrideReason.OTHER and not (body.note or "").strip():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                "a note is required when the reason is 'other' (D-05)")
        if body.decision in NEEDS_NOTE and len((body.note or "").strip()) < 3:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                f"say why: a note is required to {body.decision.value.replace('_', ' ')}")
        history = batch.history.get(doc_id, [])
        if body.decision == Decision.APPROVE:
            why = reasons.needs_approver(result, batch.agent.settings)
            if why and body.role != Role.APPROVER:
                raise HTTPException(status.HTTP_403_FORBIDDEN,
                                    f"an approver must approve this, because {why}; send it to an approver (D-21)")
            sent = next((r for r in reversed(history) if r.decision == Decision.SEND_TO_APPROVER), None)
            if why and sent and sent.analyst.strip().lower() == body.analyst.strip().lower():
                raise HTTPException(status.HTTP_403_FORBIDDEN,
                                    "the person who sent this for approval cannot also approve it (D-21)")
            if c.code not in (ExceptionCode.CLEAN, ExceptionCode.E01, None) \
                    and len((body.note or "").strip()) < 3:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                    "say why: a note is required to approve an invoice with an exception (D-28)")
        last = history[-1] if history else None
        if last and (last.decision, last.analyst, last.note, last.new_code) == (
                body.decision, body.analyst, body.note, new_code) and \
                (datetime.now(timezone.utc) - last.created_at).total_seconds() < 10:
            return last  # a double-click or a retried request: record it once
        review = Review(
            doc_id=doc_id, invoice_number=batch.results[doc_id].invoice_number, original_code=c.code,
            original_action=c.action, new_code=new_code, decision=body.decision, is_override=is_override,
            reason=body.reason, note=body.note, analyst=body.analyst, role=body.role,
            created_at=datetime.now(timezone.utc), proposed_action=c.proposed_action,
            settings_version=batch.agent.settings.settings_version, policy_version=batch.agent.settings.policy_version,
        )
        if c.proposed_action is not None:  # D-17: disagreeing with a proposal is not an override
            review.agrees_with_proposal = agrees(c.proposed_action, c.code, review)
        registry.record_review(batch, review)
        return review

    # ------------------------------------------------------------------ policy sandbox

    @app.post("/batches/{batch_id}/simulate")
    def simulate_policy(batch_id: str, body: PolicyOverrides) -> PolicySimulation:
        """Re-run this batch under different thresholds and report what would have changed.

        Never calls a model: recorded responses are replayed where they exist, and the rule-based
        fallbacks run where they do not, so exploring policy costs nothing.
        """
        batch = _ready_for_additions(get_batch(batch_id))
        return simulate(batch, body)

    # ------------------------------------------------------------------ dashboard (US-04) and audit (US-05)

    @app.get("/batches/{batch_id}/dashboard")
    def dashboard(batch_id: str) -> Dashboard:
        batch = get_batch(batch_id)
        return summarize(list(batch.results.values()), batch.reviews, batch.agent.settings)

    @app.get("/batches/{batch_id}/shadow")
    def shadow(batch_id: str) -> ShadowReport:
        """D-17: how often analysts agreed with what the agent would have done."""
        batch = get_batch(batch_id)
        if not batch.shadow_mode:
            raise HTTPException(status.HTTP_409_CONFLICT, f"batch {batch_id} is not in shadow mode")
        return shadow_report(list(batch.results.values()), batch.reviews)

    @app.get("/batches/{batch_id}/feedback")
    def feedback(batch_id: str) -> FeedbackReport:
        """What analyst overrides say about where the autonomy boundary should sit (D-01, D-16)."""
        batch = get_batch(batch_id)
        return analyse(batch.results, batch.reviews, batch.agent.settings)

    @app.get("/batches/{batch_id}/audit", response_model=None)
    def audit(batch_id: str, format: Literal["json", "csv"] = "json",
              action: Action | None = None) -> list[AuditRecord] | Response:
        batch = get_batch(batch_id)
        records = [_audit_record(batch, doc_id, r) for doc_id, r in batch.results.items()
                   if action is None or r.classification.action == action]
        if format == "json":
            return records
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(AuditRecord.model_fields))
        writer.writeheader()
        writer.writerows({k: _cell(v) for k, v in r.model_dump(mode="json").items()} for r in records)
        return Response(buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="audit-{batch.id}.csv"'})

    @app.get("/batches/{batch_id}/controller-summary", response_model=None)
    def controller(batch_id: str, format: Literal["json", "csv"] = "json") -> ControllerSummary | Response:
        """B09: the pack a controller signs: totals that match the dashboard, rule versions, and what is not covered."""
        batch = get_batch(batch_id)
        results = list(batch.results.values())
        s = controller_summary(batch.id, results, batch.history, batch.agent.settings,
                               summarize(results, batch.reviews, batch.agent.settings),
                               shadow_report(results, batch.reviews) if batch.shadow_mode else None)
        if format == "json":
            return s
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["section", "item", "value"])
        writer.writeheader()
        writer.writerows({k: _cell(v) for k, v in row.items()} for row in summary_rows(s))
        return Response(buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="controller-summary-{batch.id}.csv"'})

    @app.get("/batches/{batch_id}/decisions", response_model=None)
    def decisions(batch_id: str, format: Literal["json", "csv"] = "json") -> list[Review] | Response:
        """Every decision ever recorded on this batch, oldest first: the full audit history."""
        batch = get_batch(batch_id)
        events = sorted((r for rs in batch.history.values() for r in rs), key=lambda r: r.created_at)
        if format == "json":
            return events
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(Review.model_fields))
        writer.writeheader()
        writer.writerows({k: _cell(v) for k, v in e.model_dump(mode="json").items()} for e in events)
        return Response(buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="decisions-{batch.id}.csv"'})

    return app


# ---------------------------------------------------------------------- helpers


NEEDS_NOTE = {Decision.REJECT, Decision.HOLD, Decision.REQUEST_CREDIT_NOTE}


def _cell(value):
    """Stop a spreadsheet treating supplier-supplied text as a formula when the export is opened."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _next_doc_id(n: int, taken) -> str:
    while f"DOC-{n:04d}" in taken:
        n += 1
    return f"DOC-{n:04d}"


def _items(inputs: list[InvoiceInput], start: int = 1, taken=()) -> list[tuple[str, Source]]:
    items: list[tuple[str, Source]] = []
    seen = set(taken)
    for i, inp in enumerate(inputs, start):
        doc_id = inp.doc_id or _next_doc_id(i, seen)
        if doc_id in seen:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"duplicate doc_id {doc_id}")
        seen.add(doc_id)
        items.append((doc_id, Source("invoice", inp.invoice) if inp.invoice else Source("document", inp.document)))
    return items


def _summary(batch: Batch) -> BatchSummary:
    results = list(batch.results.values())
    escalated = [r for r in results if r.classification.action == Action.ESCALATE]
    latest = batch.reviews
    counts = Counter(reasons.status(r, latest.get(r.doc_id)) for r in results)
    return BatchSummary(
        id=batch.id, name=batch.name, mode=batch.mode, shadow_mode=batch.shadow_mode, domain=batch.domain,
        status=batch.status.value, created_at=batch.created_at,
        total=batch.total, processed=len(results), failed=len(batch.errors), escalated=len(escalated),
        pending_review=counts["to_decide"], counts=dict(counts),
    )


def _row(r: InvoiceResult, review: Review | None) -> ResultRow:
    inv = r.extraction.invoice
    po = r.match.matched_po if r.match else None
    c = r.classification
    reason, difference = reasons.headline(r)
    return ResultRow(
        doc_id=r.doc_id, invoice_number=r.invoice_number,
        supplier_name=inv.supplier_name if inv else None, total_amount=inv.total_amount if inv else None,
        po_number=po.po_number if po else None, match_method=r.match.method if r.match else None,
        code=c.code, action=c.action, proposed_action=c.proposed_action, confidence=c.confidence, band=c.band,
        summary=r.brief.summary if r.brief else c.rationale,
        review=review.decision if review else None, is_override=bool(review and review.is_override),
        status=reasons.status(r, review), reason=reason, difference=difference,
        due_date=inv.due_date.isoformat() if inv else None, currency=inv.currency if inv else "GBP",
    )


def _audit_record(batch: Batch, doc_id: str, r: InvoiceResult) -> AuditRecord:
    inv = r.extraction.invoice
    c = r.classification
    review = batch.reviews.get(doc_id)
    return AuditRecord(
        batch_id=batch.id, doc_id=doc_id, invoice_number=r.invoice_number,
        supplier_name=inv.supplier_name if inv else None, total_amount=str(inv.total_amount) if inv else None,
        processed_at=r.processed_at, mode=r.mode,
        po_number=r.match.matched_po.po_number if r.match and r.match.matched_po else None,
        match_method=r.match.method if r.match else None, match_score=r.match.score if r.match else None,
        code=c.code.value if c.code else None, action=c.action.value,
        proposed_action=c.proposed_action.value if c.proposed_action else None,
        confidence=c.confidence, band=c.band.value,
        rationale=c.rationale,
        discrepancies=" | ".join(d.detail for d in r.validation.discrepancies) if r.validation else "",
        llm_calls=len(r.llm_calls),
        review_decision=review.decision.value if review else None, reviewed_by=review.analyst if review else None,
        review_reason=review.reason.value if review and review.reason else None,
        is_override=bool(review and review.is_override),
        actor_type="person" if review else ("system" if c.code is None and r.validation is None else "agent"),
        agent_decision=(c.proposed_action or c.action).value,
        person_decision=review.decision.value if review else None,
        person_role=review.role.value if review else None,
        settings_version=(review.settings_version if review and review.settings_version
                          else batch.agent.settings.settings_version),
        policy_version=(review.policy_version if review and review.policy_version
                        else batch.agent.settings.policy_version),
        checks_not_performed=" | ".join(f"{s.label} ({s.reason})" for s in r.validation.checks_not_performed)
        if r.validation else "all checks: processing stopped",
    )


app = create_app()
