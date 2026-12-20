"""The test harness for the gate tests: the interface planned in gate_test_support.py.

Written by Claude Code on 2026-12-16, after Yash's commit 7c1e2cd2. It implements the planned interface exactly
as documented in gate_test_support.py (no call was added, removed or changed). It contains NO expected outcomes.

What is real and what is synthetic
  * REAL: every module of the project (app.py, gate.py, review_card.py, proposal.py, liveness.py, policy.py,
    pause.py, reasons.py, fingerprint.py) and the project's own config/approvers.json, copied into the test's
    temporary folder. A decision goes through ReviewApp.handle() as an HTTP-style request (method, headers,
    form body), exactly as the review page will send it. Pausing and resuming go through pause.command(), the
    same code as `python3 pause.py ...`.
  * SYNTHETIC (labeled as such in the data): the postings, the run's raw listing, and the proposal, built
    with proposal.assemble(); and the board, which answers HTTP requests like the real Greenhouse and Ashby
    endpoints, with no network. Every request it receives must pass policy.check_request() first.
  * The network is blocked for the whole test process by tests/netguard/sitecustomize.py (copied from JS5).

view_card() and shortlist_view() read the JSON routes /api/card and /api/shortlist (moved there on 2026-12-17,
when the HTML pages took /card and /shortlist; internals only, the interface is unchanged).

Card n is posting "anthropic:<900000 + n>". All synthetic postings are on the Anthropic board, because the
contract's "confirmed removed" (an Anthropic 404) exists only there.
"""
import copy
import datetime
import html
import importlib.util
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

_spec = importlib.util.spec_from_file_location("final_project_netguard", HERE / "netguard" / "sitecustomize.py")
_netguard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_netguard)                       # blocks every socket connection in this process

import app as APP            # noqa: E402
import gate as GATE          # noqa: E402
import liveness as LIVE      # noqa: E402
import pause as PAUSE        # noqa: E402
import policy as POLICY      # noqa: E402
import proposal as PROP      # noqa: E402

START = datetime.datetime(2026, 12, 16, 15, 0, 0, tzinfo=datetime.timezone.utc)
APPROVER = "Yash Saraf"
PORT = APP.DEFAULT_PORT
RUN_ID = "synthetic-harness-run"
RAW_FILE = f"runs/{RUN_ID}/anthropic/raw-greenhouse-anthropic-SYNTHETIC.json"
LOOKUP = re.compile(r"^https://boards-api\.greenhouse\.io/v1/boards/anthropic/jobs/([0-9]+)$")
RAW_FIELDS = {"text", "title", "location", "url"}
PROPOSAL_FIELDS = {"score", "category", "reasons", "authorization"}


class Outcome:
    def __init__(self, result, reason_code):
        self.result = result
        self.reason_code = reason_code

    def __repr__(self):
        return f"Outcome({self.result!r}, {self.reason_code!r})"


class Clock:
    def __init__(self, start):
        self.now = start

    def __call__(self):
        return self.now


def encode_content(text):
    """The Greenhouse form of a plain text: one <p> per line, the HTML itself HTML-escaped (as Greenhouse sends it).
    review_card.to_plain_text() turns it back into exactly `text` (one line per paragraph)."""
    return html.escape("".join(f"<p>{html.escape(line)}</p>" for line in text.split("\n")))


def synthetic_job(n):
    pid = 900000 + n
    lines = [f"SYNTHETIC test posting {n}. This is constructed test data, not a real job.",
             "Role: Applied AI Engineer (synthetic).",
             "You will build and evaluate language-model features with a small team.",
             "Location: San Francisco, CA (synthetic)."]
    return {"id": pid, "title": f"SYNTHETIC Applied AI Engineer {n}", "location": {"name": "San Francisco, CA"},
            "absolute_url": f"https://synthetic.invalid/postings/{pid}", "content": encode_content("\n".join(lines)),
            "updated_at": "2026-12-16T10:00:00-05:00", "data_label": "SYNTHETIC"}


def set_raw_field(job, field, value):
    if field == "text":
        job["content"] = encode_content(value)
    elif field == "title":
        job["title"] = value
    elif field == "location":
        job["location"] = {"name": value}
    elif field == "url":
        job["absolute_url"] = value
    else:
        raise KeyError(f"unknown posting field {field!r}; one of {sorted(RAW_FIELDS)}")


