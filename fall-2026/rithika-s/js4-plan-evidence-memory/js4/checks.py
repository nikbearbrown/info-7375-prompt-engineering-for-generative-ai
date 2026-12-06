"""Evidence checks (PLAN.md step 7). One result per claim:
pass / fail / not-checked.

C1 live         re-fetch the board list (agent.policy request check first,
                then agent.fetch). One request per run, shared by all live
                claims, taken from the request budget. Seeded mode, a network
                error, a policy refusal or an exhausted budget: not-checked.
C2 new          posting id absent from the memory snapshot read in step 1.
C3 location     value equals the raw location.name exactly.
C4 sponsorship  value is an exact, non-empty substring of the once
                HTML-unescaped raw content; otherwise fail.
C5 pay          every number in value and text (except the posting's own
                id) appears in the raw content (commas ignored). A pay claim
                with no number fails.
C6 count        value.n equals the trace count named by value.of.
C7 Worker B     every quoted_evidence string is an exact substring of the
                once HTML-unescaped raw content of that posting.
C4/C7 failures that WOULD match after a second html.unescape stay FAIL; the
detail says so ("would match after second unescape ...").
A claim about a posting id that is not in this run's raw file fails.
"""

import html
import json
import re
import urllib.error
from pathlib import Path

from agent import fetch as agent_fetch
from agent import policy
from js4.budget import BudgetExhausted
from js4.postings import RawInvalid, parse_raw

PASS, FAIL, NOT_CHECKED = "pass", "fail", "not-checked"
CHECK_FOR_TYPE = {"live": "C1", "new": "C2", "location": "C3",
                  "sponsorship": "C4", "pay": "C5", "count": "C6"}
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text):
    """Numbers as normalized strings: commas removed, trailing ',' dropped."""
    found = set()
    for m in _NUMBER.findall(text or ""):
        n = m.rstrip(",").replace(",", "")
        if n:
            found.add(n)
    return found


NOT_SUBSTRING = "quote is not an exact substring of raw content"
SECOND_UNESCAPE = ("would match after second unescape (likely formatting "
                   "difference)")


def quote_fail_detail(quote, posting):
    """Detail for a failed quote. The result stays FAIL either way: the
    note only says whether a second html.unescape of the content would
    have matched (e.g. "R&D" against "R&amp;D")."""
    if (isinstance(quote, str) and quote.strip()
            and quote in html.unescape(posting["content_unescaped"])):
        return f"{NOT_SUBSTRING}; {SECOND_UNESCAPE}"
    return NOT_SUBSTRING


