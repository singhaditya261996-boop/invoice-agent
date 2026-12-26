"""Deterministic synthetic data for the billback auditor. Fictional listings, owners and vendors.

    python -m scenarios.str_billback.generate            # prints a summary
    python -m scenarios.str_billback.generate --out x.json

Seeded problems, two of each: a completed task with no expense (missed billback), an expense above the rate card
or agreed quote, a vendor invoice that disagrees with the expense, an expense on a different listing from its task,
a duplicate expense for one task, an owner markup that differs from the management agreement, and an expense for a
task that is not completed. Two more records cannot be fully checked: no invoice attached, and work with no rate
or quote. Everything else is clean.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from decimal import Decimal as D

from scenarios.str_billback.models import (
    Attachment, Dataset, Expense, Listing, ManagementAgreement, Owner, OwnerCharge, RateCardEntry, Task, Vendor,
    VendorInvoice, VendorInvoiceLine,
)

LISTINGS = [("L-SEA", "12 Seaview Terrace", 3, "O-1"), ("L-LOFT", "Harbour Loft 4", 2, "O-1"),
            ("L-MILL", "The Old Mill", 4, "O-2"), ("L-QUAY", "7 Quay Street", 1, "O-2"),
            ("L-BARN", "Corner Barn", 3, "O-3"), ("L-DUNE", "Dune Cottage", 2, "O-3")]
OWNERS = [("O-1", "R. Whitfield"), ("O-2", "S. Harris"), ("O-3", "Kestrel Holdings Ltd")]
MARKUP = {"O-1": D("0.10"), "O-2": D("0.10"), "O-3": D("0.05")}
VENDORS = [("V-BW", "Brightwater Cleaning Co Ltd"), ("V-HPM", "Harbour Property Maintenance Ltd"),
           ("V-JOK", "J. Okafor Cleaning Services")]
CLEAN_RATES = {"V-BW": {1: D(55), 2: D(70), 3: D(85), 4: D(110)}, "V-JOK": {1: D(50), 2: D(65)}}
DEEP_RATES = {2: D(180), 3: D(220), 4: D(260)}


def build() -> Dataset:
    listings = {l[0]: Listing(_id=l[0], nickname=l[1], bedrooms=l[2], ownerId=l[3]) for l in LISTINGS}
    rate_card = [RateCardEntry(vendorId=v, taskType="turnover_clean", bedrooms=b, rate=r)
                 for v, rates in CLEAN_RATES.items() for b, r in rates.items()]
    rate_card += [RateCardEntry(vendorId="V-BW", taskType="deep_clean", bedrooms=b, rate=r) for b, r in DEEP_RATES.items()]

    tasks: list[Task] = []
    expenses: list[Expense] = []
    lines: dict[str, list[VendorInvoiceLine]] = {"V-BW": [], "V-HPM": [], "V-JOK": []}
    seeded: dict[str, str] = {}
    n = 0

    def vendor_for(lid: str) -> str:
        return "V-JOK" if lid in ("L-QUAY", "L-DUNE") else "V-BW"

    def add_task(tid, lid, ttype, title, day, vendor, status="completed", quote=None):
        tasks.append(Task(_id=tid, listingId=lid, reservationId=f"R-{tid[2:]}", taskType=ttype, title=title,
                          status=status, completedAt=date(2026, 12, day) if status == "completed" else None,
                          assigneeVendorId=vendor, quoteAmount=quote))

    def add_expense(tid, lid, vendor, amount, day, invoice_amount=None, attach=True, category="Cleaning"):
        nonlocal n
        n += 1
        eid = f"E-{n:03d}"
        inv_no = f"{vendor[2:]}-2612"
        expenses.append(Expense(_id=eid, vendorId=vendor, listingId=lid, ownerId=listings[lid].ownerId, taskId=tid,
                                reservationId=f"R-{tid[2:]}" if tid else None, category=category, amount=D(amount),
                                createdAt=date(2026, 12, day),
                                attachments=[Attachment(fileName=f"{inv_no}.pdf", invoiceNumber=inv_no)] if attach else []))
        if attach:
            lines[vendor].append(VendorInvoiceLine(taskId=tid, description=f"{tid}", amount=D(invoice_amount or amount)))
        return eid

    # Three turnover cleans per listing in December.
    for lid, name, beds, _ in LISTINGS:
        v = vendor_for(lid)
        for k, day in enumerate((4, 12, 20), start=1):
            tid = f"T-{lid[2:]}-{k}"
            add_task(tid, lid, "turnover_clean", f"Turnover clean, {beds} bed", day, v)

    rate = lambda lid: CLEAN_RATES[vendor_for(lid)][listings[lid].bedrooms]  # noqa: E731

    for t in list(tasks):
        lid, tid = t.listingId, t.id
        day = t.completedAt.day
        if tid in ("T-SEA-3", "T-BARN-2"):
            seeded[tid] = "missed_billback"
            continue
        if tid == "T-LOFT-2":
            seeded[add_expense(tid, lid, "V-BW", 95, day + 1)] = "above_rate"
            continue
        if tid == "T-QUAY-1":
            seeded[add_expense(tid, lid, "V-JOK", rate(lid), day + 1, invoice_amount=65)] = "invoice_mismatch"
            continue
        if tid == "T-DUNE-2":
            seeded[add_expense(tid, lid, "V-JOK", rate(lid), day + 1, invoice_amount=56)] = "invoice_mismatch"
            continue
        if tid == "T-SEA-1":  # booked to the owner's other listing
            seeded[add_expense(tid, "L-LOFT", "V-BW", rate(lid), day + 1)] = "wrong_listing"
            continue
        if tid == "T-MILL-2":
            seeded[add_expense(tid, "L-QUAY", "V-BW", rate(lid), day + 1)] = "wrong_listing"
            continue
        if tid == "T-LOFT-3":  # no invoice attached, so the invoice check cannot run
            seeded[add_expense(tid, lid, "V-BW", rate(lid), day + 1, attach=False)] = "unverifiable"
            continue
        eid = add_expense(tid, lid, vendor_for(lid), rate(lid), day + 1)
        if tid in ("T-BARN-1", "T-QUAY-2"):  # entered twice
            seeded[add_expense(tid, lid, vendor_for(lid), rate(lid), day + 2)] = "duplicate_expense"
        if tid == "T-DUNE-3":
            t.status, t.completedAt = "pending", None  # expense raised before the work was done
            seeded[eid] = "task_not_completed"

    # Maintenance and a deep clean.
    add_task("T-MILL-M1", "L-MILL", "maintenance", "Boiler repair", 9, "V-HPM", quote=D(950))
    seeded[add_expense("T-MILL-M1", "L-MILL", "V-HPM", 1200, 11, category="Maintenance")] = "above_rate"  # £1,200 vs £950
    add_task("T-SEA-M1", "L-SEA", "maintenance", "Replace kitchen tap cartridge", 15, "V-HPM", status="cancelled")
    seeded[add_expense("T-SEA-M1", "L-SEA", "V-HPM", 95, 16, category="Maintenance")] = "task_not_completed"
    add_task("T-BARN-M1", "L-BARN", "maintenance", "Emergency call-out, blocked drain", 17, "V-HPM")
    seeded[add_expense("T-BARN-M1", "L-BARN", "V-HPM", 180, 18, category="Maintenance")] = "unverifiable"
    add_task("T-MILL-D1", "L-MILL", "deep_clean", "Deep clean, 4 bed", 22, "V-BW")
    add_expense("T-MILL-D1", "L-MILL", "V-BW", 260, 23)

    invoices = [VendorInvoice(invoiceNumber=f"{v[2:]}-2612", vendorId=v, issuedAt=date(2026, 12, 28), lines=ls)
                for v, ls in lines.items() if ls]

    charges = []
    for e in expenses:
        markup, cid = MARKUP[e.ownerId], f"C-{e.id[2:]}"
        if e.id in ("E-006", "E-015"):  # charged at a different markup from the agreement
            markup = D("0.20") if e.ownerId != "O-3" else D("0.15")
            seeded[cid] = "markup_mismatch"
        charges.append(OwnerCharge(_id=cid, expenseId=e.id, ownerId=e.ownerId, listingId=e.listingId,
                                   base=e.amount, markupPct=markup, amount=(e.amount * (1 + markup)).quantize(D("0.01"))))

    return Dataset(
        listings=list(listings.values()), owners=[Owner(_id=o, fullName=n_) for o, n_ in OWNERS],
        vendors=[Vendor(_id=v, name=n_) for v, n_ in VENDORS], tasks=tasks, expenses=expenses, rateCard=rate_card,
        vendorInvoices=invoices, agreements=[ManagementAgreement(ownerId=o, markupPct=m) for o, m in MARKUP.items()],
        ownerCharges=charges, seeded=seeded,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    ds = build()
    if a.out:
        with open(a.out, "w") as f:
            json.dump(ds.model_dump(mode="json", by_alias=True), f, indent=2)
    from collections import Counter
    print(f"{len(ds.tasks)} tasks, {len(ds.expenses)} expenses, {len(ds.ownerCharges)} owner charges")
    print(dict(Counter(ds.seeded.values())))
