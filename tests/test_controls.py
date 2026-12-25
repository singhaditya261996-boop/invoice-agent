"""Brief 004: audit actors, rule versions, the controller summary, and cross-batch duplicates."""

from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import RunMode, Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "reviews.jsonl")


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


def demo(client, n=40):
    return client.post("/batches/demo", json={"mode": "offline", "input": "structured", "limit": n}).json()["id"]


def test_settings_version_is_stable_and_changes_with_settings():
    a, b = Settings(), Settings()
    looser = Settings(default_tolerance=a.default_tolerance.model_copy(update={"pct": D("0.02")}))
    assert a.settings_version == b.settings_version and a.policy_version == b.policy_version
    assert looser.settings_version != a.settings_version and looser.policy_version != a.policy_version
    # Where files are kept does not change a decision, so it does not change the version.
    assert Settings(review_log_path="/elsewhere/r.jsonl").settings_version == a.settings_version


def test_audit_rows_carry_not_checked_actor_and_versions(client, settings):
    bid = demo(client)
    rows = client.get(f"/batches/{bid}/audit").json()
    assert all(r["settings_version"] == settings.settings_version and r["policy_version"] for r in rows)
    assert {r["actor_type"] for r in rows} == {"agent"}
    assert any(r["checks_not_performed"] for r in rows) and any(r["checks_not_performed"] == "" for r in rows)
    escalated = next(r for r in rows if r["action"] == "escalate" and r["code"] not in ("E02",))
    client.post(f"/batches/{bid}/results/{escalated['doc_id']}/review",
                json={"decision": "hold", "analyst": "A. Analyst", "note": "Asked the supplier"})
    row = next(r for r in client.get(f"/batches/{bid}/audit").json() if r["doc_id"] == escalated["doc_id"])
    assert row["actor_type"] == "person" and row["agent_decision"] == "escalate"
    assert row["person_decision"] == "hold" and row["person_role"] == "analyst"


def test_controller_summary_matches_the_dashboard(client):
    bid = demo(client)
    s = client.get(f"/batches/{bid}/controller-summary").json()
    d = client.get(f"/batches/{bid}/dashboard").json()
    assert s["invoices"] == d["invoices"] == sum(s["by_code_and_action"].values())
    assert s["auto_approved"] == d["by_action"].get("auto_approve", 0)
    assert s["escalated"] == d["by_action"].get("escalate", 0)
    assert s["not_covered"]
    csv = client.get(f"/batches/{bid}/controller-summary", params={"format": "csv"}).text
    assert csv.startswith("section,item,value") and "not covered by this log" in csv


# ------------------------------------------------------------------ D-26: duplicates across batches

from tests.test_payment_safety import invoice, po, receipt  # noqa: E402


def upload(client, *invoices, pos=None, receipts=None):
    body = {"purchase_orders": [p.model_dump(mode="json") for p in (pos or [po()])],
            "goods_receipts": [g.model_dump(mode="json") for g in (receipts or [receipt()])],
            "invoices": [{"invoice": i.model_dump(mode="json")} for i in invoices]}
    bid = client.post("/batches", json=body).json()["id"]
    return bid, client.get(f"/batches/{bid}/results").json()


def test_a_resent_invoice_in_a_later_batch_is_caught(client, settings):
    first, rows = upload(client, invoice("INV-500"))
    assert rows[0]["action"] == "auto_approve"
    second, rows = upload(client, invoice("INV-500"))
    assert rows[0]["code"] == "E04" and rows[0]["action"] != "auto_approve"
    detail = client.get(f"/batches/{second}/results/{rows[0]['doc_id']}").json()
    assert first in detail["result"]["validation"]["discrepancies"][0]["reference_value"]
    # Still caught after a restart: the history is rebuilt from the saved batches.
    _, rows = upload(TestClient(create_app(settings)), invoice("INV-500"))
    assert rows[0]["code"] == "E04"


def test_demo_replays_do_not_flag_each_other(client):
    a, b = demo(client, 10), demo(client, 10)
    codes = [r["code"] for r in client.get(f"/batches/{b}/results").json()]
    assert codes == [r["code"] for r in client.get(f"/batches/{a}/results").json()]


def test_cross_batch_checks_can_be_switched_off(tmp_path):
    off = Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl", cross_batch_duplicates=False)
    c = TestClient(create_app(off))
    upload(c, invoice("INV-600"))
    _, rows = upload(c, invoice("INV-600"))
    assert rows[0]["code"] != "E04"


