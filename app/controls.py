"""What a financial controller needs to sign off a batch (brief 004, B09).

Totals come from the same `summarize` as the dashboard, so the export cannot disagree with it.
"""

from __future__ import annotations

from collections import Counter

from pydantic import BaseModel

from app.config import Settings
from app.metrics import Dashboard
from app.models import InvoiceResult, Review
from app.shadow import ShadowReport

# Stated in every export, because an audit pack that implies more coverage than it has is worse than none.
NOT_COVERED = [
    "Identity is a name and role chosen in the browser. There is no sign-in, so a person's identity is not verified.",
    "Nothing is paid here. Approval releases an invoice for payment in another system, which keeps its own log.",
    "Duplicate history covers invoices processed by this tool only, not those paid through other channels.",
    "In demo mode, AI model answers are recorded responses replayed, not live calls.",
    "Changes made to purchase orders or goods receipts after processing are not tracked.",
    "Confidence is a rule-based score, not a calibrated probability.",
    "Saved batch files on disk can be edited outside the tool without leaving a trace; there is no tamper-evident log.",
    "There is no preparer or reviewer sign-off on this summary; it is a report, not an attestation.",
]


class ControllerSummary(BaseModel):
    batch_id: str
    settings_version: str
    policy_version: str
    shadow_mode: bool
    invoices: int
    decided_by_agent: int
    auto_approved: int
    auto_rejected: int
    escalated: int
    reviewed_by_people: int
    overrides: int
    reversed_agent_decisions: int
    approved_by_approver_role: int
    not_auto_approved_because_checks_did_not_run: int
    value_auto_approved: str            # £ totals, so the controller sees money as well as counts
    value_auto_rejected: str
    value_escalated: str
    value_approved_by_people: str
    analyst_approval_limit: str
    agent_approval_limit: str           # "none" when the agent may approve any size of invoice
    prepared_at: str
    by_code_and_action: dict[str, int]
    overrides_by_reason: dict[str, int]
    shadow_agreement_rate: float | None
    not_covered: list[str]


def controller_summary(batch_id: str, results: list[InvoiceResult], history: dict[str, list[Review]],
                       settings: Settings, dashboard: Dashboard, shadow: ShadowReport | None) -> ControllerSummary:
    from datetime import datetime, timezone
    from decimal import Decimal
    by_action = dashboard.by_action
    latest = [h[-1] for h in history.values() if h]
    total = lambda rs: str(sum((r.extraction.invoice.total_amount for r in rs if r.extraction.invoice), Decimal(0)))  # noqa: E731
    approved_by_people = {r.doc_id for r in latest if r.decision.value == "approve"}
    return ControllerSummary(
        batch_id=batch_id, settings_version=settings.settings_version, policy_version=settings.policy_version,
        shadow_mode=settings.shadow_mode, invoices=dashboard.invoices,
        decided_by_agent=by_action.get("auto_approve", 0) + by_action.get("auto_reject", 0),
        auto_approved=by_action.get("auto_approve", 0), auto_rejected=by_action.get("auto_reject", 0),
        escalated=by_action.get("escalate", 0), reviewed_by_people=dashboard.reviewed, overrides=dashboard.overrides,
        reversed_agent_decisions=dashboard.reversed_autonomous_decisions,
        approved_by_approver_role=sum(1 for r in latest if r.decision.value == "approve" and r.role.value == "approver"),
        not_auto_approved_because_checks_did_not_run=sum(
            1 for r in results if r.validation and r.classification.code is not None
            and r.classification.code.value in ("clean", "E01") and r.classification.action.value == "escalate"
            and any(s.required_for_approval for s in r.validation.checks_not_performed)),
        by_code_and_action=dict(sorted(Counter(
            f"{r.classification.code.value if r.classification.code else 'unclassified'} / {r.classification.action.value}"
            for r in results).items())),
        overrides_by_reason=dashboard.override_reasons,
        value_auto_approved=total([r for r in results if r.classification.action.value == "auto_approve"]),
        value_auto_rejected=total([r for r in results if r.classification.action.value == "auto_reject"]),
        value_escalated=total([r for r in results if r.classification.action.value == "escalate"]),
        value_approved_by_people=total([r for r in results if r.doc_id in approved_by_people]),
        analyst_approval_limit=str(settings.analyst_approval_limit),
        agent_approval_limit=str(settings.agent_approval_limit) if settings.agent_approval_limit is not None else (
            "none: the agent may approve invoices above the analyst limit"),
        prepared_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        shadow_agreement_rate=shadow.agreement_rate if shadow else None,
        not_covered=NOT_COVERED,
    )


def summary_rows(s: ControllerSummary) -> list[dict[str, str]]:
    """Flat section / item / value rows, so the pack opens cleanly in a spreadsheet."""
    rows = [{"section": "batch", "item": k, "value": str(v)} for k, v in s.model_dump().items()
            if not isinstance(v, (dict, list))]
    rows += [{"section": "decisions by code and action", "item": k, "value": str(v)} for k, v in s.by_code_and_action.items()]
    rows += [{"section": "overrides by reason", "item": k, "value": str(v)} for k, v in s.overrides_by_reason.items()]
    rows += [{"section": "not covered by this log", "item": str(i + 1), "value": v} for i, v in enumerate(s.not_covered)]
    return rows
