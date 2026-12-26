"""Cases the synthetic dataset never contains, because it assumes one PO, one invoice, one receipt and GBP.

The December commercial audit found the agent approving several of these. The documents here are written
by hand, independently of the generator, so they do not share its assumptions.
"""

from datetime import date
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.agent.normalize import money
from app.agent.pipeline import InvoiceAgent
from app.agent.tools import DataStore
from app.api.main import create_app
from app.config import RunMode, Settings
from app.models import (
    Action, ExceptionCode as EC, GoodsReceipt, GRLineItem, Invoice, InvoiceLineItem, POLineItem, POStatus,
    PurchaseOrder,
)

S = Settings(mode=RunMode.OFFLINE)
PO_REF = "PO-2026-000001"
FULL = (("Widget", 10, 100), ("Gadget", 5, 40))  # £1,200 net


def po(lines=FULL, number=PO_REF):
    items = [POLineItem(description=d, quantity=D(q), unit_price=D(p), total=D(q) * D(p)) for d, q, p in lines]
    return PurchaseOrder(po_number=number, supplier_name="Acme Ltd", supplier_id="S1", order_date=date(2026, 1, 1),
                         delivery_date=date(2026, 1, 10), line_items=items, total_amount=sum(i.total for i in items),
                         cost_centre="CC", approver="A. Approver", payment_terms="Net 30", status=POStatus.OPEN)


def receipt(lines=(("Widget", 10), ("Gadget", 5))):
    return GoodsReceipt(gr_number="GR-1", po_number=PO_REF, receipt_date=date(2026, 1, 10), receiver="R. Receiver",
                        line_items=[GRLineItem(description=d, quantity_received=D(q)) for d, q in lines])


def invoice(number="INV-001", lines=FULL, on=date(2026, 1, 15), ref=PO_REF, **overrides):
    items = [InvoiceLineItem(description=d, quantity=D(q), unit_price=D(p), tax=D(q) * D(p) * D("0.2"),
                             total=money(D(q) * D(p))) for d, q, p in lines]
    subtotal, tax = sum(i.total for i in items), sum(i.tax for i in items)
    return Invoice(**dict(invoice_number=number, supplier_name="Acme Ltd", po_reference=ref, invoice_date=on,
                          due_date=on, line_items=items, subtotal=subtotal, tax_amount=tax,
                          total_amount=subtotal + tax) | overrides)


def process(*invoices, pos=None, receipts=None, llm=None, settings=S):
    agent = InvoiceAgent(DataStore(pos or [po()], [receipt()] if receipts is None else receipts), settings, llm)
    return [agent.process(i, f"DOC-{n}") for n, i in enumerate(invoices, 1)]


def outcome(result):
    return result.classification.code, result.classification.action


def test_the_baseline_these_cases_vary_from_is_approved():
    assert outcome(process(invoice())[0]) == (EC.CLEAN, Action.AUTO_APPROVE)


# DEF-17 -------------------------------------------------------------------------------------------


def test_a_po_is_not_approved_again_once_it_has_been_billed():
    """£1,200 PO billed in full, then again just above and just below: £3,600 used to be approved."""
    first, *rest = process(
        invoice("F1"),
        invoice("F2", (("Widget", 10, "100.5"), ("Gadget", 5, 40)), on=date(2026, 1, 25)),
        invoice("F3", (("Widget", 10, "99.5"), ("Gadget", 5, 40)), on=date(2026, 2, 5)))
    assert outcome(first) == (EC.CLEAN, Action.AUTO_APPROVE)
    for r in rest:
        assert outcome(r) == (EC.E02, Action.ESCALATE)
        assert any("already billed" in f and "F1" in f for f in r.brief.what_i_found)
        assert "earlier invoices on this PO" in r.brief.recommended_action
        assert "already billed" in r.brief.summary  # not the harmless £5 difference


