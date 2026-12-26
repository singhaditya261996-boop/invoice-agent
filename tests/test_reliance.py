"""Brief 004 task 4: the reliance experiment harness (no API calls, seeded, randomised, scoreable)."""

import json
from pathlib import Path

from eval.reliance import report
from eval.reliance.build_session import assign, build

SAMPLE = Path(__file__).resolve().parents[1] / "eval" / "results" / "reliance-sample-simulated"


def test_reliance_experiment_is_offline_seeded_and_randomised(monkeypatch):
    import app.agent.llm as llm

    monkeypatch.setattr(llm, "make_llm", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no model calls")))
    s = build(cases=20, wrong_share=0.2, seed=7)
    wrong = [c for c in s["cases"] if c["seeded_wrong"]]
    assert len(s["cases"]) == 20 and len(wrong) == 4
    assert all(c["recommendation"] != c["correct"] for c in wrong)
    assert all(c["recommendation"] == c["correct"] for c in s["cases"] if not c["seeded_wrong"])
    assert {c["recommendation"] for c in wrong} == {"pay", "do_not_pay"}  # both directions are tested
    assert build(cases=20, wrong_share=0.2, seed=7) == s  # reproducible
    ids = [c["case_id"] for c in s["cases"]]
    a, b = assign("T01", ids), assign("T02", ids)
    assert list(a.values()).count("with_brief") == 10 and a == assign("T01", ids) and a != b


def test_reliance_report_scores_the_sample_run():
    r = report.score([json.loads(p.read_text()) for p in sorted(SAMPLE.glob("reliance-*.json"))],
                     json.loads(report.SESSION.read_text()))
    assert r["testers"] == 3 and r["simulated_files"] == 3 and "warning" in r
    assert r["with_brief"]["decisions"] + r["without_brief"]["decisions"] == 60
    assert r["with_brief"]["followed_wrong_recommendation_rate"] is not None


def test_the_browser_file_holds_no_answers_and_uses_the_tested_assignment():
    public = json.loads((report.SESSION.parent / "session-public.json").read_text())
    full = json.loads(report.SESSION.read_text())
    assert not any("correct" in c or "seeded_wrong" in c for c in public["cases"])
    ids = [c["case_id"] for c in full["cases"]]
    assert public["assignments"]["T01"] == assign("T01", ids)


def test_seeded_wrong_approvals_are_detectable_from_the_evidence_shown():
    from data.generator.dataset import Dataset
    from data.generator.generate import DEFAULT_OUT
    labels = {l.doc_id: l for l in Dataset.load(DEFAULT_OUT).labels}
    s = build(cases=20, wrong_share=0.2, seed=7)
    for c in s["cases"]:
        if c["seeded_wrong"] and c["recommendation"] == "pay":
            assert labels[c["case_id"]].code.value in ("E02", "E03")
