"""Plain-language views of a result, for people rather than for the pipeline.

Everything here is derived deterministically from what the checks found. Nothing calls a model.
- headline: the specific problem in a few words, and the money involved.
- checks: each check with its real outcome (passed, failed, or could not be checked) and its source.
- patterns: what the line-level figures add up to, e.g. a uniform price rise.
- status: where the invoice is in the workflow, from the latest decision.
- needs_approver: why an analyst alone may not approve it (D-21).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from app.agent.normalize import description_key, gbp
from app.config import Settings
from app.models import Action, Decision, Discrepancy, ExceptionCode as EC, InvoiceResult, Review

# Checks whose failure means paying more than, or something other than, what the PO authorised.
ABOVE_PO_CHECKS = {"amount", "billed_to_date", "po_value", "line_items", "currency", "offsetting_prices"}
SOURCE = {"amount": "calculated", "billed_to_date": "calculated", "po_value": "purchase order",
          "currency": "calculated", "line_arithmetic": "calculated", "line_items": "purchase order",
          "quantity": "goods receipt", "gr_notes": "goods receipt notes", "tax": "calculated",
          "duplicate": "earlier invoices", "po_reference": "purchase orders", "po_status": "purchase order",
          "supplier_name": "purchase order", "invoice_details": "invoice", "offsetting_prices": "purchase order",
          "receipt_date": "goods receipt"}


def _dec(value: str | None) -> Decimal | None:
    try:
        return Decimal(value) if value not in (None, "") else None
    except InvalidOperation:
        return None


def _lead(result: InvoiceResult) -> Discrepancy | None:
    if not result.validation:
        return None
    code = result.classification.code
    return next((d for d in result.validation.discrepancies if d.suggested_code == code), None)


def headline(result: InvoiceResult) -> tuple[str, Decimal | None]:
    """The problem in a few words, and the money it concerns (positive = more than agreed)."""
    c = result.classification
    if c.code is None:
        issues = " ".join(result.extraction.issues)
        return ("Couldn't be processed" if "unexpected error" in issues else "Couldn't read the invoice reliably"), None
    d = _lead(result)
    inv = result.extraction.invoice
    if d is None:
        return ("Matches the PO and goods receipt" if c.code == EC.CLEAN else "Needs a check"), None
    iv, rv = _dec(d.invoice_value), _dec(d.reference_value)
    diff = iv - rv if iv is not None and rv is not None else None
    if d.check == "amount":
        if c.code == EC.E01:
            return f"Within tolerance ({gbp(diff, signed=True)} against the PO)", diff
        return (f"{gbp(abs(diff))} {'above' if diff > 0 else 'below'} the PO"), diff
    if d.check == "billed_to_date":
        return f"PO already billed: this takes it {gbp(diff)} over", diff
    if d.check == "po_value":
        return "PO has no agreed amount", iv
    if d.check == "currency":
        return f"Billed in {(d.invoice_value or '').upper()} against a {d.reference_value} PO", None
    if d.check == "line_arithmetic":
        return "The invoice's lines don't add up", diff
    if d.check == "line_items":
        line = next((l for l in (inv.line_items if inv else []) if l.description == d.invoice_value), None)
        return f"“{d.invoice_value}” isn't on the PO", line.total if line else None
    if d.check == "quantity":
        desc = d.field.removeprefix("quantity: ")
        line = next((l for l in (inv.line_items if inv else []) if l.description == desc), None)
        units = diff
        money = units * line.unit_price if line is not None and units is not None else None
        if "goods receipt" in d.detail:
            return f"{units.normalize():f} {desc} billed but not received", money
        return f"Quantity of {desc} differs from the PO", money
    if d.check == "gr_notes":
        return "Delivery note reports a problem", None
    if d.check == "tax":
        if d.field == "total_amount":
            return "Total doesn't equal net plus VAT", diff
        return f"VAT {gbp(abs(diff))} {'more' if diff > 0 else 'less'} than 20% of the lines", diff
    if d.check == "duplicate":
        prior = (d.reference_value or "").split(" / ")[-1]
        return f"Possible duplicate of {prior}", inv.total_amount if inv else None
    if d.check == "po_reference":
        return ("No PO number on the invoice" if "does not quote" in d.detail else "PO number not recognised"), None
    if d.check == "po_status":
        return "PO already closed", None
    if d.check == "supplier_name":
        return "Supplier differs from the PO", None
    if d.check == "invoice_details":
        return "Invoice details incomplete", None
    if d.check == "offsetting_prices":
        return "Line prices differ from the PO, though the total matches", _dec(d.invoice_value)
    if d.check == "receipt_date":
        return "Goods received before they were ordered", None
    return d.detail, diff


def checks(result: InvoiceResult) -> list[dict]:
    """Every check with its real outcome. A missing goods receipt is "not checked", never a pass."""
    out: list[dict] = []
    if result.match is not None:
        m = result.match
        if m.matched_po:
            out.append({"label": f"Matched to {m.matched_po.po_number}"
                        + (" by the reference on the invoice" if m.method.startswith("exact")
                           else f" by supplier, amount and lines (score {m.score:.2f})"),
                        "outcome": "passed", "source": "purchase orders"})
    v = result.validation
    if v is None:
        return out
    failed_checks = {d.check for d in v.discrepancies}
    for d in v.discrepancies:
        out.append({"label": d.detail, "outcome": "failed", "source": SOURCE.get(d.check, "calculated")})
    for line in v.checks_performed:
        if line.startswith("Goods receipt: none on file"):
            continue  # listed below from checks_not_performed, with its reason
        elif line.startswith("GR notes"):
            if "gr_notes" in failed_checks:
                continue
            out.append({"label": line, "outcome": "passed",
                        "source": "AI model" if "AI model" in line else "keyword rules"})
        else:
            source = ("purchase order" if line.startswith(("PO status", "Supplier")) else
                      "goods receipt" if line.startswith("Goods receipt") else "calculated")
            out.append({"label": line, "outcome": "passed", "source": source})
    for s in v.checks_not_performed:
        out.append({"label": s.label, "outcome": "not_checked", "source": s.reason})
    return out


def patterns(result: InvoiceResult) -> list[str]:
    """What the line-level comparison adds up to. Calculated, so it can be stated plainly."""
    inv, po = result.extraction.invoice, result.match.matched_po if result.match else None
    if not inv or not po:
        return []
    po_lines = {description_key(l.description): l for l in po.line_items}
    pairs = [(l, po_lines[description_key(l.description)]) for l in inv.line_items
             if description_key(l.description) in po_lines and po_lines[description_key(l.description)].unit_price]
    found = []
    ratios = [l.unit_price / p.unit_price for l, p in pairs]
    if len(ratios) >= 2 and all(abs(r - ratios[0]) < Decimal("0.0005") for r in ratios) and abs(ratios[0] - 1) >= Decimal("0.001"):
        pct = (ratios[0] - 1) * 100
        found.append(f"Every line is priced {pct:+.2f}% against the PO, which looks like a price change "
                     "rather than a mistake on one line.")
    changed = [l for l, p in pairs if l.unit_price != p.unit_price]
    if len(pairs) >= 2 and len(changed) == 1:
        found.append(f"Only “{changed[0].description}” is priced differently from the PO; the other lines match.")
    return found


def status(result: InvoiceResult, review: Review | None) -> str:
    """to_decide · waiting · with_approver · done · auto_approved · auto_rejected"""
    if review is None:
        return {Action.AUTO_APPROVE: "auto_approved", Action.AUTO_REJECT: "auto_rejected"}.get(
            result.classification.action, "to_decide")
    return {Decision.APPROVE: "done", Decision.REJECT: "done", Decision.HOLD: "waiting",
            Decision.REQUEST_CREDIT_NOTE: "waiting", Decision.SEND_TO_APPROVER: "with_approver"}[review.decision]


def needs_approver(result: InvoiceResult, settings: Settings) -> str | None:
    """D-21: why approving this needs the approver role, or None if an analyst may approve it."""
    inv = result.extraction.invoice
    if result.validation and any(d.check in ABOVE_PO_CHECKS and d.suggested_code == EC.E02
                                 for d in result.validation.discrepancies):
        return "it would pay more than, or something other than, the purchase order authorised"
    if inv and inv.total_amount > settings.analyst_approval_limit:
        return f"it is above the {gbp(settings.analyst_approval_limit)} limit for analyst approval"
    # D-28: spend that no open PO and receipt cover is the budget holder's call, not the analyst's.
    code = result.classification.code
    if code == EC.E05:
        return "no purchase order authorises this spend"
    if code == EC.E06:
        return "the purchase order is closed"
    if code == EC.E03:
        return "it bills for goods or work that have not been received"
    return None


# What a person would normally do next, by exception type. Shown as the primary button; it is a suggestion
# from rules, never applied automatically, and every other action stays one keystroke away.
_NEXT = {
    EC.E01: Decision.APPROVE,
    EC.E02: Decision.REQUEST_CREDIT_NOTE,
    EC.E03: Decision.HOLD,                 # wait for the rest of the delivery, or ask for a credit note
    EC.E04: Decision.REJECT,
    EC.E05: Decision.HOLD,                 # ask the supplier or requester for the PO
    EC.E06: Decision.SEND_TO_APPROVER,     # the PO owner decides whether to reopen it
    EC.E07: Decision.REJECT,               # a VAT error needs a corrected invoice, not an edit
    EC.E08: Decision.HOLD,                 # confirm the supplier's identity before paying
}


def recommended(result: InvoiceResult, settings: Settings) -> tuple[Decision, str]:
    """The suggested next step and a one-line reason for it."""
    c = result.classification
    if result.extraction.invoice is None or c.code is None:
        return Decision.HOLD, "Enter or correct the invoice details first."
    if c.code == EC.CLEAN or c.action.value == "auto_approve":
        if needs_approver(result, settings):
            return Decision.SEND_TO_APPROVER, "It matches, but its size needs an approver."
        return Decision.APPROVE, "Everything that was checked matches."
    if result.validation and any(d.check == "gr_notes" for d in result.validation.discrepancies):
        return Decision.HOLD, "The delivery note reports a problem; resolve it before paying."
    inv = result.extraction.invoice
    reduced = lambda l: l.tax == 0 or (l.total and abs(l.tax / l.total - Decimal("0.05")) < Decimal("0.005"))
    if c.code == EC.E07 and any(reduced(l) for l in inv.line_items):
        return Decision.HOLD, ("Some lines carry 0% or 5% VAT: confirm whether that rate is right for the goods, or "
                               "whether the supplier is VAT-registered, before asking for a corrected invoice.")
    if c.code == EC.E02:
        price_only = all(d.check in {"line_items"} for d in result.validation.discrepancies
                         if d.suggested_code == EC.E02) if result.validation else False
        if price_only:
            return Decision.SEND_TO_APPROVER, "A price change may have been agreed; the PO owner should confirm it."
        return Decision.REQUEST_CREDIT_NOTE, "The invoice charges more than the PO authorised."
    why = {
        EC.E03: "Billed for more than has been received so far.",
        EC.E04: "It looks like an invoice that has already been processed.",
        EC.E05: "There is no PO to check it against yet.",
        EC.E06: "The PO is closed; its owner decides whether to reopen it.",
        EC.E07: "VAT is wrong on the invoice; the supplier needs to correct it.",
        EC.E08: "The supplier name doesn't match the PO; confirm who is billing.",
    }
    return _NEXT.get(c.code, Decision.HOLD), why.get(c.code, "Needs a person to look at it.")