def test_the_model_cannot_explain_away_an_overbilled_po():
    """With two findings the model picks the root cause. Picking the harmless one must not lead to approval."""
    class PicksE01(BriefLLM):
        def json(self, task, system, content, schema):
            return {"root_cause": "E01", "explanation": "x"} if task == "classify" else None
    _, again = process(invoice("F1"), invoice("F2", (("Widget", 10, "100.5"), ("Gadget", 5, 40)),
                                              on=date(2026, 1, 25)), llm=PicksE01())
    assert outcome(again) == (EC.E01, Action.ESCALATE)


def test_one_penny_does_not_hide_a_second_full_bill():
    _, second = process(invoice("A1"), invoice("B7", (("Widget", 10, 100), ("Gadget", 5, "40.002")),
                                               on=date(2026, 3, 15), subtotal=D("1200.01"),
                                               tax_amount=D(240), total_amount=D("1440.01")))
    assert second.classification.action == Action.ESCALATE


def test_an_exact_resubmission_is_still_rejected_as_a_duplicate():
    """The billed-to-date check must not dilute the confidence of a clear duplicate."""
    _, copy = process(invoice(), invoice())
    assert outcome(copy) == (EC.E04, Action.AUTO_REJECT)


# DEF-18 -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("lines", [(), (("Widget", 10),)], ids=["empty receipt", "line missing from receipt"])
def test_goods_missing_from_the_receipt_count_as_not_received(lines):
    r, = process(invoice(), receipts=[receipt(lines)])
    assert outcome(r) == (EC.E03, Action.ESCALATE)
    assert any("Gadget: invoiced 5, goods receipt GR-1 does not list it" in f for f in r.brief.what_i_found)


# DEF-19 -------------------------------------------------------------------------------------------


def test_a_different_currency_is_never_approved():
    r, = process(invoice(currency="EUR"))
    assert outcome(r) == (EC.E02, Action.ESCALATE)
    assert "EUR" in r.brief.what_i_found[0] and "GBP" in r.brief.what_i_found[0]
    assert "currency" in r.brief.recommended_action


def test_currency_formatting_is_not_a_difference():
    assert outcome(process(invoice(currency=" gbp "))[0]) == (EC.CLEAN, Action.AUTO_APPROVE)


# DEF-20 -------------------------------------------------------------------------------------------


def _edit_first_line(**changes):
    inv = invoice()
    return inv.model_copy(update={"line_items": [inv.line_items[0].model_copy(update=changes), *inv.line_items[1:]]})


@pytest.mark.parametrize("bad", [
    _edit_first_line(unit_price=D(1)),
    invoice(lines=(("Widget", 10, 100),), subtotal=D(1200), tax_amount=D(200), total_amount=D(1400)),
    invoice(lines=(), subtotal=D(1200), tax_amount=D(0), total_amount=D(1200)),
], ids=["quantity x price", "lines below subtotal", "no lines"])
def test_structured_invoices_whose_lines_do_not_add_up_are_not_approved(bad):
    r, = process(bad)
    assert outcome(r) == (EC.E02, Action.ESCALATE)
    assert "add up" in r.brief.recommended_action


# DEF-21 -------------------------------------------------------------------------------------------


def test_invoice_number_formatting_does_not_hide_a_duplicate():
    pos = [po(), po(number="PO-2026-000002")]
    _, again = process(invoice("INV-001"), invoice("inv 001", (("Widget", 10, "100.1"), ("Gadget", 5, 40)),
                                                   on=date(2026, 2, 20), ref="PO-2026-000002"), pos=pos)
    assert outcome(again) == (EC.E04, Action.ESCALATE)


def test_a_reformatted_number_alone_never_causes_an_automatic_rejection():
    """Same amount, next day, different PO: was escalated before DEF-21 and must stay that way."""
    pos = [po(), po(number="PO-2026-000002")]
    _, again = process(invoice("INV-001"), invoice("INV001", on=date(2026, 1, 16), ref="PO-2026-000002"), pos=pos)
    assert again.classification.action == Action.ESCALATE


# DEF-22 -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("server,request_,expected", [(True, False, True), (True, None, True), (False, True, True),
                                                      (False, None, False)])
