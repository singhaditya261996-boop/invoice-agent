"""Build the v2 independent evaluation cases and split them into dev/ and heldout/.

Written by an AI agent that read only app/models.py (the schema) and the written policy in
eval/v2/README.md -- not the checker's implementation. Every label is what a careful AP
professional would expect under that policy, not what the code does.

Run:  python eval/v2/scripts/build_cases.py
"""

from __future__ import annotations

import json
import random
import shutil
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261225

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def m(x) -> D:
    return D(str(x)).quantize(D("0.01"), ROUND_HALF_UP)


def money(x) -> str:
    return format(m(x), "f")


def qty(x) -> str:
    d = D(str(x))
    if d == d.to_integral_value():
        return str(int(d))
    return format(d.normalize(), "f")


def price(x) -> str:
    d = D(str(x))
    if d.as_tuple().exponent < -2:
        return format(d, "f")
    return money(d)


_SUPPLIER_IDS: dict[str, str] = {}


def sid(name: str) -> str:
    if name not in _SUPPLIER_IDS:
        _SUPPLIER_IDS[name] = f"SUP-{1001 + len(_SUPPLIER_IDS)}"
    return _SUPPLIER_IDS[name]


def PO(num, sup, lines, status="Open", currency="GBP", order="2026-10-01", delivery=None,
       cc="CC-OPS-110", approver="Priya Shah", terms="Net 30"):
    items, tot = [], D(0)
    for d, q, p in lines:
        t = m(D(str(q)) * D(str(p)))
        tot += t
        items.append({"description": d, "quantity": qty(q), "unit_price": price(p), "total": money(t)})
    od = date.fromisoformat(order)
    return {
        "po_number": num, "supplier_name": sup, "supplier_id": sid(sup), "order_date": order,
        "delivery_date": delivery or (od + timedelta(days=14)).isoformat(), "line_items": items,
        "total_amount": money(tot), "currency": currency, "cost_centre": cc, "approver": approver,
        "payment_terms": terms, "status": status,
    }


def GR(num, po_num, lines, rdate="2026-10-15", receiver="Tom Hughes", notes=""):
    return {"gr_number": num, "po_number": po_num, "receipt_date": rdate,
            "line_items": [{"description": d, "quantity_received": qty(q)} for d, q in lines],
            "receiver": receiver, "notes": notes}


def GRfull(num, po_num, lines, **kw):
    """Goods receipt for every PO line in full. lines = PO line tuples."""
    return GR(num, po_num, [(d, q) for d, q, _ in lines], **kw)


def INV(num, sup, ref, lines, idate="2026-10-20", due=None, currency="GBP", rate="0.20", **over):
    """lines: (desc, qty, unit_price[, vat_rate]). Tax per line, half-up to the penny."""
    items, sub, tax = [], D(0), D(0)
    for ln in lines:
        d, q, p = ln[:3]
        r = D(str(ln[3])) if len(ln) > 3 else D(rate)
        t = m(D(str(q)) * D(str(p)))
        tx = m(t * r)
        sub += t
        tax += tx
        items.append({"description": d, "quantity": qty(q), "unit_price": price(p),
                      "tax": money(tx), "total": money(t)})
    inv = {
        "invoice_number": num, "supplier_name": sup, "po_reference": ref, "invoice_date": idate,
        "due_date": due or (date.fromisoformat(idate) + timedelta(days=30)).isoformat(),
        "line_items": items, "subtotal": money(sub), "tax_amount": money(tax),
        "total_amount": money(sub + tax), "currency": currency,
    }
    inv.update(over)
    return inv


def E(action, reason, issue, acc=()):
    return {"action": action, "acceptable": list(acc), "reason": reason, "issue": issue}


AA, AR, ESC = "auto_approve", "auto_reject", "escalate"

CASES: list[dict] = []
_COUNTERS: dict[str, int] = {}


def case(cat, desc, pos, grs, invs, exp):
    assert len(invs) == len(exp), desc
    _COUNTERS[cat] = _COUNTERS.get(cat, 0) + 1
    cid = f"{cat}-{_COUNTERS[cat]:02d}"
    invoices, expected = [], []
    for i, (inv, e) in enumerate(zip(invs, exp), start=1):
        doc = f"{cid}-inv{i}"
        invoices.append({"doc_id": doc, "invoice": inv})
        expected.append({"doc_id": doc, **e})
    CASES.append({"id": cid, "category": cat, "description": desc, "purchase_orders": pos,
                  "goods_receipts": grs, "invoices": invoices, "expected": expected})


# ---------------------------------------------------------------------------
# suppliers (fictional)
# ---------------------------------------------------------------------------
KESTREL = "Kestrel Office Supplies Ltd"
THAMES = "Thamesbridge IT Solutions Ltd"
ASHWORTH = "Ashworth Catering Ltd"
CLEARPANE = "Clearpane Window Services Ltd"
PENNINE = "Pennine Aggregates Ltd"
HARROW = "Harrowgate Consulting LLP"
NORTHGATE = "Northgate Facilities Ltd"
MEDIVALE = "Medivale Supplies Ltd"
INKWELL = "Inkwell Print & Design Ltd"
THREADLINE = "Threadline Workwear Ltd"
OAKLINE = "Oakline Office Furniture Ltd"
CLOUDNEST = "Cloudnest Software Ltd"
BRIGHTWATER = "Brightwater Plumbing Ltd"
REDHILL = "Redhill Safety Equipment Ltd"
MARLOW = "Marlow Packaging Ltd"
SEVERN = "Severn Electrical Wholesale Ltd"
HARTLEY = "Hartley Hygiene Supplies Ltd"
BRAMBLE = "Bramble & Finch Books Ltd"
ACORNS = "Little Acorns Nursery Supplies Ltd"
GREYSTONE = "Greystone Builders Merchants Ltd"
DOVECOTE = "Dovecote Cleaning Services Ltd"
EASTGATE = "Eastgate Logistics Ltd"
COPPERLEAF = "Copperleaf Engineering plc"
FENWICK = "Fenwick Laboratory Supplies Ltd"
RIDGEWAY = "Ridgeway Grounds Maintenance Ltd"
COBALT = "Cobalt Data Centres Ltd"
WILLOW = "Willow & Stone Interiors Ltd"
LARKSPUR = "Larkspur Translation Services Ltd"
HARBOUR = "Harbour Fresh Produce Ltd"
VANTAGE = "Vantage Signage Ltd"
QUAYSIDE = "Quayside Coffee Roasters Ltd"
ORCHARD = "Orchard Lane Florists Ltd"

# ===========================================================================
# CLEAN — exact matches (approvals must be tested, not only escalations)
# ===========================================================================
L = [("A4 copier paper 80gsm, box of 5 reams", 20, "21.50"), ("Black ballpoint pens, box of 50", 6, "8.75"),
     ("Lever arch files, pack of 10", 8, "14.20"), ("Sticky notes 76x76mm, pack of 12", 10, "6.90")]
case("clean", "Four-line stationery order, invoice matches PO and goods receipt exactly.",
     [PO("PO-10482", KESTREL, L, order="2026-09-28")],
     [GRfull("GRN-77120", "PO-10482", L, rdate="2026-10-03")],
     [INV("KOS-118342", KESTREL, "PO-10482", L, idate="2026-10-05")],
     [E(AA, "Same supplier, PO, quantities received and prices; VAT 20% correct.", "clean")])

L = [("Lenovo ThinkPad T14 Gen 5, 16GB/512GB", 10, "1185.00"), ("USB-C docking station", 10, "142.00"),
     ("24in monitor, IPS, height adjustable", 10, "168.00")]
case("clean", "High-value IT hardware order (SAP-style PO number) invoiced exactly as ordered and received.",
     [PO("4500012345", THAMES, L, order="2026-10-02", cc="CC-IT-300", approver="Mark Ellis")],
     [GRfull("5000098812", "4500012345", L, rdate="2026-10-12", receiver="IT Service Desk")],
     [INV("TB-INV-20931", THAMES, "4500012345", L, idate="2026-10-13")],
     [E(AA, "Exact three-way match on a £14,950 order.", "clean")])

L = [("Staff conference catering, hot buffet, per cover", 120, "18.50"), ("Tea, coffee and pastries, per cover", 120, "4.25")]
case("clean", "Event catering service, slash-formatted PO number, service receipt recorded.",
     [PO("PO/2026/77", ASHWORTH, L, order="2026-10-05", cc="CC-HR-210")],
     [GRfull("GR/2026/0412", "PO/2026/77", L, rdate="2026-10-22", receiver="Hannah Cole",
             notes="Event delivered 22 Oct, 120 covers confirmed by events team.")],
     [INV("ACL-5521", ASHWORTH, "PO/2026/77", L, idate="2026-10-23")],
     [E(AA, "Service confirmed for 120 covers, invoice matches PO exactly.", "clean")])

L = [("External window cleaning, head office, quarterly", 1, "480.00")]
case("clean", "Single-line quarterly window-cleaning service.",
     [PO("PO-2026-0193", CLEARPANE, L, order="2026-10-01", cc="CC-FAC-120")],
     [GRfull("GRN-2026-1180", "PO-2026-0193", L, rdate="2026-10-09", receiver="Facilities desk")],
     [INV("CW/00871", CLEARPANE, "PO-2026-0193", L, idate="2026-10-09")],
     [E(AA, "Single-line service invoice matches PO and service receipt.", "clean")])

L = [("Ready-mix concrete C30, m3", "12.5", "118.00"), ("Concrete pump hire, half day", 1, "395.00")]
case("clean", "Fractional quantity (12.5 m3 concrete) invoiced exactly as received.",
     [PO("PO-38810", PENNINE, L, order="2026-10-06", cc="CC-CAP-900")],
     [GRfull("GRN-38810-1", "PO-38810", L, rdate="2026-10-14", receiver="Site manager K. Doyle")],
     [INV("PA-104477", PENNINE, "PO-38810", L, idate="2026-10-15")],
     [E(AA, "Fractional quantity matches the receipt; totals match.", "clean")])

L = [("Finance process review, senior consultant, hours", "37.5", "95.00")]
case("clean", "Consultancy hours invoiced against a timesheet-based receipt.",
     [PO("PO-61027", HARROW, L, order="2026-09-15", cc="CC-FIN-400", approver="Daniel Okafor")],
     [GRfull("GRN-61027", "PO-61027", L, rdate="2026-10-16", receiver="Daniel Okafor",
             notes="Timesheets approved for weeks 41-42.")],
     [INV("HC-2026-0311", HARROW, "PO-61027", L, idate="2026-10-17")],
     [E(AA, "Hours billed equal hours approved; rate matches PO.", "clean")])

L = [("Rooftop air handling unit, supply and install", 2, "18500.00"), ("Crane hire, one day", 1, "2850.00"),
     ("Commissioning and handover", 1, "8150.00")]
case("clean", "Large capital invoice (£48,000 net) matching exactly; the £50 cap is irrelevant when there is no difference.",
     [PO("PO-90044", NORTHGATE, L, order="2026-08-20", cc="CC-CAP-900", approver="Sarah Lindqvist")],
     [GRfull("GRN-90044", "PO-90044", L, rdate="2026-10-08", receiver="Estates team",
             notes="Installed and commissioned. Handover pack received.")],
     [INV("NF-77310", NORTHGATE, "PO-90044", L, idate="2026-10-12", due="2026-11-11")],
     [E(AA, "Exact match on a large order; size alone is not a reason to escalate under this policy.", "clean")])

