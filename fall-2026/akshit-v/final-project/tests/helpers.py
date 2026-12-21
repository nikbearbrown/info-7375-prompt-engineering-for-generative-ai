"""Offline test harness: fake network, fake clock, stubbed `claude -p`, fake terminal (tests/CASES.md preamble).

Every fixture company, board and person here is fictional.
"""
import datetime as dt
import html
import json
import re
import shutil
import tempfile
from pathlib import Path

from sponsorscout import gates, lca, rules, stages, util
from sponsorscout.http import Response
from sponsorscout.run import Run

ROOT = util.ROOT
JACK = ROOT / "fixtures" / "persona-jack-spencer.json"
EXPIRED = ROOT / "fixtures" / "persona-expired-opt.json"
CANARY = {"greenhouse": "canary-gh", "lever": "canary-lv", "ashby": "canary-ab", "fake": "zz-sponsorscout-canary-0"}
TODAY = dt.date(2026, 12, 19)
NEWEST = "2026-09-30"


def gh_probe(name):
    return json.dumps({"name": name, "content": ""}).encode()


def gh_jobs(jobs):
    return json.dumps({"jobs": [{"id": i + 1, "title": j["title"], "location": {"name": j.get("location", "New York, NY")},
                                 "content": html.escape("<p>" + j.get("text", "Join our data team.") + "</p>"),
                                 "absolute_url": f"https://example.test/job/{i + 1}"} for i, j in enumerate(jobs)]}).encode()


def lever_jobs(jobs):
    return json.dumps([{"id": f"lv-{i + 1}", "text": j["title"], "categories": {"location": j.get("location", "New York, NY")},
                        "descriptionPlain": j.get("text", "Join our data team."), "lists": [], "additionalPlain": "",
                        "hostedUrl": f"https://example.test/lv/{i + 1}"} for i, j in enumerate(jobs)]).encode()


def ashby_jobs(jobs):
    return json.dumps({"apiVersion": "1", "jobs": [{"id": f"ab-{i + 1}", "title": j["title"],
                                                    "location": j.get("location", "New York, NY"),
                                                    "descriptionPlain": j.get("text", "Join our data team."),
                                                    "jobUrl": f"https://example.test/ab/{i + 1}", "isListed": True}
                                                   for i, j in enumerate(jobs)]}).encode()


def canary_routes():
    return {f"https://boards-api.greenhouse.io/v1/boards/{CANARY['greenhouse']}/jobs?content=true": (200, gh_jobs([])),
            f"https://api.lever.co/v0/postings/{CANARY['lever']}?mode=json": (200, lever_jobs([])),
            f"https://api.ashbyhq.com/posting-api/job-board/{CANARY['ashby']}": (200, ashby_jobs([]))}


def gh_routes(slug, name, jobs, jobs_status=200):
    return {f"https://boards-api.greenhouse.io/v1/boards/{slug}": (200, gh_probe(name)),
            f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true":
                (jobs_status, gh_jobs(jobs) if jobs_status == 200 else b"<html>error</html>")}


class FakeTransport:
    """url -> (status, body) or a list of them (served in turn). Anything else: 404."""
    def __init__(self, routes=None, raise_on_call=False):
        self.routes, self.calls, self.raise_on_call = dict(routes or {}), [], raise_on_call
        self.headers = []

    def __call__(self, url, headers):
        if self.raise_on_call:
            raise AssertionError(f"network call in a no-network test: {url}")
        self.calls.append(url)
        self.headers.append(headers)
        r = self.routes.get(url, (404, b'{"error":"not found"}'))
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        status, body = r
        return Response(url, status, body if isinstance(body, bytes) else json.dumps(body).encode())


class StubLLM:
    """Stands in for `claude -p`. Default: agrees with the code on every posting and suggests no aliases."""
    def __init__(self, second=None, alias=None, raise_on_call=False):
        self.second, self.alias, self.calls, self.raise_on_call = second, alias, [], raise_on_call

    def __call__(self, system, user, timeout):
        if self.raise_on_call:
            raise AssertionError("LLM call in a no-LLM test")
        self.calls.append({"system": system, "user": user, "timeout": timeout})
        if system.startswith("You suggest public job-board slugs"):
            batch = json.loads(user)
            return {"raw_text": json.dumps({"aliases": (self.alias or (lambda b: {}))(batch)}), "call_error": None,
                    "timed_out": False}
        payload = json.loads(user)
        if self.second:
            return self.second(payload)
        return {"raw_text": json.dumps({"postings": agree(payload)}), "call_error": None, "timed_out": False}


