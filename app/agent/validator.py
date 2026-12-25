"""Step 3: Validate (three-way match). Deterministic rules, plus the LLM for free-text GR notes.

Checks: PO reference, PO status, supplier name, currency, amount vs tolerance, line items and
quantities vs PO and goods receipt, GR notes, line arithmetic, tax recalculation, duplicates, and
what has already been billed against the PO.
Each finding is a field-level Discrepancy carrying its own evidence strength.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from rapidfuzz import fuzz

from app.agent.llm import LLM
from app.agent.normalize import description_key, gbp, money, supplier_key
from app.agent.tools import (
    DataStore, billed_to_date, check_duplicate, line_arithmetic_issues, lookup_goods_receipt, recalculate_tax,
)
from app.config import Settings
from app.models import (
    Discrepancy,
    ExceptionCode as EC,
    GoodsReceipt,
    Invoice,
    MatchResult,
    POStatus,
    SkippedCheck,
    ValidationResult,
)

# ---------------------------------------------------------------------------- GR notes

GR_NOTES_SYSTEM = """You read goods-receipt notes written by warehouse and reception staff when a delivery \
is booked in. Decide whether the note says that fewer units were accepted than were delivered or ordered \
(short delivery, backorder, items returned, rejected or damaged). Notes that only describe where or how \
goods arrived, or confirm a full delivery, do not indicate a shortfall. Report the number of units not \
received only if the note states it."""

GR_NOTES_SCHEMA = {
    "type": "object",
    "properties": {
        "indicates_shortfall": {"type": "boolean"},
        "units_not_received": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        "explanation": {"type": "string"},
    },
    "required": ["indicates_shortfall", "units_not_received", "explanation"],
    "additionalProperties": False,
}

_SHORTFALL_WORDS = re.compile(
    r"\b(returned|return|rejected|refused|damaged|broken|crushed|leaking|missing|short|shortfall|backorder|"
    r"back-order|back order|partial|faulty|defective|sent back|wrong|incorrect|replace|replaced|replacement|"
    r"not as ordered|to follow|outstanding|quarantined?|quarantining|hold|awaiting|disputed?)\b|"
    r"\bonly (got|received|delivered)\b|\b\d+ of \d+\b|\bdo not pay\b|\bdon'?t pay\b|"
    r"\bpending (qa|inspection|sign-?off|approval|check)", re.I)
_UNITS = re.compile(r"(\d+)\s*(?:units?\b|x\b|missing\b)", re.I)


@dataclass
class NotesReading:
    indicates_shortfall: bool
    units: int | None
    explanation: str
    used_llm: bool
    disputed: bool = False  # the model saw no shortfall, but the wording suggests one


def read_gr_notes(notes: str, llm: LLM | None) -> NotesReading | None:
    """D-20: the model can add a warning the keywords miss, but cannot clear one they raise."""
    if not notes.strip():
        return None
    shortfall = bool(_SHORTFALL_WORDS.search(notes))
    units = _UNITS.search(notes)
    stated = int(units.group(1)) if units and shortfall else None
    if llm:
        data = llm.json("gr_notes", GR_NOTES_SYSTEM, f"Goods receipt note:\n{notes}", GR_NOTES_SCHEMA)
        if data is not None:
            if shortfall and not data["indicates_shortfall"]:
                return NotesReading(True, stated, data["explanation"], True, disputed=True)
            return NotesReading(data["indicates_shortfall"], data["units_not_received"], data["explanation"], True)
    return NotesReading(shortfall, stated,
                        "keyword match" if shortfall else "no shortfall language", False)


# ---------------------------------------------------------------------------- validate


def validate(
    invoice: Invoice,
    match: MatchResult,
    store: DataStore,
    settings: Settings,
    llm: LLM | None = None,
) -> ValidationResult:
    found: list[Discrepancy] = []
    checked: list[str] = []
    po = match.matched_po

    # PO reference (E05)
    if match.method not in ("exact", "exact_normalized"):
        ref = invoice.po_reference
        missing = not ref or not ref.strip() or not re.search(r"\d", ref)
        suggestion = f"; closest PO by supplier, amount and lines is {po.po_number} (score {match.score:.2f})" if po else ""
        found.append(Discrepancy(
            check="po_reference", field="po_reference", invoice_value=ref,
            detail=("Invoice does not quote a PO number" if missing
                    else f"PO reference {ref!r} does not exist") + suggestion,
            suggested_code=EC.E05, confidence=0.97 if missing else 0.93,
        ))

    gr = None
    if po:
        # PO status (E06)
        checked.append(f"PO status: {po.status.value}")
        if po.status == POStatus.CLOSED:
            found.append(Discrepancy(
                check="po_status", field="status", reference_value=po.status.value,
                detail=f"PO {po.po_number} is already closed (fully fulfilled)",
                suggested_code=EC.E06, confidence=0.98,
            ))

        # Supplier name (E08)
        found += _check_supplier(invoice, po.supplier_name, checked)

        # Currency: the amounts below are only comparable in the same one (E02)
        found += _check_currency(invoice, po)

        # Amount vs tolerance (E01 / E02)
        found += _check_amount(invoice, po, settings, checked)

        # Line prices that offset each other, so the total still matches (E02)
        found += _check_offsetting_prices(invoice, po, settings)

        # Line items and quantities vs PO and GR (E03), GR notes (LLM)
        gr = lookup_goods_receipt(store, po.po_number)
        found += _check_quantities(invoice, po, gr, llm, checked)
        found += _check_receipt_date(po, gr)

    # Line arithmetic (E02): documents that fail this never get here, but structured input does
    found += _check_line_arithmetic(invoice)

    # Tax (E07): independent of the PO
    found += _check_tax(invoice, settings, checked)

    # Invoice details (E02): without these it is not a valid VAT invoice, or cannot be duplicate-checked
    found += _check_invoice_details(invoice)

    # Duplicates (E04)
    duplicates = _check_duplicate(invoice, po, store, settings, checked)
    found += duplicates

    # Already billed (E02). A duplicate is the better explanation when there is one, and a second finding
    # for the same fact would lower the confidence of a clear duplicate below the auto-reject bar.
    if po and not duplicates:
        found += _check_billed_to_date(invoice, po, store, settings)

    return ValidationResult(discrepancies=found, checks_performed=checked, goods_receipt=gr,
                            checks_not_performed=_skipped(po, gr))


# What each check needs, so a check that cannot run is listed, not silently left out (D-25).
_PO_CHECKS = [
    ("po_status", "PO is open"), ("supplier_name", "Supplier matches the PO"), ("currency", "Currency matches the PO"),
    ("amount", "Amount within tolerance of the PO"), ("offsetting_prices", "Line prices match the PO"),
    ("quantity", "Quantities match the PO"), ("billed_to_date", "PO not already fully billed"),
]
_GR_CHECKS = [
    ("goods_receipt", "Billed quantities were received"), ("gr_notes", "Delivery notes report no problem"),
    ("receipt_date", "Receipt dated after the PO"),
]


def _skipped(po, gr: GoodsReceipt | None) -> list[SkippedCheck]:
    if po is None:
        return [SkippedCheck(check=c, label=l, reason="no purchase order matched") for c, l in _PO_CHECKS + _GR_CHECKS]
    if gr is None:
        return [SkippedCheck(check=c, label=l, reason="no goods receipt found") for c, l in _GR_CHECKS]
    return []


def _check_supplier(invoice: Invoice, po_name: str, checked: list[str]) -> list[Discrepancy]:
    if supplier_key(invoice.supplier_name) == supplier_key(po_name):
        note = "exact" if invoice.supplier_name == po_name else "formatting difference only"
        checked.append(f"Supplier name matches PO ({note})")
        return []
    similarity = fuzz.ratio(supplier_key(invoice.supplier_name), supplier_key(po_name)) / 100
    # A near-identical spelling is weaker evidence of a different entity than a different name altogether.
    return [Discrepancy(
        check="supplier_name", field="supplier_name", invoice_value=invoice.supplier_name, reference_value=po_name,
        detail=f"Invoice supplier {invoice.supplier_name!r} vs PO supplier {po_name!r} (similarity {similarity:.2f})",
        suggested_code=EC.E08, confidence=0.85 if similarity >= 0.85 else 0.95,
    )]


def _check_invoice_details(invoice: Invoice) -> list[Discrepancy]:
    problems = []
    if not invoice.invoice_number.strip():
        problems.append("no invoice number")
    if invoice.due_date < invoice.invoice_date:
        problems.append(f"due date {invoice.due_date} is before the invoice date {invoice.invoice_date}")
    if not problems:
        return []
    return [Discrepancy(
        check="invoice_details", field="invoice", invoice_value=invoice.invoice_number,
        detail="The invoice is incomplete: " + "; ".join(problems),
        suggested_code=EC.E02, confidence=0.97,
    )]


def _check_currency(invoice: Invoice, po) -> list[Discrepancy]:
    billed, ordered = invoice.currency.strip().upper(), po.currency.strip().upper()
    if billed == ordered:
        return []
    return [Discrepancy(
        check="currency", field="currency", invoice_value=invoice.currency, reference_value=po.currency,
        detail=f"Invoice is in {billed or 'no stated currency'} but PO {po.po_number} is in {ordered}, so the amounts are not comparable",
        suggested_code=EC.E02, confidence=0.98,
    )]


def _check_line_arithmetic(invoice: Invoice) -> list[Discrepancy]:
    issues = line_arithmetic_issues(invoice)
    if not issues:
        return []
    return [Discrepancy(
        check="line_arithmetic", field="line_items", invoice_value=str(invoice.subtotal),
        reference_value=str(sum((l.total for l in invoice.line_items), Decimal(0))),
        detail="The invoice's own figures do not add up: " + "; ".join(issues),
        suggested_code=EC.E02, confidence=0.98,
    )]


def _check_billed_to_date(invoice: Invoice, po, store: DataStore, settings: Settings) -> list[Discrepancy]:
    """D-19: earlier bills plus this one must fit inside the PO. Each can look fine on its own."""
    prior = billed_to_date(store, po.po_number)
    if not prior:
        return []
    billed = sum((p.invoice.subtotal for p in prior), Decimal(0))
    limit = money(settings.tolerance_for(po.supplier_id, po.cost_centre).limit_for(po.total_amount))
    if billed + invoice.subtotal <= po.total_amount + limit:
        return []
    numbers = ", ".join(p.invoice.invoice_number for p in prior)
    return [Discrepancy(
        check="billed_to_date", field="subtotal", invoice_value=str(billed + invoice.subtotal),
        reference_value=str(po.total_amount),
        detail=(f"{po.po_number} was already billed {gbp(billed)} by {numbers}; this invoice takes it to "
                f"{gbp(billed + invoice.subtotal)} against a PO total of {gbp(po.total_amount)}"),
        suggested_code=EC.E02, confidence=0.97,
    )]


def _check_amount(invoice: Invoice, po, settings: Settings, checked: list[str]) -> list[Discrepancy]:
    delta = invoice.subtotal - po.total_amount
    limit = money(settings.tolerance_for(po.supplier_id, po.cost_centre).limit_for(po.total_amount))
    if delta == 0:
        checked.append(f"Subtotal {gbp(invoice.subtotal)} equals PO total")
        return []
    if po.total_amount == 0:  # e.g. a blanket order raised without an amount
        return [Discrepancy(
            check="po_value", field="subtotal", invoice_value=str(invoice.subtotal), reference_value="0",
            detail=f"{po.po_number} has a total of {gbp(po.total_amount)}, so there is no agreed amount to check "
                   f"{gbp(invoice.subtotal)} against",
            suggested_code=EC.E02, confidence=0.97,
        )]
    pct = delta / po.total_amount
    within = abs(delta) <= limit
    return [Discrepancy(
        check="amount", field="subtotal", invoice_value=str(invoice.subtotal), reference_value=str(po.total_amount),
        detail=(f"Invoice subtotal {gbp(invoice.subtotal)} vs PO total {gbp(po.total_amount)}: "
                f"difference {gbp(delta, signed=True)} ({pct:+.2%}), tolerance {gbp(limit)}"),
        suggested_code=EC.E01 if within else EC.E02, confidence=0.97,
    )]


def _check_offsetting_prices(invoice: Invoice, po, settings: Settings) -> list[Discrepancy]:
    """Line prices that differ from the PO in both directions can net to the PO total. The amount check
    passes, but the invoice does not match what was ordered (v2 held-out case price-10)."""
    po_lines = {description_key(l.description): l for l in po.line_items}
    deltas = [l.quantity * (l.unit_price - po_lines[k].unit_price) for l in invoice.line_items
              if (k := description_key(l.description)) in po_lines]
    limit = money(settings.tolerance_for(po.supplier_id, po.cost_centre).limit_for(po.total_amount))
    gross, net = sum((abs(d) for d in deltas), Decimal(0)), sum(deltas, Decimal(0))
    if gross <= limit or abs(net) > limit:  # no real price change, or the amount check already caught it
        return []
    return [Discrepancy(
        check="offsetting_prices", field="line_items", invoice_value=str(gross), reference_value=str(net),
        detail=(f"Line prices differ from PO {po.po_number} by {gbp(gross)} in total but offset each other "
                f"(net {gbp(net, signed=True)}), so the total matches while the lines do not"),
        suggested_code=EC.E02, confidence=0.9,
    )]


def _check_receipt_date(po, gr: GoodsReceipt | None) -> list[Discrepancy]:
    """Goods recorded as received before they were ordered: a data error or a retrospective PO."""
    if not gr or gr.receipt_date >= po.order_date:
        return []
    return [Discrepancy(
        check="receipt_date", field="goods_receipt.receipt_date", invoice_value=str(gr.receipt_date),
        reference_value=str(po.order_date),
        detail=(f"Goods receipt {gr.gr_number} is dated {gr.receipt_date}, before PO {po.po_number} was raised "
                f"on {po.order_date}"),
        suggested_code=EC.E03, confidence=0.8,
    )]


def _check_quantities(invoice: Invoice, po, gr: GoodsReceipt | None, llm: LLM | None,
                      checked: list[str]) -> list[Discrepancy]:
    found = []
    po_lines = {description_key(l.description): l for l in po.line_items}
    gr_lines = {description_key(l.description): l for l in gr.line_items} if gr else {}
    if gr:
        checked.append(f"Goods receipt {gr.gr_number} on file (received {gr.receipt_date}, by {gr.receiver})")
    else:
        checked.append("Goods receipt: none on file, so quantities could not be confirmed")

    short_lines = 0
    for line in invoice.line_items:
        key = description_key(line.description)
        po_line = po_lines.get(key)
        if po_line is None:
            found.append(Discrepancy(
                check="line_items", field="line_items", invoice_value=line.description,
                detail=f"Invoice line {line.description!r} ({gbp(line.total)}) is not on PO {po.po_number}",
                suggested_code=EC.E02, confidence=0.9,
            ))
            continue
        if line.quantity != po_line.quantity:
            found.append(Discrepancy(
                check="quantity", field=f"quantity: {line.description}", invoice_value=str(line.quantity),
                reference_value=str(po_line.quantity),
                detail=f"{line.description}: invoiced {line.quantity}, PO ordered {po_line.quantity}",
                suggested_code=EC.E03, confidence=0.95,
            ))
        gr_line = gr_lines.get(key)
        if gr and gr_line is None and line.quantity > 0:  # not on the receipt means not received
            short_lines += 1
            found.append(Discrepancy(
                check="quantity", field=f"quantity: {line.description}", invoice_value=str(line.quantity),
                reference_value="0",
                detail=f"{line.description}: invoiced {line.quantity}, goods receipt {gr.gr_number} does not list it",
                suggested_code=EC.E03, confidence=0.95,
            ))
        elif gr and gr_line is not None and line.quantity > gr_line.quantity_received:
            short_lines += 1
            found.append(Discrepancy(
                check="quantity", field=f"quantity: {line.description}", invoice_value=str(line.quantity),
                reference_value=str(gr_line.quantity_received),
                detail=f"{line.description}: invoiced {line.quantity}, goods receipt shows {gr_line.quantity_received} received",
                suggested_code=EC.E03, confidence=0.95,
            ))

    if gr and gr.notes.strip():
        reading = read_gr_notes(gr.notes, llm)
        how = "the AI model" if reading.used_llm else "keyword rules"
        outcome = ("no shortfall, although the wording suggests one" if reading.disputed
                   else "shortfall reported" if reading.indicates_shortfall else "no shortfall")
        checked.append(f"GR notes {gr.notes!r} read by {how}: {outcome}")
        if reading.indicates_shortfall and not short_lines:
            # Failure taxonomy: notes and structured data conflict -> escalate, do not guess
            units = f"{reading.units} units" if reading.units else "units"
            detail = (f"Goods receipt notes may report a shortfall ({gr.notes!r}): the AI model read them as a full "
                      "delivery, but the wording suggests otherwise") if reading.disputed else (
                f"Goods receipt notes report {units} not accepted ({gr.notes!r}), "
                "but the structured GR quantities show full receipt")
            found.append(Discrepancy(
                check="gr_notes", field="goods_receipt.notes", invoice_value=gr.notes,
                detail=detail,
                suggested_code=EC.E03, confidence=0.85 if reading.used_llm and not reading.disputed else 0.75,
            ))
    return found


def _check_tax(invoice: Invoice, settings: Settings, checked: list[str]) -> list[Discrepancy]:
    found = []
    expected = recalculate_tax(invoice.line_items, settings.vat_rate)
    diff = invoice.tax_amount - expected
    if abs(diff) <= settings.tax_rounding_tolerance:
        checked.append(f"VAT {gbp(invoice.tax_amount)} matches recalculation at {settings.vat_rate:.0%}")
    else:
        implied = invoice.tax_amount / invoice.subtotal if invoice.subtotal else Decimal(0)
        found.append(Discrepancy(
            check="tax", field="tax_amount", invoice_value=str(invoice.tax_amount), reference_value=str(expected),
            detail=(f"Stated VAT {gbp(invoice.tax_amount)} vs {gbp(expected)} recalculated at {settings.vat_rate:.0%} "
                    f"(difference {gbp(diff, signed=True)}; stated amount implies {implied:.1%})"),
            suggested_code=EC.E07, confidence=0.96,
        ))
    if invoice.subtotal + invoice.tax_amount != invoice.total_amount:
        found.append(Discrepancy(
            check="tax", field="total_amount", invoice_value=str(invoice.total_amount),
            reference_value=str(invoice.subtotal + invoice.tax_amount),
            detail=f"Total {gbp(invoice.total_amount)} does not equal subtotal + VAT ({gbp(invoice.subtotal + invoice.tax_amount)})",
            suggested_code=EC.E07, confidence=0.9,
        ))
    return found


def _check_duplicate(invoice: Invoice, po, store: DataStore, settings: Settings,
                     checked: list[str]) -> list[Discrepancy]:
    window = timedelta(days=settings.duplicate_date_window_days)
    hits = check_duplicate(store, po.supplier_id if po else None, invoice.supplier_name, invoice.total_amount,
                           (invoice.invoice_date - window, invoice.invoice_date + window), invoice.invoice_number,
                           po.po_number if po else None, invoice.po_reference)
    if not hits:
        checked.append(f"No prior invoice from this supplier for {gbp(invoice.total_amount)} "
                       f"within ±{settings.duplicate_date_window_days} day(s), or with the same invoice number")
        return []
    # An exact resend (same invoice number) outranks any other reading, such as a recurring bill (final review).
    hits = sorted(hits, key=lambda h: h[0].invoice.invoice_number != invoice.invoice_number)
    prior, basis = hits[0]
    same_number = prior.invoice.invoice_number == invoice.invoice_number
    same_po = po is not None and prior.po_number == po.po_number
    ref = f"{prior.doc_id} / {prior.invoice.invoice_number}" if prior.doc_id else prior.invoice.invoice_number
    if prior.rejected_by_person:
        # Resubmitting a rejected invoice is what suppliers are asked to do. A person decides whether this is it.
        confidence = 0.8
        detail = (f"Resembles invoice {prior.invoice.invoice_number} ({prior.doc_id}), which a person rejected; "
                  "this may be the corrected resubmission")
    elif not prior.verified:
        # The prior's data is unreliable, so never auto-reject on it; but never let this through either.
        confidence = 0.8
        detail = (f"Resembles invoice {prior.invoice.invoice_number} ({prior.doc_id}), which is awaiting manual "
                  "data entry (same supplier and invoice number, PO reference, or amount); this may be a "
                  "resubmission of it")
    elif basis == "po":
        # Could be a resubmission (or a misread date); could be a legitimate equal instalment. A human decides,
        # unless the pattern is a recurring bill and that recognition is switched on (D-26).
        days = abs((invoice.invoice_date - prior.invoice.invoice_date).days)
        recurring = not same_number and days >= settings.recurring_bill_min_days
        if recurring and settings.recognise_recurring_bills:
            checked.append(f"Same PO {po.po_number} and amount as {prior.invoice.invoice_number}, {days} days earlier, "
                           "with a new invoice number: treated as a recurring bill, not a duplicate")
            return []
        confidence = 0.8
        detail = (f"Same PO {po.po_number} and amount ({gbp(invoice.total_amount)}) as prior invoice "
                  f"{prior.invoice.invoice_number}, dated {days} days apart"
                  + (" with a new invoice number: probably a recurring bill; check the service period" if recurring
                     else ""))
    elif basis == "invoice_number":
        confidence = 0.8
        detail = (f"Same supplier and invoice number as prior invoice {prior.invoice.invoice_number} "
                  f"({prior.invoice.invoice_date}), but a different amount ({gbp(prior.invoice.total_amount)})")
    else:
        # Failure taxonomy: a different PO suggests a legitimate recurring charge, not a resubmission.
        confidence = 0.98 if same_number and same_po else 0.93 if same_po else 0.9 if same_number else 0.7
        detail = (f"Matches prior invoice {prior.invoice.invoice_number} ({prior.invoice.invoice_date}, "
                  f"{gbp(prior.invoice.total_amount)}): same supplier and amount"
                  f"{', same invoice number' if same_number else ''}{', same PO' if same_po else ', different PO'}")
    return [Discrepancy(
        check="duplicate", field="invoice", invoice_value=invoice.invoice_number, reference_value=ref,
        detail=detail, suggested_code=EC.E04, confidence=confidence,
    )]
