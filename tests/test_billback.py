"""Brief 005: the billback auditor scenario (tasks 5 and 6 of the research brief)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import RunMode, Settings
from scenarios.str_billback.checks import CHECKS, audit
from scenarios.str_billback.explain import explain_charge
from scenarios.str_billback.generate import build


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl")))


def test_every_seeded_problem_is_flagged_and_no_clean_record_is():
    ds = build()
    items = audit(ds, Settings())
    found = {(f.check, e) for i in items for f in i.findings for e in f.evidence}
    for record, problem in ds.seeded.items():
        if problem == "unverifiable":
            assert next(i for i in items if i.id == record).status == "not_checked"
        else:
            assert (problem, record) in found, (record, problem)
    seeded_subjects = set(ds.seeded) | {e.id for e in ds.expenses
                                        if f"C-{e.id[2:]}" in ds.seeded}
    assert all(i.status == "clean" for i in items if i.id not in seeded_subjects)
    assert {f.check for i in items for f in i.findings} == set(CHECKS)  # every check type is exercised


def test_the_headline_case_is_stated_in_money():
    items = {i.id: i for i in audit(build(), Settings())}
    boiler = items["E-019"]
    assert boiler.findings[0].title == "£250.00 above the agreed quote" and boiler.at_stake == 250


def test_a_check_that_could_not_run_is_said_so_never_passed():
    items = {i.id: i for i in audit(build(), Settings())}
    assert items["E-005"].not_checked[0].reason == "no vendor invoice attached"
    assert not any("invoice" in p.lower() for p in items["E-005"].passed)


def test_no_figure_in_an_owner_explanation_is_invented():
    ds = build()
    for item in audit(ds, Settings()):
        x = explain_charge(ds, item)
        if x is None:
            continue
        record_figures = {f.strip("£") for f in x.figures}
        for n in re.findall(r"£[\d,]+\.\d\d|\d+%", x.text):
            assert n.strip("£") in record_figures, (item.id, n)
    # A model rewording that adds a number is discarded; the template stands.
    item = next(i for i in audit(ds, Settings()) if i.id == "E-002")
    assert explain_charge(ds, item, llm=lambda t: t + " You saved £40.00.").source == "template"
    assert explain_charge(ds, item, llm=lambda t: t.replace("carried out", "done")).source == "ai"


def test_unverified_items_are_stated_in_the_owner_explanation():
    ds = build()
    item = next(i for i in audit(ds, Settings()) if i.id == "E-005")
    x = explain_charge(ds, item)
    assert "Not yet verified: no vendor invoice attached." in x.text and "invoice BW" not in x.text


def test_a_mismatched_invoice_is_not_described_as_agreeing():
    ds = build()
    item = next(i for i in audit(ds, Settings()) if i.id == "E-009")
    text = explain_charge(ds, item).text
    assert "The cost recorded is £50.00." in text and "bills" not in text


def test_flagged_records_need_a_note_and_corrections_need_an_amount(client):
    assert client.post("/billback/items/E-019/review", json={"decision": "approve", "analyst": "M"}).status_code == 422
    assert client.post("/billback/items/E-019/review",
                       json={"decision": "correct", "analyst": "M", "note": "Pay the quote"}).status_code == 422
    ok = client.post("/billback/items/E-019/review",
                     json={"decision": "correct", "analyst": "M", "note": "Pay the quote", "corrected_amount": "950"})
    assert ok.status_code == 201 and ok.json()["actor_type"] == "person" and ok.json()["settings_version"]


def test_an_owner_explanation_cannot_be_approved_until_its_flag_is_resolved(client):
    charge = next(c for c in client.get("/billback").json()["owner_charges"] if c["itemId"] == "E-006")
    assert charge["unresolved"]
    assert client.post(f"/billback/charges/{charge['chargeId']}/explanation",
                       json={"decision": "approve", "analyst": "M"}).status_code == 409
    client.post("/billback/items/E-006/review", json={"decision": "correct", "analyst": "M",
                                                       "note": "Agreement says 10%", "corrected_amount": "121.00"})
    edited = client.post(f"/billback/charges/{charge['chargeId']}/explanation",
                         json={"decision": "edit", "analyst": "M", "text": "Corrected to the agreed 10% fee."})
    assert edited.status_code == 201
    view = next(c for c in client.get("/billback").json()["owner_charges"] if c["chargeId"] == charge["chargeId"])
    assert view["state"] == "edit" and view["text"] == "Corrected to the agreed 10% fee."
    assert len(client.get("/billback/audit").json()) == 2


def test_the_scenario_is_separate_and_can_be_switched_off(tmp_path):
    off = TestClient(create_app(Settings(mode=RunMode.OFFLINE, review_log_path=tmp_path / "r.jsonl",
                                         billback_demo_enabled=False)))
    assert off.get("/billback").status_code == 404
    import ast
    from pathlib import Path
    for f in Path("scenarios/str_billback").glob("*.py"):  # never imports the AP pipeline
        tree = ast.parse(f.read_text())
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        assert not any(m.startswith("app.agent") for m in mods), f


def test_a_correction_makes_the_owner_explanation_stale_until_edited(client):
    """Final review: after correcting £1,200 to £950 the explanation still said £1,320 and could be approved."""
    client.post("/billback/items/E-019/review", json={"decision": "correct", "analyst": "M", "note": "Pay the quote",
                                                       "corrected_amount": "950"})
    charge = next(c for c in client.get("/billback").json()["owner_charges"] if c["itemId"] == "E-019")
    assert any("edit the explanation" in u for u in charge["unresolved"])
    assert client.post(f"/billback/charges/{charge['chargeId']}/explanation",
                       json={"decision": "approve", "analyst": "M"}).status_code == 409
    text = "Boiler repair at The Old Mill, at the agreed quote of £950.00 plus a 10% markup of £95.00: £1,045.00."
    client.post(f"/billback/charges/{charge['chargeId']}/explanation", json={"decision": "edit", "analyst": "M", "text": text})
    assert client.post(f"/billback/charges/{charge['chargeId']}/explanation",
                       json={"decision": "approve", "analyst": "N"}).status_code == 201
    after = next(c for c in client.get("/billback").json()["owner_charges"] if c["itemId"] == "E-019")
    assert after["state"] == "approve" and after["text"] == text and after["edited_by"] == "M"
