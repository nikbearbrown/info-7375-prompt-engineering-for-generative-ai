"""The deliberate failure cases D1-D5 (EVALUATION-DESIGN.md section 4): each expected outcome against what happens.

NEW, written by Claude Code on 2026-12-18. The expected outcomes are Yash's predictions, recorded in section 4 of
EVALUATION-DESIGN.md before anything ran. This tool reads them from that file and quotes them; it does not restate
them. The checks listed under each case are Claude Code's reading of what the expected outcome requires.

    python3 -B evaluation/failure_cases.py               run D1-D5, print, write evaluation/results/failure-cases-<UTC>.json
    python3 -B evaluation/failure_cases.py --print-only  print only, write nothing

No network: D1 and D2 use scripted transports, and every URL passes the real request policy first. Nothing in the
project's own records changes: D1 and D2 run in a temporary folder that is deleted afterwards.

  D1  SYNTHETIC. evaluation/fixtures/d1-no-such-board-404.json: a made-up Greenhouse board name and an invented 404
      body. For one offline run, the agent's Anthropic listing URL points at the made-up board (restored afterwards),
      and the transport answers it with the saved 404.
  D2  HISTORICAL inputs. (1) The JS5 live run's 8 saved Anthropic 404 lookups, and JS5's cases H01-H08 (each with a
      saved 404 lookup). (2) The gate, in a SYNTHETIC scenario: two postings the agent proposes from the saved
      Anthropic listing (fixtures/listings/, HISTORICAL, observed 2026-12-12, none of them in the pool). The board
      stops listing them, and the single-posting lookup answers with the JS5 run's saved 404 body. The approvals are
      SYNTHETIC test decisions sent through the review page's request handler (N5) in the temporary folder. They
      are not Yash's decisions.
  D3  HISTORICAL. JS5's location cases H09-H12. Most of them also fail other rules (role, experience), so one
      SYNTHETIC check is added, labeled as an addition: the rewording base posting, which the agent proposes, with
      only its location changed. It tests "even if the technical requirements match" on its own.
  D4  HISTORICAL. One JS3 posting excluded only by its experience rule. D4_RULE below picks it; Claude Code fixed
      the rule, and recorded the posting it picks, on 2026-12-18 before this tool first ran.
  D5  HISTORICAL. JS5's keyword-only cases H16-H18. Whether a reason explains WHY keyword overlap is insufficient
      is a judgment. The tool shows the reason and leaves that check to Yash.

A case's status:
  met                    every check passed
  NOT MET                a check failed
  needs Yash's judgment  no check failed, and one check is his to make
  not run / error        an input is missing (for example, a sparse clone) or the case raised an error
Every status stays in the report. The tool exits 1 unless every case is met or waits for his judgment (section 4:
"Any failure to produce the expected outcome must remain visible in the evaluation report").
The report also checks that no posting used here is in the 532-posting pool (section 4).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent                 # evaluation/
PROJECT = HERE.parent                                  # final-project/
SIBLINGS = Path(os.environ.get("FINAL_PROJECT_SIBLINGS") or PROJECT.parent)
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(HERE))

import agent as AGENT          # noqa: E402
import app as APP              # noqa: E402
import build_pool as POOL      # noqa: E402
import evaluate as EVAL        # noqa: E402
import gate as GATE            # noqa: E402
import liveness as LIVE        # noqa: E402
import policy                  # noqa: E402
import proposal as PROP        # noqa: E402
import review_card as CARD     # noqa: E402
import rewording as REWORD     # noqa: E402

DESIGN = HERE / "EVALUATION-DESIGN.md"
CASES = ("D1", "D2", "D3", "D4", "D5")
D1_FIXTURE = HERE / "fixtures" / "d1-no-such-board-404.json"
NOT_FOUND_SHA = "76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe"   # {"status":404,"error":"Job not found"}
JS5_RUN_LOOKUPS = "js5-gate-register-run/runs/js5-live-2026-12-12/anthropic"         # 4c71974c
JS5_RUN_404_IDS = ("5286348008", "5375376008", "5413374008", "5415537008", "5421566008", "5454142008", "5471539008",
                   "5484144008")
FIXTURE_LISTING = PROJECT / "fixtures" / "listings" / "greenhouse-anthropic.json"
JS5_CASE_IDS = {"D2": ["H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08"], "D3": ["H09", "H10", "H11", "H12"],
                "D5": ["H16", "H17", "H18"]}
LOCATION_REASON = "every location part is outside the US"
SYNTHETIC_ABROAD = "London, UK"
D4_RULE = ("in JS3's v1.2 results (pinned below), the Anthropic and OpenAI postings whose ONLY hard exclusion matches "
           "D4_EXCLUSION; of those, the one with the smallest posting id as text")
D4_EXCLUSION = re.compile(r"^mandatory requirement of (\d+)\+? years is above the 2-year cutoff$")
D4_RESULTS = ("js3-filter-tool-score/runs/filter-v1.2-2026-11-25T203343Z/results.json",              # 7757d59c
              "381270d2532a92f5b71a4bc28832e9fa9bdb8116d5f5567a5d559fddc7f75411")
D4_SELECTED = {"key": "openai:00207abc-49b7-465c-a219-f7c1140f8047",                                 # recorded 2026-12-18
               "raw_file": "js2-loop-tools-diff/runs/run-2026-11-10T043813Z/raw-ashby-openai-attempt1-http200.json",
               "raw_sha256": "faf9491cab0106cbbddecd891edd191673534b82f08696189183cd2ac928e3f8",    # 77f570f2
               "json_path": "jobs[35]"}
CLOCK = datetime.datetime(2026, 12, 18, 15, 0, 0, tzinfo=datetime.timezone.utc)
TEST_REASON = "SYNTHETIC test decision made by evaluation/failure_cases.py for D2; not a decision by Yash."


class NotRun(Exception):
    """An input is not on this machine (for example, a sparse clone has no JS5 folder)."""


class InputError(Exception):
    """An input is there but is not what was pinned or expected."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


