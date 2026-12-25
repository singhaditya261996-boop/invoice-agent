"""The review workflow (brief 003): decisions, history, approval authority, persistence and exports."""

from datetime import date
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app import reasons
from app.api.main import create_app
from app.config import RunMode, Settings
from tests.test_payment_safety import invoice, po, process, receipt


@pytest.fixture
def settings(tmp_path):
    return Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "reviews.jsonl")


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


def property_batch(client):
    return client.post("/batches/demo", json={"dataset": "property"}).json()["id"]


def decide(client, bid, doc, **body):
    return client.post(f"/batches/{bid}/results/{doc}/review", json={"analyst": "A. Analyst"} | body)


def test_property_demo_shows_the_headline_discrepancy(client):
    bid = property_batch(client)
    detail = client.get(f"/batches/{bid}/results/PM-02").json()
    assert detail["reason"] == "£250.00 above the PO" and detail["difference"] == "250.00"
    assert any("Deep clean" in c["label"] and c["outcome"] == "failed" for c in detail["checks"])
    assert client.get(f"/batches/{bid}").json()["domain"] == "property"


def test_an_analyst_cannot_approve_above_the_po_but_an_approver_can(client):
    bid = property_batch(client)
    denied = decide(client, bid, "PM-02", decision="approve", note="ok")
    assert denied.status_code == 403 and "approver" in denied.json()["detail"]
    sent = decide(client, bid, "PM-02", decision="send_to_approver", note="Deep clean not on rate card")
    assert sent.status_code == 201
    assert client.get(f"/batches/{bid}/results/PM-02").json()["status"] == "with_approver"
    ok = decide(client, bid, "PM-02", decision="approve", analyst="R. Patel", role="approver", note="Guest request")
    assert ok.status_code == 201 and ok.json()["role"] == "approver"


def test_the_person_who_sent_it_cannot_approve_it(client):
    bid = property_batch(client)
    decide(client, bid, "PM-05", decision="send_to_approver", analyst="R. Patel")
    same = decide(client, bid, "PM-05", decision="approve", analyst="r. patel", role="approver")
    assert same.status_code == 403 and "cannot also approve" in same.json()["detail"]


@pytest.mark.parametrize("decision", ["reject", "hold", "request_credit_note"])
def test_decisions_that_stop_payment_need_a_note(client, decision):
    bid = property_batch(client)
    assert decide(client, bid, "PM-04", decision=decision).status_code == 422
    assert decide(client, bid, "PM-04", decision=decision, note="Rate not agreed").status_code == 201


def test_every_decision_is_kept_and_exported(client):
    bid = property_batch(client)
    decide(client, bid, "PM-04", decision="hold", note="Asked Brightwater about the rate")
    decide(client, bid, "PM-04", decision="request_credit_note", note="Rate card says £55")
    detail = client.get(f"/batches/{bid}/results/PM-04").json()
    assert [h["decision"] for h in detail["history"]] == ["hold", "request_credit_note"]
    assert detail["status"] == "waiting"
    csv = client.get(f"/batches/{bid}/decisions", params={"format": "csv"}).text
    assert csv.count("PM-04") == 2 and "Asked Brightwater" in csv


def test_a_double_click_records_one_decision(client):
    bid = property_batch(client)
    for _ in range(3):
        decide(client, bid, "PM-04", decision="hold", note="Same click")
    assert len(client.get(f"/batches/{bid}/results/PM-04").json()["history"]) == 1


def test_batches_and_decisions_survive_a_restart(settings):
    first = TestClient(create_app(settings))
    bid = property_batch(first)
    decide(first, bid, "PM-04", decision="hold", note="Before restart")
    again = TestClient(create_app(settings))
    detail = again.get(f"/batches/{bid}/results/PM-04").json()
    assert detail["history"][0]["note"] == "Before restart"
    # The duplicate history is rebuilt too: the resubmitted invoice is still caught after a restart.
    resent = again.post(f"/batches/{bid}/invoices", json={"invoice": first.get(
        f"/batches/{bid}/results/PM-06").json()["result"]["extraction"]["invoice"]}).json()
    assert resent["result"]["classification"]["code"] == "E04"