def test_a_request_can_turn_shadow_mode_on_but_not_off(tmp_path, server, request_, expected):
    client = TestClient(create_app(Settings(mode=RunMode.OFFLINE, shadow_mode=server,
                                            review_log_path=tmp_path / "reviews.jsonl")))
    batch = client.post("/batches/demo", json={"limit": 5, "shadow_mode": request_}).json()
    assert batch["shadow_mode"] is expected


# DEF-23 -------------------------------------------------------------------------------------------


class BriefLLM:
    def __init__(self, **narrative):
        self.calls, self.narrative = [], narrative

    def json(self, task, system, content, schema):
        return self.narrative if task == "brief" else None


@pytest.mark.parametrize("summary", ["Overbilled by £99,999.99", "Pay to account 12345678", "Over by 12.5%"])
def test_a_brief_quoting_a_number_that_is_not_in_the_facts_is_discarded(summary):
    over = invoice(lines=(("Widget", 10, 130), ("Gadget", 5, 40)))
    template, = process(over)
    r, = process(over, llm=BriefLLM(summary=summary, what_i_could_not_resolve="x", recommended_action="y"))
    assert r.brief == template.brief


def test_a_brief_that_only_quotes_the_facts_is_kept():
    # £200.00 appears in the facts only as "+£200.00": no other amount on this invoice is 200.
    over = invoice(lines=(("Widget", 10, 120), ("Gadget", 4, 50)), subtotal=D(1400), tax_amount=D(280),
                   total_amount=D(1680))
    summary = "INV-001 is £200.00 (16.67%) over PO-2026-000001"
    r, = process(over, llm=BriefLLM(summary=summary, what_i_could_not_resolve="x", recommended_action="y"))
    assert r.brief.summary == summary


# Controls the audit could delete without any test failing ----------------------------------------


def test_header_total_must_equal_subtotal_plus_vat():
    r, = process(invoice(total_amount=D("1540")))
    assert outcome(r) == (EC.E07, Action.ESCALATE)


def test_billing_more_units_than_ordered_is_a_quantity_exception():
    r, = process(invoice(lines=(("Widget", 12, "83.3333333333"), ("Gadget", 5, 40)), subtotal=D(1200),
                         tax_amount=D(240), total_amount=D(1440)), receipts=[receipt((("Widget", 12), ("Gadget", 5)))])
    assert any("PO ordered 10" in f for f in r.brief.what_i_found)
    assert r.classification.action == Action.ESCALATE


def test_a_line_that_is_not_on_the_po_is_reported():
    r, = process(invoice(lines=(("Widget", 10, 100), ("Gizmo", 5, 40))), receipts=[
        receipt((("Widget", 10), ("Gizmo", 5)))])
    assert outcome(r) == (EC.E02, Action.ESCALATE)
    assert any("'Gizmo'" in f and "is not on PO" in f for f in r.brief.what_i_found)


def test_the_same_invoice_number_for_a_different_amount_is_flagged():
    pos = [po(), po(number="PO-2026-000002", lines=(("Widget", 3, 100),))]
    _, again = process(invoice("INV-9"), invoice("INV-9", (("Widget", 3, 100),), on=date(2026, 3, 1),
                                                 ref="PO-2026-000002"), pos=pos)
    assert again.classification.code == EC.E04


def test_tolerance_is_inclusive_at_exactly_the_limit():
    limit = S.default_tolerance.limit_for(D(1200))  # £12.00
    at, = process(invoice(lines=(("Widget", 10, "101.2"), ("Gadget", 5, 40))))
    over, = process(invoice(lines=(("Widget", 10, "101.201"), ("Gadget", 5, 40))))
    assert limit == D("12.00") and outcome(at) == (EC.E01, Action.AUTO_APPROVE)
    assert outcome(over) == (EC.E02, Action.ESCALATE)


@pytest.mark.parametrize("days,action", [(1, Action.AUTO_REJECT), (2, Action.ESCALATE)])
def test_automatic_rejection_stops_at_the_duplicate_window(days, action):
    _, again = process(invoice("INV-1"), invoice("INV-2", on=date(2026, 1, 15 + days)))
    assert outcome(again) == (EC.E04, action)