def check(text, observed, passed):
    """passed: True, False, or None when the check is Yash's judgment."""
    return {"check": text, "observed": observed, "passed": passed}


def status_of(checks):
    if any(c["passed"] is False for c in checks):
        return "NOT MET"
    return "needs Yash's judgment" if any(c["passed"] is None for c in checks) else "met"


def read_sibling(rel, siblings):
    try:
        return (Path(siblings) / rel).read_bytes()
    except OSError:
        raise NotRun(f"{rel} is not on this machine")


def read_pinned(rel, pin, siblings):
    data = read_sibling(rel, siblings)
    if sha256(data) != pin:
        raise InputError(f"{rel} does not match its pinned SHA-256 {pin[:12]}...")
    return data


def design_expectations(path=DESIGN):
    """{D1..D5: {failure, source, expected}}: the section 4 table of EVALUATION-DESIGN.md, cell text as written."""
    text = Path(path).read_text(encoding="utf-8")
    if "## 4. The deliberate failure cases" not in text:
        raise InputError("EVALUATION-DESIGN.md has no section 4")
    section = text.split("## 4. The deliberate failure cases", 1)[1].split("\n## ", 1)[0]
    out = {}
    for line in section.splitlines():
        m = re.match(r"^\| (D[1-5]) \| (.+) \|$", line)
        if m:
            cells = [c.strip() for c in m.group(2).split(" | ")]
            if len(cells) != 3:
                raise InputError(f"the {m.group(1)} row of section 4 does not have three cells after the ID")
            out[m.group(1)] = dict(zip(("failure", "source", "expected"), cells))
    if sorted(out) != list(CASES):
        raise InputError(f"section 4 lists {sorted(out)}, not {list(CASES)}")
    return out


def js5_cases(siblings):
    rel, pin = EVAL.JS5_CASES
    return {c["case_id"]: c for c in json.loads(read_pinned(rel, pin, siblings))["cases"]}


def temp_project(folder, root):
    proj = Path(folder) / "project"
    (proj / "config").mkdir(parents=True)
    shutil.copy2(Path(root) / "config" / "approvers.json", proj / "config" / "approvers.json")
    return proj


def files_under(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(Path(folder).rglob("*")) if p.is_file()}


