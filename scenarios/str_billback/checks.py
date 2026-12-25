"""Deterministic checks for the billback auditor. No model is involved in any figure or decision here.

Each record ends up flagged (a check found a problem), not fully checked (a check could not run, with the reason),
or clean. A check that could not run is never treated as a pass (D-25).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.config import Settings
from scenarios.str_billback.models import Dataset, Expense, OwnerCharge, Task

CHECKS = {
    "missed_billback": "Completed task with no expense",
    "above_rate": "Expense above the rate card or agreed quote",
    "invoice_mismatch": "Vendor invoice disagrees with the expense",
    "wrong_listing": "Expense on a different listing from its task",
    "duplicate_expense": "Second expense for the same task",
    "markup_mismatch": "Owner markup differs from the management agreement",
    "task_not_completed": "Expense for a task that is not completed",
}


class Finding(BaseModel):
    check: str
    title: str
    detail: str
    expected: Decimal | None = None
    actual: Decimal | None = None
    evidence: list[str] = Field(default_factory=list)  # record ids the finding rests on

    @property
    def difference(self) -> Decimal | None:
        return None if self.expected is None or self.actual is None else self.actual - self.expected


class Skipped(BaseModel):
    check: str
    label: str
    reason: str


class AuditItem(BaseModel):
    id: str                       # the task id for a missed billback, otherwise the expense id
    kind: Literal["task", "expense"]
    listingId: str
    listing: str
    ownerId: str
    vendor: str
    taskId: str | None
    expenseId: str | None
    chargeId: str | None
    description: str
    amount: Decimal | None
    at_stake: Decimal | None      # the money behind the main finding
    findings: list[Finding] = Field(default_factory=list)
    not_checked: list[Skipped] = Field(default_factory=list)
    passed: list[str] = Field(default_factory=list)

    @property
    def status(self) -> str:
        return "flagged" if self.findings else "not_checked" if self.not_checked else "clean"


def _gbp(x: Decimal) -> str:
    return f"£{x:,.2f}"


def audit(ds: Dataset, settings: Settings) -> list[AuditItem]:
    listings = {l.id: l for l in ds.listings}
    vendors = {v.id: v.name for v in ds.vendors}
    tasks = {t.id: t for t in ds.tasks}
    agreements = {a.ownerId: a.markupPct for a in ds.agreements}
    charges = {c.expenseId: c for c in ds.ownerCharges}
    invoices = {i.invoiceNumber: i for i in ds.vendorInvoices}
    by_task: dict[str, list[Expense]] = {}
    for e in sorted(ds.expenses, key=lambda e: (e.createdAt, e.id)):
        if e.taskId:
            by_task.setdefault(e.taskId, []).append(e)
    items: list[AuditItem] = []

    def expected_cost(t: Task) -> tuple[Decimal | None, str]:
        if t.quoteAmount is not None:
            return t.quoteAmount, "agreed quote"
        beds = listings[t.listingId].bedrooms
        hit = next((r for r in ds.rateCard if r.vendorId == t.assigneeVendorId and r.taskType == t.taskType
                    and r.bedrooms in (beds, None)), None)
        return (hit.rate, f"rate card, {t.taskType.replace('_', ' ')}, {beds} bed") if hit else (None, "")

    # Completed work that never reached an expense: money the owner was never charged.
    for t in ds.tasks:
        if t.status == "completed" and t.id not in by_task:
            cost, basis = expected_cost(t)
            l = listings[t.listingId]
            items.append(AuditItem(
                id=t.id, kind="task", listingId=l.id, listing=l.nickname, ownerId=l.ownerId,
                vendor=vendors[t.assigneeVendorId], taskId=t.id, expenseId=None, chargeId=None, description=t.title,
                amount=None, at_stake=cost,
                findings=[Finding(check="missed_billback", title="Completed, but never billed back",
                                  detail=(f"Task {t.id} was completed on {t.completedAt.day} {t.completedAt:%b} and has no expense, so the "
                                          f"owner has not been charged" + (f" (expected {_gbp(cost)} from the {basis})"
                                                                           if cost else "")),
                                  expected=cost, actual=Decimal(0) if cost else None, evidence=[t.id])]))

    for e in ds.expenses:
        t = tasks.get(e.taskId or "")
        l = listings[e.listingId]
        c = charges.get(e.id)
        item = AuditItem(id=e.id, kind="expense", listingId=l.id, listing=l.nickname, ownerId=e.ownerId,
                         vendor=vendors[e.vendorId], taskId=e.taskId, expenseId=e.id, chargeId=c.id if c else None,
                         description=t.title if t else e.category, amount=e.amount, at_stake=None)
        f, s, ok = item.findings, item.not_checked, item.passed
        if t is None:
            s.append(Skipped(check="task_link", label="Linked to a completed task", reason="no task linked"))
        else:
            if t.status != "completed":
                f.append(Finding(check="task_not_completed", title=f"Task is {t.status.replace('_', ' ')}",
                                 detail=f"Expense {e.id} ({_gbp(e.amount)}) is for task {t.id}, which is {t.status}",
                                 actual=e.amount, expected=Decimal(0), evidence=[e.id, t.id]))
            else:
                ok.append(f"Task {t.id} completed {t.completedAt.day} {t.completedAt:%b}")
            if e.listingId != t.listingId:
                f.append(Finding(check="wrong_listing", title="Booked to a different listing",
                                 detail=(f"Expense {e.id} is on {l.nickname}, but task {t.id} was at "
                                         f"{listings[t.listingId].nickname}"), evidence=[e.id, t.id]))
            else:
                ok.append(f"Same listing as the task ({l.nickname})")
            earlier = [x for x in by_task.get(t.id, []) if x.id != e.id and (x.createdAt, x.id) < (e.createdAt, e.id)]
            if earlier:
                f.append(Finding(check="duplicate_expense", title=f"Second expense for task {t.id}",
                                 detail=f"Task {t.id} already has expense {earlier[0].id} for {_gbp(earlier[0].amount)}",
                                 expected=Decimal(0), actual=e.amount, evidence=[e.id, earlier[0].id, t.id]))
            cost, basis = expected_cost(t)
            if cost is None:
                s.append(Skipped(check="above_rate", label="Amount within the rate card or quote",
                                 reason="no rate card entry or agreed quote for this work"))
            elif e.amount > cost * (1 + settings.billback_rate_tolerance):
                f.append(Finding(check="above_rate", title=f"{_gbp(e.amount - cost)} above the {basis.split(',')[0]}",
                                 detail=f"Expense {_gbp(e.amount)} against {_gbp(cost)} ({basis})",
                                 expected=cost, actual=e.amount, evidence=[e.id, t.id]))
            else:
                ok.append(f"Within the {basis} ({_gbp(cost)})")
        if not e.attachments:
            s.append(Skipped(check="invoice_mismatch", label="Vendor invoice agrees with the expense",
                             reason="no vendor invoice attached"))
        else:
            inv = invoices.get(e.attachments[0].invoiceNumber)
            line = next((x for x in inv.lines if x.taskId == e.taskId), None) if inv else None
            if line is None:
                s.append(Skipped(check="invoice_mismatch", label="Vendor invoice agrees with the expense",
                                 reason="the attached invoice has no line for this task"))
            elif line.amount != e.amount:
                f.append(Finding(check="invoice_mismatch", title=f"Invoice says {_gbp(line.amount)}",
                                 detail=(f"Invoice {inv.invoiceNumber} bills {_gbp(line.amount)} for {e.taskId}; the "
                                         f"expense records {_gbp(e.amount)}"),
                                 expected=line.amount, actual=e.amount, evidence=[e.id, inv.invoiceNumber]))
            else:
                ok.append(f"Matches invoice {inv.invoiceNumber} ({_gbp(line.amount)})")
        if c is not None:
            agreed = agreements.get(e.ownerId)
            if agreed is None:
                s.append(Skipped(check="markup_mismatch", label="Markup matches the agreement",
                                 reason="no management agreement on file"))
            elif c.markupPct != agreed:
                right = (c.base * (1 + agreed)).quantize(Decimal("0.01"))
                f.append(Finding(check="markup_mismatch", title=f"Markup {c.markupPct:.0%}, agreement says {agreed:.0%}",
                                 detail=(f"Owner charge {c.id} is {_gbp(c.amount)} at {c.markupPct:.0%}; at the agreed "
                                         f"{agreed:.0%} it would be {_gbp(right)}"),
                                 expected=right, actual=c.amount, evidence=[c.id, e.id]))
            else:
                ok.append(f"Markup {agreed:.0%}, as agreed")
        main = next((x for x in f if x.difference is not None), None)
        item.at_stake = main.difference if main else (e.amount if any(x.check == "wrong_listing" for x in f) else None)
        items.append(item)
    order = {"flagged": 0, "not_checked": 1, "clean": 2}
    return sorted(items, key=lambda i: (order[i.status], -(i.at_stake or 0), i.id))