def test_queue_can_be_sorted_by_due_date_and_filtered_by_status(client):
    bid = property_batch(client)
    rows = client.get(f"/batches/{bid}/results", params={"sort": "due", "status": "to_decide"}).json()
    assert rows and all(r["status"] == "to_decide" for r in rows)
    assert [r["due_date"] for r in rows] == sorted(r["due_date"] for r in rows)
    assert client.get(f"/batches/{bid}").json()["counts"]["to_decide"] == len(rows)


def test_a_request_cannot_switch_on_paid_live_mode(client):
    assert client.post("/batches/demo", json={"mode": "live", "limit": 2}).status_code == 403


def test_exports_do_not_let_invoice_text_run_as_a_spreadsheet_formula(client):
    bad = invoice("=HYPERLINK(\"http://x\")")
    body = {"purchase_orders": [po().model_dump(mode="json")], "goods_receipts": [receipt().model_dump(mode="json")],
            "invoices": [{"invoice": bad.model_dump(mode="json")}]}
    bid = client.post("/batches", json=body).json()["id"]
    assert "'=HYPERLINK" in client.get(f"/batches/{bid}/audit", params={"format": "csv"}).text


def test_config_names_the_model_that_actually_answers(tmp_path):
    demo = Settings(mode=RunMode.DEMO, llm_provider="google", google_model="gemini-3-flash-preview",
                    review_log_path=tmp_path / "r.jsonl")
    config = TestClient(create_app(demo)).get("/config").json()
    assert config["llm_model"] == "gemini-3-flash-preview" and config["llm_replayed"] is True


# ------------------------------------------------------------------ plain-language views (app/reasons.py)


def test_a_missing_goods_receipt_is_not_shown_as_a_passed_check():
    r, = process(invoice(), receipts=[])
    receipt_checks = [c for c in reasons.checks(r) if c["source"] == "no goods receipt found"]
    assert receipt_checks and all(c["outcome"] == "not_checked" for c in receipt_checks)
    assert not any(c["outcome"] == "passed" and "receipt" in c["label"].lower() for c in reasons.checks(r))


def test_a_uniform_price_rise_is_named():
    r, = process(invoice(lines=(("Widget", 10, "113.09"), ("Gadget", 5, "45.236"))))
    assert any("Every line is priced +13.09%" in p for p in reasons.patterns(r))


def test_large_invoices_need_an_approver_even_when_clean():
    big = invoice(lines=(("Widget", 100, 100), ("Gadget", 5, 40)))
    r, = process(big, pos=[po(lines=(("Widget", 100, 100), ("Gadget", 5, 40)))],
                 receipts=[receipt((("Widget", 100), ("Gadget", 5)))])
    assert "limit" in reasons.needs_approver(r, Settings())


@pytest.mark.parametrize("note", ["Wrong colour supplied, will be replaced", "Only got 10 of the 12",
                                  "2 cartons crushed, refused"])
def test_delivery_notes_that_report_a_problem_are_caught_without_a_model(note):
    r, = process(invoice(), receipts=[receipt().model_copy(update={"notes": note})])
    assert r.classification.action.value == "escalate"


def test_an_invoice_without_a_number_is_not_approved():
    r, = process(invoice(number=" "))
    assert r.classification.action.value == "escalate" and reasons.headline(r)[0] == "Invoice details incomplete"


def test_zero_rated_lines_get_advice_to_confirm_not_to_add_vat():
    r, = process(invoice(tax_amount=D(0), total_amount=D(1200),
                         line_items=[l.model_copy(update={"tax": D(0)}) for l in invoice().line_items]))
    assert "zero-rated" in r.brief.recommended_action


def test_the_suggested_next_step_comes_from_rules_and_fits_the_problem(client):
    bid = property_batch(client)
    suggested = {d: client.get(f"/batches/{bid}/results/{d}").json()["recommended"]
                 for d in ("PM-01", "PM-02", "PM-07", "PM-08", "PM-09")}
    # A sole trader charging no VAT may be right: hold and check, don't demand a corrected invoice.
    assert suggested == {"PM-01": "approve", "PM-02": "request_credit_note", "PM-07": "reject",
                         "PM-08": "hold", "PM-09": "hold"}


def test_the_property_example_can_be_switched_off(tmp_path):
    off = Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl", property_demo_enabled=False)
    c = TestClient(create_app(off))
    assert c.post("/batches/demo", json={"dataset": "property"}).status_code == 404
    assert c.get("/config").json()["property_demo_enabled"] is False
