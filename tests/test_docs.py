"""The acceptance documents name tests as evidence. Those tests must exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "docs" / "acceptance" / "test-scenarios.md", ROOT / "docs" / "acceptance" / "defect-log.md"]


def test_every_test_named_in_the_acceptance_docs_exists():
    defined = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        defined |= set(re.findall(r"^def (test_\w+)", path.read_text(), re.MULTILINE))
    for doc in DOCS:
        named = set(re.findall(r"`(test_\w+)`", doc.read_text()))
        assert named, f"{doc.name} names no tests"
        assert not named - defined, f"{doc.name} cites tests that do not exist: {sorted(named - defined)}"