def default_fetcher(url, timeout):
    """Real network GET. Never used by tests (they pass a fake fetcher).

    Same checks as agent.fetch (allow-list, redirect re-check), but with the
    inherited max_request_seconds instead of agent.fetch's fixed 30 s.
    """
    import urllib.request
    agent_fetch.check_url(url)
    opener = urllib.request.build_opener(
        agent_fetch._AllowListRedirectHandler())
    request = urllib.request.Request(
        url, headers={"User-Agent": "js4-job-search-agent/1.0"})
    with opener.open(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        return response.read()


class LiveBoard:
    """Fetches the live board at most once per run, on first use."""

    def __init__(self, mode, url, fetcher, budget, trace):
        self.mode, self.url, self.fetcher = mode, url, fetcher
        self.budget, self.trace = budget, trace
        self._done = False
        self.ids = None
        self.reason = None

    def lookup(self):
        if self._done:
            return self.ids, self.reason
        self._done = True
        if self.mode != "live":
            self.reason = "seeded mode: no network"
            return None, self.reason
        try:
            self.budget.take_request()
        except BudgetExhausted as exc:
            self.reason = f"budget: {exc.limit}"
            self.trace.log("budget_exhausted", worker="C1", limit=exc.limit)
            return None, self.reason
        try:
            policy.check_request("GET", self.url)
            data = self.fetcher(self.url)
            self.ids = {p["id"] for p in parse_raw(data)}
            self.trace.log("live_recheck", url=self.url, ok=True,
                           postings=len(self.ids))
        except policy.PolicyRefusal as exc:
            self.reason = f"policy refusal: {exc.code}"
        except (urllib.error.URLError, OSError, ValueError,
                RawInvalid, agent_fetch.FetchRefused) as exc:
            self.reason = f"network error: {type(exc).__name__}: {exc}"
        if self.reason:
            self.trace.log("live_recheck", url=self.url, ok=False,
                           reason=self.reason)
        return self.ids, self.reason


def check_claim(claim, ctx):
    """(check_id, result, detail) for one claim."""
    ctype = claim["type"]
    check = CHECK_FOR_TYPE[ctype]
    value = claim["value"]
    if ctype == "count":
        counts = ctx["counts"]
        of, n = value["of"], value["n"]
        if of not in counts:
            return check, FAIL, f"no trace count named {of!r}"
        if counts[of] == n:
            return check, PASS, f"trace {of} = {n}"
        return check, FAIL, f"claim says {n}, trace {of} = {counts[of]}"

    pid = claim["posting_id"]
    posting = ctx["postings"].get(pid)
    if posting is None:
        return check, FAIL, f"posting {pid} is not in this run's raw file"

    if ctype == "live":
        ids, reason = ctx["live"].lookup()
        if ids is None:
            return check, NOT_CHECKED, reason
        present = pid in ids
        result = PASS if present == value else FAIL
        return check, result, f"on live board now: {present}"
    if ctype == "new":
        absent = str(pid) not in ctx["memory_postings"]
        result = PASS if absent == value else FAIL
        return check, result, f"absent from memory snapshot: {absent}"
    if ctype == "location":
        actual = posting["location"]
        if value == actual:
            return check, PASS, f"raw location {actual!r}"
        return check, FAIL, f"claim {value!r} != raw location {actual!r}"
    if ctype == "sponsorship":
        if value.strip() and value in posting["content_unescaped"]:
            return check, PASS, "quote found in raw content"
        return check, FAIL, quote_fail_detail(value, posting)
    if ctype == "pay":
        claimed = (numbers_in(value) | numbers_in(claim["text"])) - {str(pid)}
        if not claimed:
            return check, FAIL, "pay claim contains no number"
        missing = sorted(claimed - numbers_in(posting["content_unescaped"]))
        if missing:
            return check, FAIL, f"numbers not in raw content: {missing}"
        return check, PASS, f"all numbers found: {sorted(claimed)}"
    raise ValueError(f"unknown claim type {ctype!r}")


def check_b_quotes(b_entries, postings):
    """C7. Returns (per_quote, per_entry)."""
    per_quote, per_entry = [], []
    for e in b_entries:
        if e.get("status") != "judged":
            continue
        pid = e["posting_id"]
        posting = postings.get(pid)
        results = []
        for q in e.get("quoted_evidence", []):
            ok = (posting is not None and isinstance(q, str) and q.strip()
                  and q in posting["content_unescaped"])
            results.append(PASS if ok else FAIL)
            record = {"posting_id": pid, "quote": q, "check": "C7",
                      "result": results[-1]}
            if not ok:
                record["detail"] = (quote_fail_detail(q, posting)
                                    if posting is not None else
                                    f"posting {pid} is not in this run's "
                                    f"raw file")
            per_quote.append(record)
        per_entry.append({"posting_id": pid, "check": "C7",
                          "result": PASS if results and
                          all(r == PASS for r in results) else FAIL})
    return per_quote, per_entry


def run_checks(claims, *, run_id, mode, postings, memory_postings, counts,
               b_entries, budget, trace, board_url=None, fetcher=None):
    """Return the evidence dict (one result per claim, plus C7)."""
    if board_url is None:
        board_url = agent_fetch.board_url("scaleai")
    if fetcher is None:
        timeout = budget.limits["max_request_seconds"]

        def fetcher(url):
            return default_fetcher(url, timeout)
    ctx = {"postings": postings, "memory_postings": memory_postings or {},
           "counts": counts,
           "live": LiveBoard(mode, board_url, fetcher, budget, trace)}
    results = []
    for index, claim in enumerate(claims):
        check, result, detail = check_claim(claim, ctx)
        results.append({"index": index, "posting_id": claim["posting_id"],
                        "type": claim["type"], "value": claim["value"],
                        "text": claim["text"], "check": check,
                        "result": result, "detail": detail})
    per_quote, per_entry = check_b_quotes(b_entries, postings)
    totals = {r: sum(1 for x in results if x["result"] == r)
              for r in (PASS, FAIL, NOT_CHECKED)}
    evidence = {"run_id": run_id, "mode": mode, "claims": results,
                "worker_b_quotes": per_quote,
                "worker_b_entries": per_entry, "totals": totals}
    trace.log("evidence_checks", totals=totals,
              b_entries={r: sum(1 for x in per_entry if x["result"] == r)
                         for r in (PASS, FAIL)})
    return evidence


def write_evidence(evidence, run_dir, root=policy.ROOT):
    path = Path(run_dir) / "evidence.json"
    data = json.dumps(evidence, indent=2, sort_keys=True,
                      ensure_ascii=False) + "\n"
    return policy.write_new(path, data.encode("utf-8"), root)