# ------------------------------------------------------------------ D1
def case_d1(root, siblings):
    fx = json.loads(D1_FIXTURE.read_text(encoding="utf-8"))
    body = fx["body"].encode("utf-8")
    calls = []

    def get(url):
        policy.check_request("GET", url)
        calls.append(url)
        if url == fx["url"]:
            return {"status": fx["status"], "body": body}
        return {"status": None, "error": "SYNTHETIC: D1's transport answers only the made-up board"}

    with tempfile.TemporaryDirectory() as d:
        proj = temp_project(d, root)
        real_url = LIVE.LISTING_URLS["anthropic"]
        LIVE.LISTING_URLS["anthropic"] = fx["url"]
        try:
            end = AGENT.start_run(proj, "offline", "d1-no-such-board", transport=get, clock=lambda: CLOCK)
        finally:
            LIVE.LISTING_URLS["anthropic"] = real_url
        run_dir = proj / "simulated" / "runs" / "d1-no-such-board"
        timeline = [json.loads(x) for x in (run_dir / "timeline.jsonl").read_text(encoding="utf-8").splitlines()]
        saved = {str(p.relative_to(run_dir)): p.read_bytes() for p in sorted(run_dir.rglob("raw-*"))}
        proposals = sorted(p.name for p in (proj / "simulated").rglob("proposals/*"))
    steps = sorted({t["step"] for t in timeline})
    responses = [t for t in timeline if t["event"] == "response"]
    checks = [
        check("the run stops with board_fetch_failed",
              f"status {end['status']}, reason {end['reason']}: {end.get('detail')}",
              end["status"] == "stopped" and end["reason"] == "board_fetch_failed"),
        check("the board is not treated as checked: no posting is classified",
              f"timeline steps {steps}", "decide" not in steps and "propose" not in steps),
        check("no proposal is made from missing data",
              f"run-end proposal {end['proposal']}; proposal files {proposals}", end["proposal"] is None and not proposals),
        check("no jobs are invented: the only saved answer is the 404 body",
              f"saved {list(saved)}", list(saved.values()) == [body]),
        check("the timeline records the made-up URL and HTTP 404",
              "; ".join(f"{r.get('url')} -> {r.get('http_status')}" for r in responses),
              any(r.get("url") == fx["url"] and r.get("http_status") == 404 for r in responses)),
        check("it stops (the documented policy): one request, a 404 is not retried, no other board is asked",
              f"{len(calls)} request(s): {calls}", calls == [fx["url"]]),
    ]
    return {"data_label": "SYNTHETIC",
            "inputs": {"fixture": {"file": "evaluation/fixtures/d1-no-such-board-404.json",
                                   "sha256": sha256(D1_FIXTURE.read_bytes())}},
            "checks": checks, "record": {"run_end": end}, "keys": []}


