"""Build the facilities-services sample (data/facilities/dataset.json). Synthetic, hand-specified.

    python -m data.facilities.build

Nine supplier invoices for cleaning and maintenance at managed sites, each against a purchase order and a goods
receipt (the site team's record of work done). A compact accounts-payable sample whose cases are easy to read
in a demo: a charge not on the PO, a rate above the PO, part of an order not delivered, a resent invoice, an
invoice with no PO, VAT that does not match 20%. No real company, site or person is represented.

History: this began as a property-management example that treated a rate card as a purchase order. Independent
research (December 2026) found that framing wrong for short-term rentals, which have no purchase orders, so it was
re-homed as plain AP data and the property scenario was rebuilt separately in scenarios/str_billback.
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


def tasks(number, po_number, lines, receiver="Site team", notes="", date="2026-11-30"):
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
SEA, LOFT, MILL, QUAY = ("FAC-SEA: Seaview offices", "FAC-LOFT: Harbour studio", "FAC-MILL: Old Mill depot",
                         "FAC-QUAY: Quay Street shop")

pos = [
    po("PO-FM-SEA-2611", CLEAN, "V-101", SEA, "R. Patel (portfolio manager)",
       [("Office clean, 3 floors", 6, 75), ("Consumables pack", 6, 12)]),
    po("PO-FM-LOFT-2611", CLEAN, "V-101", LOFT, "R. Patel (portfolio manager)",
       [("Office clean, 2 floors", 10, 85), ("Consumables pack", 10, 10)]),
    po("PO-FM-MILL-2611", CLEAN, "V-101", MILL, "R. Patel (portfolio manager)",
       [("Office clean, 4 floors", 8, 110), ("Consumables pack", 8, 16)]),
    po("PO-FM-QUAY-2611", CLEAN, "V-101", QUAY, "R. Patel (portfolio manager)",
       [("Office clean, 1 floor", 9, 55)]),
    po("PO-FM-7731", MAINT, "V-204", MILL, "S. Harris (site owner)",
       [("Boiler service and repair, labour and parts", 1, 300)], ordered="2026-11-18"),
    po("PO-FM-7745", MAINT, "V-204", SEA, "R. Patel (portfolio manager)",
       [("Replace kitchen tap cartridge", 1, 95)], ordered="2026-11-20"),
    po("PO-FM-QUAY-2611-S", SOLO, "V-310", QUAY, "R. Patel (portfolio manager)",
       [("Window clean, 1 floor", 4, 40)]),
]
grs = [
    tasks("GRN-SEA-2611", "PO-FM-SEA-2611", [("Office clean, 3 floors", 6), ("Consumables pack", 6)]),
    tasks("GRN-LOFT-2611", "PO-FM-LOFT-2611", [("Office clean, 2 floors", 10), ("Consumables pack", 10)]),
    tasks("GRN-MILL-2611", "PO-FM-MILL-2611", [("Office clean, 4 floors", 7), ("Consumables pack", 7)],
          notes="Booking for site visit 88213 cancelled; clean not carried out, no cancellation fee due"),
    tasks("GRN-QUAY-2611", "PO-FM-QUAY-2611", [("Office clean, 1 floor", 9)]),
    tasks("GRN-WO-7731", "PO-FM-7731", [("Boiler service and repair, labour and parts", 1)], date="2026-11-21"),
    tasks("GRN-WO-7745", "PO-FM-7745", [("Replace kitchen tap cartridge", 1)], date="2026-11-22"),
    tasks("GRN-QUAY-2611-S", "PO-FM-QUAY-2611-S", [("Window clean, 1 floor", 4)]),
]
invoices = [
    ("FM-01", invoice("BW-26-1101", CLEAN, "PO-FM-SEA-2611", [("Office clean, 3 floors", 6, 75), ("Consumables pack", 6, 12)])),
    # The headline case: £1,200 invoiced, £950 supported by the PO and the work recorded.
    ("FM-02", invoice("BW-26-1102", CLEAN, "PO-FM-LOFT-2611", [("Office clean, 2 floors", 10, 85),
                                                            ("Deep clean (requested by site)", 1, 250),
                                                            ("Consumables pack", 10, 10)])),
    ("FM-03", invoice("BW-26-1103", CLEAN, "PO-FM-MILL-2611", [("Office clean, 4 floors", 8, 110), ("Consumables pack", 8, 16)])),
    ("FM-04", invoice("BW-26-1104", CLEAN, "PO-FM-QUAY-2611", [("Office clean, 1 floor", 9, 65)])),
    ("FM-05", invoice("HPM-4410", MAINT, "PO-FM-7731", [("Boiler service and repair, labour and parts", 1, 640)], date="2026-12-16", due="2026-12-30")),
    ("FM-06", invoice("HPM-4418", MAINT, "PO-FM-7745", [("Replace kitchen tap cartridge", 1, 95)], date="2026-12-17", due="2026-12-31")),
    ("FM-07", invoice("HPM-4418", MAINT, "PO-FM-7745", [("Replace kitchen tap cartridge", 1, 95)], date="2026-12-17", due="2026-12-31")),
    ("FM-08", invoice("HPM-4422", MAINT, None, [("Emergency call-out, blocked drain", 1, 180)], date="2026-12-20", due="2027-01-03")),
    ("FM-09", invoice("JO-0031", SOLO, "PO-FM-QUAY-2611-S", [("Window clean, 1 floor", 4, 40)], vat=Decimal(0))),
]

if __name__ == "__main__":
    OUT.write_text(json.dumps({
        "name": "Facilities services: 9 supplier invoices (synthetic)",
        "purchase_orders": pos, "goods_receipts": grs,
        "invoices": [{"doc_id": d, "invoice": i} for d, i in invoices],
    }, indent=2) + "\n")
    print(f"wrote {OUT}: {len(invoices)} invoices, {len(pos)} purchase orders")
