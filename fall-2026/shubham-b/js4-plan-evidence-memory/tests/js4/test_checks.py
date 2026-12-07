"""The JS4 checks catch what they claim to and share no code with the generator."""

from __future__ import annotations

import ast

from job_search_agent.js4 import checks as checks_mod
from tests.conftest import REPO_ROOT

SRC = (
    "&lt;p&gt;We are &lt;b&gt;unable to sponsor&lt;/b&gt; visas at this time.&lt;/p&gt;"
)


def test_checks_import_only_the_standard_library() -> None:
    tree = ast.parse((REPO_ROOT / "src/job_search_agent/js4/checks.py").read_text())
    mods = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    mods |= {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    }
    assert not {m for m in mods if m.startswith("job_search_agent")}
    assert mods <= {"__future__", "html", "re", "collections.abc", "datetime", "typing"}


def test_k4_quote_in_source() -> None:
    assert (
        checks_mod.k4_quote_in_source("…We are unable to sponsor visas…", [SRC])[0]
        == checks_mod.PASS
    )
    assert (
        checks_mod.k4_quote_in_source("We are able to sponsor visas", [SRC])[0]
        == checks_mod.FAIL
    )
    assert (
        checks_mod.k4_quote_in_source("unable to sponsor | sponsor visas", [SRC])[0]
        == checks_mod.PASS
    )
    assert checks_mod.k4_quote_in_source(None, [SRC])[0] == checks_mod.CANNOT


def test_k2_new_vs_employer_date() -> None:
    prev = "2026-11-11T01:26:35+00:00"
    assert (
        checks_mod.k2_new_vs_employer_date("2026-11-20T10:00:00-05:00", prev)[0]
        == checks_mod.PASS
    )
    assert (
        checks_mod.k2_new_vs_employer_date("2026-09-03T13:30:34-04:00", prev)[0]
        == checks_mod.FAIL
    )
    assert checks_mod.k2_new_vs_employer_date(None, prev)[0] == checks_mod.CANNOT
    assert (
        checks_mod.k2_new_vs_employer_date("2026-09-03", None)[0] == checks_mod.CANNOT
    )


def test_k3_remote() -> None:
    assert checks_mod.k3_remote(True, {"isRemote": True})[0] == checks_mod.PASS
    assert (
        checks_mod.k3_remote(True, {"isRemote": False, "workplaceType": "OnSite"})[0]
        == checks_mod.FAIL
    )
    assert checks_mod.k3_remote(False, {})[0] == checks_mod.CANNOT


def test_k5_pay() -> None:
    ashby = {
        "compensation": {
            "summaryComponents": [
                {
                    "compensationType": "Salary",
                    "minValue": 150000,
                    "maxValue": 200000,
                    "currencyCode": "USD",
                },
                {
                    "compensationType": "EquityPercentage",
                    "minValue": 0.1,
                    "maxValue": 0.2,
                },
            ]
        }
    }
    gh = {
        "pay_input_ranges": [
            {"min_cents": 15000000, "max_cents": 20000000, "currency_type": "USD"}
        ]
    }
    assert checks_mod.k5_pay((150000, 200000), ashby)[0] == checks_mod.PASS
    assert checks_mod.k5_pay((150000, 200000), gh)[0] == checks_mod.PASS
    assert checks_mod.k5_pay((99000, 200000), ashby)[0] == checks_mod.FAIL
    assert checks_mod.k5_pay(None, ashby)[0] == checks_mod.FAIL
    assert checks_mod.k5_pay((1, 2), {})[0] == checks_mod.CANNOT


def test_k6_catches_42_in_trace_99_in_claim() -> None:
    trace = {"new": 42, "gone_confirmed": 3}
    ok = {
        "headline": "42 new postings, 3 gone.",
        "claims": [{"metric": "new", "value": 42, "text": "42 postings are new"}],
    }
    assert {r for r, _ in checks_mod.k6_summary(ok, trace)} == {checks_mod.PASS}
    planted = {
        "headline": "99 new postings.",
        "claims": [{"metric": "new", "value": 99, "text": "99 postings are new"}],
    }
    res = checks_mod.k6_summary(planted, trace)
    assert [r for r, _ in res] == [
        checks_mod.FAIL,
        checks_mod.FAIL,
    ] and "trace 42" in res[0][1]
    text_only = {
        "claims": [{"metric": "new", "value": 42, "text": "99 postings are new"}]
    }
    assert checks_mod.k6_summary(text_only, trace)[0][0] == checks_mod.FAIL
    assert (
        checks_mod.k6_summary({"claims": [{"metric": "vibes", "value": 1}]}, trace)[0][
            0
        ]
        == checks_mod.FAIL
    )
