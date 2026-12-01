import json
import socket

import pytest

from js4 import liveness
from js4.liveness import NotAllowed, check_url, ensure_allowed, http_get, run
from js4.load_postings import Posting


# ---------- fakes: no test in this file touches the network ----------

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("tests must not open network connections")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


class Clock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


def ok(pid):
    return (200, json.dumps({"id": pid}).encode())


class FakeHTTP:
    """Answers per check_url from a script: a list of responses, one per attempt.

    A response is (code, body), or an exception instance to raise.
    Each request advances the clock by `cost` seconds.
    """
    def __init__(self, clock, script=None, default=None, cost=0.1):
        self.clock, self.script, self.default, self.cost = clock, script or {}, default, cost
        self.calls = []

    def __call__(self, url, timeout):
        assert timeout == liveness.TIMEOUT_SECONDS
        self.calls.append(url)
        self.clock.t += self.cost
        queue = self.script.get(url)
        answer = queue.pop(0) if queue else self.default(url)
        if isinstance(answer, BaseException):
            raise answer
        return answer


def gh(pid, company="databricks"):
    return Posting(company, "greenhouse", str(pid), f"Job {pid}", f"https://{company}.com/job?gh_jid={pid}")


def lv(pid):
    return Posting("spotify", "lever", pid, f"Job {pid}", f"https://jobs.lever.co/spotify/{pid}")


def go(tmp_path, postings, script=None, default=None, cost=0.1):
    clock = Clock()
    if default is None:
        default = lambda url: ok(url.rsplit("/", 1)[1])
    fake = FakeHTTP(clock, script, default, cost)
    out = tmp_path / "liveness_results.json"
    report = run(postings, out, get=fake, clock=clock, sleep=clock.sleep, now=lambda: "2026-11-30T00:00:00+00:00")
    return report, fake, clock, out


def only(report):
    assert len(report["results"]) == 1
    return report["results"][0]


# ---------- required behaviour ----------

def test_200_marks_live(tmp_path):
    p = gh(101)
    report, fake, clock, _ = go(tmp_path, [p], {check_url(p): [ok("101")]})
    r = only(report)
    assert (r["status"], r["http_code"], r["attempts"]) == ("live", 200, 1)
    assert clock.sleeps == []


def test_404_marks_gone_without_retry(tmp_path):
    p = gh(101)
    report, fake, clock, _ = go(tmp_path, [p], {check_url(p): [(404, b"")]})
    r = only(report)
    assert (r["status"], r["http_code"], r["attempts"]) == ("gone", 404, 1)
    assert len(fake.calls) == 1


def test_500_retries_once_then_error(tmp_path):
    p = gh(101)
    report, fake, clock, _ = go(tmp_path, [p], {check_url(p): [(500, b""), (500, b"")]})
    r = only(report)
    assert (r["status"], r["http_code"], r["attempts"]) == ("error", 500, 2)
    assert len(fake.calls) == 2
    assert clock.sleeps == [2]


def test_timeout_retries_once_then_error(tmp_path):
    p = lv("abc-123")
    report, fake, clock, _ = go(tmp_path, [p], {check_url(p): [TimeoutError("timed out"),
                                                              TimeoutError("timed out")]})
    r = only(report)
    assert (r["status"], r["http_code"], r["attempts"]) == ("error", None, 2)
    assert "TimeoutError" in r["detail"]
    assert clock.sleeps == [2]


def test_retry_succeeds_on_second_attempt(tmp_path):
    p = gh(101)
    report, fake, clock, _ = go(tmp_path, [p], {check_url(p): [(503, b""), ok("101")]})
    r = only(report)
    assert (r["status"], r["http_code"], r["attempts"]) == ("live", 200, 2)
    assert clock.sleeps == [2]


def test_time_limit_stops_and_marks_remaining_unchecked(tmp_path):
    postings = [gh(i) for i in range(1, 31)]
    # Every request takes the full 5 s timeout. Request 24 starts at 115 s and ends at 120 s;
    # request 25 would need 120 + 5 > 120, so the run stops before it.
    report, fake, clock, _ = go(tmp_path, postings, cost=5)
    statuses = [r["status"] for r in report["results"]]
    assert statuses == ["live"] * 24 + ["unchecked"] * 6
    assert report["run"]["stop_reason"] == "time_limit_reached"
    assert len(fake.calls) == 24
    assert clock.t <= liveness.TIME_LIMIT_SECONDS
    for r in report["results"][24:]:
        assert (r["http_code"], r["checked_at"], r["attempts"]) == (None, None, 0)