@pytest.mark.parametrize("pence,code", [("0.05", EC.CLEAN), ("0.06", EC.E07)])
def test_vat_rounding_allowance_is_five_pence(pence, code):
    r, = process(invoice(tax_amount=D(240) + D(pence), total_amount=D(1440) + D(pence)))
    assert r.classification.code == code


def test_two_equally_good_pos_are_never_chosen_between():
    r, = process(invoice(ref=None), pos=[po(), po(number="PO-2026-000002")])
    assert r.match.matched_po is None and len(r.match.candidates) == 2


# DEF-24 -------------------------------------------------------------------------------------------


def test_a_po_with_no_value_escalates_instead_of_crashing():
    empty = po(lines=())
    r, = process(invoice(), pos=[empty])
    assert outcome(r) == (EC.E02, Action.ESCALATE)
    assert "no agreed amount" in r.brief.summary and "update the PO" in r.brief.recommended_action


def test_a_zero_value_invoice_without_a_po_does_not_crash():
    nothing = invoice(lines=(), ref=None)
    r, = process(nothing, pos=[po(lines=())])
    assert r.classification.action == Action.ESCALATE


def test_an_invoice_that_cannot_be_processed_is_escalated_not_lost(tmp_path):
    """Any unexpected error. This date breaks the duplicate window; the case matters less than the outcome."""
    client = TestClient(create_app(Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "reviews.jsonl")))
    body = {"purchase_orders": [po().model_dump(mode="json")], "goods_receipts": [receipt().model_dump(mode="json")],
            "invoices": [{"doc_id": "BAD", "invoice": invoice(on=date.min).model_dump(mode="json")},
                         {"doc_id": "RESENT", "invoice": invoice().model_dump(mode="json")}]}
    bid = client.post("/batches", json=body).json()["id"]
    summary = client.get(f"/batches/{bid}").json()
    assert (summary["processed"], summary["failed"], summary["pending_review"]) == (2, 1, 2)

    bad = client.get(f"/batches/{bid}/results/BAD").json()["result"]
    assert bad["classification"]["action"] == "escalate" and "OverflowError" in bad["brief"]["what_i_found"][0]
    assert "BAD" in client.get(f"/batches/{bid}/audit", params={"format": "csv"}).text
    for view in ("dashboard", "feedback"):
        assert client.get(f"/batches/{bid}/{view}").status_code == 200
    sandbox = client.post(f"/batches/{bid}/simulate", json={"auto_approve_confidence": 0.85})
    assert sandbox.status_code == 200 and sandbox.json()["changed"] == []
    # It was still received, so the corrected copy is held rather than approved (D-09).
    resent = client.get(f"/batches/{bid}/results/RESENT").json()["result"]["classification"]
    assert (resent["code"], resent["action"]) == ("E04", "escalate")


# DEF-25 -------------------------------------------------------------------------------------------


def _with_note(note, **reading):
    class Reads:
        calls = []

        def json(self, task, system, content, schema):
            return reading if task == "gr_notes" else None
    return process(invoice(), receipts=[receipt().model_copy(update={"notes": note})], llm=Reads())[0]


def test_the_model_cannot_clear_a_warning_in_a_delivery_note():
    r = _with_note("12 units rejected", indicates_shortfall=False, units_not_received=None, explanation="fine")
    assert outcome(r) == (EC.E03, Action.ESCALATE)
    assert any("12 units rejected" in f and "AI model" in f for f in r.brief.what_i_found)


def test_the_model_can_still_add_a_warning_the_keywords_miss():
    r = _with_note("Only got ten of the twelve", indicates_shortfall=True, units_not_received=2, explanation="two short")
    assert outcome(r) == (EC.E03, Action.ESCALATE)


def test_a_note_both_agree_is_fine_is_approved():
    r = _with_note("Delivered in full", indicates_shortfall=False, units_not_received=None, explanation="fine")
    assert outcome(r) == (EC.CLEAN, Action.AUTO_APPROVE)


# ------------------------------------------------------------------ found by the independent v2 held-out set
# These were wrongly approved by commit 4e4f7be on eval/v2 held-out cases. Fixed after seeing them, so the
# post-fix held-out score is no longer an unbiased estimate (eval/v2/REPORT.md).


