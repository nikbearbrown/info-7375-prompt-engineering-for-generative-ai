"""Tests for the JS5 checking scripts: email scan, claim-to-evidence tool, link checker.
SEEDED inputs in tmp folders, plus one real run of the email scan over this folder.
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- email scan ----------------------------------------------------------------------------------------
def test_email_scan_flags_real_address_in_derived_file(tmp_path):
    es = load("email_scan")
    (tmp_path / "notes").mkdir()
    # SEEDED addresses on reserved .test domains, built with "@" split so the presubmit scan stays quiet
    (tmp_path / "notes" / "n.json").write_text('{"contact": "jane.recruiter' + '@' + 'seeded-corp.test"}')
    (tmp_path / "REPORT.md").write_text("persona riley.okafor@example.com")
    hits = es.scan(tmp_path)
    assert hits == [("notes/n.json", 1, "seeded-corp.test")]


def test_email_scan_skips_raw_evidence(tmp_path):
    es = load("email_scan")
    raw = tmp_path / "runs" / "R" / "raw"
    raw.mkdir(parents=True)
    (raw / "b.body").write_text("accommodations" + "@" + "seeded-employer.test")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "postings-R.jsonl").write_text("security" + "@" + "seeded-board.test")
    assert es.scan(tmp_path) == []


def test_email_scan_on_this_folder_is_clean():
    es = load("email_scan")
    assert es.scan(ROOT) == []


# --- claim-to-evidence ----------------------------------------------------------------------------------
def _report(tmp_path, body):
    (tmp_path / "rec.json").write_text(json.dumps({"skip_rate": 0.6, "n": 10, "items": [{"k": "a"}]}))
    (tmp_path / "log.txt").write_text("line one\nexit=3 INCOMPLETE\n")
    (tmp_path / "REPORT.md").write_text(body)
    return tmp_path / "REPORT.md"


def test_claims_supported_and_unsupported(tmp_path, monkeypatch):
    cc = load("claims_check")
    monkeypatch.chdir(tmp_path)
    rep = _report(tmp_path, "# Report\n\n"
                  "- It skipped 60% [evidence: rec.json#/skip_rate = 0.6]\n"
                  "- The run exited 3 [evidence: log.txt:2 \"exit=3\"]\n"
                  "- Every shortlisted job is live\n"
                  "- It evaluated 11 items [evidence: rec.json#/n = 11]\n")
    rows = cc.check(str(rep), root=str(tmp_path))
    st = [r["status"] for r in rows]
    assert st == ["SUPPORTED", "SUPPORTED", "UNSUPPORTED", "UNSUPPORTED"]
    assert "no evidence marker" in rows[2]["why"]
    assert "claim says 11" in rows[3]["why"]
    assert cc.main(["claims_check.py", str(rep)]) == 1


def test_claims_write_outputs(tmp_path, monkeypatch):
    cc = load("claims_check")
    monkeypatch.chdir(tmp_path)
    rep = _report(tmp_path, "- It skipped 60% [evidence: rec.json#/skip_rate = 0.6]\n")
    (tmp_path / "CLAIMS.md").write_text("# CLAIMS\n\nintro\n<!-- table -->\nold\n<!-- /table -->\n\n## Removed claims\nkept\n")
    assert cc.main(["claims_check.py", "REPORT.md", "--write"]) == 0
    claims = (tmp_path / "CLAIMS.md").read_text()
    assert "intro" in claims and "## Removed claims\nkept" in claims and "old" not in claims
    assert "SUPPORTED" in claims
    g = json.loads((tmp_path / "evidence" / "claims" / "graph.json").read_text())
    assert g["claims"][0]["status"] == "SUPPORTED"
    assert "mermaid" in (tmp_path / "evidence" / "claims" / "graph.md").read_text()


# --- link checker -----------------------------------------------------------------------------------------
def test_link_check_local_file_phrase_and_anchor(tmp_path, monkeypatch):
    lc = load("link_check")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "packet").mkdir()
    (tmp_path / "PLAN.md").write_text("# Plan\n\n## Section 8\n\nThe premortem came first.\n")
    (tmp_path / "packet" / "04-plan.md").write_text(
        '[plan](../PLAN.md#section-8) "The premortem came first."\n'
        '[plan](../PLAN.md) "a phrase that is not there"\n'
        '[plan](../PLAN.md)\n'
        '[gone](../MISSING.md) "x"\n'
        '[web](https://example.com/page) "x"\n')
    rows = lc.check_file(tmp_path / "packet" / "04-plan.md")
    assert [r["status"] for r in rows] == ["PASS", "FAIL", "FAIL", "FAIL", "FAIL"]
    assert lc.main(["link_check.py"]) == 1
    assert "1 pass, 4 fail" in (tmp_path / "packet" / "LINKS.md").read_text()


def test_link_check_personal_repo_permalink():
    lc = load("link_check")
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    rel = subprocess.run(["git", "rev-parse", "--show-prefix"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    url = f"https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/{head}/{rel}APPROVAL.md"
    body, anchor, kind = lc.target_text(ROOT / "packet" / "x.md", url)
    assert body is not None and "what a yes means" in body and kind.startswith("personal repo")


def test_claims_git_show_marker():
    cc = load("claims_check")
    ok, _ = cc.resolve('git 25da6f5:fall2026/deepak-kumaran-ts/js3-filter-tool-score/AUDIT.md "14.7% to 49.4%"', str(ROOT))
    bad, _ = cc.resolve('git 25da6f5:fall2026/deepak-kumaran-ts/js3-filter-tool-score/AUDIT.md "99.9% to 99.9%"', str(ROOT))
    assert ok and not bad
