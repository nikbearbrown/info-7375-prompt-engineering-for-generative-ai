"""The attention budget, where it is actually spent.

A read-only review on 2026-12-13 (finding 5) found that APPROVAL.md section 6.1
described truncation, a withheld count and an `unreviewed` state, and that none of the
three existed: the review sheet presented everything and P8 refused only after the
reviewer had read it. These tests pin the fix at the place attention is spent, and the
other column -- that nothing is withheld when the proposal fits -- so a truncation that
never triggers is not mistaken for one that works.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval.gate import ATTENTION_BUDGET


def _stamped() -> set[pathlib.Path]:
    return set((ROOT / "out").glob("review_sheet-*.md"))


def _run_review_sheet() -> str:
    """Run the review sheet and remove any stamped copy it did not already have.

    The stamped copy exists so a real reading survives the next proposal. A test that
    feeds the tool a padded proposal would leave behind a file that looks exactly like
    a real reading of a proposal nobody ever proposed, which is a fabricated record in
    the one place the record is supposed to be trustworthy. Caught while checking what
    the supervised run would leave in `out/`, not by a reviewer.
    """
    before = _stamped()
    out = subprocess.run([sys.executable, "-m", "tools.review_sheet"],
                         cwd=ROOT, capture_output=True, text=True, timeout=120)
    try:
        assert out.returncode == 0, out.stderr
    finally:
        for path in _stamped() - before:
            path.unlink()
    return out.stdout


def _write_proposal(items: list[dict]) -> None:
    path = ROOT / "proposal" / "proposal.json"
    data = json.loads(path.read_text())
    data["items"] = items
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")


def test_a_proposal_inside_the_budget_withholds_nothing():
    original = (ROOT / "proposal" / "proposal.json").read_bytes()
    try:
        text = _run_review_sheet()
        assert "Nothing withheld." in text
        assert not (ROOT / "out" / "unreviewed.json").exists() or \
            json.loads((ROOT / "out" / "unreviewed.json").read_text())["items"], \
            "a stale unreviewed.json from an earlier run would be misleading"
    finally:
        (ROOT / "proposal" / "proposal.json").write_bytes(original)


def test_an_over_budget_proposal_is_truncated_before_the_reviewer_reads_it():
    original = (ROOT / "proposal" / "proposal.json").read_bytes()
    unreviewed_path = ROOT / "out" / "unreviewed.json"
    had_unreviewed = unreviewed_path.exists()
    try:
        base = json.loads(original)["items"][0]
        items = []
        for n in range(ATTENTION_BUDGET + 3):
            copy = dict(base)
            copy["identity"] = f"lever:pad-{n:03d}"
            copy["posting_id"] = f"pad-{n:03d}"
            copy["title"] = f"Padding posting {n}"
            copy["score_total"] = 20 - n          # descending, so order is decidable
            items.append(copy)
        _write_proposal(items)

        text = _run_review_sheet()

        assert f"Items in the proposal: **{len(items)}**" in text
        assert "3 withheld" in text
        assert "not rejected" in text

        sheet = (ROOT / "out" / "review_sheet.md").read_text()
        headings = [line for line in sheet.splitlines()
                    if re.match(r"^## \d+\. ", line)]
        assert len(headings) == ATTENTION_BUDGET, (
            f"the reviewer was shown {len(headings)} postings, budget "
            f"{ATTENTION_BUDGET}"
        )
        assert "Padding posting 0" in sheet, "the highest score must be shown"
        assert "Padding posting 12" not in sheet, "the lowest must not be"

        withheld = json.loads(unreviewed_path.read_text())
        assert withheld["state"] == "unreviewed"
        assert len(withheld["items"]) == 3
        assert {i["title"] for i in withheld["items"]} == {
            "Padding posting 10", "Padding posting 11", "Padding posting 12"}
    finally:
        (ROOT / "proposal" / "proposal.json").write_bytes(original)
        if not had_unreviewed and unreviewed_path.exists():
            unreviewed_path.unlink()
        subprocess.run([sys.executable, "-m", "tools.review_sheet"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
