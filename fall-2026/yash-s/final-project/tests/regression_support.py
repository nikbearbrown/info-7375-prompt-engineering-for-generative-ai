"""Support for Claude Code's regression tests (tests/test_gate_regressions.py). It contains NO expected outcomes.

Written by Claude Code on 2026-12-17, at Yash's request ("Add regression tests for the changes and the most important
known gaps"). These are NOT Yash's tests: his own cases are tests/test_my_gate.py and tests/my-cases/.

Project(folder, ...) is the planned gate Harness (tests/gate_harness.py, unchanged) with a few more ways to build
the SYNTHETIC project. Every Harness call works on it unchanged:
    kinds={n: "skip" | "escalate"}   card n is an item the agent skipped or escalated (in pre_review), not proposed
    empty_text={n, ...}               card n's posting has no text, so its card is text_unavailable (C2.2)
    observation_date="YYYY-MM-DD"     the proposal's scope names this date instead of the UTC date of observed_at
    cards=11                          more cards than one batch holds (C4.4)
Extra calls (all through the same request handler as the review page):
    p.add_proposal(run_id)            a NEW proposal, observed now, from what the board serves now (P1, P4)
    p.view_card_in(proposal_id, n)    card n of that proposal, as the review page shows it
    p.decide(card, decision, reason, **kw)   like submit(), but returns the whole answer, with "failing"
    p.request(method, path, ...)      one raw request -> (status, headers, answer): the answer is parsed JSON when
                                      the server says application/json, otherwise the raw bytes (an HTML page)
    p.files()                         {relative path: SHA-256} of every file under the project folder
    p.log_lines()                     the gate log, parsed
"""
import hashlib
import json
import urllib.parse

import gate_harness as GH
from gate_harness import APP, APPROVER, LIVE, PROP, Harness, encode_content, synthetic_job


def scripted_transport(listing_jobs=(), lookups=None, openai_jobs=(), listing_status=200, calls=None):
    """A transport (url -> answer) for liveness tests, with no network. Every URL must pass the real policy first.
    listing_jobs: the postings in the Anthropic listing. lookups: {posting id: answer dict} for the Anthropic
    single-posting lookup (missing ids answer 404). listing_status: the Anthropic listing's HTTP status."""
    lookups = lookups or {}

    def get(url):
        GH.POLICY.check_request("GET", url)
        if calls is not None:
            calls.append(url)
        if url == LIVE.LISTING_URLS["anthropic"]:
            if listing_status != 200:
                return {"status": listing_status, "body": b"{}"}
            return {"status": 200, "body": json.dumps({"jobs": list(listing_jobs)}).encode("utf-8")}
        if url == LIVE.LISTING_URLS["openai"]:
            return {"status": 200, "body": json.dumps({"jobs": list(openai_jobs)}).encode("utf-8")}
        m = GH.LOOKUP.match(url)
        if m and m.group(1) in lookups:
            return dict(lookups[m.group(1)])
        return {"status": 404, "body": b'{"status":404,"error":"Job not found"}'}
    return get


