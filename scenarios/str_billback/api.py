"""HTTP endpoints for the billback auditor, mounted at /billback only when `billback_demo_enabled` is on.

Separate from the accounts-payable batches: its own data, checks, decisions and audit log.
"""

from __future__ import annotations

import csv
import io
import json
import threading
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app.config import Settings
from app.models import Role
from scenarios.str_billback.checks import CHECKS, audit
from scenarios.str_billback.explain import explain_charge
from scenarios.str_billback.generate import build


class ItemDecision(BaseModel):
    decision: Literal["approve", "correct"]
    note: str | None = None
    corrected_amount: Decimal | None = None
    analyst: str = Field(min_length=1)
    role: Role = Role.ANALYST


class ExplanationDecision(BaseModel):
    decision: Literal["approve", "edit"]
    text: str | None = None
    analyst: str = Field(min_length=1)


class Event(BaseModel):
    subject: str
    kind: Literal["item", "explanation"]
    decision: str
    note: str | None = None
    corrected_amount: Decimal | None = None
    text: str | None = None
    analyst: str
    role: str = "analyst"
    actor_type: str = "person"
    settings_version: str
    created_at: datetime


def router(settings: Settings) -> APIRouter:
    r = APIRouter(prefix="/billback", tags=["billback auditor"])
    data = build()
    path = settings.review_log_path.parent / "billback-events.json"
    lock = threading.Lock()
    events: list[Event] = [Event.model_validate(e) for e in json.loads(path.read_text())] if path.exists() else []

    def save() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps([e.model_dump(mode="json") for e in events]))
        tmp.replace(path)

    def latest(kind: str, subject: str) -> Event | None:
        return next((e for e in reversed(events) if e.kind == kind and e.subject == subject), None)

    def view() -> dict:
        items = audit(data, settings)
        rows = []
        for i in items:
            last = latest("item", i.id)
            rows.append(i.model_dump(mode="json") | {
                "status": i.status,
                "resolution": last.model_dump(mode="json") if last else None,
                "history": [e.model_dump(mode="json") for e in events if e.kind == "item" and e.subject == i.id],
            })
        charges = []
        for i in items:
            x = explain_charge(data, i)
            if x is None:
                continue
            mine = [e for e in events if e.kind == "explanation" and e.subject == x.chargeId]
            last, edit = (mine[-1] if mine else None), next((e for e in reversed(mine) if e.decision == "edit"), None)
            resolution = latest("item", i.id)
            unresolved = list(x.blocked_by) if x.blocked_by and not resolution else []
            # A correction changes the figures, so the generated text is stale until a person rewrites it.
            if resolution and resolution.decision == "correct" and not (edit and edit.created_at > resolution.created_at):
                unresolved.append(f"the record was corrected{f' to £{resolution.corrected_amount:,.2f}' if resolution.corrected_amount else ''}; "
                                  "edit the explanation to match before approving")
            charges.append(x.model_dump(mode="json") | {
                "itemId": i.id, "unresolved": unresolved,
                "state": last.decision if last else "draft",
                "text": edit.text if edit else x.text,          # an approval never discards an edit
                "edited_by": edit.analyst if edit else None,
            })
        flagged = [i for i in items if i.status == "flagged"]
        return {
            "name": "Billback audit: December, 6 listings (synthetic)",
            "settings_version": settings.settings_version,
            "summary": {
                "records": len(items), "flagged": len(flagged),
                "not_checked": sum(i.status == "not_checked" for i in items),
                "clean": sum(i.status == "clean" for i in items),
                "resolved": sum(1 for i in items if i.status != "clean" and latest("item", i.id)),
                "by_check": {k: sum(any(f.check == k for f in i.findings) for i in items) for k in CHECKS},
                "missed_billbacks_value": str(sum((i.at_stake or 0 for i in items
                                                   if any(f.check == "missed_billback" for f in i.findings)), Decimal(0))),
            },
            "checks": CHECKS,
            "items": rows,
            "owner_charges": charges,
        }

    @r.get("")
    def overview() -> dict:
        return view()

    @r.post("/items/{item_id}/review", status_code=201)
    def review_item(item_id: str, body: ItemDecision) -> Event:
        item = next((i for i in audit(data, settings) if i.id == item_id), None)
        if item is None:
            raise HTTPException(404, f"no record {item_id}")
        if item.status != "clean" and len((body.note or "").strip()) < 3:
            raise HTTPException(422, "say why: a note is required to approve or correct a flagged or unchecked record")
        if body.decision == "correct" and body.corrected_amount is None and item.kind == "expense":
            raise HTTPException(422, "give the corrected amount")
        with lock:
            e = Event(subject=item_id, kind="item", decision=body.decision, note=body.note,
                      corrected_amount=body.corrected_amount, analyst=body.analyst, role=body.role.value,
                      settings_version=settings.settings_version, created_at=datetime.now(timezone.utc))
            events.append(e)
            save()
        return e

    @r.post("/charges/{charge_id}/explanation", status_code=201)
    def decide_explanation(charge_id: str, body: ExplanationDecision) -> Event:
        charge = next((c for c in view()["owner_charges"] if c["chargeId"] == charge_id), None)
        if charge is None:
            raise HTTPException(404, f"no owner charge {charge_id}")
        if body.decision == "approve" and charge["unresolved"]:
            raise HTTPException(409, "resolve the flagged record behind this charge first: " + "; ".join(charge["unresolved"]))
        if body.decision == "edit" and not (body.text or "").strip():
            raise HTTPException(422, "an edit needs the new text")
        with lock:
            e = Event(subject=charge_id, kind="explanation", decision=body.decision, text=body.text, analyst=body.analyst,
                      settings_version=settings.settings_version, created_at=datetime.now(timezone.utc))
            events.append(e)
            save()
        return e

    @r.get("/audit", response_model=None)
    def audit_log(format: Literal["json", "csv"] = "json") -> list[Event] | Response:
        if format == "json":
            return events
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(Event.model_fields))
        w.writeheader()
        for e in events:
            w.writerow({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" else v)
                        for k, v in e.model_dump(mode="json").items()})
        return Response(buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="billback-audit.csv"'})

    return r
