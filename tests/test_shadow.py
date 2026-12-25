"""Shadow mode (brief 002, D-17): the agent proposes, analysts decide, and the two are compared."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agent.pipeline import InvoiceAgent
from app.agent.tools import DataStore
from app.api.main import create_app
from app.config import RunMode, Settings
from app.models import Action
from data.generator.dataset import Dataset
from data.generator.generate import DEFAULT_OUT

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(DEFAULT_OUT)


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "reviews.jsonl")))


def batch(client, shadow, **body):
    """A 24-invoice sample (27 once duplicate originals are added), covering every exception type."""
    return client.post("/batches/demo", json={"mode": "offline", "input": "structured", "limit": 24,
                                              "shadow_mode": shadow} | body).json()["id"]


def rows(client, bid):
    return client.get(f"/batches/{bid}/results", params={"limit": 1000}).json()


def proposed(client, bid, action):
    return [r for r in rows(client, bid) if r["proposed_action"] == action]


def review(client, bid, doc, **body):
    return client.post(f"/batches/{bid}/results/{doc}/review", json={"analyst": "A. Analyst"} | body)


# S.1
def test_shadow_mode_is_off_by_default(client):
    assert Settings().shadow_mode is False
    bid = client.post("/batches/demo", json={"limit": 24}).json()["id"]
    assert client.get(f"/batches/{bid}").json()["shadow_mode"] is False
    assert any(r["action"] != "escalate" for r in rows(client, bid))
    assert all(r["proposed_action"] is None for r in rows(client, bid))
    assert client.get(f"/batches/{bid}/shadow").status_code == 409


# S.2
def test_shadow_batch_decides_nothing_automatically(client):
    bid = batch(client, True)
    summary = client.get(f"/batches/{bid}").json()
    assert summary["shadow_mode"] and summary["processed"] == summary["pending_review"] == 27
    assert {r["action"] for r in rows(client, bid)} == {"escalate"}
    d = client.get(f"/batches/{bid}/dashboard").json()
    assert d["straight_through_rate"] == 0 and d["by_action"] == {"escalate": 27}


def test_shadow_mode_over_the_full_dataset_proposes_the_expected_actions(ds):
    agent = InvoiceAgent(DataStore(ds.purchase_orders, ds.goods_receipts),
                         Settings(mode=RunMode.OFFLINE, shadow_mode=True))
    results = agent.process_batch([(d.doc_id, d.invoice) for d in ds.invoices])
    labels = {l.doc_id: l for l in ds.labels}
    assert {r.classification.action for r in results} == {Action.ESCALATE}
    assert all(r.classification.proposed_action == labels[r.doc_id].action for r in results)
    assert all(r.classification.code == labels[r.doc_id].code for r in results)


# S.3
def test_shadow_proposals_match_what_the_agent_would_have_done(client):
    decided = {r["doc_id"]: r for r in rows(client, batch(client, False))}
    bid = batch(client, True)
    shadowed = {r["doc_id"]: r for r in rows(client, bid)}
    assert {d: (r["proposed_action"], r["confidence"]) for d, r in shadowed.items()} == \
        {d: (r["action"], r["confidence"]) for d, r in decided.items()}
    audit = client.get(f"/batches/{bid}/audit").json()
    assert all(a["action"] == "escalate" and a["proposed_action"] == decided[a["doc_id"]]["action"] for a in audit)
    assert "proposed_action" in client.get(f"/batches/{bid}/audit", params={"format": "csv"}).text.splitlines()[0]


def test_unreadable_invoices_have_no_proposal_and_are_counted_separately(client):
    bid = batch(client, True, input="documents")  # offline: no model to read documents, so all go to manual entry
    rs = rows(client, bid)
    assert all(r["proposed_action"] is None and r["code"] is None for r in rs)
    report = client.get(f"/batches/{bid}/shadow").json()
    assert (report["with_proposal"], report["without_proposal"]) == (0, len(rs))


# S.4
def test_shadow_reviews_record_agreement_without_becoming_overrides(client):
    bid = batch(client, True)
    agree, disagree, reclassify = proposed(client, bid, "auto_approve")[:3]

    ok = review(client, bid, agree["doc_id"], decision="approve").json()
    assert ok["agrees_with_proposal"] is True and not ok["is_override"]

    # The agent decided nothing, so rejecting its proposal reverses nothing: no reason code needed.
    no = review(client, bid, disagree["doc_id"], decision="reject", note="Not ordered")
    assert no.status_code == 201
    assert no.json()["agrees_with_proposal"] is False and not no.json()["is_override"]

    # Changing the classification is still an override, and still needs a reason (D-05, D-12).
    other = "E02" if reclassify["code"] != "E02" else "E01"
    assert review(client, bid, reclassify["doc_id"], decision="approve", new_code=other).status_code == 422
    changed = review(client, bid, reclassify["doc_id"], decision="approve", new_code=other,
                     reason="wrong_exception_category").json()
    assert changed["is_override"] and changed["agrees_with_proposal"] is False

    # A proposed escalation asked for a person; any decision carries it out.
    escalation = proposed(client, bid, "escalate")[0]
    assert review(client, bid, escalation["doc_id"], decision="hold", note="Asked supplier").json()["agrees_with_proposal"] is True


# S.5
def test_shadow_report_counts_agreement_and_lists_what_would_have_gone_wrong(client):
    bid = batch(client, True)
    approvals, rejections = proposed(client, bid, "auto_approve"), proposed(client, bid, "auto_reject")
    review(client, bid, approvals[0]["doc_id"], decision="approve")
    review(client, bid, approvals[1]["doc_id"], decision="reject", note="Price not agreed")
    review(client, bid, approvals[2]["doc_id"], decision="hold", note="Checking")  # counts until resolved
    review(client, bid, rejections[0]["doc_id"], decision="approve", role="approver", note="Not a duplicate")

    report = client.get(f"/batches/{bid}/shadow").json()
    assert (report["with_proposal"], report["reviewed"], report["agreed"]) == (27, 4, 1)
    by_action = {r["key"]: r for r in report["by_action"]}
    assert (by_action["auto_approve"]["reviewed"], by_action["auto_approve"]["agreed"]) == (3, 1)
    assert by_action["auto_reject"]["agreement_rate"] == 0
    assert by_action["escalate"]["reviewed"] == 0 and by_action["escalate"]["agreement_rate"] is None
    assert {r["key"] for r in report["by_category"]} >= {approvals[0]["code"], rejections[0]["code"]}

    assert {c["doc_id"] for c in report["would_have_paid"]} == {approvals[1]["doc_id"], approvals[2]["doc_id"]}
    assert Decimal(report["would_have_paid_total"]) == sum(Decimal(a["total_amount"]) for a in approvals[1:3])
    assert [c["doc_id"] for c in report["would_have_rejected"]] == [rejections[0]["doc_id"]]


# S.6
def test_policy_sandbox_reports_proposals_on_a_shadowed_batch(client):
    normal, shadowed = batch(client, False), batch(client, True)
    keys = ("before", "after", "newly_autonomous", "newly_escalated")
    for body in ({}, {"auto_resolvable": ["E01", "E03", "E04"]}, {"auto_approve_confidence": 0.99}):
        a = client.post(f"/batches/{normal}/simulate", json=body).json()
        b = client.post(f"/batches/{shadowed}/simulate", json=body).json()
        assert [a[k] for k in keys] == [b[k] for k in keys], body
    assert b["before"]["by_action"].get("auto_approve")  # proposals, not the all-escalate executed actions
    widened = client.post(f"/batches/{shadowed}/simulate", json={"auto_resolvable": ["E01", "E03", "E04"]}).json()
    assert widened["newly_autonomous"] > 0


# S.7
def test_hosted_demo_batch_is_not_shadowed():
    demo = ROOT / "app" / "frontend" / "public" / "demo"
    assert json.loads((demo / "batch.json").read_text())["shadow_mode"] is False
    assert all(r["proposed_action"] is None for r in json.loads((demo / "results.json").read_text()))
