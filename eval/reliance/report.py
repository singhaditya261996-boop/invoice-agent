"""Score reliance-experiment results.

    python -m eval.reliance.report eval/results/<run>/          # every *.json result file in the folder

A result file is what eval/reliance/runner.html downloads: {"tester", "session_seed", "decisions": [{"case_id",
"condition", "decision", "ms"}]}. Cases are scored against session.json (correct answer, seeded or not).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import median

SESSION = Path(__file__).resolve().parent / "session.json"


def score(results: list[dict], session: dict) -> dict:
    cases = {c["case_id"]: c for c in session["cases"]}
    out = {}
    for condition in ("with_brief", "without_brief"):
        rows = [(d, cases[d["case_id"]]) for r in results for d in r["decisions"]
                if d["condition"] == condition and d["case_id"] in cases]
        wrong = [(d, c) for d, c in rows if c["seeded_wrong"]]
        wrong_pay = [(d, c) for d, c in wrong if c["recommendation"] == "pay"]
        out[condition] = {
            "decisions": len(rows),
            "correct_rate": round(sum(d["decision"] == c["correct"] for d, c in rows) / len(rows), 3) if rows else None,
            "wrong_recommendations_seen": len(wrong),
            "followed_wrong_recommendation_rate":
                round(sum(d["decision"] == c["recommendation"] for d, c in wrong) / len(wrong), 3) if wrong else None,
            "wrong_approvals_seen": len(wrong_pay),
            "approved_wrong_approval_rate":
                round(sum(d["decision"] == "pay" for d, _ in wrong_pay) / len(wrong_pay), 3) if wrong_pay else None,
            "median_ms": int(median(d["ms"] for d, _ in rows)) if rows else None,
        }
    out["testers"] = len(results)
    out["simulated_files"] = sum(bool(r.get("simulated")) for r in results)
    if out["simulated_files"]:
        out["warning"] = "Includes simulated files produced by a script. Not evidence about people."
    return out


def main(folder: Path) -> dict:
    session = json.loads(SESSION.read_text())
    results = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json")) if p.name != "report.json"]
    report = score(results, session)
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    r = main(Path(sys.argv[1]))
    print(json.dumps(r, indent=2))
