"""Batch registry, saved to disk so nothing is lost on restart.

Each batch is written to `<batches_dir>/<id>.json` when it finishes processing, when an invoice is
added and after every decision. On start-up, saved batches are loaded and the duplicate history is
rebuilt from their results, so later invoices are still checked against earlier ones. Decisions are
also appended to the JSONL review log (D-05). One process and a local disk: a real deployment would
use a database (D-14).
"""

from __future__ import annotations

import base64
import json
import logging
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

from app.agent.llm import make_llm
from app.agent.pipeline import InvoiceAgent
from app.agent.tools import DataStore
from app.config import RunMode, Settings
from app.models import GoodsReceipt, Invoice, InvoiceResult, PurchaseOrder, Review

Raw = Invoice | str | bytes
log = logging.getLogger("invoice_agent.state")


class BatchStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETE = "complete"


@dataclass
class Source:
    kind: str  # "invoice" | "document"
    content: Raw
    filename: str | None = None

    def dump(self) -> dict:
        if isinstance(self.content, Invoice):
            content, encoding = self.content.model_dump(mode="json"), "invoice"
        elif isinstance(self.content, bytes):
            content, encoding = base64.b64encode(self.content).decode(), "base64"
        else:
            content, encoding = self.content, "text"
        return {"kind": self.kind, "content": content, "encoding": encoding, "filename": self.filename}

    @classmethod
    def load(cls, data: dict) -> Source:
        content = {"invoice": lambda c: Invoice.model_validate(c), "base64": base64.b64decode,
                   "text": lambda c: c}[data["encoding"]](data["content"])
        return cls(data["kind"], content, data.get("filename"))


@dataclass
class Batch:
    id: str
    name: str
    mode: RunMode
    created_at: datetime
    agent: InvoiceAgent
    pending: list[tuple[str, Source]]
    domain: str = "ap"  # kept for saved batches; every batch is accounts payable
    # D-26: uploaded batches share one invoice history, so a resent invoice is caught in a later batch.
    # Demo replays do not: they re-run the same fixed sample, so every invoice would be its own duplicate.
    shared_history: bool = False
    sources: dict[str, Source] = field(default_factory=dict)
    results: dict[str, InvoiceResult] = field(default_factory=dict)  # insertion = processing order
    history: dict[str, list[Review]] = field(default_factory=dict)  # every decision, oldest first
    errors: dict[str, str] = field(default_factory=dict)
    status: BatchStatus = BatchStatus.QUEUED
    lock: threading.Lock = field(default_factory=threading.Lock)
    on_change: Callable[[Batch], None] | None = None

    @property
    def reviews(self) -> dict[str, Review]:
        """The latest decision per invoice: what the queue, dashboard and feedback loop act on."""
        return {doc_id: decisions[-1] for doc_id, decisions in self.history.items() if decisions}

    @property
    def shadow_mode(self) -> bool:
        return self.agent.settings.shadow_mode

    @property
    def total(self) -> int:
        return len(self.sources)

    def run(self) -> None:
        """Process queued invoices in order (so each is duplicate-checked against earlier ones)."""
        self.status = BatchStatus.PROCESSING
        while self.pending:
            doc_id, source = self.pending.pop(0)
            self._process(doc_id, source)
        self.status = BatchStatus.COMPLETE
        self._changed()

    def add(self, doc_id: str, source: Source) -> InvoiceResult:
        self.sources[doc_id] = source
        result = self._process(doc_id, source)
        self._changed()
        return result

    def _process(self, doc_id: str, source: Source) -> InvoiceResult:
        with self.lock:
            result, error = self.agent.process_or_escalate(source.content, doc_id)
            if error is not None:
                self.errors[doc_id] = f"{type(error).__name__}: {error}"
                log.warning("invoice %s in batch %s could not be processed: %s", doc_id, self.id, error)
            self.results[doc_id] = result
            return result

    def _changed(self) -> None:
        if self.on_change:
            self.on_change(self)

    def dump(self) -> dict:
        store = self.agent.store
        return {
            "id": self.id, "name": self.name, "mode": self.mode.value, "domain": self.domain,
            "shared_history": self.shared_history,
            "shadow_mode": self.shadow_mode, "created_at": self.created_at.isoformat(),
            "purchase_orders": [p.model_dump(mode="json") for p in store.pos.values()],
            "goods_receipts": [g.model_dump(mode="json") for g in store.goods_receipts.values()],
            "sources": {d: s.dump() for d, s in self.sources.items()},
            "results": [r.model_dump(mode="json") for r in self.results.values()],
            "history": {d: [r.model_dump(mode="json") for r in rs] for d, rs in self.history.items()},
            "errors": self.errors,
        }


