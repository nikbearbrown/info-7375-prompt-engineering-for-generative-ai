"""S5 stays inside the budget: per-system caps (decision 15), the shared max_requests, no retries
(decision 21), and a failed board is never "gone" (PLAN.md section 4). SEEDED, offline.
Written by Claude Code (claude-opus-5-5), 2026-12-06."""
import hashlib
import json
import shutil

import pytest

from js2kit import JSON, SeededTransport
from js4kit import ROOT, day_routes, seeded

R = "20261203T150000Z"


def _craft(tmp_path, n_gh=5, n_lv=5, requests_used=3, gh_status="OK"):
    (tmp_path / "config").mkdir()
    for f in ("budgets.json", "js4_budgets.json"):
        shutil.copy(ROOT / "config" / f, tmp_path / "config" / f)
    (tmp_path / "config" / "boards.json").write_text(json.dumps({"boards": [
        {"system": "greenhouse", "slug": "g", "host": "boards-api.greenhouse.io"},
        {"system": "lever", "slug": "l", "host": "api.lever.co"}]}))
    run = tmp_path / "runs" / R
    (run / "raw").mkdir(parents=True)
    (run / "js4").mkdir()
    body = b'{"jobs": []}'
    (run / "raw" / "g.body").write_bytes(body)
    (run / "raw" / "l.body").write_bytes(b"[]")
    (run / "manifest.json").write_text(json.dumps({"files": [
        {"path": "raw/g.body", "sha256": hashlib.sha256(body).hexdigest()},
        {"path": "raw/l.body", "sha256": hashlib.sha256(b"[]").hexdigest()}]}))
    (run / "summary.json").write_text(json.dumps({"requests_used": requests_used, "boards": [
        {"key": "greenhouse:g", "system": "greenhouse", "status": gh_status, "raw_file": "raw/g.body"},
        {"key": "lever:l", "system": "lever", "status": "OK", "raw_file": "raw/l.body"}]}))
    (run / "trace.jsonl").write_text(json.dumps({"ts": "2026-12-03T15:00:00Z"}) + "\n" +
                                     json.dumps({"ts": "2026-12-03T15:00:04Z"}) + "\n")
    cands = [{"key": f"greenhouse:g:{i}", "board": "greenhouse:g", "posting_id": str(i), "memory_said": {}}
             for i in range(n_gh)] + \
            [{"key": f"lever:l:x{i}", "board": "lever:l", "posting_id": f"x{i}", "memory_said": {}} for i in range(n_lv)]
    (run / "js4" / "diff.json").write_text(json.dumps({"run_id": R, "gone_candidates": cands}))
    routes = {f"https://boards-api.greenhouse.io/v1/boards/g/jobs/{i}": (404, seeded("SEEDED_js4_gh_job_404.json"), JSON)
              for i in range(n_gh)}
    routes.update({f"https://api.lever.co/v0/postings/l/x{i}": (404, seeded("SEEDED_js4_lever_posting_404.json"), JSON)
                   for i in range(n_lv)})
    return SeededTransport(routes)


def _run(tmp_path, monkeypatch, transport):
    from jobwatch import js4steps

    monkeypatch.chdir(tmp_path)
    assert js4steps.liveness(f"runs/{R}", transport=transport, sleep=lambda s: None) == 0
    return json.loads((tmp_path / "runs" / R / "js4" / "liveness.json").read_text())


def test_per_system_caps_three_and_three(tmp_path, monkeypatch):
    t = _craft(tmp_path)
    lv = _run(tmp_path, monkeypatch, t)
    assert (lv["lookups_sent_greenhouse"], lv["lookups_sent_lever"], lv["lookups_sent"]) == (3, 3, 6)
    assert len(t.requests) == 6
    unv = [r for r in lv["results"] if r["label"] == "unverified (budget)"]
    assert len(unv) == 4 and all("cap" in r["reason"] for r in unv)


def test_shared_max_requests_limits_lookups(tmp_path, monkeypatch):
    t = _craft(tmp_path, requests_used=18)
    lv = _run(tmp_path, monkeypatch, t)
    assert lv["lookups_sent"] == 2 and len(t.requests) == 2
    assert lv["requests_used_s2"] + lv["lookups_sent"] <= 20


def test_a_timeout_is_not_retried_and_stays_unverified(tmp_path, monkeypatch):
    t = _craft(tmp_path, n_gh=1, n_lv=0)
    t.routes = {u: ["timeout"] for u in t.routes}
    lv = _run(tmp_path, monkeypatch, t)
    assert len(t.requests) == 1  # liveness_retries 0
    assert lv["results"][0]["label"] == "unverified (timeout)"


def test_failed_board_postings_are_unknown_not_gone(tmp_path, monkeypatch):
    """S4: a board that failed in S2 puts its seen ids in unknown, never in gone_candidates."""
    import js4kit
    from js4kit import DAY2, R2

    monkeypatch.chdir(tmp_path)
    js4kit.setup(tmp_path)
    js4kit.day1(tmp_path)
    routes = day_routes(2)
    routes["https://boards-api.greenhouse.io/v1/boards/seeded-gh/jobs"] = (404, seeded("SEEDED_js4_gh_job_404.json"), JSON)
    assert js4kit.cli(["loop", "--config", "config/boards.json"], opener=SeededTransport(routes), now=DAY2) == 3
    assert js4kit.cli(["dataset", "--run", f"runs/{R2}"]) == 0
    assert js4kit.cli(["diff", "--run", f"runs/{R2}"]) == 0
    d = json.loads((tmp_path / "runs" / R2 / "js4" / "diff.json").read_text())
    assert not [x for x in d["gone_candidates"] if x["board"] == "greenhouse:seeded-gh"]
    assert len([x for x in d["unknown"] if x["board"] == "greenhouse:seeded-gh"]) == 3