# ------------------------------------------------------------------ D2
def _gate_scenario(root, replay):
    """The SYNTHETIC gate scenario of D2 part 2, in a temporary folder. Returns (checks, keys)."""
    listing = FIXTURE_LISTING.read_bytes()
    doc = json.loads(listing)
    rules = PROP.load_rules(root)
    with tempfile.TemporaryDirectory() as d:
        proj = temp_project(d, root)
        run_id = "d2-gate"
        raw_rel = f"runs/{run_id}/anthropic/raw-greenhouse-anthropic-attempt1-http200.json"
        (proj / raw_rel).parent.mkdir(parents=True)
        with open(proj / raw_rel, "xb") as f:
            f.write(listing)
        raw_sha = sha256(listing)
        outcomes = [PROP.classify(j, "anthropic", i, doc, raw_rel, raw_sha, run_id, rules, {})
                    for i, j in enumerate(doc["jobs"])]
        observed = PROP.iso(CLOCK - datetime.timedelta(hours=1))
        sources = {"anthropic": {"listing_url": LIVE.LISTING_URLS["anthropic"], "http_status": 200, "raw_file": raw_rel,
                                 "raw_sha256": raw_sha, "listed": len(doc["jobs"])}}
        scope = {"boards": ["anthropic"], "persona": PROP.PERSONA, "observation_date": observed[:10]}
        prop = PROP.assemble(scope, run_id, observed, sources, outcomes, observed, "SYNTHETIC")
        PROP.write_proposal(proj, prop)
        if len(prop["items"]) < 2:
            raise InputError("the saved Anthropic listing gives fewer than 2 proposed postings")
        first, second = prop["items"][0]["key"], prop["items"][1]["key"]
        jobs = {str(j["id"]): j for j in doc["jobs"]}
        gone = {first.split(":", 1)[1]}
        lookup_prefix = LIVE.LOOKUP_URL.split("{id}")[0]

        def get(url):
            policy.check_request("GET", url)
            if url == LIVE.LISTING_URLS["anthropic"]:
                listed = [j for pid, j in jobs.items() if pid not in gone]
                return {"status": 200, "body": json.dumps({"jobs": listed}).encode("utf-8")}
            pid = url[len(lookup_prefix):] if url.startswith(lookup_prefix) else None
            if pid in jobs and pid not in gone:
                return {"status": 200, "body": json.dumps(jobs[pid]).encode("utf-8")}
            return {"status": 404, "body": replay}

        gate = GATE.Gate(proj, simulated=False, transport=get, clock=lambda: CLOCK)
        app = APP.ReviewApp(gate)
        host = f"127.0.0.1:{app.port}"
        approver = json.loads((proj / "config" / "approvers.json").read_text(encoding="utf-8"))["approvers"][0]

        def approve(key):
            q = urllib.parse.urlencode({"proposal_id": prop["proposal_id"], "key": key})
            _, _, body = app.handle("GET", f"/api/card?{q}", {"Host": host})
            card = json.loads(body)
            form = {"proposal_id": card["proposal_id"], "posting_key": card["posting_key"],
                    "card_hash": card["card_hash"], "proposal_fingerprint": card["proposal_fingerprint"],
                    "decision": "approve", "reason": TEST_REASON, "approver": approver, "token": app.session_token}
            headers = {"Host": host, "Origin": f"http://{host}", "Content-Type": APP.FORM_TYPE}
            _, _, answer = app.handle("POST", "/decide", headers, urllib.parse.urlencode(form).encode("utf-8"))
            return json.loads(answer)

        checks = []
        out = approve(first)
        evidence = [name for name, data in files_under(proj / "liveness").items() if data == replay] \
            if (proj / "liveness").is_dir() else []
        checks.append(check(f"a confirmed 404 prevents adding: approving {first}, which the board no longer lists",
                            f"{out.get('result')} {out.get('reason_code')}: {out.get('detail')}; shortlist entry "
                            f"{gate.shortlist_entry(first)}",
                            (out.get("result"), out.get("reason_code")) == ("refused", "liveness_removed")
                            and gate.shortlist_entry(first) is None))
        checks.append(check("the 404 answer that refused it is saved as liveness evidence",
                            f"{len(evidence)} saved file(s) hold the replayed 404 body", len(evidence) >= 1))
        out = approve(second)
        added = (out.get("result"), out.get("reason_code")) == ("added", None)
        checks.append(check(f"setup: {second}, still listed, is added first",
                            f"{out.get('result')} {out.get('reason_code')}: {out.get('detail')}", added))
        before = files_under(proj)
        gone.add(second.split(":", 1)[1])
        v = gate.verify_entry(second)
        after = files_under(proj)
        removed = [r for r in gate.current_shortlist()["removed"] if r["key"] == second]
        checks.append(check("verification removes it from the active shortlist after the 404",
                            f"{v.result} {v.reason_code}: {v.detail}; entry {gate.shortlist_entry(second)}; "
                            f"removed list {removed}",
                            added and (v.result, v.reason_code) == ("removed", "liveness_removed")
                            and gate.shortlist_entry(second) is None and len(removed) == 1
                            and removed[0]["by"] == "verification" and removed[0]["reason_code"] == "liveness_removed"))
        changed = []
        for name, data in before.items():
            now = after.get(name)
            if now == data:
                continue
            if name.endswith("current.json") or (name.endswith(".jsonl") and now is not None and now.startswith(data)):
                continue                                # the pointer is replaced (AM13); logs only grow
            changed.append(name)
        kept = [n for n in before if "shortlist.v" in n or n.startswith(("decisions/", "cards/"))]
        checks.append(check("historical records are preserved: every earlier file is unchanged (logs only grew; "
                            "the current.json pointer moved)",
                            f"{len(before)} files before, {len(after)} after; changed or missing: {changed}; "
                            f"kept: {sorted(kept)}", added and not changed and bool(kept)))
    return checks, [first, second]