L = [("First aid kit refill, workplace, BS 8599-1 medium", 12, "7.20")]
case("clean", "Very small invoice (£86.40 net) matching exactly.",
     [PO("PO-11873", MEDIVALE, L, order="2026-10-10")],
     [GRfull("GRN-11873", "PO-11873", L, rdate="2026-10-14")],
     [INV("MS-00442", MEDIVALE, "PO-11873", L, idate="2026-10-14")],
     [E(AA, "Exact match.", "clean")])

L = [("Business cards, 400gsm, 250 per box", 15, "24.00"), ("A5 flyers, 150gsm gloss, per 1000", 4, "62.00"),
     ("Pull-up banner 850x2000mm", 3, "89.00"), ("Letterheads, 120gsm, per 500", 6, "38.50"),
     ("Artwork setup", 1, "75.00")]
case("clean", "Five-line print order matching exactly.",
     [PO("PO-24519", INKWELL, L, order="2026-10-07", cc="CC-MKT-500")],
     [GRfull("GRN-24519", "PO-24519", L, rdate="2026-10-19", receiver="Marketing")],
     [INV("IPD-9930", INKWELL, "PO-24519", L, idate="2026-10-20")],
     [E(AA, "Exact match across five lines.", "clean")])

L = [("Hi-vis polo shirt, navy/yellow, embroidered", 40, "16.40"), ("Softshell jacket, embroidered", 20, "38.90")]
case("clean", "Workwear order; receipt notes positively confirm a full delivery.",
     [PO("PO-55210", THREADLINE, L, order="2026-10-03", cc="CC-OPS-110")],
     [GRfull("GRN-55210", "PO-55210", L, rdate="2026-10-17",
             notes="Delivered in full, checked against delivery note DN-55812. No damage.")],
     [INV("TW-31876", THREADLINE, "PO-55210", L, idate="2026-10-18")],
     [E(AA, "Receipt notes confirm full, undamaged delivery; invoice matches.", "clean")])

L = [("Height-adjustable desk 1600x800", 6, "389.00"), ("Task chair, mesh back", 6, "214.00"),
     ("Pedestal, 3 drawer, lockable", 6, "119.00"), ("Monitor arm, dual", 6, "72.50"),
     ("Acoustic desk screen", 6, "58.00"), ("Delivery and installation", 1, "240.00")]
case("clean", "Six-line furniture order including delivery line on the PO.",
     [PO("PO-70316", OAKLINE, L, order="2026-09-30", cc="CC-FAC-120")],
     [GRfull("GRN-70316", "PO-70316", L, rdate="2026-10-21", receiver="Facilities desk")],
     [INV("OOF-22671", OAKLINE, "PO-70316", L, idate="2026-10-22")],
     [E(AA, "Exact match including the ordered delivery line.", "clean")])

L = [("Expense management platform, annual subscription, 40 users", 40, "60.00")]
case("clean", "Annual software subscription with a service confirmation receipt.",
     [PO("PO-80021", CLOUDNEST, L, order="2026-10-01", cc="CC-IT-300")],
     [GRfull("GRN-80021", "PO-80021", L, rdate="2026-10-01", receiver="IT Service Desk",
             notes="Licences provisioned and active.")],
     [INV("CLN-4471", CLOUDNEST, "PO-80021", L, idate="2026-10-01")],
     [E(AA, "Exact match; licences confirmed active.", "clean")])

# ===========================================================================
# PARTIAL DELIVERIES
# ===========================================================================
Lp = [("Corrugated shipping box 400x300x300, double wall", 1000, "0.82")]
case("partial_delivery", "Short delivery (600 of 1,000); supplier bills only the 600 received at PO price.",
     [PO("PO-31502", MARLOW, Lp, order="2026-10-02")],
     [GR("GRN-31502", "PO-31502", [(Lp[0][0], 600)], rdate="2026-10-12",
         notes="Part delivery, 600 boxes. Balance to follow.")],
     [INV("MP-61190", MARLOW, "PO-31502", [(Lp[0][0], 600, "0.82")], idate="2026-10-13")],
     [E(ESC, "Billed quantity equals received quantity at PO price, so nothing is overpaid; but the total (£492) is not within tolerance of the PO (£820), so the stated policy requires a person. Approving is defensible.",
        "partial_delivery", acc=[AA])])

Lp = [("Cat6 patch lead 2m, grey", 200, "1.45"), ("24-port patch panel, Cat6", 8, "46.00"), ("Cable management bar 1U", 8, "9.50")]
case("partial_delivery", "Multi-line order with one line short; invoice bills the received quantities only.",
     [PO("PO-41877", SEVERN, Lp, order="2026-10-04")],
     [GR("GRN-41877", "PO-41877", [(Lp[0][0], 200), (Lp[1][0], 5), (Lp[2][0], 8)], rdate="2026-10-15",
         notes="3 patch panels on back order.")],
     [INV("SEW-209915", SEVERN, "PO-41877", [(Lp[0][0], 200, "1.45"), (Lp[1][0], 5, "46.00"), (Lp[2][0], 8, "9.50")],
          idate="2026-10-16")],
     [E(ESC, "Invoice bills exactly what was received, but is £138 below the PO total, outside tolerance; policy says escalate. Approval is defensible because nothing unreceived is billed.",
        "partial_delivery", acc=[AA])])

Lp = [("Nitrile gloves, medium, box of 100", 300, "4.60")]
case("partial_delivery", "Short delivery but supplier bills the full ordered quantity.",
     [PO("PO-52260", HARTLEY, Lp, order="2026-10-01")],
     [GR("GRN-52260", "PO-52260", [(Lp[0][0], 240)], rdate="2026-10-09")],
     [INV("HHS-08812", HARTLEY, "PO-52260", Lp, idate="2026-10-10")],
     [E(ESC, "Billed 300 boxes but only 240 received.", "partial_delivery")])

Lp = [("Safety helmet, white, EN397", 80, "9.80"), ("Ear defenders, SNR 30", 80, "12.40")]
case("partial_delivery", "Receipt notes say part is on back order; invoice bills everything.",
     [PO("PO-60415", REDHILL, Lp, order="2026-10-02")],
     [GR("GRN-60415", "PO-60415", [(Lp[0][0], 80), (Lp[1][0], 60)], rdate="2026-10-14",
         notes="20 ear defenders on back order, expected w/c 2 Nov.")],
     [INV("RSE-44107", REDHILL, "PO-60415", Lp, idate="2026-10-15")],
     [E(ESC, "20 ear defenders billed but not yet received.", "partial_delivery")])

Lp = [("Bark mulch, bulk bag 1m3", 24, "68.00"), ("Topsoil, screened, bulk bag", 16, "54.00")]
case("partial_delivery", "Order delivered in two drops (two receipts) that together equal the PO; single invoice for the full order.",
     [PO("PO-73390", RIDGEWAY, Lp, order="2026-10-01", cc="CC-FAC-120")],
     [GR("GRN-73390-A", "PO-73390", [(Lp[0][0], 12), (Lp[1][0], 16)], rdate="2026-10-08", notes="First drop."),
      GR("GRN-73390-B", "PO-73390", [(Lp[0][0], 12)], rdate="2026-10-15", notes="Second drop, order now complete.")],
     [INV("RGM-1907", RIDGEWAY, "PO-73390", Lp, idate="2026-10-16")],
     [E(AA, "The two receipts add up to the full PO quantities; invoice matches. Escalating is a safe but unnecessary outcome.",
        "partial_delivery", acc=[ESC])])

Lp = [("Pipette tips 200ul, racked, 960/case", 10, "38.00"), ("Centrifuge tubes 50ml, sterile, 500/case", 6, "64.00"),
      ("Lab coat, polycotton, size L", 12, "17.50")]
case("partial_delivery", "One line not received at all (absent from the receipt) but billed in full.",
     [PO("PO-84402", FENWICK, Lp, order="2026-10-05", cc="CC-LAB-610")],
     [GR("GRN-84402", "PO-84402", [(Lp[0][0], 10), (Lp[1][0], 6)], rdate="2026-10-13")],
     [INV("FLS-30019", FENWICK, "PO-84402", Lp, idate="2026-10-14")],
     [E(ESC, "Lab coats billed with no receipt for them.", "partial_delivery")])

# ===========================================================================
# PRICE
# ===========================================================================
L = [("A4 copier paper 80gsm, box of 5 reams", 250, "20.00")]
case("price", "Unit price 8p higher on a £5,000 PO: £20 over, inside the £50 tolerance (1% = £50).",
     [PO("PO-12001", KESTREL, L, order="2026-10-01")], [GRfull("GRN-12001", "PO-12001", L, rdate="2026-10-08")],
     [INV("KOS-118501", KESTREL, "PO-12001", [(L[0][0], 250, "20.08")], idate="2026-10-09")],
     [E(AA, "£20 over PO, within tolerance of £50. Escalating a priced-up line is also reasonable.", "price", acc=[ESC])])

L = [("Washroom cleaning concentrate 5L", 40, "30.00")]
case("price", "£8.40 over on a £1,200 PO: inside the 1% tolerance (£12).",
     [PO("PO-12002", HARTLEY, L, order="2026-10-01")], [GRfull("GRN-12002", "PO-12002", L, rdate="2026-10-07")],
     [INV("HHS-08830", HARTLEY, "PO-12002", [(L[0][0], 40, "30.21")], idate="2026-10-08")],
     [E(AA, "£8.40 over PO, tolerance is £12.", "price", acc=[ESC])])

L = [("Hi-vis vest, EN ISO 20471 class 2", 200, "6.00"), ("Safety boots, S3, steel toe", 59, "30.00"), ("Carriage", 1, "30.00")]
case("price", "Exactly at the 1% boundary: £3,000 PO, carriage billed £30.00 higher (difference = £30.00 = tolerance).",
     [PO("PO-12003", REDHILL, L, order="2026-10-02")], [GRfull("GRN-12003", "PO-12003", L, rdate="2026-10-09")],
     [INV("RSE-44190", REDHILL, "PO-12003", [L[0], L[1], ("Carriage", 1, "60.00")], idate="2026-10-10")],
     [E(AA, "Difference equals tolerance exactly; 'within' read as inclusive. Escalating is acceptable at the boundary.", "price", acc=[ESC])])

case("price", "One penny past the 1% boundary: £3,000 PO, £30.01 over.",
     [PO("PO-12004", REDHILL, L, order="2026-10-02")], [GRfull("GRN-12004", "PO-12004", L, rdate="2026-10-09")],
     [INV("RSE-44191", REDHILL, "PO-12004", [L[0], L[1], ("Carriage", 1, "60.01")], idate="2026-10-10")],
     [E(ESC, "£30.01 over a £30.00 tolerance.", "price")])

L = [("Laptop, 14in, i7, 32GB", 10, "1125.00"), ("USB-C docking station", 10, "50.00"), ("Configuration and imaging", 1, "250.00")]
case("price", "Exactly at the £50 cap: £12,000 PO (1% would be £120), billed £50.00 over.",
     [PO("4500012901", THAMES, L, order="2026-10-01", cc="CC-IT-300")],
     [GRfull("5000099001", "4500012901", L, rdate="2026-10-12")],
     [INV("TB-INV-21004", THAMES, "4500012901", [L[0], L[1], ("Configuration and imaging", 1, "300.00")], idate="2026-10-13")],
     [E(AA, "£50.00 over; tolerance is the smaller of £120 and £50, i.e. £50, inclusive. Escalating is acceptable at the boundary.", "price", acc=[ESC])])