def test_recurring_monthly_bills_are_not_duplicates(tmp_path):
    """Same PO and amount each month, new invoice number: a recurring bill (research AP-003 to AP-005)."""
    from datetime import date
    monthly = po(lines=(("Cleaning service, monthly", 1, 400),), number="PO-1")
    monthly = monthly.model_copy(update={"total_amount": D(4800)})  # a year of monthly bills
    service = receipt((("Cleaning service, monthly", 1),))
    bills = [invoice(f"CLN-{m}", lines=(("Cleaning service, monthly", 1, 400),), on=date(2026, m, 1), ref="PO-1")
             for m in (1, 2, 3)]
    on = Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl", recognise_recurring_bills=True)
    c = TestClient(create_app(on))
    bid, rows = upload(c, *bills, pos=[monthly], receipts=[service])
    assert "E04" not in [r["code"] for r in rows]
    for r in rows:
        found = c.get(f"/batches/{bid}/results/{r['doc_id']}").json()["result"]["validation"]["discrepancies"]
        assert not any(d["check"] == "duplicate" for d in found)
    # They still go to a person: each bill is a part of a blanket PO, which the engine does not settle alone (D-19).
    assert all(r["action"] == "escalate" for r in rows)
    # Off (the default), the warning stays but says what it probably is.
    default = Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "default" / "d.jsonl")
    c = TestClient(create_app(default))
    bid, rows = upload(c, *bills, pos=[monthly], receipts=[service])
    assert rows[1]["code"] == "E04" and rows[1]["action"] == "escalate"
    found = c.get(f"/batches/{bid}/results/{rows[1]['doc_id']}").json()["result"]["validation"]["discrepancies"]
    assert any(d["check"] == "duplicate" and "recurring bill" in d["detail"] for d in found)
    # An exact resend is still a duplicate, recurring recognition or not.
    _, rows = upload(TestClient(create_app(on)), bills[0], bills[0], pos=[monthly], receipts=[service])
    assert rows[1]["code"] == "E04"


def test_dashboard_counts_duplicate_flags_and_what_people_did(client):
    bid, rows = upload(client, invoice("INV-700"), invoice("INV-700"))
    dup = next(r for r in rows if r["code"] == "E04")
    d = client.get(f"/batches/{bid}/dashboard").json()
    assert d["duplicate_flags"] == 1
    if dup["action"] == "escalate":
        client.post(f"/batches/{bid}/results/{dup['doc_id']}/review",
                    json={"decision": "reject", "analyst": "A. Analyst", "note": "Resent copy"})
        assert client.get(f"/batches/{bid}/dashboard").json()["duplicate_flags_confirmed"] == 1


def test_an_invoice_added_to_an_older_batch_is_checked_against_newer_ones(client):
    """Final review: B approved INV-900, then INV-900 added to the older batch A was approved again."""
    a, _ = upload(client, invoice("INV-899", supplier_name="Unrelated Trading Ltd", ref=None))
    b, rows = upload(client, invoice("INV-900"))
    assert rows[0]["action"] == "auto_approve"
    added = client.post(f"/batches/{a}/invoices", json={"invoice": invoice("INV-900").model_dump(mode="json")}).json()
    assert added["result"]["classification"]["code"] == "E04"
    assert added["result"]["classification"]["action"] != "auto_approve"


def test_a_person_rejecting_an_invoice_protects_its_resubmission_in_a_later_batch(client):
    a, rows = upload(client, invoice("INV-910", ref=None))
    client.post(f"/batches/{a}/results/{rows[0]['doc_id']}/review",
                json={"decision": "reject", "analyst": "A. Analyst", "note": "No PO quoted"})
    _, rows = upload(client, invoice("INV-910"))
    assert rows[0]["code"] == "E04" and rows[0]["action"] == "escalate"


def test_an_exact_resend_stays_a_duplicate_with_recurring_recognition_on(tmp_path):
    """Final review: with recognition on, an exact resend lost its flag because only the first match was read."""
    from datetime import date
    monthly = po(lines=(("Cleaning service, monthly", 1, 400),), number="PO-1").model_copy(update={"total_amount": D(4800)})
    service = receipt((("Cleaning service, monthly", 1),))
    jan = invoice("CLN-1", lines=(("Cleaning service, monthly", 1, 400),), on=date(2026, 1, 1), ref="PO-1")
    feb = invoice("CLN-2", lines=(("Cleaning service, monthly", 1, 400),), on=date(2026, 2, 1), ref="PO-1")
    on = Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl", recognise_recurring_bills=True)
    _, rows = upload(TestClient(create_app(on)), jan, feb, feb, pos=[monthly], receipts=[service])
    assert rows[2]["code"] == "E04"
