"""Request and response bodies for the HTTP API."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.config import RunMode
from app.models import (
    Action,
    ConfidenceBand,
    Decision,
    ExceptionCode,
    GoodsReceipt,
    Invoice,
    InvoiceResult,
    OverrideReason,
    PurchaseOrder,
    Review,
    Role,
)


class InvoiceInput(BaseModel):
    """One invoice: either already structured, or the raw document text for LLM extraction."""

    doc_id: str | None = None
    invoice: Invoice | None = None
    document: str | None = None

    @model_validator(mode="after")
    def exactly_one(self) -> InvoiceInput:
        if (self.invoice is None) == (self.document is None):
            raise ValueError("provide exactly one of 'invoice' or 'document'")
        return self


class BatchCreate(BaseModel):
    name: str | None = None
    mode: RunMode | None = None  # defaults to the server's configured mode
    shadow_mode: bool | None = None  # D-17; can turn it on, not off
    purchase_orders: list[PurchaseOrder]
    goods_receipts: list[GoodsReceipt] = Field(default_factory=list)
    invoices: list[InvoiceInput] = Field(default_factory=list)


class DemoBatchCreate(BaseModel):
    mode: RunMode | None = None
    shadow_mode: bool | None = None  # D-17; can turn it on, not off
    input: Literal["structured", "documents"] = "structured"  # documents require an LLM (live or demo fixtures)
    limit: int | None = Field(default=None, ge=1)
    dataset: Literal["ap", "property"] = "ap"  # property: cleaning and maintenance invoices (data/property)


class BatchSummary(BaseModel):
    id: str
    name: str
    mode: RunMode
    shadow_mode: bool = False
    domain: str = "ap"
    status: str
    created_at: datetime
    total: int
    processed: int
    failed: int
    escalated: int
    pending_review: int  # still to decide
    counts: dict[str, int] = Field(default_factory=dict)  # by workflow status: to_decide, waiting, with_approver, done


class ResultRow(BaseModel):
    """Compact row for the review queue."""

    doc_id: str
    invoice_number: str | None
    supplier_name: str | None
    total_amount: Decimal | None
    po_number: str | None
    match_method: str | None
    code: ExceptionCode | None
    action: Action
    proposed_action: Action | None = None  # D-17 shadow mode
    confidence: float
    band: ConfidenceBand
    summary: str
    review: Decision | None
    is_override: bool
    status: str = "to_decide"  # to_decide · waiting · with_approver · done · auto_approved · auto_rejected
    reason: str = ""  # the specific problem in plain words
    difference: Decimal | None = None  # money the problem concerns; positive means more than agreed
    due_date: str | None = None
    currency: str = "GBP"


class Check(BaseModel):
    label: str
    outcome: Literal["passed", "failed", "not_checked"]
    source: str  # where the evidence came from: calculated, purchase order, goods receipt, AI model…


class ResultDetail(BaseModel):
    result: InvoiceResult
    review: Review | None
    history: list[Review] = Field(default_factory=list)
    status: str = "to_decide"
    reason: str = ""
    difference: Decimal | None = None
    checks: list[Check] = Field(default_factory=list)
    patterns: list[str] = Field(default_factory=list)
    needs_approver: str | None = None  # why an analyst alone may not approve it (D-21)
    recommended: str = "hold"            # suggested next step, from rules (app/reasons.py)
    recommended_why: str = ""


class ReviewCreate(BaseModel):
    decision: Decision
    new_code: ExceptionCode | None = None  # omit to keep the agent's classification
    reason: OverrideReason | None = None  # required when this overrides the agent (D-05)
    note: str | None = None
    analyst: str = Field(min_length=1)
    role: Role = Role.ANALYST


class AuditRecord(BaseModel):
    """US-05: one line of the audit trail."""

    batch_id: str
    doc_id: str
    invoice_number: str | None
    supplier_name: str | None
    total_amount: str | None
    processed_at: datetime
    mode: str
    po_number: str | None
    match_method: str | None
    match_score: float | None
    code: str | None
    action: str
    proposed_action: str | None  # D-17 shadow mode: what the agent would have done
    confidence: float
    band: str
    rationale: str
    discrepancies: str
    llm_calls: int
    review_decision: str | None
    reviewed_by: str | None
    review_reason: str | None
    is_override: bool
    # Brief 004: who acted, under which rules, and what could not be checked
    actor_type: Literal["agent", "person", "system"] = "agent"
    agent_decision: str = ""          # what the agent did or, in shadow mode, proposed
    person_decision: str | None = None
    person_role: str | None = None
    settings_version: str = ""
    policy_version: str = ""
    checks_not_performed: str = ""


# --------------------------------------------------------------------------- policy sandbox


class PolicyOverrides(BaseModel):
    """Thresholds to try. Anything omitted keeps the batch's configured value."""

    tolerance_pct: Decimal | None = Field(default=None, ge=0, le=1)
    tolerance_absolute: Decimal | None = Field(default=None, ge=0)
    auto_approve_confidence: float | None = Field(default=None, ge=0, le=1)
    auto_reject_duplicate_confidence: float | None = Field(default=None, ge=0, le=1)
    auto_resolvable: list[ExceptionCode] | None = None


class PolicyOutcome(BaseModel):
    by_action: dict[str, int]
    auto_resolution_rate: float
    straight_through_rate: float


class PolicyChange(BaseModel):
    doc_id: str
    invoice_number: str | None
    supplier_name: str | None
    total_amount: Decimal | None
    before_code: ExceptionCode | None
    before_action: Action
    after_code: ExceptionCode | None
    after_action: Action
    after_confidence: float


class PolicySimulation(BaseModel):
    """What this batch would have looked like under different rules (US-04, D-01, D-02)."""

    applied: dict[str, str]
    llm: str  # "replayed" (recorded responses) or "rules" (no model)
    before: PolicyOutcome
    after: PolicyOutcome
    changed: list[PolicyChange]
    newly_autonomous: int  # escalations the agent would now settle alone
    newly_escalated: int  # decisions it would now hand back to a human
    risk: list[str]