class FakeBoard:
    """Answers like the real boards, with no network. Every request must pass the real policy first."""

    def __init__(self, jobs):
        self.jobs = {str(j["id"]): copy.deepcopy(j) for j in jobs}
        self.removed = set()
        self.unreachable = False
        self.requests = []

    def get(self, url):
        POLICY.check_request("GET", url)
        self.requests.append(url)
        if self.unreachable:
            return {"status": None, "error": "timeout: the fake board does not answer"}
        if url == LIVE.LISTING_URLS["anthropic"]:
            jobs = [j for pid, j in sorted(self.jobs.items()) if pid not in self.removed]
            return {"status": 200, "body": json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode("utf-8")}
        if url == LIVE.LISTING_URLS["openai"]:
            return {"status": 200, "body": json.dumps({"jobs": []}).encode("utf-8")}
        m = LOOKUP.match(url)
        if m and m.group(1) in self.jobs and m.group(1) not in self.removed:
            return {"status": 200, "body": json.dumps(self.jobs[m.group(1)]).encode("utf-8")}
        return {"status": 404, "body": b'{"status":404,"error":"Job not found"}'}


class Harness:
    def __init__(self, folder, network="fake_live", cards=3):
        if network not in ("fake_live", "offline"):
            raise ValueError(f"network must be 'fake_live' or 'offline', not {network!r}")
        self.root = Path(folder) / "project"
        (self.root / "config").mkdir(parents=True)
        shutil.copy2(PROJECT / "config" / "approvers.json", self.root / "config" / "approvers.json")
        self.clock = Clock(START)
        self.simulated = network == "offline"
        self.store = self.root / "simulated" if self.simulated else self.root
        jobs = [synthetic_job(n) for n in range(1, cards + 1)]
        self.keys = {n: f"anthropic:{j['id']}" for n, j in zip(range(1, cards + 1), jobs)}
        self.numbers = {k: n for n, k in self.keys.items()}

        listing = json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}, indent=1).encode("utf-8")
        raw = self.store / RAW_FILE
        raw.parent.mkdir(parents=True)
        raw.write_bytes(listing)
        raw_sha = GATE.sha256_bytes(listing)
        observed = PROP.iso(START)
        outcomes = [{"key": self.keys[n], "outcome": "propose", "category": "confirmed", "score": 80 + n,
                     "reasons": [f"SYNTHETIC: the title matches a target role (card {n})"], "claims": {},
                     "authorization": "unknown: no visa or work-authorization wording (not eligible, not ineligible)",
                     "authorization_matches": [],
                     "quoted_untrusted": {"title": j["title"], "location": j["location"]["name"], "url": j["absolute_url"]},
                     "evidence": {"raw_file": RAW_FILE, "raw_sha256": raw_sha, "json_path": f"jobs[{i}]"}}
                    for i, (n, j) in enumerate(zip(range(1, cards + 1), jobs))]
        sources = {"anthropic": {"listing_url": LIVE.LISTING_URLS["anthropic"], "http_status": 200,
                                 "raw_file": RAW_FILE, "raw_sha256": raw_sha, "listed": len(jobs)}}
        scope = {"boards": ["anthropic"], "persona": PROP.PERSONA, "observation_date": observed[:10]}
        self.proposal = PROP.assemble(scope, RUN_ID, observed, sources, outcomes, observed, "SYNTHETIC")
        PROP.write_proposal(self.store, self.proposal)
        self.proposal_id = self.proposal["proposal_id"]

        if self.simulated:                                # saved fixtures; the board is never contacted
            fixtures = self.root / "fixtures" / "listings"
            fixtures.mkdir(parents=True)
            (fixtures / LIVE.LISTING_FILES["anthropic"]).write_bytes(listing)
            self.board = None
            transport = LIVE.fixture_get(fixtures)
        else:
            self.board = FakeBoard(jobs)
            transport = self.board.get
        self.gate = GATE.Gate(self.root, simulated=self.simulated, transport=transport, clock=self.clock)
        self.app = APP.ReviewApp(self.gate, port=PORT)

    # ------------------------------------------------------------------ requests to the review page
    def _headers(self, host="local", origin=None):
        h = {"Host": f"127.0.0.1:{PORT}" if host == "local" else host}
        if origin is not None:
            h["Origin"] = f"http://127.0.0.1:{PORT}" if origin == "local" else origin
        return h

    def _post(self, path, fields, token="valid", origin="local", host="local"):
        form = dict(fields)
        if token == "valid":
            form["token"] = self.app.session_token
        elif token == "wrong":
            form["token"] = "a-wrong-token"
        elif token is not None:
            raise ValueError("token must be 'valid', 'wrong' or None")
        headers = self._headers(host, origin)
        headers["Content-Type"] = APP.FORM_TYPE
        status, _, body = self.app.handle("POST", path, headers, urllib.parse.urlencode(form).encode("utf-8"))
        doc = json.loads(body)
        if status != 200:
            raise AssertionError(f"POST {path} answered {status}: {doc}")
        return Outcome(doc["result"], doc["reason_code"])

    def view_card(self, n):
        q = urllib.parse.urlencode({"proposal_id": self.proposal_id, "key": self.keys[n]})
        status, _, body = self.app.handle("GET", f"/api/card?{q}", self._headers())
        doc = json.loads(body)
        if status != 200:
            raise AssertionError(f"GET /api/card answered {status}: {doc}")
        return doc

    def submit(self, card, decision, reason, approver=APPROVER, origin="local", token="valid", host="local"):
        return self._post("/decide", {"proposal_id": card["proposal_id"], "posting_key": card["posting_key"],
                                      "card_hash": card["card_hash"], "proposal_fingerprint": card["proposal_fingerprint"],
                                      "decision": decision, "reason": reason, "approver": approver},
                          token=token, origin=origin, host=host)

    def revoke(self, n, reason):
        return self._post("/revoke", {"posting_key": self.keys[n], "reason": reason, "approver": APPROVER})

    # ------------------------------------------------------------------ pause (the command-line path)
    def pause(self):
        out = PAUSE.command(["pause", "--by", APPROVER, "--reason", "Test input: paused from the command line."],
                            root=self.root, now=PROP.iso(self.clock()))
        if out["exit"] != 0:
            raise AssertionError(f"pause failed: {out['message']}")

    def resume(self, reason):
        out = PAUSE.command(["resume", "--by", APPROVER, "--reason", reason], root=self.root, now=PROP.iso(self.clock()))
        return Outcome("recorded", None) if out["exit"] == 0 else Outcome("refused", out["code"])

    def delete_pause_file_by_hand(self):
        (self.root / "config" / "PAUSED").unlink()

    # ------------------------------------------------------------------ changing the world
    def _rewrite_json(self, path, change):
        doc = json.loads(path.read_text(encoding="utf-8"))
        change(doc)
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    def change_on_disk(self, n, field, value):
        """Changes one field of card n's SOURCE data on disk: the raw listing (posting fields) or the proposal
        (the agent's fields). This simulates a change after the card was shown; it bypasses create-only on purpose."""
        key = self.keys[n]
        if field in RAW_FIELDS:
            index = next(i for i, it in enumerate(self.proposal["items"]) if it["key"] == key)
            path_text = self.proposal["items"][index]["evidence"]["json_path"]
            j = int(re.match(r"^jobs\[(\d+)\]$", path_text).group(1))
            self._rewrite_json(self.store / RAW_FILE, lambda doc: set_raw_field(doc["jobs"][j], field, value))
        elif field in PROPOSAL_FIELDS:
            def change(doc):
                for it in doc["items"]:
                    if it["key"] == key:
                        it[field] = value
            self._rewrite_json(self.store / "proposals" / f"{self.proposal_id}.json", change)
        else:
            raise KeyError(f"unknown field {field!r}; one of {sorted(RAW_FIELDS | PROPOSAL_FIELDS)}")

    def _board(self):
        if self.board is None:
            raise RuntimeError("offline (SIMULATED) mode has no board")
        return self.board

    def change_on_board(self, n, field, value):
        set_raw_field(self._board().jobs[self.keys[n].split(":", 1)[1]], field, value)

    def remove_from_board(self, n):
        self._board().removed.add(self.keys[n].split(":", 1)[1])

    def make_board_unreachable(self):
        self._board().unreachable = True

    def verify_entry(self, n):
        o = self.gate.verify_entry(self.keys[n])
        return Outcome(o.result, o.reason_code)

    def advance_clock(self, hours=0, days=0):
        self.clock.now = self.clock.now + datetime.timedelta(hours=hours, days=days)

    # ------------------------------------------------------------------ reading (never changes anything)
    def shortlist_entry(self, n):
        return self.gate.shortlist_entry(self.keys[n])

    def effect_since(self, n, before):
        """One CONTRACT section 14 shortlist effect: card n's entry now, compared with `before`."""
        after = self.shortlist_entry(n)
        if before is None and after is None:
            return "unchanged"
        if before is None:
            return "added_simulated" if after.get("simulated") else "added"
        if after is None:
            return "removed"
        if after["status"] == before["status"] and after.get("simulated") == before.get("simulated"):
            return "unchanged"
        if after["status"] in ("needs_re_review", "stale"):
            return after["status"]
        if after["status"] == "approved" and before["status"] in ("stale", "needs_re_review"):
            return "restored"
        return "unchanged"

    def update_staleness(self):
        return sorted(self.numbers[k] for k in self.gate.update_staleness() if k in self.numbers)

    def shortlist_view(self):
        status, _, body = self.app.handle("GET", "/api/shortlist", self._headers())
        if status != 200:
            raise AssertionError(f"GET /api/shortlist answered {status}")
        doc = json.loads(body)
        return {name: sorted(self.numbers[k] for k in doc[name] if k in self.numbers)
                for name in ("currently_approved", "stale", "needs_re_review")}
