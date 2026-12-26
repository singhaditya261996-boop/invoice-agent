"""Agent configuration: tolerances, confidence thresholds, and autonomy rules.

Every value here traces to a decision in docs/decision-log.md. Change them there first.
"""

from __future__ import annotations

import os
from pathlib import Path
from decimal import Decimal
from enum import Enum

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from app.models import ExceptionCode


class RunMode(str, Enum):
    DEMO = "demo"  # cached LLM responses from data/fixtures (PRD §3.4)
    LIVE = "live"  # real Claude API calls
    OFFLINE = "offline"  # no LLM: rule-based fallbacks only (tests, deterministic baseline)


class ToleranceConfig(BaseModel):
    """D-02: default is 1% or GBP 50, whichever is smaller. Overridable per supplier / cost centre."""

    pct: Decimal = Decimal("0.01")
    absolute: Decimal = Decimal("50.00")

    def limit_for(self, po_total: Decimal) -> Decimal:
        return min(po_total * self.pct, self.absolute)


class Settings(BaseModel):
    mode: RunMode = RunMode.DEMO
    llm_provider: str = "anthropic"  # "anthropic" (the model this product would ship with) or "google"
    llm_model: str = "claude-opus-5"
    google_model: str = "gemini-2.5-flash"
    llm_effort: str = "medium"  # low | medium | high | xhigh | max; tune against eval (Step 5)
    llm_max_tokens: int = 16000
    record_fixtures: bool = False  # live mode: also write responses to the demo-mode fixture store
    reuse_recorded: bool = False  # live mode: replay an identical earlier request instead of paying again
    fixtures_path: Path = Path(__file__).resolve().parents[1] / "data" / "fixtures" / "llm_responses.json"

    # D-02 tolerances
    default_tolerance: ToleranceConfig = Field(default_factory=ToleranceConfig)
    supplier_tolerances: dict[str, ToleranceConfig] = Field(default_factory=dict)  # keyed by supplier_id
    cost_centre_tolerances: dict[str, ToleranceConfig] = Field(default_factory=dict)

    # D-06: asymmetric thresholds
    auto_approve_confidence: float = 0.95
    auto_reject_duplicate_confidence: float = 0.85

    # D-01: only these exception types may be auto-resolved in MVP
    auto_resolvable: frozenset[ExceptionCode] = frozenset({ExceptionCode.E01, ExceptionCode.E04})
    # D-16: the ceiling autonomy may ever reach, whatever the evidence says. The exception taxonomy
    # marks the rest "always escalate" because they are questions of authority or identity — paying
    # more than the PO authorises, paying with no PO at all, paying a different legal entity — and no
    # override rate answers those. A low override rate means the agent categorises them correctly,
    # which is a different claim entirely.
    eligible_for_autonomy: frozenset[ExceptionCode] = frozenset({
        ExceptionCode.E01, ExceptionCode.E03, ExceptionCode.E04, ExceptionCode.E07})
    # D-18: eligible categories whose correct resolution needs an action the product does not have.
    # Today the agent can only approve an invoice as billed, and these invoices are billed wrongly:
    # E03 for the full PO quantity although fewer arrived, E07 with VAT the agent recalculated as
    # wrong. Accuracy alone cannot make them autonomous; the missing action has to be built first.
    autonomy_needs_action: dict[ExceptionCode, str] = Field(default_factory=lambda: {
        ExceptionCode.E03: "settle at the quantity actually delivered",
        ExceptionCode.E07: "return the invoice to the supplier for corrected VAT",
    })

    # D-17 shadow mode: the agent proposes, analysts decide, nothing is approved or rejected on its
    # own. Read once when a batch is created, so a batch is either shadowed throughout or not at all.
    shadow_mode: bool = False

    # D-21: an analyst may approve up to this invoice total; above it, or above the PO, needs an approver.
    analyst_approval_limit: Decimal = Decimal("10000")
    # D-28: the largest invoice the agent may approve on its own. None keeps today's behaviour, in which the agent
    # may approve invoices an analyst could not. Setting it to the analyst limit removes about 30% of auto-approvals
    # on the synthetic set, so it is the owner's decision. The controller summary states which applies.
    agent_approval_limit: Decimal | None = None

    # D-27 billback auditor (scenarios/str_billback): an expense may exceed its rate card or agreed quote by this
    # share before it is flagged. Owner markups must match the management agreement exactly.
    billback_rate_tolerance: Decimal = Decimal("0.05")
    billback_demo_enabled: bool = True

    # Failure taxonomy: "False match" mitigation
    min_match_score: float = 0.95
    min_match_margin: float = 0.05  # best fuzzy candidate must beat the runner-up by this much

    # PRD §3.1 Step 2 fuzzy-match window
    fuzzy_amount_window_pct: Decimal = Decimal("0.10")
    fuzzy_date_window_days: int = 90

    # PRD §3.1 Step 1 fallback. Threshold value not specified in PRD — assumption, revisit after eval.
    min_extraction_confidence: float = 0.90

    # Duplicate detection window (PRD §2.3: same or ±1 day)
    duplicate_date_window_days: int = 1
    # D-26: invoices are also checked against every earlier uploaded batch, not only their own
    cross_batch_duplicates: bool = True
    # D-26: same PO and amount, new invoice number, at least this many days later reads as a recurring bill.
    # Off by default: turning it on lets such bills be approved without a duplicate warning (CLAUDE.md rule 3).
    recognise_recurring_bills: bool = False
    recurring_bill_min_days: int = 25

    # UK VAT (PRD §2.3)
    vat_rate: Decimal = Decimal("0.20")
    # Per-line rounding can differ from rounding on the subtotal by a few pence.
    tax_rounding_tolerance: Decimal = Decimal("0.05")

    # Without a goods receipt the three-way match is incomplete (US-06: flag uncertainty)
    missing_gr_confidence_factor: float = 0.85
    # Several discrepancies on one invoice: root cause is a judgement call
    overlapping_confidence_factor: float = 0.85

    # Cost reporting. USD list prices per million tokens (input, output); GBP rate is an assumption.
    llm_prices_usd_per_mtok: dict[str, tuple[float, float]] = Field(default_factory=lambda: {
        "claude-opus-5": (5.0, 25.0),
        "claude-opus-4-8": (5.0, 25.0),
        "claude-sonnet-5": (2.0, 10.0),
        "claude-haiku-4-5": (1.0, 5.0),
    })
    gbp_per_usd: float = 0.79

    @property
    def model_name(self) -> str:
        return self.google_model if self.llm_provider == "google" else self.llm_model

    # API
    review_log_path: Path = Path(__file__).resolve().parents[1] / "var" / "reviews.jsonl"
    state_dir: Path | None = None  # where batches are saved; defaults to a "batches" folder beside the review log

    # Not part of how an invoice is decided, so not part of the version (brief 004).
    _UNVERSIONED = {"fixtures_path", "review_log_path", "state_dir", "cors_origins", "record_fixtures", "reuse_recorded",
                    "llm_prices_usd_per_mtok", "gbp_per_usd", "billback_demo_enabled", "llm_max_tokens"}
    _POLICY = {"default_tolerance", "supplier_tolerances", "cost_centre_tolerances", "auto_approve_confidence",
               "auto_reject_duplicate_confidence", "auto_resolvable", "shadow_mode", "analyst_approval_limit",
               "agent_approval_limit"}

    def _digest(self, fields: set[str] | None, exclude: set[str] = frozenset()) -> str:
        import hashlib
        import json
        data = self.model_dump(mode="json", include=fields, exclude=exclude or None)
        canonical = json.dumps(data, sort_keys=True, default=lambda v: sorted(v) if isinstance(v, (set, frozenset)) else str(v))
        return hashlib.sha256(canonical.encode()).hexdigest()[:12]

    @property
    def settings_version(self) -> str:
        """Stable fingerprint of every setting that can change a decision. Same settings, same value."""
        return self._digest(None, self._UNVERSIONED)

    @property
    def policy_version(self) -> str:
        """Fingerprint of the autonomy policy alone: tolerances, thresholds, what may be settled alone, who may approve."""
        return self._digest(self._POLICY)

    @property
    def batches_dir(self) -> Path:
        return self.state_dir or self.review_log_path.parent / "batches"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Feedback loop (D-16): the evidence bar before autonomy is recommended to move
    # 40 reviews is the smallest sample where a clean record can clear the bar below: with 20, even
    # zero overrides leaves a 16% upper bound, so widening could never be recommended.
    feedback_min_reviews: int = 40  # per category, before any recommendation is made
    # Tied to the PRD's own < 15% override target: widen only when we are 95% confident the
    # category's true override rate is already below what the product promises.
    feedback_widen_max_override: float = 0.15
    feedback_narrow_min_override: float = 0.25  # matches the PRD's rollback trigger
    feedback_narrow_min_reversal: float = 0.05  # reversed autonomous decisions are the louder signal

    # Trust design §7.1 confidence bands
    band_green_min: float = 0.90
    band_amber_min: float = 0.70

    def tolerance_for(self, supplier_id: str | None, cost_centre: str | None) -> ToleranceConfig:
        """Supplier override beats cost-centre override beats default."""
        if supplier_id and supplier_id in self.supplier_tolerances:
            return self.supplier_tolerances[supplier_id]
        if cost_centre and cost_centre in self.cost_centre_tolerances:
            return self.cost_centre_tolerances[cost_centre]
        return self.default_tolerance


def load_settings() -> Settings:
    """Settings from the environment, loading a local .env first (never committed)."""
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    provider = os.getenv("INVOICE_AGENT_PROVIDER", "anthropic")
    model = os.getenv("INVOICE_AGENT_MODEL")  # demo mode must name the model whose responses were recorded
    return Settings(
        mode=RunMode(os.getenv("INVOICE_AGENT_MODE", RunMode.DEMO.value)),
        llm_provider=provider,
        billback_demo_enabled=os.getenv("INVOICE_AGENT_BILLBACK_DEMO", "1").lower() not in ("0", "false", "no"),
        **({"google_model" if provider == "google" else "llm_model": model} if model else {}),
    )
