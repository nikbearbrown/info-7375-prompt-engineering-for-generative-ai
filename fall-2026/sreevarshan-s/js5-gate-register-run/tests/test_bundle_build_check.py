"""Build and --check on a synthetic source tree: read-only check, change detection, missing inputs."""
import json
from pathlib import Path

import pytest

from js5 import bundle_inputs as bi
from tests.conftest import tree_state

REPO = Path(__file__).resolve().parents[1]
NOW = "2026-12-07T00:00:00Z"


def test_build_then_verify_and_check_pass(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now=NOW)
    assert bi.verify(fake_repo) == []
    assert bi.check(fake_sources, fake_repo) == []


def test_build_keeps_claim_values_unchanged(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now=NOW)
    orig = json.loads((fake_sources / bi.ORIGINALS["packet"]).read_text(encoding="utf-8"))
    out = json.loads((fake_repo / "inputs/js3/claim_labels.json").read_text(encoding="utf-8"))
    assert out["source"]["status"] == orig["status"]
    for o, b in zip(orig["postings"], out["postings"], strict=True):
        assert b["id"] == o["id"] and type(b["id"]) is type(o["id"])  # ids are not converted
        for c in bi.CLAIMS:
            assert b["claims"][c] == o["claims"][c]
        for f in bi.POSTING_FIELDS:
            if f != "claims":
                assert b[f] == o[f]


def test_build_writes_only_inputs_and_never_touches_originals(fake_sources, fake_repo):
    before = tree_state(fake_sources)
    bi.build(fake_sources, fake_repo, now=NOW)
    assert tree_state(fake_sources) == before
    assert {p.relative_to(fake_repo).parts[0] for p in fake_repo.rglob("*")} == {"inputs"}


def test_check_is_read_only(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now=NOW)
    src_before, repo_before = tree_state(fake_sources), tree_state(fake_repo)
    assert bi.check(fake_sources, fake_repo) == []
    assert bi.verify(fake_repo) == []
    assert tree_state(fake_sources) == src_before
    assert tree_state(fake_repo) == repo_before


def test_check_detects_a_changed_original(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now=NOW)
    p = fake_sources / bi.ORIGINALS["liveness"]
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["results"][0]["status"] = "gone"
    p.write_text(json.dumps(obj), encoding="utf-8")
    problems = bi.check(fake_sources, fake_repo)
    assert "inputs/js4/liveness_results.json: differs from the re-derived original" in problems
    assert "inputs/js4/liveness_results.json: manifest original_sha256 differs" in problems


def test_check_detects_a_changed_bundle(fake_sources, fake_repo):
    bi.build(fake_sources, fake_repo, now=NOW)
    (fake_repo / "inputs/js3/scorer.py").write_text("# edited\n", encoding="utf-8")
    assert "inputs/js3/scorer.py: differs from the re-derived original" in bi.check(fake_sources, fake_repo)


@pytest.mark.parametrize("key", sorted(bi.ORIGINALS))
def test_missing_original_raises_and_writes_nothing(fake_sources, fake_repo, key):
    (fake_sources / bi.ORIGINALS[key]).unlink()
    with pytest.raises(bi.MissingInput, match="missing input"):
        bi.build(fake_sources, fake_repo, now=NOW)
    assert list(fake_repo.iterdir()) == []


def test_missing_original_gives_exit_2_on_check(fake_sources, capsys):
    (fake_sources / bi.ORIGINALS["packet"]).unlink()
    assert bi.main(["--check", "--source-root", str(fake_sources)]) == 2
    assert "MISSING missing input" in capsys.readouterr().err


def test_no_sibling_folders_gives_exit_2_on_check(tmp_path, capsys):
    assert bi.main(["--check", "--source-root", str(tmp_path / "nowhere")]) == 2
    assert "MISSING" in capsys.readouterr().err


def test_missing_manifest_raises_on_verify(real_bundle_copy):
    (real_bundle_copy / "inputs/MANIFEST.json").unlink()
    with pytest.raises(bi.MissingInput):
        bi.verify(real_bundle_copy)


def test_original_that_breaks_the_schema_is_refused(fake_sources, fake_repo):
    p = fake_sources / bi.ORIGINALS["packet"]
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["postings"][0]["claims"]["role_type"]["my_label"] = "maybe"
    p.write_text(json.dumps(obj), encoding="utf-8")
    with pytest.raises(bi.BundleError, match="label 'maybe'"):
        bi.build(fake_sources, fake_repo, now=NOW)
    assert list(fake_repo.iterdir()) == []


def test_original_with_contacts_in_a_kept_field_is_refused(fake_sources, fake_repo):
    p = fake_sources / bi.ORIGINALS["packet"]
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["postings"][0]["claims"]["role_type"]["note"] = "ask fake.person@example.com"
    p.write_text(json.dumps(obj), encoding="utf-8")
    with pytest.raises(bi.BundleError, match="email address"):
        bi.build(fake_sources, fake_repo, now=NOW)


def test_bad_arguments_give_exit_2(capsys):
    assert bi.main(["--frobnicate"]) == 2
    assert bi.main(["--check", "--verify"]) == 2
    assert bi.main(["--source-root"]) == 2


def test_verify_command_on_the_committed_bundle(capsys):
    assert bi.main(["--verify"]) == 0
    assert "bundle matches its manifest, schema and privacy rules" in capsys.readouterr().out