def agree(payload, flip=()):
    out = []
    excluded = json.loads(JACK.read_text(encoding="utf-8"))["exclude_posting_location_patterns"]
    for p in payload["postings"]:
        e = rules.evaluate_posting({"title": p["title"], "location": p["location"], "text": p["text"]}, excluded)
        q = e["qualifies"] if p["id"] not in flip else not e["qualifies"]
        out.append({"id": p["id"], "qualifies": q, "reason": "stub", "quote": p["text"][:20] or p["title"]})
    return out


class FakeIO:
    """A terminal. `answer(prompt, printed)` returns what the person types."""
    def __init__(self, answer, tty=True):
        self.answer, self.tty, self.printed, self.prompts = answer, tty, [], []

    def input(self, prompt):
        self.prompts.append(prompt)
        return self.answer(prompt, self.printed)

    def print(self, s=""):
        self.printed.append(str(s))

    def stdin_tty(self):
        return self.tty

    def stdout_tty(self):
        return self.tty


def g1_answers(decisions, wrong_sha=False, default="a"):
    """decisions: slug -> 'a' | 'r' | 'd' | 'q'. Types the evidence SHA-256 shown on screen."""
    def answer(prompt, printed):
        shown = [l for l in printed if l.startswith("Proposed board:") or l.startswith("Evidence SHA-256:")]
        if prompt.startswith("approve (a)"):
            slug = re.search(r"slug (\S+)", [l for l in shown if l.startswith("Proposed board:")][-1]).group(1)
            return decisions.get(slug, default)
        if prompt.startswith("Type the first"):
            sha = [l for l in shown if l.startswith("Evidence SHA-256:")][-1].split(":", 1)[1].strip()
            return "0" * 12 if wrong_sha else sha[:12]
        return ""
    return answer


def lca_row(name, status="Certified", date="2026-08-15", visa="H-1B", case="I-200-26227-000001", title="Data Analyst"):
    return {"CASE_NUMBER": case, "CASE_STATUS": status, "DECISION_DATE": date, "VISA_CLASS": visa,
            "EMPLOYER_NAME": name, "JOB_TITLE": title, "SOC_TITLE": "Data Scientists", "WAGE_RATE_OF_PAY_FROM": "85000",
            "WAGE_UNIT_OF_PAY": "Year", "WORKSITE_CITY": "New York", "WORKSITE_STATE": "NY"}


class Env:
    """One temporary out/ with one run. Use as a context manager."""
    def __init__(self, run_id="t1", persona=JACK):
        self.tmp = Path(tempfile.mkdtemp(prefix="ss-test-"))
        self.out = self.tmp / "out"
        self.clock = util.FakeClock()
        self.run = Run(self.out / "runs" / run_id, self.out, self.clock)
        self.persona = self.tmp / "persona.json"
        shutil.copyfile(persona, self.persona)
        self.transport = FakeTransport(canary_routes())
        self.llm = StubLLM()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def g0(self, tty=True):
        sha = util.sha256_file(self.persona)
        io = FakeIO(lambda p, _: "approve" if p.startswith("approve") else sha[:12], tty=tty)
        return gates.g0(self.run, self.persona, io, TODAY)

    def fetch(self, companies, lca_rows=(), known=None, routes=None, budget=None, newest=NEWEST):
        self.transport.routes.update(routes or {})
        snap = {"newest_decision_date": newest, "extract_sha256": "test",
                "rows": {c["company_name"]: lca.rows_for(c["company_name"], list(lca_rows)) for c in companies}}
        return stages.stage_fetch(self.run, companies, known or {}, snap, self.transport, self.llm, CANARY, budget)

    def decide(self, decisions=None, wrong_sha=False, tty=True, default="a"):
        io = FakeIO(g1_answers(decisions or {}, wrong_sha, default), tty=tty)
        self.last_io = io
        return stages.stage_decide(self.run, io)

    def verdict(self, sec=None, heldout=False, eval_dir=None, budget=None):
        return stages.stage_verdict(self.run, self.transport, self.llm, sec_user_agent=sec, heldout=heldout,
                                    eval_dir=eval_dir, budget_overrides=budget)

    def verdicts(self):
        return {r["company"]: r for r in self.run.read_json("verdicts.json")["verdicts"]}

    def card(self, name):
        return self.run.read_json(f"cards/{util.company_key(name)}.json")

    def full(self, companies, lca_rows=(), known=None, routes=None, decisions=None):
        self.g0()
        self.fetch(companies, lca_rows, known, routes)
        self.decide(decisions)
        return self.verdict()


def company(name, titles="", website="example.test"):
    return {"company_name": name, "website": website, "top_job_titles_sponsored": titles}


def known_gh(name, slug):
    return {name: [{"ats": "greenhouse", "slug": slug, "source": "test"}]}