class Project(Harness):
    def __init__(self, folder, network="fake_live", cards=3, kinds=None, empty_text=(), observation_date=None):
        self._kinds = dict(kinds or {})
        self._empty = set(empty_text)
        self._observation_date = observation_date
        self._cards = cards
        orig = GH.synthetic_job

        def job(n):
            j = orig(n)
            if n in self._empty:
                j["content"] = encode_content("")
            return j
        GH.synthetic_job = job                       # only while the parent builds the project
        try:
            super().__init__(folder, network=network, cards=cards)
        finally:
            GH.synthetic_job = orig
        if self._kinds or self._observation_date:
            self._rebuild_first_proposal()

    # ------------------------------------------------------------------ building
    def _outcomes(self, jobs, raw_file, raw_sha):
        out = []
        for i, j in enumerate(jobs):
            n = self.numbers[f"anthropic:{j['id']}"]
            evidence = {"raw_file": raw_file, "raw_sha256": raw_sha, "json_path": f"jobs[{i}]"}
            kind = self._kinds.get(n, "propose")
            if kind == "propose":
                out.append({"key": self.keys[n], "outcome": "propose", "category": "confirmed", "score": 80 + n,
                            "reasons": [f"SYNTHETIC: the title matches a target role (card {n})"], "claims": {},
                            "authorization": "unknown: no visa or work-authorization wording (not eligible, not ineligible)",
                            "authorization_matches": [],
                            "quoted_untrusted": {"title": j["title"], "location": j["location"]["name"],
                                                 "url": j["absolute_url"]},
                            "evidence": evidence})
            else:
                out.append({"key": self.keys[n], "outcome": kind, "score": 40 + n, "js3_decision": "review",
                            "reason": f"SYNTHETIC: the agent's {kind} reason for card {n}", "evidence": evidence})
        return out

    def _write_run(self, run_id, jobs, observed, observation_date=None):
        raw_file = f"runs/{run_id}/anthropic/raw-greenhouse-anthropic-SYNTHETIC.json"
        listing = json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}, indent=1).encode("utf-8")
        raw = self.store / raw_file
        raw.parent.mkdir(parents=True, exist_ok=True)
        with open(raw, "xb") as f:
            f.write(listing)
        raw_sha = hashlib.sha256(listing).hexdigest()
        sources = {"anthropic": {"listing_url": LIVE.LISTING_URLS["anthropic"], "http_status": 200,
                                 "raw_file": raw_file, "raw_sha256": raw_sha, "listed": len(jobs)}}
        scope = {"boards": ["anthropic"], "persona": PROP.PERSONA,
                 "observation_date": observation_date or observed[:10]}
        prop = PROP.assemble(scope, run_id, observed, sources, self._outcomes(jobs, raw_file, raw_sha), observed,
                             "SYNTHETIC")
        PROP.write_proposal(self.store, prop)
        return prop

    def _rebuild_first_proposal(self):
        """Replaces the parent's proposal (nothing has been shown or decided yet) with one that has the options."""
        (self.store / "proposals" / f"{self.proposal_id}.json").unlink()
        raw = json.loads((self.store / GH.RAW_FILE).read_text(encoding="utf-8"))
        (self.store / GH.RAW_FILE).unlink()
        self.proposal = self._write_run(GH.RUN_ID, raw["jobs"], PROP.iso(GH.START), self._observation_date)
        self.proposal_id = self.proposal["proposal_id"]

    def add_proposal(self, run_id):
        jobs = [GH.copy.deepcopy(self.board.jobs[k.split(":", 1)[1]]) for _, k in sorted(self.keys.items())]
        return self._write_run(run_id, jobs, PROP.iso(self.clock()))["proposal_id"]

    # ------------------------------------------------------------------ requests
    def request(self, method, path, form=None, token="valid", host="local", origin="local", content_type=None):
        headers = self._headers(host, origin if method == "POST" else None)
        body = b""
        if method == "POST":
            form = dict(form or {})
            if token == "valid":
                form["token"] = self.app.session_token
            headers["Content-Type"] = content_type or APP.FORM_TYPE
            body = urllib.parse.urlencode(form).encode("utf-8")
        status, out_headers, data = self.app.handle(method, path, headers, body)
        if out_headers.get("Content-Type", "").startswith("application/json"):
            return status, out_headers, json.loads(data)
        return status, out_headers, data              # not JSON: the test checks the status, not a parse error

    def view_card_in(self, proposal_id, n):
        q = urllib.parse.urlencode({"proposal_id": proposal_id, "key": self.keys[n]})
        status, _, doc = self.request("GET", f"/api/card?{q}")
        if status != 200:
            raise AssertionError(f"GET /api/card answered {status}: {doc}")
        return doc

    def decide(self, card, decision, reason, approver=APPROVER, **kw):
        status, _, doc = self.request("POST", "/decide", {
            "proposal_id": card["proposal_id"], "posting_key": card["posting_key"], "card_hash": card["card_hash"],
            "proposal_fingerprint": card["proposal_fingerprint"], "decision": decision, "reason": reason,
            "approver": approver}, **kw)
        if status != 200:
            raise AssertionError(f"POST /decide answered {status}: {doc}")
        return doc

    # ------------------------------------------------------------------ reading
    def files(self):
        return {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(self.root.rglob("*")) if p.is_file()}

    def log_lines(self):
        log = self.store / "logs" / "gate-log.jsonl"
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