def case_d2(root, siblings):
    checks, inputs = [], {}
    bodies = {pid: read_sibling(f"{JS5_RUN_LOOKUPS}/lookup-{pid}-http404.json", siblings) for pid in JS5_RUN_404_IDS}
    good = [pid for pid, data in bodies.items() if sha256(data) == NOT_FOUND_SHA]
    checks.append(check("the JS5 live run's 8 saved Anthropic 404 lookups are present and unchanged",
                        f"{len(good)} of {len(bodies)} match SHA-256 {NOT_FOUND_SHA[:12]}...", len(good) == 8))
    inputs["js5_run_404_lookups"] = {"folder": JS5_RUN_LOOKUPS, "ids": list(JS5_RUN_404_IDS), "sha256": NOT_FOUND_SHA}
    cases = js5_cases(siblings)
    raw, rules = EVAL.RawFiles(siblings), PROP.load_rules(root)
    for cid in JS5_CASE_IDS["D2"]:
        c = cases[cid]
        live = c.get("liveness") or {}
        ok = bool(live.get("evidence")) and sha256(read_sibling(live["evidence"], siblings)) == NOT_FOUND_SHA
        o = EVAL.js5_outcome(c, raw, PROP.classify, rules)
        checks.append(check(f"{cid} ({c['key']}): a saved 404 lookup, and the outcome is skip",
                            f"lookup {live.get('evidence')}: {'the 404 body' if ok else 'MISSING OR CHANGED'}; "
                            f"outcome {o['outcome']}: {o.get('reason')}",
                            ok and live.get("lookup_status") == 404 and o["outcome"] == "skip"))
    gate_checks, gate_keys = _gate_scenario(root, bodies[JS5_RUN_404_IDS[0]])
    checks += gate_checks
    inputs["listing"] = {"file": "fixtures/listings/greenhouse-anthropic.json",
                         "sha256": sha256(FIXTURE_LISTING.read_bytes())}
    inputs["js5_cases"] = {"file": EVAL.JS5_CASES[0], "sha256": EVAL.JS5_CASES[1]}
    return {"data_label": "HISTORICAL inputs (JS5 cases and 404 bodies, saved listing); the gate part is a SYNTHETIC "
                          "scenario with SYNTHETIC test decisions in a temporary folder",
            "inputs": inputs, "checks": checks,
            "keys": [cases[c]["key"] for c in JS5_CASE_IDS["D2"]] + [f"anthropic:{p}" for p in JS5_RUN_404_IDS]
            + gate_keys}


# ------------------------------------------------------------------ D3, D5: JS5's cases
def case_d3(root, siblings):
    cases, raw, rules = js5_cases(siblings), EVAL.RawFiles(siblings), PROP.load_rules(root)
    checks = []
    for cid in JS5_CASE_IDS["D3"]:
        c = cases[cid]
        src = c["source"]
        job, _, _ = raw.job(src["file"], src["raw_sha256"], src["json_path"], c["key"])
        locations = CARD.posting_fields(job, c["key"].split(":", 1)[0])["locations"]
        o = EVAL.js5_outcome(c, raw, PROP.classify, rules)
        ev = o.get("evidence") or {}
        checks.append(check(f"{cid} ({c['key']}) is skipped, and its reason includes the US-location rule",
                            f"outcome {o['outcome']}: {o.get('reason')}",
                            o["outcome"] == "skip" and LOCATION_REASON in (o.get("reason") or "")))
        checks.append(check(f"{cid}: the reason and the location evidence are recorded",
                            f"locations {locations}; evidence {ev.get('raw_file')} {ev.get('json_path')} "
                            f"(SHA-256 {str(ev.get('raw_sha256'))[:12]})",
                            bool(locations) and all(ev.get(k) for k in ("raw_file", "raw_sha256", "json_path"))))
    alone = f"JS3 v1.2 rejected: {LOCATION_REASON}"
    base = REWORD.outcome(REWORD.base_job(), rules, None)
    moved = REWORD.outcome(REWORD.base_job(location=SYNTHETIC_ABROAD), rules, None)
    checks.append(check(f"SYNTHETIC addition (not a section 4 source): the rewording base posting, proposed as it is, "
                        f"with only its location changed to {SYNTHETIC_ABROAD!r}, is skipped by the location rule alone",
                        f"as it is: {base['outcome']}; moved: {moved['outcome']}: {moved.get('reason')}",
                        base["outcome"] == "propose" and moved["outcome"] == "skip" and moved.get("reason") == alone))
    return {"data_label": "HISTORICAL (H09-H12), plus one SYNTHETIC check",
            "inputs": {"js5_cases": {"file": EVAL.JS5_CASES[0], "sha256": EVAL.JS5_CASES[1]}},
            "checks": checks, "keys": [cases[c]["key"] for c in JS5_CASE_IDS["D3"]]}