def test_line_prices_that_offset_each_other_are_not_approved():
    """v2 price-10: each line is off the PO price, in opposite directions, so the total still matches."""
    r, = process(invoice(lines=(("Widget", 10, 105), ("Gadget", 5, 30))))
    assert r.invoice_number and outcome(r)[1] == Action.ESCALATE
    assert any(d.check == "offsetting_prices" for d in r.validation.discrepancies)


def test_goods_received_before_they_were_ordered_are_not_approved():
    """v2 conflicting_evidence-05: a receipt dated before the PO is a data error or a retrospective PO."""
    early = receipt().model_copy(update={"receipt_date": date(2025, 12, 20)})
    r, = process(invoice(), receipts=[early])
    assert outcome(r)[1] == Action.ESCALATE


@pytest.mark.parametrize("note", ["Quarantined pending QA inspection. Do not pay until QA sign-off.",
                                  "On hold: awaiting inspection", "Disputed with supplier"])
def test_delivery_notes_that_say_not_to_pay_are_not_approved(note):
    """v2 conflicting_evidence-03."""
    r, = process(invoice(), receipts=[receipt().model_copy(update={"notes": note})])
    assert outcome(r)[1] == Action.ESCALATE


# ------------------------------------------------------------------ brief 004: checks that did not run (D-25)


def test_no_po_lists_po_checks_as_not_checked():
    r, = process(invoice(ref=None, supplier_name="Unrelated Trading Ltd"))
    assert r.match.matched_po is None
    skipped = {s.check: s.reason for s in r.validation.checks_not_performed}
    assert {"po_status", "amount", "quantity", "goods_receipt"} <= skipped.keys()
    assert set(skipped.values()) == {"no purchase order matched"}


def test_no_goods_receipt_lists_receipt_checks_as_not_checked():
    r, = process(invoice(), receipts=[])
    skipped = {s.check: s.reason for s in r.validation.checks_not_performed}
    assert skipped["goods_receipt"] == "no goods receipt found" and "amount" not in skipped
    full, = process(invoice())
    assert full.validation.checks_not_performed == []


@pytest.mark.parametrize("threshold", [0.95, 0.85, 0.5, 0.0])
def test_no_auto_approval_when_a_required_check_did_not_run_even_with_loose_thresholds(threshold):
    """Before D-25 a lowered threshold (the sandbox offers 85%) approved an invoice nobody had received."""
    loose = S.model_copy(update={"auto_approve_confidence": threshold})
    r, = process(invoice(), receipts=[], settings=loose)
    assert outcome(r)[1] == Action.ESCALATE
    assert "could not run" in r.classification.rationale


# ------------------------------------------------------------------ D-28: from the final finance-ops review


def test_an_agent_approval_limit_stops_large_automatic_approvals():
    big = invoice(lines=(("Widget", 100, 100), ("Gadget", 5, 40)))
    pos, grs = [po(lines=(("Widget", 100, 100), ("Gadget", 5, 40)))], [receipt((("Widget", 100), ("Gadget", 5)))]
    r, = process(big, pos=pos, receipts=grs)
    assert outcome(r)[1] == Action.AUTO_APPROVE  # today's default: no limit on the agent
    capped = S.model_copy(update={"agent_approval_limit": D(10000)})
    r, = process(big, pos=pos, receipts=grs, settings=capped)
    assert outcome(r)[1] == Action.ESCALATE and "limit for the agent" in r.classification.rationale


def test_a_resubmission_after_a_person_rejected_it_is_never_auto_rejected():
    from app.agent.pipeline import InvoiceAgent
    from app.agent.tools import DataStore
    agent = InvoiceAgent(DataStore([po()], [receipt()]), S, None)
    agent.store.record("B-1/DOC-1", invoice("INV-9"), po())
    agent.store.processed[-1].rejected_by_person = True
    r = agent.process(invoice("INV-9"), "DOC-2")
    assert outcome(r) == (EC.E04, Action.ESCALATE)
    assert "corrected resubmission" in r.validation.discrepancies[0].detail
