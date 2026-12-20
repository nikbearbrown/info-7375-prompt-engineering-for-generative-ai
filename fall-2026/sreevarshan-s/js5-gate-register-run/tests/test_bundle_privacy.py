"""No resume, contacts, credentials or transcripts are bundled, and the rules catch them."""
import json
from pathlib import Path

import pytest

from js5 import bundle_inputs as bi
from tests.conftest import FAKE_CONTACTS

REPO = Path(__file__).resolve().parents[1]

# The fictional persona's contact details as they appear in JS1's persona files.
PERSONA_CONTACTS = ("priya.nair@example.com", "(617) 555-0163", "555-0163",
                    "priyanair-example", "linkedin.com/in/", "github.com/")


def _files() -> dict[str, bytes]:
    return {p.relative_to(REPO).as_posix(): p.read_bytes()
            for p in (REPO / "inputs").rglob("*") if p.is_file()}


def test_real_bundle_has_no_privacy_problems():
    assert bi.privacy_problems(_files()) == []


def test_persona_contact_details_are_absent():
    for path, data in _files().items():
        text = data.decode("utf-8").lower()
        for s in PERSONA_CONTACTS:
            assert s.lower() not in text, (path, s)


def test_no_resume_or_transcript_files():
    names = {Path(p).name.lower() for p in _files()}
    for bad in ("resume", "cv", "transcript", ".env", "credential", "token", "cookie", ".jsonl"):
        assert not any(bad in n for n in names), bad


def test_candidate_scope_has_only_allowed_fields():
    cs = json.loads((REPO / "inputs/candidate_scope.json").read_text(encoding="utf-8"))
    assert set(cs) == bi.CANDIDATE_FIELDS
    assert cs["candidate_ref"] == "priya-nair-fictional" and cs["fictional"] is True


def test_excluded_claims_and_candidate_block_are_absent():
    cl = json.loads((REPO / "inputs/js3/claim_labels.json").read_text(encoding="utf-8"))
    assert "candidate" not in cl
    for p in cl["postings"]:
        assert not {"masters_ok", "years_within_reach", "asks_python"} & set(p["claims"])
        assert not {"company", "company_note", "filter_matched_words"} & set(p)


@pytest.mark.parametrize("path,content,expect", [
    ("inputs/js3/claim_labels.json", b'{"note": "write to someone@example.org"}', "email address"),
    ("inputs/js3/claim_labels.json", b'{"note": "call (617) 555-0199"}', "phone number"),
    ("inputs/js3/claim_labels.json", b'{"api_key": "x"}', "forbidden key"),
    ("inputs/js3/claim_labels.json", b'{"a": {"password": "x"}}', "forbidden key"),
    ("inputs/js3/claim_labels.json", b'{"a": [{"session_token": "x"}]}', "forbidden key"),
    ("inputs/candidate_scope.json", b'{"email": "x"}', "forbidden key"),
    ("inputs/candidate_scope.json", b'{"resume": {}}', "forbidden key"),
    ("inputs/candidate_scope.json", b'{"x": "linkedin.com/in/someone"}', "forbidden text"),
    ("inputs/transcript.jsonl", b'{}', "not an allowed bundled file"),
    ("inputs/.env", b'TOKEN=x', "not an allowed bundled file"),
])
def test_privacy_rules_catch_injected_data(path, content, expect):
    files = _files()
    files[path] = content
    assert any(expect in p for p in bi.privacy_problems(files))


def test_education_key_allowed_only_in_public_ats_records():
    files = {"inputs/candidate_scope.json": b'{"education": []}'}
    assert any("forbidden key" in p for p in bi.privacy_problems(files))
    name = bi.RAW_FILES["stripe"][1]
    files = {f"inputs/js2_raw/{name}": b'{"jobs": [{"education": "education_required"}]}'}
    assert bi.privacy_problems(files) == []


def test_contacts_in_the_originals_do_not_reach_the_bundle(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now="2026-12-07T00:00:00Z")
    blob = b"".join(p.read_bytes() for p in (fake_repo / "inputs").rglob("*") if p.is_file()).decode()
    for s in FAKE_CONTACTS + ("Fake Person", "opt_end_date", "current_location"):
        assert s not in blob, s
