"""Liveness refresh, with a fake HTTP function only. No test sends a request."""
import json

import pytest

from js5 import refresh_liveness as rl
from js5 import evidence


def fake(responses):
    calls = []

    def get(url, timeout):
        calls.append(url)
        r = responses.get(url, (404, b""))
        if isinstance(r, list):
            r = r.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    return get, calls


def items():
    return rl.postings()


def test_bundled_list_is_the_47_postings_and_all_urls_are_allow_listed():
    ps = items()
    assert len(ps) == 47 and len({(p["board"], p["id"]) for p in ps}) == 47
    for p in ps:
        rl.ensure_allowed(rl.check_url(p))


@pytest.mark.parametrize("url", ["http://boards-api.greenhouse.io/v1/x", "https://evil.example/x",
                                 "https://boards-api.greenhouse.io:8443/x", "https://u:p" "@api.lever.co/x",
                                 "https://api.lever.co.evil.example/x"])
def test_disallowed_urls_are_refused(url):
    with pytest.raises(rl.NotAllowed):
        rl.ensure_allowed(url)


def test_unknown_board_refused_before_any_request():
    with pytest.raises(rl.NotAllowed):
        rl.check_url({"id": "1", "board": "acme", "ats": "greenhouse"})
    with pytest.raises(rl.NotAllowed):
        rl.check_url({"id": "1", "board": "acme", "ats": "lever"})


def test_live_gone_error_and_wrong_body(tmp_path):
    ps = items()[:4]
    u = [rl.check_url(p) for p in ps]
    get, calls = fake({u[0]: (200, json.dumps({"id": ps[0]["id"]}).encode()),
                       u[1]: (404, b""),
                       u[2]: [(500, b""), OSError("timeout")],
                       u[3]: [(200, b'{"id": "other"}'), (200, b"<html>login</html>")]})
    rep = rl.run(ps, tmp_path / "l.json", get=get, sleep=lambda s: None, now=lambda: "2026-12-07T00:00:00+00:00")
    st = [r["status"] for r in rep["results"]]
    assert st == ["live", "gone", "error", "error"]
    assert rep["run"]["requests_made"] == 6 and len(calls) == 6


def test_request_budget_stops_and_marks_unchecked(tmp_path, monkeypatch):
    monkeypatch.setattr(rl, "MAX_REQUESTS", 3)
    get, calls = fake({})
    rep = rl.run(items()[:5], tmp_path / "l.json", get=get, sleep=lambda s: None)
    assert len(calls) == 3 and rep["run"]["stop_reason"] == "request_budget_reached"
    assert [r["status"] for r in rep["results"]] == ["gone", "gone", "gone", "unchecked", "unchecked"]


def test_time_limit_stops(tmp_path):
    t = iter(range(0, 10000, 60))
    get, calls = fake({})
    rep = rl.run(items()[:5], tmp_path / "l.json", get=get, sleep=lambda s: None, clock=lambda: next(t))
    assert rep["run"]["stop_reason"] == "time_limit_reached" and "unchecked" in {r["status"] for r in rep["results"]}


def test_output_is_readable_as_an_evidence_snapshot(tmp_path):
    """A refreshed file can replace the bundled one for the gate (offline_run --liveness)."""
    import shutil
    root = tmp_path / "root"
    shutil.copytree(rl.REPO / "inputs", root / "inputs")
    ps = items()
    responses = {rl.check_url(p): (200, json.dumps({"id": p["id"]}).encode()) for p in ps}
    get, _ = fake(responses)
    rl.run(ps, root / "output/refresh/X/liveness_results.json", get=get, sleep=lambda s: None,
           now=lambda: "2026-12-07T10:00:00+00:00")
    snap = evidence.load_snapshot(root, "output/refresh/X/liveness_results.json")
    assert snap.started_at == "2026-12-07T10:00:00Z" and len(snap.postings) == 47
    assert all(p["liveness"]["status"] == "live" for p in snap.postings)


def test_dry_run_sends_nothing(capsys, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(rl, "http_get", boom)
    monkeypatch.setattr(rl.urllib.request, "urlopen", boom)
    assert rl.main([]) == 0
    out = capsys.readouterr().out
    assert out.count("would GET") == 47 and "none sent" in out


def test_run_has_no_default_network_function():
    import inspect
    assert inspect.signature(rl.run).parameters["get"].default is inspect.Parameter.empty
