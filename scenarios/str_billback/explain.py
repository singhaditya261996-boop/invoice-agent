"""Owner-charge explanations (task 6, backlog B08): what an owner would read before a statement is approved.

Every figure is copied from a record, and anything that could not be verified is said so. A model may reword the
text, but only if it introduces no number that is not already in the template; otherwise the template stands
(the same rule as app/agent/reporter.py, invariant 2). Nothing is sent anywhere: a manager approves or edits it.
"""

from __future__ import annotations

import re
from decimal import Decimal

from pydantic import BaseModel

from scenarios.str_billback.checks import AuditItem
from scenarios.str_billback.models import Dataset

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


class OwnerExplanation(BaseModel):
    chargeId: str
    ownerId: str
    owner: str
    listing: str
    amount: Decimal
    text: str
    figures: dict[str, str]           # every figure in the text, and the record it came from
    unverified: list[str]
    blocked_by: list[str]             # findings that should be resolved before this goes on a statement
    source: str = "template"          # "template" or "ai"


def _gbp(x: Decimal) -> str:
    return f"£{x:,.2f}"


def explain_charge(ds: Dataset, item: AuditItem, llm=None) -> OwnerExplanation | None:
    charge = next((c for c in ds.ownerCharges if c.id == item.chargeId), None)
    if charge is None:
        return None
    expense = next(e for e in ds.expenses if e.id == charge.expenseId)
    task = next((t for t in ds.tasks if t.id == expense.taskId), None)
    owner = next(o.fullName for o in ds.owners if o.id == charge.ownerId)
    vendor = next(v.name for v in ds.vendors if v.id == expense.vendorId)
    invoice_no = expense.attachments[0].invoiceNumber if expense.attachments else None
    markup = (charge.amount - charge.base).quantize(Decimal("0.01"))
    when = f" on {task.completedAt.day} {task.completedAt:%B}" if task and task.completedAt else ""
    figures = {_gbp(charge.base): f"expense {expense.id}", f"{charge.markupPct:.0%}": f"owner charge {charge.id}",
               _gbp(markup): f"owner charge {charge.id} minus expense {expense.id}", _gbp(charge.amount): f"owner charge {charge.id}"}
    lines = [
        f"{task.title if task else expense.category} at {item.listing}{when}, carried out by {vendor}.",
        # Say the invoice agrees only when the check confirmed it did.
        (f"The vendor's invoice {invoice_no} bills {_gbp(charge.base)} for this work."
         if any(p.startswith("Matches invoice") for p in item.passed) else f"The cost recorded is {_gbp(charge.base)}."),
        f"Markup on the vendor cost at {charge.markupPct:.0%}, under your management agreement: {_gbp(markup)}. "
        f"Total charged to you: {_gbp(charge.amount)}.",
    ]
    unverified = [f"{s.label}: {s.reason}" for s in item.not_checked]
    if unverified:
        lines.append("Not yet verified: " + "; ".join(s.reason for s in item.not_checked) + ".")
    text = " ".join(lines)
    out = OwnerExplanation(chargeId=charge.id, ownerId=charge.ownerId, owner=owner, listing=item.listing,
                           amount=charge.amount, text=text, figures=figures, unverified=unverified,
                           blocked_by=[f.title for f in item.findings])
    if llm is not None:
        reworded = llm(text)
        if reworded and set(_NUM.findall(reworded)) <= set(_NUM.findall(text)):
            out.text, out.source = reworded, "ai"
    return out
