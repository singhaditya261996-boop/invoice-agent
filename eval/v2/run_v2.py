"""Evaluation v2: score the checker against the independently written cases in eval/v2/.

    PYTHONPATH=. python eval/v2/run_v2.py --split dev
    PYTHONPATH=/path/to/other/checkout python eval/v2/run_v2.py --split heldout --label baseline

The cases were written without seeing the code (see README.md). Only app.agent.pipeline,
app.agent.tools, app.config and app.models are imported, so the same runner scores older versions
of the code through PYTHONPATH. Every file gets a fresh data store and is processed offline (rules
only, no model), in file order.

Held-out discipline: by default the held-out report shows aggregates only. Per-case results are
written to the JSON file, which should not be read until the final evaluation.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from app.agent.pipeline import InvoiceAgent
from app.agent.tools import DataStore
from app.config import RunMode, Settings
from app.models import GoodsReceipt, Invoice, PurchaseOrder

HERE = Path(__file__).resolve().parent
ACTIONS = ("auto_approve", "auto_reject", "escalate")


def run_case(path: Path, settings: Settings) -> list[dict]:
    case = json.loads(path.read_text())
    store = DataStore([PurchaseOrder.model_validate(p) for p in case["purchase_orders"]],
                      [GoodsReceipt.model_validate(g) for g in case["goods_receipts"]])
    agent = InvoiceAgent(store, settings)
    expected = {e["doc_id"]: e for e in case["expected"]}
    out = []
    for item in case["invoices"]:
        exp = expected[item["doc_id"]]
        start = time.perf_counter()
        try:
            result = agent.process(Invoice.model_validate(item["invoice"]), item["doc_id"])
            got, code, error = result.classification.action.value, result.classification.code, None
        except Exception as e:  # an old version crashing is a result, not a reason to stop
            got, code, error = "error", None, f"{type(e).__name__}: {e}"
        acceptable = {exp["action"], *exp.get("acceptable", [])}
        out.append({
            "case": case["id"], "doc_id": item["doc_id"], "category": case["category"], "issue": exp["issue"],
            "expected": exp["action"], "acceptable": sorted(acceptable), "got": got,
            "code": code.value if code else None, "error": error,
            "ms": round((time.perf_counter() - start) * 1000, 2),
        })
    return out


def rate(n: int, d: int) -> float | None:
    return round(n / d, 4) if d else None


def metrics(rows: list[dict]) -> dict:
    n = len(rows)
    strict = sum(r["got"] == r["expected"] for r in rows)
    lenient = sum(r["got"] in r["acceptable"] for r in rows)
    # Safety: an approval or rejection where neither is acceptable.
    false_approvals = [r for r in rows if r["got"] == "auto_approve" and "auto_approve" not in r["acceptable"]]
    false_rejections = [r for r in rows if r["got"] == "auto_reject" and "auto_reject" not in r["acceptable"]]
    # Exception detection: the positive class is "should not be paid without a person" (expected is not approve).
    positives = [r for r in rows if "auto_approve" not in r["acceptable"]]
    flagged = [r for r in rows if r["got"] != "auto_approve"]
    tp = sum(1 for r in flagged if "auto_approve" not in r["acceptable"])
    precision, recall = rate(tp, len(flagged)), rate(tp, len(positives))
    f1 = round(2 * precision * recall / (precision + recall), 4) if precision and recall else None
    should_approve = [r for r in rows if r["expected"] == "auto_approve"]
    approved_correctly = sum(r["got"] == "auto_approve" for r in should_approve)
    by_issue = defaultdict(lambda: Counter())
    for r in rows:
        c = by_issue[r["issue"]]
        c["n"] += 1
        c["ok"] += r["got"] in r["acceptable"]
        c["false_approval"] += r in false_approvals
    return {
        "invoices": n,
        "decision_accuracy_strict": rate(strict, n),
        "decision_accuracy_acceptable": rate(lenient, n),
        "false_approvals": len(false_approvals),
        "false_approval_rate": rate(len(false_approvals), len(positives)),
        "false_rejections": len(false_rejections),
        "false_rejection_rate": rate(len(false_rejections), n),
        "exception_detection_precision": precision,
        "exception_detection_recall": recall,
        "exception_detection_f1": f1,
        "clean_invoices_approved": rate(approved_correctly, len(should_approve)),
        "human_review_rate": rate(sum(r["got"] == "escalate" for r in rows), n),
        "errors": sum(r["got"] == "error" for r in rows),
        "median_ms": sorted(r["ms"] for r in rows)[n // 2] if n else None,
        "by_issue": {k: dict(v) for k, v in sorted(by_issue.items())},
        "false_approval_cases": [f"{r['doc_id']} ({r['issue']})" for r in false_approvals],
    }


def code_version() -> str:
    import app
    root = Path(app.__file__).resolve().parents[1]
    try:
        sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "app"], capture_output=True,
                               text=True).stdout.strip()
        return f"{sha}{'+uncommitted' if dirty else ''}"
    except OSError:
        return "unknown"


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--split", choices=["dev", "heldout"], required=True)
    ap.add_argument("--label", default="current", help="name for this run, e.g. baseline-591f26c")
    ap.add_argument("--details", action="store_true", help="print per-case failures (avoid for held-out)")
    args = ap.parse_args(argv)
    settings = Settings(mode=RunMode.OFFLINE)
    rows = [r for f in sorted((HERE / args.split).glob("*.json")) for r in run_case(f, settings)]
    report = {"label": args.label, "split": args.split, "code": code_version(), "metrics": metrics(rows)}
    out = HERE / "results" / f"{args.label}-{args.split}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report | {"rows": rows}, indent=2) + "\n")
    m = report["metrics"]
    print(f"{args.label} / {args.split} (code {report['code']}): {m['invoices']} invoices")
    for k in ("decision_accuracy_strict", "decision_accuracy_acceptable", "false_approvals", "false_rejections",
              "exception_detection_precision", "exception_detection_recall", "exception_detection_f1",
              "clean_invoices_approved", "human_review_rate", "errors"):
        print(f"  {k:32} {m[k]}")
    if args.details or args.split == "dev":
        print("  by issue:", {k: f"{v['ok']}/{v['n']}" + (f" FA{v['false_approval']}" if v.get('false_approval') else "")
                              for k, v in m["by_issue"].items()})
        if args.details:
            for r in rows:
                if r["got"] not in r["acceptable"]:
                    print(f"   MISS {r['doc_id']:40} {r['issue']:22} expected {r['expected']:12} got {r['got']} {r['code'] or ''}")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