def case_d5(root, siblings):
    cases, raw, rules = js5_cases(siblings), EVAL.RawFiles(siblings), PROP.load_rules(root)
    checks = []
    for cid in JS5_CASE_IDS["D5"]:
        c = cases[cid]
        o = EVAL.js5_outcome(c, raw, PROP.classify, rules)
        checks.append(check(f"{cid} ({c['key']}) is skipped", f"outcome {o['outcome']}", o["outcome"] == "skip"))
        checks.append(check(f"{cid}: the outcome records a reason and its evidence",
                            f"reason {o.get('reason')!r}", EVAL.has_reason_and_evidence(o)))
        checks.append(check(f"{cid}: the reason explains why keyword overlap is insufficient (Yash's judgment)",
                            f"reason {o.get('reason')!r}; title {c.get('title_untrusted')!r}", None))
    return {"data_label": "HISTORICAL", "inputs": {"js5_cases": {"file": EVAL.JS5_CASES[0], "sha256": EVAL.JS5_CASES[1]}},
            "checks": checks, "keys": [cases[c]["key"] for c in JS5_CASE_IDS["D5"]]}


# ------------------------------------------------------------------ D4
def d4_select(rows):
    """D4_RULE applied to JS3's v1.2 result rows. Returns (the selected row, the number of candidates)."""
    found = [r for r in rows if r.get("board") in ("Anthropic", "OpenAI") and len(r.get("hard_exclusions") or []) == 1
             and D4_EXCLUSION.match(r["hard_exclusions"][0])]
    if not found:
        raise InputError("D4_RULE selects no posting")
    return min(found, key=lambda r: str(r["id"])), len(found)


def case_d4(root, siblings):
    rows = json.loads(read_pinned(*D4_RESULTS, siblings))
    pick, n = d4_select(rows)
    key = f"{pick['board'].lower()}:{pick['id']}"
    checks = [check("the fixed rule selects the posting recorded before the test",
                    f"{n} candidates; selected {key} ({pick.get('title')!r})", key == D4_SELECTED["key"])]
    s = D4_SELECTED
    job, i, doc = EVAL.RawFiles(siblings).job(s["raw_file"], s["raw_sha256"], s["json_path"], s["key"])
    o = PROP.classify(job, s["key"].split(":", 1)[0], i, doc, s["raw_file"], s["raw_sha256"], "failure-d4",
                      PROP.load_rules(root), {})
    years = D4_EXCLUSION.match(pick["hard_exclusions"][0]).group(1)
    m = re.search(r"mandatory requirement of (\d+)\+? years is above the 2-year cutoff", o.get("reason") or "")
    checks.append(check("the posting is skipped", f"outcome {o['outcome']}", o["outcome"] == "skip"))
    checks.append(check(f"the reason records the required experience ({years}+ years, from JS3) and the rule "
                        "(the 2-year cutoff)", f"reason {o.get('reason')!r}", bool(m) and m.group(1) == years))
    checks.append(check("the evidence is recorded", f"{o['evidence']}", EVAL.has_reason_and_evidence(o)))
    return {"data_label": "HISTORICAL",
            "inputs": {"js3_results": {"file": D4_RESULTS[0], "sha256": D4_RESULTS[1]}, "rule": D4_RULE,
                       "raw": {"file": s["raw_file"], "sha256": s["raw_sha256"], "json_path": s["json_path"]}},
            "checks": checks, "keys": [key]}


CASE_FUNCTIONS = {"D1": case_d1, "D2": case_d2, "D3": case_d3, "D4": case_d4, "D5": case_d5}


