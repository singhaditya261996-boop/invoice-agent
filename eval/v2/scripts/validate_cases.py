"""Validate every v2 case file: schema (app.models only) plus label sanity checks.

Run:  PYTHONPATH=. .venv/bin/python eval/v2/scripts/validate_cases.py

Imports nothing from the checker -- only the pydantic schema in app.models. The sanity checks
re-derive, from the written policy, the conditions an auto_approve label needs, so a labelling
mistake by the case author shows up here rather than as a spurious product failure.
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal as D
from pathlib import Path

from app.models import GoodsReceipt, Invoice, POStatus, PurchaseOrder

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = {"auto_approve", "auto_reject", "escalate"}
ISSUES = {"clean", "price", "quantity", "partial_delivery", "duplicate", "missing_po", "missing_receipt",
          "multiple_pos", "currency", "tax", "rounding", "discount", "credit_note", "ambiguous_description",
          "conflicting_evidence", "closed_po", "supplier_mismatch", "over_billing", "formatting"}
TOP_KEYS = {"id", "category", "description", "purchase_orders", "goods_receipts", "invoices", "expected"}
VAT_RATES = {D("0"), D("0.05"), D("0.20")}


def approve_sanity(case: dict, inv: Invoice, pos: dict[str, PurchaseOrder]) -> list[str]:
    errs = []
    ref = (inv.po_reference or "").strip().replace(" ", "-")
    po = pos.get(ref)
    if po is None:
        return [f"auto_approve but PO reference {inv.po_reference!r} not found"]
    if po.status == POStatus.CLOSED:
        errs.append("auto_approve on a closed PO")
    if inv.currency.upper() != po.currency.upper():
        errs.append("auto_approve with currency mismatch")
    if inv.due_date < inv.invoice_date:
        errs.append("auto_approve with due date before invoice date")
    if not inv.invoice_number.strip():
        errs.append("auto_approve with blank invoice number")
    for li in inv.line_items:
        if (li.quantity * li.unit_price).quantize(D("0.01")) != li.total:
            errs.append(f"line does not add up: {li.description}")
        if li.total and (li.tax / li.total).quantize(D("0.01")) not in VAT_RATES:
            errs.append(f"unusual VAT rate on line {li.description}")
    if sum(li.total for li in inv.line_items) != inv.subtotal:
        errs.append("subtotal != sum of lines")
    if sum(li.tax for li in inv.line_items) != inv.tax_amount:
        errs.append("tax != sum of line tax")
    if inv.subtotal + inv.tax_amount != inv.total_amount:
        errs.append("total != subtotal + tax")
    tol = min(po.total_amount * D("0.01"), D("50"))
    if abs(inv.subtotal - po.total_amount) > tol:
        errs.append(f"subtotal {inv.subtotal} outside tolerance {tol} of PO {po.total_amount}")
    received = sum((li.quantity_received for g in case["goods_receipts"] if g["po_number"] == po.po_number
                    for li in GoodsReceipt(**g).line_items), D(0))
    billed = sum((li.quantity for li in inv.line_items if li.total > 0), D(0))
    if received == 0:
        errs.append("auto_approve with nothing received")
    elif billed > received:
        errs.append(f"billed quantity {billed} above received {received}")
    return errs


def main() -> int:
    errors, seen_ids, seen_docs, n = [], set(), set(), {"dev": 0, "heldout": 0}
    for sub in ("dev", "heldout"):
        for f in sorted((ROOT / sub).glob("*.json")):
            n[sub] += 1
            c = json.loads(f.read_text())
            where = f"{sub}/{f.name}"
            if set(c) != TOP_KEYS:
                errors.append(f"{where}: keys {sorted(set(c) ^ TOP_KEYS)}")
            if c["id"] in seen_ids:
                errors.append(f"{where}: duplicate case id")
            seen_ids.add(c["id"])
            if c["category"] not in ISSUES:
                errors.append(f"{where}: bad category {c['category']}")
            try:
                pos = {p.po_number: p for p in (PurchaseOrder(**p) for p in c["purchase_orders"])}
                for g in c["goods_receipts"]:
                    GoodsReceipt(**g)
                invs = {i["doc_id"]: Invoice(**i["invoice"]) for i in c["invoices"]}
            except Exception as e:  # noqa: BLE001
                errors.append(f"{where}: schema error {e}")
                continue
            for d in invs:
                if d in seen_docs:
                    errors.append(f"{where}: duplicate doc_id {d}")
                seen_docs.add(d)
            if [e["doc_id"] for e in c["expected"]] != [i["doc_id"] for i in c["invoices"]]:
                errors.append(f"{where}: expected doc_ids do not align with invoices")
            for e in c["expected"]:
                if set(e) != {"doc_id", "action", "acceptable", "reason", "issue"}:
                    errors.append(f"{where}: expected keys {sorted(e)}")
                if e["action"] not in ACTIONS or not set(e["acceptable"]) <= ACTIONS or e["action"] in e["acceptable"]:
                    errors.append(f"{where}: bad action/acceptable in {e['doc_id']}")
                if e["issue"] not in ISSUES:
                    errors.append(f"{where}: bad issue {e['issue']}")
                if not e["reason"].strip():
                    errors.append(f"{where}: empty reason")
                if e["action"] == "auto_approve":
                    for msg in approve_sanity(c, invs[e["doc_id"]], pos):
                        errors.append(f"{where} {e['doc_id']}: {msg}")
    for e in errors:
        print("ERROR", e)
    print(f"checked dev={n['dev']} heldout={n['heldout']} total={sum(n.values())}; errors={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
