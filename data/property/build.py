"""Build the property-management demo set (data/property/dataset.json). Synthetic, hand-specified.

    python -m data.property.build

Mapping onto the existing engine, from docs/upgrade/research/property-management-scenario.md:
- purchase order  -> a monthly rate card or an approved work order for one property and vendor;
- goods receipt   -> the completed tasks for that month, as logged in the property management system;
- cost centre     -> the property; approver -> the person who approves spend for that owner.
No real company, property or person is represented. Scenario frequencies are not claimed.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

OUT = Path(__file__).resolve().parent / "dataset.json"
VAT = Decimal("0.20")


def money(x) -> str:
    return str(Decimal(x).quantize(Decimal("0.01")))


def po(number, vendor, vendor_id, prop, approver, lines, status="Open", ordered="2026-11-01"):
    items = [{"description": d, "quantity": str(q), "unit_price": money(p), "total": money(Decimal(q) * Decimal(p))}
             for d, q, p in lines]
    return {"po_number": number, "supplier_name": vendor, "supplier_id": vendor_id, "order_date": ordered,
            "delivery_date": "2026-11-30", "line_items": items,
            "total_amount": money(sum(Decimal(i["total"]) for i in items)), "currency": "GBP",
            "cost_centre": prop, "approver": approver, "payment_terms": "Net 14", "status": status}


def tasks(number, po_number, lines, receiver="Operations (task log)", notes="", date="2026-11-30"):
    return {"gr_number": number, "po_number": po_number, "receipt_date": date, "receiver": receiver, "notes": notes,
            "line_items": [{"description": d, "quantity_received": str(q)} for d, q in lines]}


def invoice(number, vendor, ref, lines, date="2026-12-18", due="2027-01-08", vat=VAT):
    items = [{"description": d, "quantity": str(q), "unit_price": money(p),
              "tax": money(Decimal(q) * Decimal(p) * vat), "total": money(Decimal(q) * Decimal(p))}
             for d, q, p in lines]
    sub = sum(Decimal(i["total"]) for i in items)
    tax = sum(Decimal(i["tax"]) for i in items)
    return {"invoice_number": number, "supplier_name": vendor, "po_reference": ref, "invoice_date": date,
            "due_date": due, "line_items": items, "subtotal": money(sub), "tax_amount": money(tax),
            "total_amount": money(sub + tax), "currency": "GBP"}


CLEAN = "Brightwater Cleaning Co Ltd"
MAINT = "Harbour Property Maintenance Ltd"
SOLO = "J. Okafor Cleaning Services"  # a sole trader below the VAT threshold
SEA, LOFT, MILL, QUAY = ("12 Seaview Terrace (3 bed)", "Harbour Loft 4 (2 bed)", "The Old Mill (4 bed)",
                         "7 Quay Street (1 bed)")

pos = [
    po("RC-SEA-2611", CLEAN, "V-101", SEA, "R. Patel (portfolio manager)",
       [("Turnover clean, 3 bed", 6, 75), ("Linen and towel pack", 6, 12)]),
    po("RC-LOFT-2611", CLEAN, "V-101", LOFT, "R. Patel (portfolio manager)",
       [("Turnover clean, 2 bed", 10, 85), ("Linen and towel pack", 10, 10)]),
    po("RC-MILL-2611", CLEAN, "V-101", MILL, "R. Patel (portfolio manager)",
       [("Turnover clean, 4 bed", 8, 110), ("Linen and towel pack", 8, 16)]),
    po("RC-QUAY-2611", CLEAN, "V-101", QUAY, "R. Patel (portfolio manager)",
       [("Turnover clean, 1 bed", 9, 55)]),
    po("WO-7731", MAINT, "V-204", MILL, "Owner approval: S. Harris (limit £300)",
       [("Boiler service and repair, labour and parts", 1, 300)], ordered="2026-11-18"),
    po("WO-7745", MAINT, "V-204", SEA, "R. Patel (portfolio manager)",
       [("Replace kitchen tap cartridge", 1, 95)], ordered="2026-11-20"),
    po("RC-QUAY-2611-S", SOLO, "V-310", QUAY, "R. Patel (portfolio manager)",
       [("Mid-stay clean, 1 bed", 4, 40)]),
]
grs = [
    tasks("TASKS-SEA-2611", "RC-SEA-2611", [("Turnover clean, 3 bed", 6), ("Linen and towel pack", 6)]),
    tasks("TASKS-LOFT-2611", "RC-LOFT-2611", [("Turnover clean, 2 bed", 10), ("Linen and towel pack", 10)]),
    tasks("TASKS-MILL-2611", "RC-MILL-2611", [("Turnover clean, 4 bed", 7), ("Linen and towel pack", 7)],
          notes="Reservation 88213 cancelled 5 days before arrival; clean task cancelled, no late-cancellation fee due"),
    tasks("TASKS-QUAY-2611", "RC-QUAY-2611", [("Turnover clean, 1 bed", 9)]),
    tasks("TASKS-WO-7731", "WO-7731", [("Boiler service and repair, labour and parts", 1)], date="2026-11-21"),
    tasks("TASKS-WO-7745", "WO-7745", [("Replace kitchen tap cartridge", 1)], date="2026-11-22"),
    tasks("TASKS-QUAY-2611-S", "RC-QUAY-2611-S", [("Mid-stay clean, 1 bed", 4)]),
]
invoices = [
    ("PM-01", invoice("BW-26-1101", CLEAN, "RC-SEA-2611", [("Turnover clean, 3 bed", 6, 75), ("Linen and towel pack", 6, 12)])),
    # The headline case: £1,200 invoiced, £950 supported by the rate card and completed tasks.
    ("PM-02", invoice("BW-26-1102", CLEAN, "RC-LOFT-2611", [("Turnover clean, 2 bed", 10, 85),
                                                            ("Deep clean (requested by guest)", 1, 250),
                                                            ("Linen and towel pack", 10, 10)])),
    ("PM-03", invoice("BW-26-1103", CLEAN, "RC-MILL-2611", [("Turnover clean, 4 bed", 8, 110), ("Linen and towel pack", 8, 16)])),
    ("PM-04", invoice("BW-26-1104", CLEAN, "RC-QUAY-2611", [("Turnover clean, 1 bed", 9, 65)])),
    ("PM-05", invoice("HPM-4410", MAINT, "WO-7731", [("Boiler service and repair, labour and parts", 1, 640)], date="2026-12-16", due="2026-12-30")),
    ("PM-06", invoice("HPM-4418", MAINT, "WO-7745", [("Replace kitchen tap cartridge", 1, 95)], date="2026-12-17", due="2026-12-31")),
    ("PM-07", invoice("HPM-4418", MAINT, "WO-7745", [("Replace kitchen tap cartridge", 1, 95)], date="2026-12-17", due="2026-12-31")),
    ("PM-08", invoice("HPM-4422", MAINT, None, [("Emergency call-out, blocked drain", 1, 180)], date="2026-12-20", due="2027-01-03")),
    ("PM-09", invoice("JO-0031", SOLO, "RC-QUAY-2611-S", [("Mid-stay clean, 1 bed", 4, 40)], vat=Decimal(0))),
]

if __name__ == "__main__":
    OUT.write_text(json.dumps({
        "name": "Property management: cleaning and maintenance, December (synthetic)",
        "purchase_orders": pos, "goods_receipts": grs,
        "invoices": [{"doc_id": d, "invoice": i} for d, i in invoices],
    }, indent=2) + "\n")
    print(f"wrote {OUT}: {len(invoices)} invoices, {len(pos)} rate cards or work orders")