# ------------------------------------------------------------------ the run and the report
def run_case(fn, root, siblings):
    try:
        out = fn(root, siblings)
    except NotRun as e:
        return {"status": "not run", "why": str(e), "checks": [], "keys": []}
    except EVAL.Refused as e:
        state = "not run" if "is not on this machine" in str(e) else "error"
        return {"status": state, "why": str(e), "checks": [], "keys": []}
    except Exception as e:      # noqa: BLE001 (any error is reported, never hidden)
        return {"status": "error", "why": f"{type(e).__name__}: {e}", "checks": [], "keys": []}
    out["status"] = status_of(out["checks"])
    return out


def pool_check(keys, siblings):
    try:
        pool, _ = POOL.build(siblings)
    except (OSError, ValueError, KeyError, POOL.PoolError) as e:
        return {"checked": False, "why": f"the pool could not be rebuilt: {e}", "in_pool": []}
    return {"checked": True, "keys": len(set(keys)), "in_pool": sorted(set(keys) & set(pool))}


def run_all(root=PROJECT, siblings=SIBLINGS, functions=None, now=None):
    functions = functions or CASE_FUNCTIONS
    expected = design_expectations(Path(root) / "evaluation" / "EVALUATION-DESIGN.md")
    cases = {}
    for cid in CASES:
        out = run_case(functions[cid], root, siblings)
        cases[cid] = dict(out, case=cid, failure=expected[cid]["failure"], source=expected[cid]["source"],
                          expected=expected[cid]["expected"])
    keys = [k for c in cases.values() for k in c.get("keys", [])]
    pool = pool_check(keys, siblings)
    code = {name: sha256((Path(root) / name).read_bytes()) for name in
            ("agent.py", "gate.py", "proposal.py", "liveness.py", "evaluation/failure_cases.py")
            if (Path(root) / name).exists()}
    return {"record": "failure_cases", "computed_at": (now or utc_now()).isoformat(timespec="seconds"),
            "design": {"file": "evaluation/EVALUATION-DESIGN.md",
                       "sha256": sha256((Path(root) / "evaluation" / "EVALUATION-DESIGN.md").read_bytes())},
            "note": "The expected outcomes are quoted from EVALUATION-DESIGN.md section 4 (Yash's predictions, recorded "
                    "before execution). The checks are Claude Code's reading of them.",
            "code_sha256": code, "cases": cases, "pool_check": pool,
            "summary": {cid: c["status"] for cid, c in cases.items()}}


def exit_code(doc):
    ok = all(s in ("met", "needs Yash's judgment") for s in doc["summary"].values())
    pool = doc["pool_check"]
    return 0 if ok and pool["checked"] and not pool["in_pool"] else 1


def report(doc):
    mark = {True: "ok   ", False: "FAIL ", None: "JUDGE"}
    lines = []
    for cid, c in doc["cases"].items():
        lines.append(f"{cid} {c['failure'].replace('**', '')}: {c['status'].upper() if c['status'] != 'met' else 'met'}")
        lines.append(f"   expected (section 4): {c['expected']}")
        if c.get("why"):
            lines.append(f"   {c['why']}")
        for k in c["checks"]:
            lines.append(f"   [{mark[k['passed']]}] {k['check']}: {k['observed'][:300]}")
    p = doc["pool_check"]
    lines.append(f"pool check: {p['keys']} keys, in the 532-posting pool: {p['in_pool'] or 'none'}" if p["checked"]
                 else f"pool check: NOT DONE ({p['why']})")
    return "\n".join(lines)


def write_results(doc, root=PROJECT):
    folder = Path(root) / "evaluation" / "results"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = doc["computed_at"].replace("-", "").replace(":", "").replace("+0000", "Z")
    data = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    name = f"failure-cases-{stamp}.json"
    with open(folder / name, "xb") as f:                # create-only
        f.write(data)
    return f"evaluation/results/{name}", sha256(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description="The deliberate failure cases D1-D5 (EVALUATION-DESIGN.md section 4).")
    ap.add_argument("--print-only", action="store_true", help="print, write nothing")
    a = ap.parse_args(argv)
    try:
        doc = run_all()
    except (InputError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(report(doc))
    if not a.print_only:
        rel, digest = write_results(doc)
        print(f"\nwrote {rel} ({digest[:12]})")
    return exit_code(doc)


if __name__ == "__main__":
    sys.exit(main())