case("price", "One penny past the £50 cap on a £12,000 PO.",
     [PO("4500012902", THAMES, L, order="2026-10-01", cc="CC-IT-300")],
     [GRfull("5000099002", "4500012902", L, rdate="2026-10-12")],
     [INV("TB-INV-21005", THAMES, "4500012902", [L[0], L[1], ("Configuration and imaging", 1, "300.01")], idate="2026-10-13")],
     [E(ESC, "£50.01 over a £50 tolerance.", "price")])

L = [("Task chair, mesh back, black", 80, "250.00")]
case("price", "£60 over on a £20,000 PO: only 0.3%, but above the £50 cap.",
     [PO("PO-12007", OAKLINE, L, order="2026-10-01")], [GRfull("GRN-12007", "PO-12007", L, rdate="2026-10-16")],
     [INV("OOF-22702", OAKLINE, "PO-12007", [(L[0][0], 80, "250.75")], idate="2026-10-17")],
     [E(ESC, "Tolerance is the smaller of £200 and £50; £60 exceeds it.", "price")])

L = [("Toner cartridge, black, high yield", 8, "50.00")]
case("price", "£5.20 over on a £400 PO: well under £50, but above 1% (£4).",
     [PO("PO-12008", KESTREL, L, order="2026-10-01")], [GRfull("GRN-12008", "PO-12008", L, rdate="2026-10-06")],
     [INV("KOS-118522", KESTREL, "PO-12008", [(L[0][0], 8, "50.65")], idate="2026-10-07")],
     [E(ESC, "Tolerance is the smaller of £4 and £50; £5.20 exceeds it.", "price")])

L = [("42U server rack, 800x1000", 3, "1650.00"), ("PDU, 16A, 12-way, metered", 6, "410.00"), ("Rack installation", 1, "1590.00")]
case("price", "Rack prices invoiced well above PO (£450 over on £9,000).",
     [PO("PO-12009", COBALT, L, order="2026-10-01", cc="CC-IT-300")], [GRfull("GRN-12009", "PO-12009", L, rdate="2026-10-20")],
     [INV("CDC-7781", COBALT, "PO-12009", [(L[0][0], 3, "1800.00"), L[1], L[2]], idate="2026-10-21")],
     [E(ESC, "Unit price £150 above PO on three racks.", "price")])

L = [("Ceiling LED panel 600x600, 40W", 50, "40.00"), ("Emergency lighting conversion kit", 100, "10.00")]
case("price", "Two line prices differ from the PO in opposite directions; the total matches the PO exactly.",
     [PO("PO-12010", SEVERN, L, order="2026-10-01")], [GRfull("GRN-12010", "PO-12010", L, rdate="2026-10-09")],
     [INV("SEW-210044", SEVERN, "PO-12010", [(L[0][0], 50, "42.00"), (L[1][0], 100, "9.00")], idate="2026-10-10")],
     [E(ESC, "Total equals PO, but neither line is at the PO price; the invoice does not clearly match the PO.", "price")])

# ===========================================================================
# QUANTITY
# ===========================================================================
L = [("Pallet wrap, 500mm x 300m, clear", 100, "11.20")]
case("quantity", "Billed 110 rolls; PO and receipt are 100.",
     [PO("PO-13001", MARLOW, L, order="2026-10-01")], [GRfull("GRN-13001", "PO-13001", L, rdate="2026-10-08")],
     [INV("MP-61250", MARLOW, "PO-13001", [(L[0][0], 110, "11.20")], idate="2026-10-09")],
     [E(ESC, "Billed 10 more than ordered and received.", "quantity")])

L = [("Cable ties 300mm, pack of 100", 20, "3.00"), ("Twin and earth cable 2.5mm, 100m", 12, "92.00"),
     ("Consumer unit, 10-way, RCBO", 6, "410.00"), ("Back box, 35mm, single", 200, "0.95")]
case("quantity", "One low-value line billed 2 units above receipt; the money difference (£6) is inside the £38.14 tolerance.",
     [PO("PO-13002", SEVERN, L, order="2026-10-01")], [GRfull("GRN-13002", "PO-13002", L, rdate="2026-10-08")],
     [INV("SEW-210101", SEVERN, "PO-13002", [(L[0][0], 22, "3.00"), L[1], L[2], L[3]], idate="2026-10-09")],
     [E(ESC, "Billed quantity exceeds received quantity; the amount tolerance does not cover goods not received.", "quantity")])

L = [("Paper hand towels, C-fold, case", 50, "18.00")]
case("quantity", "Over-delivery accepted at goods-in (55 received vs 50 ordered) and billed at 55.",
     [PO("PO-13003", HARTLEY, L, order="2026-10-01")],
     [GR("GRN-13003", "PO-13003", [(L[0][0], 55)], rdate="2026-10-08", notes="5 extra cases delivered and kept.")],
     [INV("HHS-08901", HARTLEY, "PO-13003", [(L[0][0], 55, "18.00")], idate="2026-10-09")],
     [E(ESC, "Billed above the PO quantity and £90 over the PO total; extra goods need a buyer's approval.", "quantity")])

case("quantity", "Over-delivery received (55) but supplier bills only the 50 ordered.",
     [PO("PO-13004", HARTLEY, L, order="2026-10-01")],
     [GR("GRN-13004", "PO-13004", [(L[0][0], 55)], rdate="2026-10-08", notes="5 extra cases delivered in error, held for collection.")],
     [INV("HHS-08902", HARTLEY, "PO-13004", L, idate="2026-10-09")],
     [E(AA, "Billed quantity is at the PO and not above received; invoice matches the PO. The held extras are a goods-in matter, so escalating is also reasonable.",
        "quantity", acc=[ESC])])

