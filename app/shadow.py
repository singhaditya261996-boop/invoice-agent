"""Shadow mode (D-17): how often analysts agree with what the agent would have done.

In shadow mode the agent decides nothing on its own. It records a proposal on every invoice it could
read, and every invoice goes to an analyst. This compares the two, so a customer can see the agent
agreeing with their own team on their own invoices before any autonomy is switched on.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel

from app.models import Action, Decision, ExceptionCode, InvoiceResult, Review

# The decision that carries out each proposal. A proposed escalation asks for a person, so any
# decision carries it out; agreement then rests on the classification alone.
CARRIES_OUT = {Action.AUTO_APPROVE: Decision.APPROVE, Action.AUTO_REJECT: Decision.REJECT}


def agrees(proposed: Action, original_code: ExceptionCode | None, review: Review) -> bool:
    """The analyst agrees when they keep the agent's classification and carry out its proposal."""
    expected = CARRIES_OUT.get(proposed)
    return review.new_code == original_code and (expected is None or review.decision == expected)


class AgreementRow(BaseModel):
    key: str  # a proposed action, or an exception code
    proposed: int
    reviewed: int
    agreed: int
    agreement_rate: float | None


class ShadowCase(BaseModel):
    doc_id: str
    invoice_number: str | None
    supplier_name: str | None
    total_amount: Decimal | None
    code: ExceptionCode | None
    confidence: float
    decision: Decision
    analyst: str
    note: str | None


class ShadowReport(BaseModel):
    invoices: int
    with_proposal: int
    without_proposal: int  # could not be read: no proposal to compare against
    reviewed: int
    agreed: int
    agreement_rate: float | None
    by_action: list[AgreementRow]
    by_category: list[AgreementRow]
    # Proposed approvals an analyst rejected or held: what the agent would have paid that a person would not.
    would_have_paid: list[ShadowCase]
    would_have_paid_total: Decimal
    # Proposed rejections an analyst approved: costly in a different way, to the supplier relationship.
    would_have_rejected: list[ShadowCase]


def _row(key: str, results: list[InvoiceResult], reviews: dict[str, Review]) -> AgreementRow:
    reviewed = [r for r in results if r.doc_id in reviews]
    agreed = sum(bool(reviews[r.doc_id].agrees_with_proposal) for r in reviewed)
    return AgreementRow(key=key, proposed=len(results), reviewed=len(reviewed), agreed=agreed,
                        agreement_rate=round(agreed / len(reviewed), 4) if reviewed else None)


def _case(r: InvoiceResult, review: Review) -> ShadowCase:
    inv = r.extraction.invoice
    return ShadowCase(
        doc_id=r.doc_id, invoice_number=r.invoice_number, supplier_name=inv.supplier_name if inv else None,
        total_amount=inv.total_amount if inv else None, code=r.classification.code,
        confidence=r.classification.confidence, decision=review.decision, analyst=review.analyst, note=review.note,
    )


def report(results: list[InvoiceResult], reviews: dict[str, Review]) -> ShadowReport:
    proposed = [r for r in results if r.classification.proposed_action is not None]
    reviewed = [r for r in proposed if r.doc_id in reviews]
    agreed = sum(bool(reviews[r.doc_id].agrees_with_proposal) for r in reviewed)

    by_action = [_row(a.value, [r for r in proposed if r.classification.proposed_action == a], reviews)
                 for a in Action if any(r.classification.proposed_action == a for r in proposed)]
    codes = sorted({r.classification.code for r in proposed if r.classification.code}, key=lambda c: c.value)
    by_category = [_row(c.value, [r for r in proposed if r.classification.code == c], reviews) for c in codes]

    def proposals(action: Action, decisions: set[Decision]) -> list[ShadowCase]:
        return [_case(r, reviews[r.doc_id]) for r in reviewed
                if r.classification.proposed_action == action and reviews[r.doc_id].decision in decisions]

    # A hold on a would-be approval counts until it is resolved: the cautious reading (brief 002).
    would_have_paid = proposals(Action.AUTO_APPROVE, {Decision.REJECT, Decision.HOLD, Decision.SEND_TO_APPROVER,
                                                      Decision.REQUEST_CREDIT_NOTE})
    return ShadowReport(
        invoices=len(results), with_proposal=len(proposed), without_proposal=len(results) - len(proposed),
        reviewed=len(reviewed), agreed=agreed,
        agreement_rate=round(agreed / len(reviewed), 4) if reviewed else None,
        by_action=by_action, by_category=by_category,
        would_have_paid=would_have_paid,
        would_have_paid_total=sum((c.total_amount or Decimal(0) for c in would_have_paid), Decimal(0)),
        would_have_rejected=proposals(Action.AUTO_REJECT, {Decision.APPROVE}),
    )