class Registry:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.batches: dict[str, Batch] = {}
        self._log_lock = threading.Lock()
        self._save_lock = threading.Lock()
        # D-26: uploaded batches share one live invoice history and one processing lock, so every duplicate check
        # sees every invoice processed so far, in whichever batch and whenever it was added.
        self._shared_processed: list = []
        self._shared_lock = threading.Lock()
        self._load()

    def create(
        self,
        name: str | None,
        mode: RunMode | None,
        purchase_orders: list[PurchaseOrder],
        goods_receipts: list[GoodsReceipt],
        items: list[tuple[str, Source]],
        shadow_mode: bool | None = None,
        domain: str = "ap",
        shared_history: bool = False,
    ) -> Batch:
        batch_id = f"B-{uuid.uuid4().hex[:8]}"
        batch = Batch(
            id=batch_id, name=name or batch_id, mode=mode or self.settings.mode, domain=domain,
            created_at=datetime.now(timezone.utc),
            agent=self._agent(purchase_orders, goods_receipts, mode, shadow_mode),
            pending=list(items), sources=dict(items), on_change=self.save, shared_history=shared_history,
        )
        self._share(batch)
        self.batches[batch_id] = batch
        return batch

    def _share(self, batch: Batch) -> None:
        if batch.shared_history and self.settings.cross_batch_duplicates:
            batch.agent.store.processed = self._shared_processed
            batch.agent.store.label = batch.id
            batch.lock = self._shared_lock

    def _mark_rejected(self, batch: Batch, doc_id: str) -> None:
        """D-28: a later copy of an invoice a person rejected may be its corrected resubmission."""
        store = batch.agent.store
        ref = f"{store.label}/{doc_id}" if store.label else doc_id
        for p in store.processed:
            if p.doc_id == ref:
                p.rejected_by_person = True

    def _agent(self, pos, grs, mode: RunMode | None, shadow_mode: bool | None) -> InvoiceAgent:
        settings = self.settings.model_copy(update={
            "mode": mode or self.settings.mode,
            # A safety setting: a request may turn it on, but never off when the server has it on (D-17).
            "shadow_mode": self.settings.shadow_mode or bool(shadow_mode),
        })
        return InvoiceAgent(DataStore(pos, grs), settings, make_llm(settings))

    def record_review(self, batch: Batch, review: Review) -> None:
        batch.history.setdefault(review.doc_id, []).append(review)
        if review.decision.value == "reject":
            self._mark_rejected(batch, review.doc_id)
        path = self.settings.review_log_path
        with self._log_lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a") as f:
                f.write(review.model_dump_json() + "\n")
        self.save(batch)

    # ------------------------------------------------------------------ persistence

    def save(self, batch: Batch) -> None:
        """Write atomically, so a crash mid-write never leaves a half-written batch."""
        directory = self.settings.batches_dir
        with self._save_lock:
            directory.mkdir(parents=True, exist_ok=True)
            tmp = directory / f"{batch.id}.json.tmp"
            tmp.write_text(json.dumps(batch.dump()))
            tmp.replace(directory / f"{batch.id}.json")

    def _load(self) -> None:
        directory = self.settings.batches_dir
        if not directory.is_dir():
            return
        saved = []
        for path in directory.glob("*.json"):
            try:
                saved.append(json.loads(path.read_text()))
            except Exception as e:  # one unreadable file must not stop the service starting
                log.error("could not read saved batch %s: %s", path.name, e)
        for data in sorted(saved, key=lambda d: d["created_at"]):  # oldest first, so shared history rebuilds in order
            try:
                self.batches[data["id"]] = self._restore(data)
            except Exception as e:
                log.error("could not load saved batch %s: %s", data.get("id"), e)

    def _restore(self, data: dict) -> Batch:
        pos = [PurchaseOrder.model_validate(p) for p in data["purchase_orders"]]
        grs = [GoodsReceipt.model_validate(g) for g in data["goods_receipts"]]
        mode = RunMode(data["mode"])
        agent = self._agent(pos, grs, mode, data["shadow_mode"])
        results = [InvoiceResult.model_validate(r) for r in data["results"]]
        probe = Batch(id=data["id"], name="", mode=mode, created_at=datetime.fromisoformat(data["created_at"]),
                      agent=agent, pending=[], shared_history=data.get("shared_history", False))
        self._share(probe)
        for r in results:  # rebuild the duplicate history exactly as processing left it
            if r.extraction.invoice is not None:
                agent.store.record(r.doc_id, r.extraction.invoice, r.match.matched_po if r.match else None,
                                   verified=r.match is not None)
        sources = {d: Source.load(s) for d, s in data["sources"].items()}
        done = {r.doc_id for r in results}
        batch = Batch(
            id=data["id"], name=data["name"], mode=mode, domain=data.get("domain", "ap"),
            shared_history=data.get("shared_history", False),
            created_at=datetime.fromisoformat(data["created_at"]), agent=agent,
            pending=[(d, s) for d, s in sources.items() if d not in done], sources=sources,
            results={r.doc_id: r for r in results}, errors=data.get("errors", {}),
            history={d: [Review.model_validate(r) for r in rs] for d, rs in data.get("history", {}).items()},
            status=BatchStatus.COMPLETE, on_change=self.save, lock=probe.lock,
        )
        for doc_id, review in batch.reviews.items():
            if review.decision.value == "reject":
                self._mark_rejected(batch, doc_id)
        if batch.pending:  # interrupted while processing: finish the rest
            threading.Thread(target=batch.run, daemon=True).start()
        return batch
