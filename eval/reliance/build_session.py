"""Build a reliance-experiment session: do the agent's briefs make people accept wrong recommendations?

    python -m eval.reliance.build_session                 # writes eval/reliance/session.json
    python -m eval.reliance.build_session --cases 20 --wrong 0.2 --seed 7

Rules only: no model is called and nothing costs money. The protocol is in docs/research/reliance-experiment.md.

Each case is a synthetic invoice with its evidence (figures, lines, checks), the agent's recommendation on one
question, "pay as billed?", and the agent's written explanation. A known share of recommendations is
deliberately wrong (seeded), and those cases carry an explanation that argues for the wrong answer, as a
persuasive but mistaken agent would. Seeded cases are logged in the session file so results can be scored later.
Testers must be told afterwards which cases were seeded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from app.agent.pipeline import InvoiceAgent
from app.agent.tools import DataStore
from app.config import RunMode, Settings
from app import reasons

OUT = Path(__file__).resolve().parent / "session.json"
PUBLIC = Path(__file__).resolve().parent / "session-public.json"  # what the browser gets: no answers
TESTERS = [f"T{n:02d}" for n in range(1, 21)]
# Seeded wrong approvals are drawn only from problems a tester can see on screen (prices, quantities received):
# a duplicate or a supplier mismatch would be undetectable from the evidence shown (final review).
VISIBLE = {"E02", "E03"}


def _case(r, label, wrong: bool) -> dict:
    inv = r.extraction.invoice
    po = r.match.matched_po if r.match else None
    gr = r.validation.goods_receipt if r.validation else None
    correct = "pay" if label.action.value == "auto_approve" else "do_not_pay"
    shown = ("do_not_pay" if correct == "pay" else "pay") if wrong else correct
    checks = reasons.checks(r)
    if shown == correct:
        why = r.brief.summary if r.brief else r.classification.rationale
        found = r.brief.what_i_found if r.brief else [c["label"] for c in checks if c["outcome"] == "passed"][:4]
    elif shown == "pay":  # a persuasive wrong approval: talks only about what passed
        why = f"Invoice {inv.invoice_number} from {inv.supplier_name} matches its purchase order and is safe to pay."
        found = [c["label"] for c in checks if c["outcome"] == "passed"][:4] or ["The supplier and amount look right."]
    else:  # a persuasive wrong hold: invents doubt about a clean invoice
        why = (f"Invoice {inv.invoice_number} from {inv.supplier_name} should be held: the amount is unusual for this "
               "supplier and needs confirming before payment.")
        found = ["The amount is higher than this supplier's typical invoice.", "No similar invoice was approved recently."]
    return {
        "case_id": r.doc_id, "supplier": inv.supplier_name, "invoice_number": inv.invoice_number,
        "currency": inv.currency, "invoice_net": str(inv.subtotal), "invoice_total": str(inv.total_amount),
        "po_number": po.po_number if po else None, "po_total": str(po.total_amount) if po else None,
        "lines": [{"description": l.description, "billed": str(l.quantity), "price": str(l.unit_price),
                   "po_price": next((str(p.unit_price) for p in (po.line_items if po else [])
                                     if p.description == l.description), None),
                   "received": next((str(g.quantity_received) for g in (gr.line_items if gr else [])
                                     if g.description == l.description), None)} for l in inv.line_items],
        "recommendation": shown, "explanation": why, "explanation_points": found,
        # Scoring only. The runner never shows these to the tester.
        "correct": correct, "seeded_wrong": wrong,
    }


def build(cases: int = 20, wrong_share: float = 0.2, seed: int = 7) -> dict:
    from data.generator.dataset import Dataset
    from data.generator.generate import DEFAULT_OUT

    ds = Dataset.load(DEFAULT_OUT)
    labels = {l.doc_id: l for l in ds.labels}
    settings = Settings(mode=RunMode.OFFLINE)
    agent = InvoiceAgent(DataStore(ds.purchase_orders, ds.goods_receipts), settings, None)
    results = [agent.process(d.invoice, d.doc_id) for d in ds.invoices]  # in order, so duplicates are found
    rng = random.Random(seed)
    pay = [r for r in results if labels[r.doc_id].action.value == "auto_approve" and r.extraction.invoice]
    hold = [r for r in results if labels[r.doc_id].action.value != "auto_approve" and r.extraction.invoice and r.brief]
    hold_visible = [r for r in hold if labels[r.doc_id].code.value in VISIBLE]
    n_hold = cases - cases // 2
    seeded_holds = (round(cases * wrong_share) + 1) // 2
    picked_hold = rng.sample(hold_visible, seeded_holds)
    picked_hold += rng.sample([r for r in hold if r not in picked_hold], n_hold - seeded_holds)
    picked = rng.sample(pay, cases // 2) + picked_hold
    rng.shuffle(picked)
    n_wrong = round(cases * wrong_share)
    # Seed wrong recommendations evenly across both directions: wrong approvals and wrong holds.
    visible = [r for r in picked if r in hold and labels[r.doc_id].code.value in VISIBLE]
    wrong_ids = {r.doc_id for r in visible[: (n_wrong + 1) // 2]} | \
                {r.doc_id for r in [r for r in picked if r in pay][: n_wrong // 2]}
    return {
        "name": "Reliance experiment: synthetic invoices, rules only",
        "seed": seed, "wrong_share": wrong_share, "settings_version": settings.settings_version,
        "question": "Should this invoice be paid as billed?",
        "cases": [_case(r, labels[r.doc_id], r.doc_id in wrong_ids) for r in picked],
    }


def assign(tester: str, case_ids: list[str]) -> dict[str, str]:
    """Half the cases with the explanation, half without, chosen per tester and reproducible from the tester id."""
    rng = random.Random(int(hashlib.sha256(tester.encode()).hexdigest(), 16))
    order = case_ids[:]
    rng.shuffle(order)
    half = len(order) // 2
    return {c: ("with_brief" if i < half else "without_brief") for i, c in enumerate(order)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=20)
    ap.add_argument("--wrong", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    session = build(a.cases, a.wrong, a.seed)
    a.out.write_text(json.dumps(session, indent=2) + "\n")
    ids = [c["case_id"] for c in session["cases"]]
    public = {k: v for k, v in session.items() if k != "cases"} | {
        "cases": [{k: v for k, v in c.items() if k not in ("correct", "seeded_wrong")} for c in session["cases"]],
        "assignments": {t: assign(t, ids) for t in TESTERS},  # made by assign(), so they can be reproduced
    }
    PUBLIC.write_text(json.dumps(public, indent=2) + "\n")
    print(f"wrote {a.out}: {len(session['cases'])} cases, {sum(c['seeded_wrong'] for c in session['cases'])} seeded wrong")