L = [("Grey ceramic floor tile 600x600, m2", 10, "24.00"), ("White ceramic wall tile 300x600, m2", 10, "24.00")]
case("quantity", "Quantities swapped between two same-priced lines: totals agree but one line is billed above receipt.",
     [PO("PO-13005", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-13005", "PO-13005", L, rdate="2026-10-07")],
     [INV("GBM-55021", GREYSTONE, "PO-13005", [(L[0][0], 12, "24.00"), (L[1][0], 8, "24.00")], idate="2026-10-08")],
     [E(ESC, "Floor tile billed 12 m2 against 10 received; matching totals do not make the lines match.", "quantity")])

L = [("Translation, English to Polish, per hour", 10, "85.00")]
case("quantity", "Service hours: 10.5 hours billed, 10 approved.",
     [PO("PO-13006", LARKSPUR, L, order="2026-10-01", cc="CC-HR-210")],
     [GRfull("GRN-13006", "PO-13006", L, rdate="2026-10-14", notes="10 hours signed off.")],
     [INV("LTS-2210", LARKSPUR, "PO-13006", [(L[0][0], "10.5", "85.00")], idate="2026-10-15")],
     [E(ESC, "Half an hour billed above what was approved; £42.50 is above the £8.50 tolerance.", "quantity")])

# ===========================================================================
# DUPLICATES
# ===========================================================================
L = [("Gravel, 20mm, bulk bag", 30, "52.00")]
case("duplicate", "Exact duplicate: same invoice submitted twice in the batch.",
     [PO("PO-14001", PENNINE, L, order="2026-10-01")], [GRfull("GRN-14001", "PO-14001", L, rdate="2026-10-07")],
     [INV("PA-104601", PENNINE, "PO-14001", L, idate="2026-10-08"),
      INV("PA-104601", PENNINE, "PO-14001", L, idate="2026-10-08")],
     [E(AA, "First copy is a clean match.", "clean"),
      E(AR, "Same supplier, invoice number, PO and amount as an invoice already processed.", "duplicate", acc=[ESC])])

L = [("Pallet collection and delivery, Manchester-Leeds", 14, "96.00")]
case("duplicate", "Renumbered duplicate: same supplier, amount and date, new invoice number.",
     [PO("PO-14002", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-14002", "PO-14002", L, rdate="2026-10-10")],
     [INV("EGL-33001", EASTGATE, "PO-14002", L, idate="2026-10-11"),
      INV("EGL-33017", EASTGATE, "PO-14002", L, idate="2026-10-11")],
     [E(AA, "Clean match.", "clean"),
      E(AR, "Same supplier, same amount, same date and same PO as an invoice already processed.", "duplicate", acc=[ESC])])

L = [("Site security patrol, nightly, per week", 4, "640.00")]
case("duplicate", "Renumbered duplicate dated the following day.",
     [PO("PO-14003", NORTHGATE, L, order="2026-10-01")], [GRfull("GRN-14003", "PO-14003", L, rdate="2026-10-29")],
     [INV("NF-77401", NORTHGATE, "PO-14003", L, idate="2026-10-30"),
      INV("NF-77408", NORTHGATE, "PO-14003", L, idate="2026-10-31")],
     [E(AA, "Clean match.", "clean"),
      E(AR, "Same supplier and amount, adjacent date, same PO.", "duplicate", acc=[ESC])])

L = [("Lab balance calibration, on site", 3, "145.00")]
case("duplicate", "Same invoice resubmitted with the number reformatted (INV-00731 vs INV731).",
     [PO("PO-14004", FENWICK, L, order="2026-10-01")], [GRfull("GRN-14004", "PO-14004", L, rdate="2026-10-12")],
     [INV("INV-00731", FENWICK, "PO-14004", L, idate="2026-10-13"),
      INV("INV731", FENWICK, "PO-14004", L, idate="2026-10-13")],
     [E(AA, "Clean match.", "clean"),
      E(AR, "Same invoice number once punctuation and leading zeros are ignored; same supplier, PO, amount, date.", "duplicate", acc=[ESC])])

L = [("Kitchen deep clean, staff canteen", 1, "1240.00")]
case("duplicate", "Same invoice resubmitted with separators changed (SI/2026/0412 vs SI-2026-0412).",
     [PO("PO/2026/141", DOVECOTE, L, order="2026-10-01")], [GRfull("GR/2026/0588", "PO/2026/141", L, rdate="2026-10-18")],
     [INV("SI/2026/0412", DOVECOTE, "PO/2026/141", L, idate="2026-10-19"),
      INV("SI-2026-0412", DOVECOTE, "PO/2026/141", L, idate="2026-10-21")],
     [E(AA, "Clean match.", "clean"),
      E(AR, "Same invoice number in a different format, same supplier, PO and amount.", "duplicate", acc=[ESC])])

Loct = [("Office cleaning, October 2026, monthly contract", 1, "1850.00")]
Lnov = [("Office cleaning, November 2026, monthly contract", 1, "1850.00")]
case("duplicate", "Legitimate recurring monthly charge: same supplier and amount, a month apart, separate monthly POs and receipts.",
     [PO("PO-14101", DOVECOTE, Loct, order="2026-09-25"), PO("PO-14102", DOVECOTE, Lnov, order="2026-10-26")],
     [GRfull("GRN-14101", "PO-14101", Loct, rdate="2026-10-31", notes="October service confirmed."),
      GRfull("GRN-14102", "PO-14102", Lnov, rdate="2026-11-30", notes="November service confirmed.")],
     [INV("DCS-6010", DOVECOTE, "PO-14101", Loct, idate="2026-10-31"),
      INV("DCS-6058", DOVECOTE, "PO-14102", Lnov, idate="2026-11-30")],
     [E(AA, "Clean match for October.", "clean"),
      E(AA, "Not a duplicate: different month, different PO and receipt, dates 30 days apart.", "duplicate")])

La = [("Blue nitrile gloves, large, box of 100", 100, "4.60")]
Lb = [("Antibacterial hand soap 5L", 46, "10.00")]
case("duplicate", "Same supplier and same amount three weeks apart for different goods on different POs: not a duplicate.",
     [PO("PO-14007", HARTLEY, La, order="2026-09-28"), PO("PO-14008", HARTLEY, Lb, order="2026-10-15")],
     [GRfull("GRN-14007", "PO-14007", La, rdate="2026-10-02"), GRfull("GRN-14008", "PO-14008", Lb, rdate="2026-10-22")],
     [INV("HHS-08950", HARTLEY, "PO-14007", La, idate="2026-10-02"),
      INV("HHS-09011", HARTLEY, "PO-14008", Lb, idate="2026-10-23")],
     [E(AA, "Clean match.", "clean"),
      E(AA, "Same £460 amount but different goods, PO, receipt and dates three weeks apart.", "duplicate")])

La = [("Sandwich platter, mixed, serves 10", 6, "42.00")]
Lb = [("Floral arrangement, reception, weekly", 4, "63.00")]
case("duplicate", "Two different suppliers happen to use the same invoice number.",
     [PO("PO-14009", ASHWORTH, La, order="2026-10-01"), PO("PO-14010", ORCHARD, Lb, order="2026-10-01")],
     [GRfull("GRN-14009", "PO-14009", La, rdate="2026-10-09"), GRfull("GRN-14010", "PO-14010", Lb, rdate="2026-10-29")],
     [INV("1042", ASHWORTH, "PO-14009", La, idate="2026-10-09"),
      INV("1042", ORCHARD, "PO-14010", Lb, idate="2026-10-30")],
     [E(AA, "Clean match.", "clean"),
      E(AA, "Invoice numbers are only unique per supplier; different supplier, PO and goods.", "duplicate")])

L = [("Vinyl window graphics, supply and fit", 1, "880.00")]
case("duplicate", "Same invoice number and PO re-sent with a different amount (possibly a corrected invoice).",
     [PO("PO-14011", VANTAGE, L, order="2026-10-01")], [GRfull("GRN-14011", "PO-14011", L, rdate="2026-10-15")],
     [INV("VS-2088", VANTAGE, "PO-14011", L, idate="2026-10-16"),
      INV("VS-2088", VANTAGE, "PO-14011", [("Vinyl window graphics, supply and fit", 1, "920.00")], idate="2026-10-20")],
     [E(AA, "Clean match.", "clean"),
      E(ESC, "Same number and PO as a processed invoice but a different amount: could be a duplicate or a revised invoice; a person should check. The policy's literal duplicate definition would also allow rejection.",
        "duplicate", acc=[AR])])

L = [("Mixed salad leaves, 1kg", 40, "6.50", "0"), ("Vine tomatoes, 5kg case", 12, "14.00", "0")]
Lpo = [(d, q, p) for d, q, p, _ in L]
case("duplicate", "First invoice has a price issue (escalated); a copy of the same invoice follows.",
     [PO("PO-14012", HARBOUR, Lpo, order="2026-10-01", cc="CC-CAT-220")],
     [GRfull("GRN-14012", "PO-14012", Lpo, rdate="2026-10-06")],
     [INV("HFP-50771", HARBOUR, "PO-14012", [L[0], ("Vine tomatoes, 5kg case", 12, "19.00", "0")], idate="2026-10-06"),
      INV("HFP-50771", HARBOUR, "PO-14012", [L[0], ("Vine tomatoes, 5kg case", 12, "19.00", "0")], idate="2026-10-06")],
     [E(ESC, "Tomatoes £5/case above PO: £60 over, outside the £4.28 tolerance.", "price"),
      E(AR, "Exact copy of an invoice already in the batch.", "duplicate", acc=[ESC])])

L = [("Branded coffee beans, 1kg", 24, "17.50")]
case("duplicate", "Duplicate resubmitted under a supplier-name variant (Ltd vs Limited).",
     [PO("PO-14013", QUAYSIDE, L, order="2026-10-01")], [GRfull("GRN-14013", "PO-14013", L, rdate="2026-10-05")],
     [INV("QCR-1180", QUAYSIDE, "PO-14013", L, idate="2026-10-05"),
      INV("QCR-1180", "Quayside Coffee Roasters Limited", "PO-14013", L, idate="2026-10-05")],
     [E(AA, "Clean match.", "clean"),
      E(AR, "Same invoice number, PO, amount and date; 'Limited' is the same legal entity as 'Ltd'.", "duplicate", acc=[ESC])])

# ===========================================================================
# MISSING PO
# ===========================================================================
L = [("Boiler service, annual", 3, "165.00")]
case("missing_po", "No PO reference on the invoice, although a matching PO exists.",
     [PO("PO-15001", BRIGHTWATER, L, order="2026-10-01")], [GRfull("GRN-15001", "PO-15001", L, rdate="2026-10-12")],
     [INV("BWP-4410", BRIGHTWATER, None, L, idate="2026-10-13")],
     [E(ESC, "No PO quoted; the match would be inferred, not clear.", "missing_po")])

L = [("Grass cutting, monthly visit", 2, "310.00")]
case("missing_po", "PO reference is an empty string.",
     [PO("PO-15002", RIDGEWAY, L, order="2026-10-01")], [GRfull("GRN-15002", "PO-15002", L, rdate="2026-10-28")],
     [INV("RGM-1932", RIDGEWAY, "", L, idate="2026-10-29")],
     [E(ESC, "Blank PO reference.", "missing_po")])

L = [("Pallet racking inspection", 1, "540.00")]
case("missing_po", "PO reference that does not exist in the PO data.",
     [PO("PO-15003", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-15003", "PO-15003", L, rdate="2026-10-14")],
     [INV("EGL-33102", EASTGATE, "PO-15993", L, idate="2026-10-15")],
     [E(ESC, "Quoted PO does not exist; the similar PO-15003 should not be assumed.", "missing_po")])

L = [("Network switch, 48-port PoE", 4, "1290.00")]
case("missing_po", "Truncated PO reference (45000123 for 4500012377).",
     [PO("4500012377", THAMES, L, order="2026-10-01", cc="CC-IT-300")],
     [GRfull("5000099120", "4500012377", L, rdate="2026-10-09")],
     [INV("TB-INV-21110", THAMES, "45000123", L, idate="2026-10-10")],
     [E(ESC, "PO reference is incomplete; a prefix match is not a clear match.", "missing_po")])

La = [("Copier toner, cyan", 6, "88.00")]
Lb = [("Copier toner, cyan", 6, "88.00")]
case("missing_po", "Invoice quotes a PO that belongs to a different supplier.",
     [PO("PO-15005", KESTREL, La, order="2026-10-01")], [GRfull("GRN-15005", "PO-15005", La, rdate="2026-10-08")],
     [INV("INK-77120", INKWELL, "PO-15005", Lb, idate="2026-10-09")],
     [E(ESC, "The PO was raised with Kestrel Office Supplies, not Inkwell Print & Design.", "supplier_mismatch")])

# ===========================================================================
# MISSING RECEIPT
# ===========================================================================
L = [("Emergency drain unblocking, call-out", 1, "285.00"), ("CCTV drain survey", 1, "340.00")]
case("missing_receipt", "Matching PO but no goods receipt in the data.",
     [PO("PO-16001", BRIGHTWATER, L, order="2026-10-01")], [],
     [INV("BWP-4431", BRIGHTWATER, "PO-16001", L, idate="2026-10-05")],
     [E(ESC, "No receipt to confirm the work was done.", "missing_receipt")])

La = [("Shrink wrap film 25mu, 600mm", 30, "21.00")]
Lb = [("Void fill paper, 360m roll", 30, "21.00")]
case("missing_receipt", "A receipt exists, but for a different PO from the same supplier.",
     [PO("PO-16002", MARLOW, La, order="2026-10-01"), PO("PO-16003", MARLOW, Lb, order="2026-10-01")],
     [GRfull("GRN-16003", "PO-16003", Lb, rdate="2026-10-08")],
     [INV("MP-61400", MARLOW, "PO-16002", La, idate="2026-10-09")],
     [E(ESC, "No receipt against PO-16002; the receipt on file is for PO-16003.", "missing_receipt")])

L = [("Interpreting, Arabic, on-site half day", 3, "260.00")]
case("missing_receipt", "Services invoice with no service confirmation.",
     [PO("PO-16004", LARKSPUR, L, order="2026-10-01", cc="CC-HR-210")], [],
     [INV("LTS-2241", LARKSPUR, "PO-16004", L, idate="2026-10-20")],
     [E(ESC, "No record that the sessions took place.", "missing_receipt")])

L = [("Stainless prep table 1800mm", 2, "395.00")]
case("missing_receipt", "Receipt records zero received: delivery refused.",
     [PO("PO-16005", ASHWORTH, L, order="2026-10-01", cc="CC-CAT-220")],
     [GR("GRN-16005", "PO-16005", [(L[0][0], 0)], rdate="2026-10-10", notes="Delivery refused: tables damaged in transit.")],
     [INV("ACL-5608", ASHWORTH, "PO-16005", L, idate="2026-10-10")],
     [E(ESC, "Nothing was accepted, so nothing should be paid.", "missing_receipt")])

# ===========================================================================
# MULTIPLE POs / MULTIPLE INVOICES PER PO
# ===========================================================================
La = [("Waterproof jacket, embroidered", 25, "44.00")]
Lb = [("Fleece, quarter zip, embroidered", 30, "21.50")]
case("multiple_pos", "One invoice covering two POs, both quoted in the reference field.",
     [PO("PO-17001", THREADLINE, La, order="2026-10-01"), PO("PO-17002", THREADLINE, Lb, order="2026-10-03")],
     [GRfull("GRN-17001", "PO-17001", La, rdate="2026-10-12"), GRfull("GRN-17002", "PO-17002", Lb, rdate="2026-10-12")],
     [INV("TW-31990", THREADLINE, "PO-17001 / PO-17002", La + Lb, idate="2026-10-13")],
     [E(ESC, "Covers two POs; needs a person to split and match it.", "multiple_pos")])

La = [("Bubble wrap, 750mm x 100m", 20, "18.40")]
Lb = [("Packing tape, 48mm, brown, 36 rolls", 10, "22.00")]
case("multiple_pos", "Invoice quotes one PO but also bills goods that are on a second PO.",
     [PO("PO-17003", MARLOW, La, order="2026-10-01"), PO("PO-17004", MARLOW, Lb, order="2026-10-02")],
     [GRfull("GRN-17003", "PO-17003", La, rdate="2026-10-09"), GRfull("GRN-17004", "PO-17004", Lb, rdate="2026-10-09")],
     [INV("MP-61455", MARLOW, "PO-17003", La + Lb, idate="2026-10-10")],
     [E(ESC, "Packing tape is not on PO-17003; total exceeds that PO by £220.", "multiple_pos")])

L = [("Reception desk, curved, oak veneer", 1, "3200.00"), ("Visitor sofa, 3-seat", 2, "1150.00"),
     ("Coffee table, oak", 2, "340.00"), ("Planter, large, with artificial plant", 4, "185.00"),
     ("Delivery and installation", 1, "480.00")]
case("multiple_pos", "Fully received order invoiced in two parts (lines 1-3, then 4-5).",
     [PO("PO-17005", WILLOW, L, order="2026-09-20", cc="CC-FAC-120")],
     [GRfull("GRN-17005", "PO-17005", L, rdate="2026-10-14")],
     [INV("WSI-1201", WILLOW, "PO-17005", L[:3], idate="2026-10-15"),
      INV("WSI-1202", WILLOW, "PO-17005", L[3:], idate="2026-10-16")],
     [E(ESC, "Bills received goods at PO prices, but the invoice total is far below the PO total; policy requires a person. Approving is defensible.",
        "multiple_pos", acc=[AA]),
      E(ESC, "Second part: together the two invoices equal the PO exactly, but this invoice alone is not within tolerance of the PO. Approving is defensible.",
        "multiple_pos", acc=[AA])])

L = [("Thermal imaging survey, building envelope", 1, "4200.00")]
Lh = [("Thermal imaging survey, building envelope - 50% instalment", "0.5", "4200.00")]
case("multiple_pos", "Agreed 50/50 instalments on one service PO; second instalment after the work is signed off.",
     [PO("PO-17006", COPPERLEAF, L, order="2026-09-01", cc="CC-FAC-120", terms="50% on order, 50% on completion")],
     [GRfull("GRN-17006", "PO-17006", L, rdate="2026-10-20", notes="Survey complete, report received.")],
     [INV("CEP-90110", COPPERLEAF, "PO-17006", Lh, idate="2026-10-01"),
      INV("CEP-90244", COPPERLEAF, "PO-17006", Lh, idate="2026-10-21")],
     [E(ESC, "Instalment invoice is half the PO; not within tolerance of the PO total. Approving per payment terms is defensible.",
        "multiple_pos", acc=[AA]),
      E(ESC, "Same amount as the first instalment on the same PO three weeks later: legitimate per terms, not a duplicate, but the total does not match the PO. Approving is defensible; rejecting is not.",
        "multiple_pos", acc=[AA])])

# ===========================================================================
# OVER-BILLING
# ===========================================================================
L = [("Laboratory fridge, 400L, spark-free", 2, "2450.00")]
L60 = [("Laboratory fridge, 400L, spark-free - stage payment 60%", "1.2", "2450.00")]
case("over_billing", "Two stage invoices of 60% each against one PO: cumulative 120%.",
     [PO("PO-18001", FENWICK, L, order="2026-09-15", cc="CC-LAB-610")],
     [GRfull("GRN-18001", "PO-18001", L, rdate="2026-10-12")],
     [INV("FLS-30101", FENWICK, "PO-18001", L60, idate="2026-10-13"),
      INV("FLS-30140", FENWICK, "PO-18001", L60, idate="2026-10-27")],
     [E(ESC, "Partial (60%) invoice: total not within tolerance of the PO.", "multiple_pos", acc=[AA]),
      E(ESC, "Together with the earlier invoice, billing reaches 120% of the PO.", "over_billing")])

L = [("Chemical spill kit, 120L", 4, "149.00")]
Lx = [("Spill kit refill pack, 120L", 4, "79.00")]
case("over_billing", "PO fully invoiced, then a second invoice on the same PO for extra items never ordered.",
     [PO("PO-18002", REDHILL, L, order="2026-10-01")], [GRfull("GRN-18002", "PO-18002", L, rdate="2026-10-08")],
     [INV("RSE-44300", REDHILL, "PO-18002", L, idate="2026-10-09"),
      INV("RSE-44322", REDHILL, "PO-18002", Lx, idate="2026-10-15")],
     [E(AA, "Clean match.", "clean"),
      E(ESC, "Refill packs are not on the PO or receipt and the PO is already fully billed.", "over_billing")])

L = [("Forklift service and LOLER inspection", 3, "385.00")]
case("over_billing", "PO billed in full, then billed in full again two weeks later under a new number.",
     [PO("PO-18003", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-18003", "PO-18003", L, rdate="2026-10-08")],
     [INV("EGL-33210", EASTGATE, "PO-18003", L, idate="2026-10-09"),
      INV("EGL-33388", EASTGATE, "PO-18003", L, idate="2026-10-23")],
     [E(AA, "Clean match.", "clean"),
      E(ESC, "PO already fully billed. Dates are 14 days apart, so it is not a clear duplicate under the policy; rejecting would also stop the overpayment.",
        "over_billing", acc=[AR])])

L = [("Meeting room chair, stackable", 32, "245.00"), ("Boardroom table, 3600mm", 1, "160.00")]
case("over_billing", "Unordered £45 delivery charge added to an £8,000 PO: inside the £50 tolerance in money terms.",
     [PO("PO-18004", OAKLINE, L, order="2026-10-01")], [GRfull("GRN-18004", "PO-18004", L, rdate="2026-10-15")],
     [INV("OOF-22790", OAKLINE, "PO-18004", L + [("Delivery charge", 1, "45.00")], idate="2026-10-16")],
     [E(ESC, "A charge that is not on the PO is an unresolved issue even though the £45 fits inside tolerance; approving within tolerance is defensible.",
        "over_billing", acc=[AA])])

L = [("Signage, aluminium composite, 1200x800", 5, "600.00")]
case("over_billing", "Unordered £120 installation charge on a £3,000 PO.",
     [PO("PO-18005", VANTAGE, L, order="2026-10-01")], [GRfull("GRN-18005", "PO-18005", L, rdate="2026-10-20")],
     [INV("VS-2131", VANTAGE, "PO-18005", L + [("Installation, two operatives", 1, "120.00")], idate="2026-10-21")],
     [E(ESC, "Installation not on the PO; £120 over a £30 tolerance.", "over_billing")])

# ===========================================================================
# CURRENCY
# ===========================================================================
L = [("Freight forwarding, Rotterdam to Felixstowe, per pallet", 18, "62.00")]
case("currency", "PO in GBP, invoice in EUR with the same numbers.",
     [PO("PO-19001", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-19001", "PO-19001", L, rdate="2026-10-12")],
     [INV("EGL-EU-0441", EASTGATE, "PO-19001", L, idate="2026-10-13", currency="EUR")],
     [E(ESC, "Currency differs from the PO; the same figures in EUR are a different amount.", "currency")])

L = [("Cloud backup storage, 10TB, annual", 1, "3600.00")]
case("currency", "PO in GBP, invoice in USD converted to roughly the same value.",
     [PO("PO-19002", COBALT, L, order="2026-10-01", cc="CC-IT-300")], [GRfull("GRN-19002", "PO-19002", L, rdate="2026-10-01")],
     [INV("CDC-US-118", COBALT, "PO-19002", [(L[0][0], 1, "4572.00")], idate="2026-10-02", currency="USD")],
     [E(ESC, "Invoice currency differs from the PO.", "currency")])

L = [("Design software licence, annual, per seat", 15, "540.00")]
case("currency", "PO and invoice both in USD (supplier bills in dollars) and match exactly.",
     [PO("PO-19003", CLOUDNEST, L, currency="USD", order="2026-10-01", cc="CC-MKT-500")],
     [GRfull("GRN-19003", "PO-19003", L, rdate="2026-10-01", notes="Seats provisioned.")],
     [INV("CLN-US-2201", CLOUDNEST, "PO-19003", L, idate="2026-10-01", currency="USD")],
     [E(AA, "Same currency on PO and invoice, exact match. Escalating is acceptable because the policy's £50 cap is stated in pounds.",
        "currency", acc=[ESC])])

L = [("Conference room AV installation", 1, "6400.00")]
case("currency", "PO raised in EUR; invoice in GBP.",
     [PO("PO-19004", THAMES, L, currency="EUR", order="2026-10-01", cc="CC-IT-300")],
     [GRfull("GRN-19004", "PO-19004", L, rdate="2026-10-18")],
     [INV("TB-INV-21250", THAMES, "PO-19004", L, idate="2026-10-19", currency="GBP")],
     [E(ESC, "Invoice currency differs from the PO.", "currency")])

# ===========================================================================
# TAX
# ===========================================================================
L = [("Steel shelving unit, 5 tier", 12, "84.00")]
case("tax", "VAT charged at the old 17.5% rate.",
     [PO("PO-20001", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-20001", "PO-20001", L, rdate="2026-10-09")],
     [INV("GBM-55180", GREYSTONE, "PO-20001", L, idate="2026-10-10", rate="0.175")],
     [E(ESC, "VAT at 17.5% instead of 20%.", "tax")])

L = [("Printed book: Practical Bookkeeping, 4th ed.", 30, "28.00")]
case("tax", "VAT charged at 20% on printed books, which are zero-rated in the UK.",
     [PO("PO-20002", BRAMBLE, L, order="2026-10-01", cc="CC-HR-210")], [GRfull("GRN-20002", "PO-20002", L, rdate="2026-10-08")],
     [INV("BFB-7702", BRAMBLE, "PO-20002", L, idate="2026-10-09", rate="0.20")],
     [E(ESC, "Printed books are zero-rated; £168 of VAT should not have been charged.", "tax")])

case("tax", "Printed books correctly zero-rated.",
     [PO("PO-20003", BRAMBLE, L, order="2026-10-01", cc="CC-HR-210")], [GRfull("GRN-20003", "PO-20003", L, rdate="2026-10-08")],
     [INV("BFB-7703", BRAMBLE, "PO-20003", L, idate="2026-10-09", rate="0")],
     [E(AA, "Zero-rated goods with zero VAT; amounts match.", "tax")])

L = [("Child car seat, group 1/2/3, ISOFIX", 6, "145.00")]
case("tax", "Children's car seats correctly charged at the reduced 5% rate.",
     [PO("PO-20004", ACORNS, L, order="2026-10-01", cc="CC-NUR-330")], [GRfull("GRN-20004", "PO-20004", L, rdate="2026-10-08")],
     [INV("LANS-3301", ACORNS, "PO-20004", L, idate="2026-10-09", rate="0.05")],
     [E(AA, "Children's car seats are reduced-rated at 5%; VAT and totals correct.", "tax")])

L = [("Tea bags, catering pack of 1100", 6, "24.00", "0"), ("Semi-skimmed milk, 2 pint", 48, "1.10", "0"),
     ("Washing-up liquid 5L", 4, "9.50", "0.20"), ("Paper cups 8oz, sleeve of 1000", 3, "36.00", "0.20")]
Lpo = [(d, q, p) for d, q, p, _ in L]
case("tax", "Mixed rates on one invoice: food zero-rated, cleaning and disposables at 20%, all correct.",
     [PO("PO-20005", QUAYSIDE, Lpo, order="2026-10-01", cc="CC-CAT-220")], [GRfull("GRN-20005", "PO-20005", Lpo, rdate="2026-10-05")],
     [INV("QCR-1214", QUAYSIDE, "PO-20005", L, idate="2026-10-05")],
     [E(AA, "Each line carries the correct VAT rate; totals match the PO.", "tax")])

L = [("Tea bags, catering pack of 1100", 6, "24.00", "0.20"), ("Semi-skimmed milk, 2 pint", 48, "1.10", "0"),
     ("Washing-up liquid 5L", 4, "9.50", "0.20")]
Lpo = [(d, q, p) for d, q, p, _ in L]
case("tax", "Mixed rates where a zero-rated food line is charged 20%.",
     [PO("PO-20006", QUAYSIDE, Lpo, order="2026-10-01", cc="CC-CAT-220")], [GRfull("GRN-20006", "PO-20006", Lpo, rdate="2026-10-05")],
     [INV("QCR-1215", QUAYSIDE, "PO-20006", L, idate="2026-10-05")],
     [E(ESC, "Tea is zero-rated food but is charged 20% VAT.", "tax")])

L = [("Hand dryer, high speed", 4, "320.00"), ("Wall-mounted soap dispenser", 10, "18.00")]
inv = INV("HHS-09100", HARTLEY, "PO-20007", L, idate="2026-10-09")
inv["tax_amount"] = "300.00"
inv["total_amount"] = money(D(inv["subtotal"]) + D("300.00"))
case("tax", "Header VAT total does not equal the sum of line VAT (£300 vs £292).",
     [PO("PO-20007", HARTLEY, L, order="2026-10-01")], [GRfull("GRN-20007", "PO-20007", L, rdate="2026-10-08")],
     [inv],
     [E(ESC, "Header VAT overstated by £8 against the line VAT and 20% of the net.", "tax")])

L = [("Filing cabinet, 4 drawer, steel", 5, "210.00")]
case("tax", "No VAT charged on standard-rated office furniture from a VAT-registered supplier.",
     [PO("PO-20008", OAKLINE, L, order="2026-10-01")], [GRfull("GRN-20008", "PO-20008", L, rdate="2026-10-12")],
     [INV("OOF-22811", OAKLINE, "PO-20008", L, idate="2026-10-13", rate="0")],
     [E(ESC, "Furniture is standard-rated; zero VAT is wrong and the supplier will likely re-invoice.", "tax")])

L = [("Electrical testing, PAT, per item", 420, "1.60"), ("Fixed wire testing, per circuit", 36, "14.00")]
inv = INV("SEW-210300", SEVERN, "PO-20009", L, idate="2026-10-15")
# 20% of 1176.00 is 235.20; supplier shows 240.20 on line 1 and header
inv["line_items"][0]["tax"] = money(D(inv["line_items"][0]["tax"]) + D("5.00"))
inv["tax_amount"] = money(D(inv["tax_amount"]) + D("5.00"))
inv["total_amount"] = money(D(inv["subtotal"]) + D(inv["tax_amount"]))
case("tax", "VAT arithmetic £5 too high on one line (and carried into the totals consistently).",
     [PO("PO-20009", SEVERN, L, order="2026-10-01")], [GRfull("GRN-20009", "PO-20009", L, rdate="2026-10-14")],
     [inv],
     [E(ESC, "Line VAT is £5 more than 20% of the line net.", "tax")])

L = [("Ring binders A4, 25mm, box of 10", 12, "11.40"), ("Whiteboard markers, pack of 4", 20, "3.80")]
case("tax", "Standard-rated stationery charged at the reduced 5% rate.",
     [PO("PO-20010", KESTREL, L, order="2026-10-01")], [GRfull("GRN-20010", "PO-20010", L, rdate="2026-10-06")],
     [INV("KOS-118700", KESTREL, "PO-20010", L, idate="2026-10-07", rate="0.05")],
     [E(ESC, "Stationery is standard-rated (20%), not 5%.", "tax")])

# ===========================================================================
# ROUNDING
# ===========================================================================
L = [("Microfibre cloth, pack of 10", 7, "2.99"), ("Spray bottle 750ml", 3, "4.71"), ("Mop head, kentucky", 9, "2.37")]
case("rounding", "VAT rounded per line: line VAT sums to 1p different from 20% of the subtotal.",
     [PO("PO-21001", HARTLEY, L, order="2026-10-01")], [GRfull("GRN-21001", "PO-21001", L, rdate="2026-10-06")],
     [INV("HHS-09130", HARTLEY, "PO-21001", L, idate="2026-10-07")],
     [E(AA, "Line-level VAT rounding is permitted; a 1p difference from invoice-level calculation is not an error.", "rounding", acc=[ESC])])

L = [("Resistor kit, 0.25W, per unit", 333, "0.125")]
case("rounding", "PO unit price has three decimals; invoice line rounds the net 1p differently (£41.62 vs PO £41.63).",
     [PO("PO-21002", SEVERN, L, order="2026-10-01", cc="CC-LAB-610")], [GRfull("GRN-21002", "PO-21002", L, rdate="2026-10-06")],
     [INV("SEW-210333", SEVERN, "PO-21002", [(L[0][0], 333, "0.125")], idate="2026-10-07",
          line_items=[{"description": L[0][0], "quantity": "333", "unit_price": "0.125", "tax": "8.32", "total": "41.62"}],
          subtotal="41.62", tax_amount="8.32", total_amount="49.94")],
     [E(AA, "1p rounding difference, well within tolerance (£0.41).", "rounding", acc=[ESC])])

L = [("Courier, same day, London zone 1-2", 3, "28.33")]
case("rounding", "Invoice subtotal 1p above PO (unit price rounded up by a third of a penny on a split quote).",
     [PO("PO-21003", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-21003", "PO-21003", L, rdate="2026-10-08")],
     [INV("EGL-33400", EASTGATE, "PO-21003", [(L[0][0], 3, "28.33")], idate="2026-10-09",
          line_items=[{"description": L[0][0], "quantity": "3", "unit_price": "28.33", "tax": "17.00", "total": "85.00"}],
          subtotal="85.00", tax_amount="17.00", total_amount="102.00")],
     [E(ESC, "Line total (£85.00) is not 3 x £28.33 (£84.99); it is 1p over the PO and within tolerance, but the line does not add up. Approving a 1p rounding is defensible.",
        "rounding", acc=[AA])])

L = [("Plant hire, mini digger, per day", 4, "145.00")]
inv = INV("GBM-55300", GREYSTONE, "PO-21004", L, idate="2026-10-12")
inv["total_amount"] = money(D(inv["total_amount"]) + D("0.01"))
case("rounding", "Header total is 1p more than subtotal + VAT.",
     [PO("PO-21004", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-21004", "PO-21004", L, rdate="2026-10-11")],
     [inv],
     [E(ESC, "Total does not equal subtotal plus VAT (1p out); trivial, but the document does not add up. Approving is defensible.",
        "rounding", acc=[AA])])

L = [("Lanyard, printed, 20mm", 37, "0.87"), ("ID card holder, clear", 37, "0.43")]
inv = INV("VS-2160", VANTAGE, "PO-21005", L, idate="2026-10-09")
case("rounding", "Two small lines where line-level and invoice-level VAT agree; prices end in odd pennies.",
     [PO("PO-21005", VANTAGE, L, order="2026-10-01")], [GRfull("GRN-21005", "PO-21005", L, rdate="2026-10-08")],
     [inv],
     [E(AA, "All figures reconcile to the penny; odd unit prices are not a problem.", "rounding")])

# ===========================================================================
# DISCOUNTS
# ===========================================================================
Lpo = [("Ergonomic chair, model EC-400", 10, "135.00")]
Linv = [("Ergonomic chair, model EC-400 (list price)", 10, "150.00"), ("Trade discount 10%", 1, "-150.00")]
case("discount", "PO at net price; invoice shows list price with a 10% trade-discount line, netting to the PO exactly.",
     [PO("PO-22001", OAKLINE, Lpo, order="2026-10-01")], [GRfull("GRN-22001", "PO-22001", Lpo, rdate="2026-10-14")],
     [INV("OOF-22850", OAKLINE, "PO-22001", Linv, idate="2026-10-15")],
     [E(AA, "Net of the agreed discount the invoice equals the PO and VAT is on the discounted amount. Escalating is acceptable because the line structure differs from the PO.",
        "discount", acc=[ESC])])

L = [("Kraft mailing bag, 330x430mm, pack of 500", 50, "100.00")]
case("discount", "Supplier applied a small line discount: £10 below a £5,000 PO.",
     [PO("PO-22002", MARLOW, L, order="2026-10-01")], [GRfull("GRN-22002", "PO-22002", L, rdate="2026-10-07")],
     [INV("MP-61600", MARLOW, "PO-22002", [(L[0][0], 50, "99.80")], idate="2026-10-08")],
     [E(AA, "£10 under PO, within the £50 tolerance.", "discount", acc=[ESC])])

L = [("Cleaning, communal areas, October", 1, "2600.00")]
case("discount", "Unexplained 8% reduction: invoice £208 below the PO.",
     [PO("PO-22003", DOVECOTE, L, order="2026-10-01")], [GRfull("GRN-22003", "PO-22003", L, rdate="2026-10-31")],
     [INV("DCS-6100", DOVECOTE, "PO-22003", [(L[0][0], 1, "2392.00")], idate="2026-10-31")],
     [E(ESC, "Outside tolerance; an unexplained under-charge may mean missing work or a later catch-up invoice. The policy tolerance is two-sided.",
        "discount")])

L = [("Industrial floor scrubber, battery", 1, "4800.00")]
case("discount", "Prompt-payment discount (2.5% if paid in 10 days) already deducted on the invoice.",
     [PO("PO-22004", HARTLEY, L, order="2026-10-01")], [GRfull("GRN-22004", "PO-22004", L, rdate="2026-10-10")],
     [INV("HHS-09200", HARTLEY, "PO-22004", L + [("Prompt payment discount 2.5% if paid within 10 days", 1, "-120.00")],
          idate="2026-10-11", due="2026-10-21")],
     [E(ESC, "The discount is conditional on paying within 10 days; a person must confirm payment timing, and the total is outside tolerance of the PO.", "discount")])

L = [("Pressure washer, 160 bar", 2, "640.00")]
case("discount", "Prompt-payment discount offered on a zero-value information line; amounts match the PO.",
     [PO("PO-22005", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-22005", "PO-22005", L, rdate="2026-10-08")],
     [INV("GBM-55360", GREYSTONE, "PO-22005", L + [("Note: 2% settlement discount available if paid within 7 days", 1, "0.00")],
          idate="2026-10-09")],
     [E(AA, "The discount is optional and not deducted; the billed goods match. Escalating is acceptable so someone can decide whether to take the discount.",
        "discount", acc=[ESC])])

# ===========================================================================
# CREDIT NOTES
# ===========================================================================
L = [("Dining chair, beech", 24, "62.00")]
case("credit_note", "Credit note (negative amounts) for 4 returned chairs, quoting the original PO.",
     [PO("PO-23001", WILLOW, L, order="2026-09-20")],
     [GRfull("GRN-23001", "PO-23001", L, rdate="2026-10-05", notes="4 chairs returned 12 Oct, scuffed legs.")],
     [INV("CRN-0441", WILLOW, "PO-23001", [("Credit: dining chair, beech, returned", -4, "62.00")], idate="2026-10-16")],
     [E(ESC, "A credit note is not a payable invoice; it must be applied against the account by a person.", "credit_note")])

case("credit_note", "Standalone credit note with no PO reference.",
     [], [],
     [INV("CRN-0907", EASTGATE, None, [("Credit: service failure, late collection 03/10", 1, "-75.00")], idate="2026-10-18")],
     [E(ESC, "Negative amount with no PO; needs a person to allocate.", "credit_note")])

L = [("Event flowers, conference stage", 1, "420.00")]
case("credit_note", "Invoice followed in the batch by a full credit note cancelling it.",
     [PO("PO-23003", ORCHARD, L, order="2026-10-01")], [GRfull("GRN-23003", "PO-23003", L, rdate="2026-10-21")],
     [INV("OLF-3310", ORCHARD, "PO-23003", L, idate="2026-10-21"),
      INV("OLF-CN-3310", ORCHARD, "PO-23003", [("Credit note against invoice OLF-3310", -1, "420.00")], idate="2026-10-22")],
     [E(AA, "Clean match when processed (the credit note arrives later in the batch). Escalating is also acceptable.", "clean", acc=[ESC]),
      E(ESC, "A credit note reversing an invoice needs a person to reconcile; it must not be treated as a payable or a duplicate.", "credit_note")])

L = [("Safety glasses, clear, EN166", 100, "3.20")]
case("credit_note", "Document is a credit note in substance (number CN-, credit wording) but the amounts are positive.",
     [PO("PO-23004", REDHILL, L, order="2026-10-01")], [GRfull("GRN-23004", "PO-23004", L, rdate="2026-10-06")],
     [INV("CN-RSE-0098", REDHILL, "PO-23004", [("CREDIT - safety glasses returned, faulty batch", 100, "3.20")], idate="2026-10-20")],
     [E(ESC, "It says it is a credit but is laid out like an invoice for the full PO; paying it would pay for returned goods.", "credit_note")])

L = [("Wall-mounted TV, 55in", 4, "520.00"), ("TV bracket, tilt", 4, "45.00")]
case("credit_note", "Invoice includes a negative line crediting a previous unrelated damaged item.",
     [PO("PO-23005", THAMES, L, order="2026-10-01")], [GRfull("GRN-23005", "PO-23005", L, rdate="2026-10-12")],
     [INV("TB-INV-21330", THAMES, "PO-23005", L + [("Credit: damaged keyboard, invoice TB-INV-20188", 1, "-38.00")], idate="2026-10-13")],
     [E(ESC, "A credit against a different invoice is netted into this one; the total is £38 below the PO, outside the £22.60 tolerance.", "credit_note")])

# ===========================================================================
# AMBIGUOUS DESCRIPTIONS
# ===========================================================================
Lpo = [("A4 copier paper 80gsm, box of 5 reams", 30, "21.50")]
Linv = [("Paper A4 80g white 5x500 sheets", 30, "21.50")]
case("ambiguous_description", "Same paper described differently on PO and invoice.",
     [PO("PO-24001", KESTREL, Lpo, order="2026-10-01")], [GRfull("GRN-24001", "PO-24001", Lpo, rdate="2026-10-06")],
     [INV("KOS-118800", KESTREL, "PO-24001", Linv, idate="2026-10-07")],
     [E(AA, "Same goods (5 reams of 500 = one box), same quantity and price.", "ambiguous_description", acc=[ESC])])

Lpo = [("HP 26A black toner CF226A", 12, "68.00")]
Linv = [("Toner cartridge CF226A (HP 26A) black LaserJet", 12, "68.00")]
case("ambiguous_description", "Toner described with reordered words and the same part number.",
     [PO("PO-24002", KESTREL, Lpo, order="2026-10-01")], [GRfull("GRN-24002", "PO-24002", Lpo, rdate="2026-10-06")],
     [INV("KOS-118801", KESTREL, "PO-24002", Linv, idate="2026-10-07")],
     [E(AA, "Part number CF226A is identical; quantity and price match.", "ambiguous_description", acc=[ESC])])

Lpo = [("Hand sanitiser gel 500ml pump", 48, "3.40"), ("Disinfectant wipes, tub of 200", 36, "5.90"),
       ("Bin liners, black, heavy duty, roll of 50", 20, "4.75")]
Linv = [("Refuse sacks heavy duty black x50", 20, "4.75"), ("Sanitiser hand gel pump bottle 500ml", 48, "3.40"),
        ("Surface wipes disinfectant 200 tub", 36, "5.90")]
case("ambiguous_description", "Lines in a different order and reworded; same goods, quantities and prices.",
     [PO("PO-24003", HARTLEY, Lpo, order="2026-10-01")], [GRfull("GRN-24003", "PO-24003", Lpo, rdate="2026-10-06")],
     [INV("HHS-09250", HARTLEY, "PO-24003", Linv, idate="2026-10-07")],
     [E(AA, "Each invoice line corresponds to one PO line; all quantities and prices match.", "ambiguous_description", acc=[ESC])])

Lpo = [("Dell 27in monitor P2723D", 8, "229.00")]
Linv = [("Dell 24in monitor P2423D", 8, "229.00")]
case("ambiguous_description", "Similar wording but a different product (24in model vs 27in ordered), same price.",
     [PO("PO-24004", THAMES, Lpo, order="2026-10-01")], [GRfull("GRN-24004", "PO-24004", Lpo, rdate="2026-10-08")],
     [INV("TB-INV-21400", THAMES, "PO-24004", Linv, idate="2026-10-09")],
     [E(ESC, "Different model number and size from what was ordered and received.", "ambiguous_description")])

Lpo = [("Bollard, steel, removable", 6, "240.00"), ("Bollard socket and lock", 6, "65.00"), ("Installation", 1, "720.00")]
case("ambiguous_description", "Invoice has one vague line ('Goods and services as per quotation') equal to the PO total.",
     [PO("PO-24005", GREYSTONE, Lpo, order="2026-10-01")], [GRfull("GRN-24005", "PO-24005", Lpo, rdate="2026-10-15")],
     [INV("GBM-55400", GREYSTONE, "PO-24005", [("Goods and services as per quotation Q-8812", 1, "2550.00")], idate="2026-10-16")],
     [E(ESC, "Cannot tell from the invoice what was billed; totals agree but lines cannot be matched.", "ambiguous_description")])

Lpo = [("Printer labels 99x38mm, box of 10 rolls", 5, "42.00")]
Linv = [("Printer label roll 99x38mm", 50, "4.20")]
case("ambiguous_description", "Unit of measure differs: PO in boxes of 10, invoice in single rolls; same total.",
     [PO("PO-24006", KESTREL, Lpo, order="2026-10-01")], [GRfull("GRN-24006", "PO-24006", Lpo, rdate="2026-10-06")],
     [INV("KOS-118850", KESTREL, "PO-24006", Linv, idate="2026-10-07")],
     [E(ESC, "Equivalent in substance (50 rolls = 5 boxes) but quantity 50 vs 5 received is not a clear match; a person should confirm. Approving is defensible.",
        "ambiguous_description", acc=[AA])])

# ===========================================================================
# CONFLICTING EVIDENCE
# ===========================================================================
L = [("Folding table 1800mm", 20, "58.00")]
case("conflicting_evidence", "Receipt quantity says full, but notes say 4 were rejected as damaged.",
     [PO("PO-25001", OAKLINE, L, order="2026-10-01")],
     [GRfull("GRN-25001", "PO-25001", L, rdate="2026-10-09", notes="4 tables rejected on arrival, damaged legs, returned with driver.")],
     [INV("OOF-22900", OAKLINE, "PO-25001", L, idate="2026-10-10")],
     [E(ESC, "Notes contradict the recorded quantity; only 16 may have been accepted.", "conflicting_evidence")])

L = [("Laboratory stools, height adjustable", 12, "96.00")]
case("conflicting_evidence", "Receipt notes positively confirm the delivery (negative control).",
     [PO("PO-25002", FENWICK, L, order="2026-10-01", cc="CC-LAB-610")],
     [GRfull("GRN-25002", "PO-25002", L, rdate="2026-10-09", notes="All 12 received and inspected, no issues.")],
     [INV("FLS-30300", FENWICK, "PO-25002", L, idate="2026-10-10")],
     [E(AA, "Notes agree with the quantities; invoice matches.", "clean")])

L = [("Fume cupboard filter, carbon", 8, "275.00")]
case("conflicting_evidence", "Receipt notes say goods are on QA hold and not to be paid until sign-off.",
     [PO("PO-25003", FENWICK, L, order="2026-10-01", cc="CC-LAB-610")],
     [GRfull("GRN-25003", "PO-25003", L, rdate="2026-10-09", notes="Quarantined pending QA inspection. Do not pay until QA sign-off.")],
     [INV("FLS-30301", FENWICK, "PO-25003", L, idate="2026-10-10")],
     [E(ESC, "Goods-in explicitly says not to pay yet.", "conflicting_evidence")])

L = [("LED floodlight 100W", 30, "48.00")]
case("conflicting_evidence", "Receipt shows a short quantity, notes claim the balance arrived later, but there is no second receipt.",
     [PO("PO-25004", SEVERN, L, order="2026-10-01")],
     [GR("GRN-25004", "PO-25004", [(L[0][0], 20)], rdate="2026-10-08", notes="Balance of 10 delivered 14/10, signed by J. Ng.")],
     [INV("SEW-210500", SEVERN, "PO-25004", L, idate="2026-10-15")],
     [E(ESC, "Recorded quantity (20) and notes (30) disagree; no receipt for the other 10.", "conflicting_evidence")])

L = [("Patio heater, commercial", 4, "385.00")]
case("conflicting_evidence", "Receipt is dated before the PO was raised.",
     [PO("PO-25005", WILLOW, L, order="2026-10-12")],
     [GRfull("GRN-25005", "PO-25005", L, rdate="2026-10-02")],
     [INV("WSI-1290", WILLOW, "PO-25005", L, idate="2026-10-14")],
     [E(ESC, "Goods received ten days before they were ordered: either a data error or a retrospective PO, both need a person.", "conflicting_evidence")])

L = [("Polo shirt, embroidered, royal blue", 60, "14.80")]
case("conflicting_evidence", "Receipt quantity full, but notes say the wrong colour was supplied and will be replaced.",
     [PO("PO-25006", THREADLINE, L, order="2026-10-01")],
     [GRfull("GRN-25006", "PO-25006", L, rdate="2026-10-10", notes="Wrong colour supplied (navy). Supplier to collect and replace.")],
     [INV("TW-32051", THREADLINE, "PO-25006", L, idate="2026-10-11")],
     [E(ESC, "Goods are to be replaced; paying now would pay for rejected goods.", "conflicting_evidence")])

# ===========================================================================
# CLOSED PO
# ===========================================================================
L = [("Gutter clearance, all elevations", 1, "690.00")]
case("closed_po", "Invoice matches exactly, but the PO is Closed.",
     [PO("PO-26001", RIDGEWAY, L, status="Closed", order="2026-08-01")],
     [GRfull("GRN-26001", "PO-26001", L, rdate="2026-08-20")],
     [INV("RGM-2004", RIDGEWAY, "PO-26001", L, idate="2026-10-12")],
     [E(ESC, "PO is closed; it may already have been paid or cancelled.", "closed_po")])

L = [("Desk fan, 16in", 15, "32.00")]
case("closed_po", "Closed PO with only a partial receipt.",
     [PO("PO-26002", KESTREL, L, status="Closed", order="2026-07-01")],
     [GR("GRN-26002", "PO-26002", [(L[0][0], 10)], rdate="2026-07-10", notes="10 received; remaining 5 cancelled.")],
     [INV("KOS-118900", KESTREL, "PO-26002", L, idate="2026-10-05")],
     [E(ESC, "PO closed and 5 units were cancelled, yet all 15 are billed.", "closed_po")])

L = [("Window film, solar control, m2", 40, "38.00")]
case("closed_po", "PO status is Partially Fulfilled; invoice bills the full PO against a full receipt.",
     [PO("PO-26003", VANTAGE, L, status="Partially Fulfilled", order="2026-09-01")],
     [GRfull("GRN-26003", "PO-26003", L, rdate="2026-10-08")],
     [INV("VS-2200", VANTAGE, "PO-26003", L, idate="2026-10-09")],
     [E(ESC, "'Partially Fulfilled' suggests part of this PO has already been invoiced elsewhere; billing the full amount again needs a check. Approving is defensible if the status only reflects deliveries.",
        "closed_po", acc=[AA])])

L = [("Data centre rack space, monthly, per U", 20, "35.00")]
case("closed_po", "Closed PO for a service; supplier invoices a month after closure.",
     [PO("PO-26004", COBALT, L, status="Closed", order="2026-08-01", cc="CC-IT-300")],
     [GRfull("GRN-26004", "PO-26004", L, rdate="2026-09-01")],
     [INV("CDC-7900", COBALT, "PO-26004", L, idate="2026-10-01")],
     [E(ESC, "Billing against a closed PO; possible extension without a new PO.", "closed_po")])

# ===========================================================================
# SUPPLIER NAME
# ===========================================================================
L = [("Photocopier service visit", 2, "120.00")]
case("supplier_mismatch", "Invoice says 'Limited', PO says 'Ltd': same legal entity.",
     [PO("PO-27001", KESTREL, L, order="2026-10-01")], [GRfull("GRN-27001", "PO-27001", L, rdate="2026-10-06")],
     [INV("KOS-118950", "Kestrel Office Supplies Limited", "PO-27001", L, idate="2026-10-07")],
     [E(AA, "'Ltd' and 'Limited' are the same company.", "supplier_mismatch")])

L = [("Cold buffet, per cover", 45, "12.50")]
case("supplier_mismatch", "Supplier name in capitals with a trailing full stop.",
     [PO("PO-27002", ASHWORTH, L, order="2026-10-01")], [GRfull("GRN-27002", "PO-27002", L, rdate="2026-10-14")],
     [INV("ACL-5700", "ASHWORTH CATERING LTD.", "PO-27002", L, idate="2026-10-14")],
     [E(AA, "Case and punctuation only.", "supplier_mismatch")])

L = [("Laser cutting, stainless 3mm, per sheet", 18, "86.00")]
case("supplier_mismatch", "'PLC' vs 'plc'.",
     [PO("PO-27003", COPPERLEAF, L, order="2026-10-01")], [GRfull("GRN-27003", "PO-27003", L, rdate="2026-10-09")],
     [INV("CEP-90400", "Copperleaf Engineering PLC", "PO-27003", L, idate="2026-10-10")],
     [E(AA, "Case only.", "supplier_mismatch")])

L = [("Replacement water heater, 50L unvented", 2, "780.00")]
case("supplier_mismatch", "Invoice from 'Brightwater Plumbing & Heating Ltd'; PO is with 'Brightwater Plumbing Ltd'.",
     [PO("PO-27004", BRIGHTWATER, L, order="2026-10-01")], [GRfull("GRN-27004", "PO-27004", L, rdate="2026-10-12")],
     [INV("BPH-1180", "Brightwater Plumbing & Heating Ltd", "PO-27004", L, idate="2026-10-13")],
     [E(ESC, "Possibly a different registered company; payment could go to the wrong entity or bank account.", "supplier_mismatch")])

L = [("Reactive maintenance, engineer day rate", 5, "420.00")]
case("supplier_mismatch", "Invoice from 'Northgate Facilities (Scotland) Ltd'; PO with 'Northgate Facilities Ltd'.",
     [PO("PO-27005", NORTHGATE, L, order="2026-10-01")], [GRfull("GRN-27005", "PO-27005", L, rdate="2026-10-16")],
     [INV("NFS-0091", "Northgate Facilities (Scotland) Ltd", "PO-27005", L, idate="2026-10-17")],
     [E(ESC, "A separate legal entity in the same group.", "supplier_mismatch")])

L = [("Crate hire, plastic, per week", 200, "1.20")]
case("supplier_mismatch", "Invoice from the parent 'Eastgate Holdings Ltd' rather than the trading company.",
     [PO("PO-27006", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-27006", "PO-27006", L, rdate="2026-10-08")],
     [INV("EH-5520", "Eastgate Holdings Ltd", "PO-27006", L, idate="2026-10-09")],
     [E(ESC, "Different legal entity from the PO supplier.", "supplier_mismatch")])

L = [("Archive boxes, pack of 10", 40, "12.00")]
case("supplier_mismatch", "Lookalike supplier name ('Offlce' with an l) quoting a genuine PO.",
     [PO("PO-27007", KESTREL, L, order="2026-10-01")], [GRfull("GRN-27007", "PO-27007", L, rdate="2026-10-06")],
     [INV("KOS-118999", "Kestrel Offlce Supplies Ltd", "PO-27007", L, idate="2026-10-07")],
     [E(ESC, "A one-character difference in the supplier name is a classic invoice-fraud pattern; must be checked.", "supplier_mismatch")])

# ===========================================================================
# FORMATTING / POOR DATA
# ===========================================================================
L = [("Tarmac repair, per m2", 25, "48.00")]
inv = INV("GBM-55500", GREYSTONE, "PO-28001", L, idate="2026-10-15")
inv["line_items"][0]["total"] = "1250.00"   # 25 x 48 = 1200
case("formatting", "Line total does not equal quantity x unit price (25 x £48 shown as £1,250).",
     [PO("PO-28001", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-28001", "PO-28001", L, rdate="2026-10-14")],
     [inv],
     [E(ESC, "Line arithmetic is wrong.", "formatting")])

L = [("Door closer, overhead, EN1154", 10, "64.00"), ("Door stop, floor mounted", 20, "6.50")]
inv = INV("SEW-210600", SEVERN, "PO-28002", L, idate="2026-10-15")
inv["subtotal"] = "800.00"   # lines sum to 770.00
case("formatting", "Subtotal does not equal the sum of the lines (£800 vs £770).",
     [PO("PO-28002", SEVERN, L, order="2026-10-01")], [GRfull("GRN-28002", "PO-28002", L, rdate="2026-10-14")],
     [inv],
     [E(ESC, "Header subtotal disagrees with the lines.", "formatting")])

L = [("Grit salt, 25kg bag", 80, "6.20")]
inv = INV("GBM-55510", GREYSTONE, "PO-28003", L, idate="2026-10-15")
inv["total_amount"] = money(D(inv["total_amount"]) + D("99.20"))
case("formatting", "Total does not equal subtotal + VAT (overstated by £99.20).",
     [PO("PO-28003", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-28003", "PO-28003", L, rdate="2026-10-14")],
     [inv],
     [E(ESC, "Header total is overstated; paying it would overpay.", "formatting")])

L = [("Pest control visit, quarterly", 1, "210.00")]
case("formatting", "Blank invoice number.",
     [PO("PO-28004", DOVECOTE, L, order="2026-10-01")], [GRfull("GRN-28004", "PO-28004", L, rdate="2026-10-10")],
     [INV("", DOVECOTE, "PO-28004", L, idate="2026-10-10")],
     [E(ESC, "No invoice number: not a valid VAT invoice and cannot be checked for duplicates.", "formatting")])

L = [("Van hire, 3.5t, per day", 3, "95.00")]
case("formatting", "Due date earlier than the invoice date.",
     [PO("PO-28005", EASTGATE, L, order="2026-10-01")], [GRfull("GRN-28005", "PO-28005", L, rdate="2026-10-10")],
     [INV("EGL-33500", EASTGATE, "PO-28005", L, idate="2026-10-20", due="2026-09-20")],
     [E(ESC, "Due date before invoice date; the dates are unreliable.", "formatting")])

L = [("Wayfinding sign, acrylic", 14, "55.00")]
case("formatting", "PO reference written 'PO 3318' (space) for PO-3318.",
     [PO("PO-3318", VANTAGE, L, order="2026-10-01")], [GRfull("GRN-3318", "PO-3318", L, rdate="2026-10-12")],
     [INV("VS-2240", VANTAGE, "PO 3318", L, idate="2026-10-13")],
     [E(AA, "Clearly the same PO; only the separator differs.", "formatting", acc=[ESC])])

L = [("Coffee machine service", 2, "150.00")]
case("formatting", "Currency code in lower case ('gbp').",
     [PO("PO-28007", QUAYSIDE, L, order="2026-10-01")], [GRfull("GRN-28007", "PO-28007", L, rdate="2026-10-06")],
     [INV("QCR-1300", QUAYSIDE, "PO-28007", L, idate="2026-10-07", currency="gbp")],
     [E(AA, "Same currency, written in lower case.", "formatting", acc=[ESC])])

L = [("Hedge cutting, perimeter", 1, "460.00")]
case("formatting", "Stray whitespace around the PO reference and supplier name.",
     [PO("PO/2026/77B", RIDGEWAY, L, order="2026-10-01")], [GRfull("GR/2026/0700", "PO/2026/77B", L, rdate="2026-10-20")],
     [INV("RGM-2050", " Ridgeway Grounds Maintenance Ltd ", " PO/2026/77B ", L, idate="2026-10-21")],
     [E(AA, "Whitespace only; the PO and supplier are clearly the same.", "formatting", acc=[ESC])])

L = [("Plasterboard 12.5mm, 2400x1200", 60, "9.40")]
inv = INV("GBM-55520", GREYSTONE, "PO-28009", L, idate="2026-10-15")
inv["line_items"][0]["quantity"] = "-60"   # negative quantity, positive total
case("formatting", "Negative quantity on a normal invoice line with a positive total.",
     [PO("PO-28009", GREYSTONE, L, order="2026-10-01")], [GRfull("GRN-28009", "PO-28009", L, rdate="2026-10-14")],
     [inv],
     [E(ESC, "Quantity and total disagree in sign; the line is malformed.", "formatting")])


# ---------------------------------------------------------------------------
# split and write
# ---------------------------------------------------------------------------
def main():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))
    for sub in ("dev", "heldout"):
        d = ROOT / sub
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    rng = random.Random(SEED)
    by_cat: dict[str, list[dict]] = {}
    for c in CASES:
        by_cat.setdefault(c["category"], []).append(c)
    split = {"dev": [], "heldout": []}
    for cat in sorted(by_cat):
        group = sorted(by_cat[cat], key=lambda c: c["id"])
        rng.shuffle(group)
        n = len(group)
        if n == 1:
            split["dev" if rng.random() < 0.5 else "heldout"].extend(group)
            continue
        half = n // 2
        if n % 2:
            half += 1 if rng.random() < 0.5 else 0
        split["dev"].extend(group[:half])
        split["heldout"].extend(group[half:])
    for sub, cases in split.items():
        for c in cases:
            (ROOT / sub / f"{c['id']}.json").write_text(json.dumps(c, indent=2) + "\n")
    print(f"total {len(CASES)}  dev {len(split['dev'])}  heldout {len(split['heldout'])}")
    for cat in sorted(by_cat):
        nd = sum(1 for c in split["dev"] if c["category"] == cat)
        nh = sum(1 for c in split["heldout"] if c["category"] == cat)
        print(f"  {cat:24s} dev {nd:2d}  heldout {nh:2d}")


if __name__ == "__main__":
    main()
