"""Deterministic digest (R6) and the independent verifier (R7, PLAN §8). Written before js4/ exists."""
import ast
import re
import sys

import pytest

from tests.helpers import REAL, ROOT, S50

from js4 import digest, report, run, verify  # noqa: E402

STDLIB = set(sys.stdlib_module_names)


@pytest.fixture(scope="module")
def seeded_root(tmp_path_factory):
    """A root holding only the five seeded captures and the config. The real folder also holds later LIVE captures,
    and the verifier rightly rejects a seeded-only digest against them (K2: memory older than the disk)."""
    import shutil
    r = tmp_path_factory.mktemp("seeded_root")
    (r / "raw").mkdir()
    shutil.copy(ROOT / "raw" / "CAPTURES.json", r / "raw")
    for rel in REAL.values():
        shutil.copy(ROOT / rel, r / rel)
    shutil.copytree(ROOT / "config", r / "config")
    return r


@pytest.fixture(scope="module")
def seeded(tmp_path_factory, seeded_root):
    d = tmp_path_factory.mktemp("seeded")
    # exit 3, not 0: the deliberate 404 board is an unavailable source (PLAN §7). Corrected after the
    # tests-first commit, which wrongly expected 0.
    assert run.main(["seeded", "--memory", str(d / "memory"), "--out", str(d / "out")]) == 3
    text = digest.build(seeded_root, d / "memory")
    return d, text


def fact_lines(text):
    return [l for l in text.splitlines() if l.startswith("- [F")]


def test_verifier_imports_nothing_but_the_standard_library():
    tree = ast.parse((ROOT / "js4" / "verify.py").read_text())
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0, "relative import in the verifier"
            mods.add(n.module.split(".")[0])
    assert mods <= STDLIB, mods - STDLIB


def test_every_fact_line_matches_the_grammar(seeded):
    _, text = seeded
    lines = fact_lines(text)
    assert len(lines) > 20
    for l in lines:
        assert verify.FACT_RE.match(l), l


def test_clean_seeded_digest_passes(seeded_root, seeded):
    _, text = seeded
    res = verify.verify_text(seeded_root, text)
    assert res["verdict"] == "PASS", [f for f in res["facts"] if f["result"] == "FAIL"]
    assert len(res["facts"]) == len(fact_lines(text))


def test_digest_follows_s50(seeded):
    _, text = seeded
    s50 = [l for l in fact_lines(text) if S50 in l]
    preds = {verify.FACT_RE.match(l)["pred"] for l in s50}
    assert {"latest_board_observation", "first_observed_by_watch", "location", "workplace",
            "work_authorization", "pay", "employer_published_at"} <= preds
    assert any("**conflicting**" in l for l in s50)
    assert any("**no statement found by this scan**" in l for l in s50)


def test_planted_pay_change_fails_on_exactly_that_fact(seeded_root, seeded):
    _, text = seeded
    planted, fact_id = run.plant_one_change(text)
    assert planted != text and planted.count("\n") == text.count("\n")
    res = verify.verify_text(seeded_root, planted)
    failed = [f for f in res["facts"] if f["result"] == "FAIL"]
    assert res["verdict"] == "FAIL" and [f["id"] for f in failed] == [fact_id]
    assert failed[0]["evidence"]  # the raw quote or field the verifier read


def test_planted_count_change_fails(seeded_root, seeded):
    _, text = seeded
    line = next(l for l in fact_lines(text) if "first_observed_by_watch (raw/js1" in l and "greenhouse:databricks ·" in l)
    bad = text.replace(line, re.sub(r"\*\*93\*\*", "**99**", line))
    assert bad != text
    assert verify.verify_text(seeded_root, bad)["verdict"] == "FAIL"


def test_quote_absent_from_source_fails(seeded_root, seeded):
    _, text = seeded
    line = next(l for l in fact_lines(text) if S50 in l and "· pay" in l)
    bad = text.replace(line, line.replace("San Francisco and New York", "San Francisco and Boston"))
    assert verify.verify_text(seeded_root, bad)["verdict"] == "FAIL"


def test_downstream_report_withholds_a_failed_digest(seeded_root, seeded, tmp_path):
    _, text = seeded
    planted, _ = run.plant_one_change(text)
    p = tmp_path / "digest.PLANTED_TEST_COPY.md"
    p.write_text(planted)
    verdict, rep = report.publish(seeded_root, p, tmp_path / "pub")
    assert verdict == "FAIL" and "WITHHELD" in rep
    c = tmp_path / "digest.md"
    c.write_text(text)
    verdict, rep = report.publish(seeded_root, c, tmp_path / "pub2")
    assert verdict == "PASS" and "PUBLISHED" in rep


def test_digest_never_claims_closure_or_freshness(seeded):
    _, text = seeded
    body = "\n".join(fact_lines(text)).lower()
    for word in ("closed", "reopened", "re-opened", "newly posted", "old posting", "expired"):
        assert word not in body, word


def test_recompute_two_date_diff_from_raw():
    d = verify.recompute_board_diff(ROOT, REAL["oct30_dbx"], REAL["nov10_dbx"])
    assert (d["present_in_both"], d["first_observed_by_watch"], d["absent_from_verified_complete_board"]) == (827, 93, 75)
    assert d["completeness_b"] == "verified"


def test_store_diff_equals_raw_recomputation(seeded):
    d, _ = seeded
    store = run.store_diff(d / "memory", 1, 2, "greenhouse:databricks")
    raw = verify.recompute_board_diff(ROOT, REAL["oct30_dbx"], REAL["nov10_dbx"])
    for k in ("present_in_both", "first_observed_by_watch", "absent_from_verified_complete_board"):
        assert sorted(store[k + "_ids"]) == sorted(raw[k + "_ids"])


def test_verifier_rejects_a_seeded_claim_when_a_newer_capture_is_on_disk(seeded):
    """Found on 2026-12-06 after the first live run: memory built only from Nov 10 says 'observed present';
    the folder now holds a later verified-complete capture. The verifier must not pass the stale claim."""
    _, text = seeded
    if not list((ROOT / "raw" / "live").glob("*_greenhouse_databricks.json.gz")):
        pytest.skip("no live capture in this folder")
    res = verify.verify_text(ROOT, text)
    assert res["verdict"] == "FAIL"
    assert any(f["pred"] == "latest_board_observation" and f["result"] == "FAIL" for f in res["facts"])
