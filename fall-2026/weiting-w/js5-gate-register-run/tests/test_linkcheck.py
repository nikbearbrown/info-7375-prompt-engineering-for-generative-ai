"""The link checker, against something it should accept and something it should reject.

It read `packet/*.md` and nothing else until 2026-12-13, which is how three documents
came to cite `AUDIT.md` -- a file that has never existed -- while the checker reported
every link and citation clean. These tests exercise the part that found that, so the
blind spot cannot come back quietly.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packet import linkcheck


def test_it_reads_the_whole_folder_not_only_the_packet():
    scanned = {p.name for p in linkcheck._all_text_files()}
    assert "REGISTER.md" in scanned, "REGISTER.md is where one dead name was hiding"
    assert "approvers.txt" in scanned, "another was in approval/approvers.txt"
    assert "09-audit-note.md" in scanned
    assert len(linkcheck._all_text_files()) > len(linkcheck._packet_docs()) + 5


def test_a_name_that_exists_is_not_reported():
    assert (ROOT / "REGISTER.md").exists()
    reported = {m["name"] for m in linkcheck._named_file_misses()}
    assert "REGISTER.md" not in reported
    assert "packet/09-audit-note.md" not in reported


def test_a_name_that_does_not_exist_anywhere_is_reported(tmp_path, monkeypatch):
    """The other column. `AUDIT.md` is the real case, kept as a fixture rather than
    left in the documents, so the checker is shown rejecting it rather than only
    claimed to."""
    doc = ROOT / "reports" / "zz-linkcheck-fixture.md"
    doc.write_text("This cites `AUDIT.md` and `reports/no-such-file.json`.\n")
    try:
        reported = {(m["from"], m["name"]) for m in linkcheck._named_file_misses()}
    finally:
        doc.unlink()
    assert ("reports/zz-linkcheck-fixture.md", "reports/no-such-file.json") in reported
    # AUDIT.md is declared in known_absent.json with a reason, so it is NOT reported.
    assert ("reports/zz-linkcheck-fixture.md", "AUDIT.md") not in reported


def test_every_known_absent_name_has_a_declared_category():
    data = json.loads((ROOT / "packet" / "known_absent.json").read_text())
    for name, category in data["names"].items():
        assert category in data["categories"], \
            f"{name} is declared absent with an undeclared reason {category!r}"


def test_prose_is_not_mistaken_for_a_filename():
    """The regex has to be narrow or the check drowns in false positives and gets
    switched off, which is the usual fate of a noisy check."""
    for not_a_file in ("locations_ok", "--approver", "R-BYTES", "G4_location",
                       "coverage_gaps", "insufficient"):
        assert not linkcheck.NAMED_FILE.findall(f"`{not_a_file}`"), not_a_file
    assert linkcheck.NAMED_FILE.findall("`reports/evalset.md`") == \
        ["reports/evalset.md"]
