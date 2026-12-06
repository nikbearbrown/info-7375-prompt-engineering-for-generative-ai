"""Network boundary (PLAN §6), enforced before any dispatch. Written before js4/ exists."""
import pytest

from js4 import live, netpolicy  # noqa: E402

BOARDS = {("greenhouse", "databricks"), ("ashby", "notion")}
OK = [
    "https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/6865704002",
    "https://api.ashbyhq.com/posting-api/job-board/notion",
]
BAD = [
    ("POST", "https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true"),
    ("GET", "http://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true"),
    ("GET", "https://evil.example/v1/boards/databricks/jobs?content=true"),
    ("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true"),   # not a configured board
    ("GET", "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/123?x=1"),    # no query on per-job
    ("GET", "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/abc"),
    ("GET", "https://u:p@boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true"),
    ("GET", "https://boards-api.greenhouse.io:8443/v1/boards/databricks/jobs?content=true"),
    ("GET", "https://boards-api.greenhouse.io/v1/boards/databricks/applications"),
]


@pytest.mark.parametrize("url", OK)
def test_allowed(url):
    netpolicy.check_request("GET", url, BOARDS)


@pytest.mark.parametrize("method,url", BAD)
def test_refused(method, url):
    with pytest.raises(netpolicy.PolicyError):
        netpolicy.check_request(method, url, BOARDS)


def test_budget_is_charged_before_dispatch_and_refuses_when_spent():
    b = live.Budget({"per_job_gets_per_run": 1})
    b.take("per_job_gets_per_run")
    calls = []
    with pytest.raises(live.BudgetExhausted):
        b.take("per_job_gets_per_run")
        calls.append("dispatched")
    assert calls == []


def test_claude_calls_budget_is_zero():
    import json
    from tests.helpers import ROOT
    assert json.loads((ROOT / "config" / "budgets.json").read_text())["claude_digest_calls_per_run"] == 0