def test_output_file_has_one_entry_per_posting(tmp_path):
    postings = [gh(1), gh(2, "stripe"), lv("u-1"), lv("u-2")]
    script = {check_url(postings[1]): [(404, b"")],
              check_url(postings[3]): [(500, b""), (500, b"")]}
    report, _, _, out = go(tmp_path, postings, script)
    data = json.loads(out.read_text())
    assert data == report
    assert [(r["board"], r["id"]) for r in data["results"]] == [
        ("databricks", "1"), ("stripe", "2"), ("spotify", "u-1"), ("spotify", "u-2")]
    for r in data["results"]:
        assert {"id", "board", "title", "url", "status", "http_code", "checked_at"} <= set(r)
    assert [r["status"] for r in data["results"]] == ["live", "gone", "live", "error"]
    assert data["run"]["counts"] == {"live": 2, "gone": 1, "error": 1, "unchecked": 0}


@pytest.mark.parametrize("answer", [
    (201, b'{"id": "101"}'), (204, b""), (301, b""), (302, b""), (403, b""), (429, b""),
    (500, b""), (503, b""), ConnectionResetError("reset"), TimeoutError("slow"), OSError("dns"),
])
def test_never_live_without_200(tmp_path, answer):
    p = gh(101)
    report, _, _, _ = go(tmp_path, [p], {check_url(p): [answer, answer]})
    r = only(report)
    assert r["status"] != "live"
    assert r["status"] == "error"


# ---------- extra guards ----------

@pytest.mark.parametrize("body", [b"<html>Sign in</html>", b'{"id": "999"}', b"{}", b"[1, 2]", b"null"])
def test_200_with_wrong_or_missing_body_id_is_not_live(tmp_path, body):
    p = gh(101)
    report, _, _, _ = go(tmp_path, [p], {check_url(p): [(200, body), (200, body)]})
    r = only(report)
    assert (r["status"], r["http_code"]) == ("error", 200)


def test_check_urls_match_plan(tmp_path):
    assert check_url(gh(8656900002)) == "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/8656900002"
    assert check_url(gh(5601879, "stripe")) == "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/5601879"
    assert check_url(lv("186b763a-2a61-4563-8813-ff6b40c9c8a7")) == \
        "https://api.lever.co/v0/postings/spotify/186b763a-2a61-4563-8813-ff6b40c9c8a7"


def test_id_is_escaped_in_url():
    url = check_url(gh("1/../../evil"))
    assert url == "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/1%2F..%2F..%2Fevil"
    ensure_allowed(url)


def test_lever_site_other_than_spotify_is_refused():
    with pytest.raises(NotAllowed):
        check_url(Posting("acme", "lever", "x", "t", "https://jobs.lever.co/acme/x"))


@pytest.mark.parametrize("url", [
    "http://boards-api.greenhouse.io/v1/boards/stripe/jobs/1",
    "https://boards-api.greenhouse.io.evil.com/v1/boards/stripe/jobs/1",
    "https://api.lever.co@evil.com/v0/postings/spotify/x",
    "https://stripe.com/jobs/search?gh_jid=1",
    "https://api.lever.co:8443/v0/postings/spotify/x",
])
def test_http_get_refuses_hosts_outside_plan(url):
    with pytest.raises(NotAllowed):
        http_get(url, 5)


def test_no_retry_started_if_it_cannot_finish_in_time(tmp_path):
    p, q = gh(1), gh(2)
    # First attempt ends at 114 s; a retry would need 114 + 2 + 5 > 120.
    clock = Clock()
    fake = FakeHTTP(clock, {check_url(p): [(500, b"")]}, cost=114)
    report = run([p, q], tmp_path / "o.json", get=fake, clock=clock, sleep=clock.sleep)
    first, second = report["results"]
    assert (first["status"], first["attempts"], first["http_code"]) == ("unchecked", 1, 500)
    assert second["status"] == "unchecked"
    assert report["run"]["stop_reason"] == "time_limit_reached"
    assert clock.sleeps == []


def test_request_budget_is_enforced(tmp_path, monkeypatch):
    monkeypatch.setattr(liveness, "MAX_REQUESTS", 3)
    postings = [gh(i) for i in range(1, 6)]
    report, fake, _, _ = go(tmp_path, postings, cost=0.01)
    assert len(fake.calls) == 3
    assert [r["status"] for r in report["results"]] == ["live", "live", "live", "unchecked", "unchecked"]
    assert report["run"]["stop_reason"] == "request_budget_reached"


def test_all_errors_reports_all_checks_failed(tmp_path):
    postings = [gh(1), lv("u")]
    report, _, _, out = go(tmp_path, postings, default=lambda url: (500, b""))
    assert report["run"]["stop_reason"] == "all_checks_failed"
    assert out.exists()


def test_normal_run_has_no_stop_reason(tmp_path):
    report, _, _, _ = go(tmp_path, [gh(1), gh(2)])
    assert report["run"]["stop_reason"] is None
    assert report["run"]["requests_made"] == 2


def test_default_output_path_is_inside_repo_output():
    assert liveness.OUTPUT == liveness.REPO / "output" / "liveness_results.json"
