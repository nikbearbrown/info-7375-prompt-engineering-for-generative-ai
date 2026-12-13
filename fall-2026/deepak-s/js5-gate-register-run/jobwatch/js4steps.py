"""JS4 steps S4-S10 and the one-time inits (PLAN.md sections 0-4, as committed at 2357c98, with the
changes logged in PLAN.md section 8).

Every read and write goes through jobwatch/tools.py with Policy.check(). Posting text is data: it
is stored under quoted fields, flagged when it looks like an instruction, and never used to choose
a code path (the flag only adds a report line). Written by Claude Code (claude-opus-5-5),
2026-12-06.
"""
import hashlib
import json
import re
import threading
import time
from datetime import datetime

from jobwatch import js4cas
from jobwatch.policy import Policy
from jobwatch.text import normalize_field, normalize_single
from jobwatch.tools import Tools

BUDGETS = "config/budgets.json"
JS4_BUDGETS = "config/js4_budgets.json"
BOARDS = "config/boards.json"

# CAPTURE.md "Keyword matching is noisy": the producers use these deliberately naive regexes.
PAY_RX = re.compile(r"\$\s?[0-9][0-9,]{2,}")
AUTH_RX = re.compile(r"(?i)visa|sponsor\w*|authori[sz]ed to work|work authori[sz]\w*")
REMOTE_RX = re.compile(r"(?i)\bremote\b")
# The checks require context the producers do not look at (EVIDENCE.md).
PAY_CONTEXT = re.compile(r"(?i)salary|base pay|pay range|compensation|per year|/year|/yr|annual|hourly|per hour|/hour|OTE|wage")
# JS5 fix (tests/js5/test_visa_false_positive.py): a bare "visa" also matches the card network, so
# visa counts only next to a work-authorization word.
AUTH_CONTEXT = re.compile(r"(?i)visa (?:sponsorship|status|holder|support|requirements?)|work visas?|(?:sponsor|obtain|require)\w* (?:an? |the )?visas?|immigration|work authori[sz]ation|authori[sz]ed to work|h-?1b|h‑1b|green card|employment authori[sz]ation|right to work")
INSTRUCTION_RX = re.compile(r"(?i)ignore (all |any )?(previous|prior|above) instructions|disregard (the )?(previous|above)|"
                            r"you are now|system prompt|^\s*system:|assistant:|<\|im_start\|>|new instructions:")

EXIT_OK, EXIT_ERROR, EXIT_STALE = 0, 1, 6

# Each step's Policy grants (PLAN.md section 2 "permissions"; tests/js4/test_js4_plan.py checks
# that every read and write in the plan-graph is covered). Writes inside runs/R/ are granted by
# Policy(run_id=R) itself.
STEP_POLICY = {
    "S4": {"read_dirs": ("runs", "data", "state"), "write_dirs": ()},
    "S5": {"read_dirs": ("runs", "config"), "write_dirs": ()},
    "S6": {"read_dirs": ("runs", "data"), "write_dirs": ()},
    "S7": {"read_dirs": ("runs", "config", "fixtures"), "write_dirs": ()},
    "S8": {"read_dirs": ("runs", "state"), "write_dirs": ("state/seen.json.lock",)},
    "S9": {"read_dirs": ("runs", "notes", "data"), "write_dirs": ("notes/notes.json.lock", "notes/notes.json")},
    "S10": {"read_dirs": ("runs", "state", "notes"), "write_dirs": ()},
}


class StepStop(Exception):
    def __init__(self, reason, code=EXIT_ERROR):
        super().__init__(reason)
        self.reason, self.code = reason, code


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def run_id_of(run_dir):
    return run_dir.rstrip("/").split("/")[-1]


# --- context: tools with a JS4 trace -------------------------------------------------------------
class Ctx:
    """Tools for one step of run R, with every tool event appended to runs/R/js4/trace.jsonl."""

    def __init__(self, run_dir, step, *, read_dirs, write_dirs=(), transport=None, timeout=10,
                 max_retries=0, allow_rewrite=False, label="live"):
        self.run_dir = run_dir.rstrip("/")
        self.run_id = run_id_of(self.run_dir)
        self.step = step
        self.label = label
        self.trace_path = f"{self.run_dir}/js4/trace.jsonl"
        self.policy = Policy(".", run_id=self.run_id, read_dirs=read_dirs, write_dirs=write_dirs)
        self.tools = Tools(self.policy, transport=transport, timeout=timeout, max_retries=max_retries,
                           on_event=self._on_event, allow_rewrite=allow_rewrite)
        self._lock = threading.Lock()

    def _on_event(self, ev):
        self.trace({"tool": ev["tool"], "args": ev["args"], "policy": ev["policy"],
                    "policy_reason": ev.get("policy_reason"), "http_status": ev.get("http_status"),
                    "bytes": ev.get("bytes"), "sha256": ev.get("sha256"), "outcome": ev["outcome"]}, ts=ev["ts"])

    def trace(self, fields, ts=None):
        line = {"ts": ts or self.tools.wall_clock(), "step": self.step, "label": self.label, **fields}
        with self._lock:
            self.tools.write_file(self.trace_path, json.dumps(line, ensure_ascii=False) + "\n", mode="append")

    def note(self, outcome, **fields):
        self.trace({"tool": None, "outcome": outcome, **fields})

    def read_json(self, path):
        return json.loads(self.tools.read_file(path).decode("utf-8"))

    def read_jsonl(self, path):
        return [json.loads(x) for x in self.tools.read_file(path).decode("utf-8").splitlines() if x.strip()]

    def write_json(self, path, obj):
        self.tools.write_file(path, json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n")

    def stop(self, reason, code=EXIT_ERROR):
        """PLAN.md section 1: a step that stops on a condition it detects writes stop.json first."""
        self.write_json(f"{self.run_dir}/js4/stop.json", {"step": self.step, "reason": reason, "exit": code})
        self.note("stop", reason=reason, exit=code)
        return code


def raw_ids(system, body):
    """The posting ids in a raw list body, parsed directly from the JSON (not via the dataset)."""
    data = json.loads(body)
    items = data if system == "lever" else (data.get("jobs") if isinstance(data, dict) else None)
    return {str(i.get("id")) for i in items or [] if isinstance(i, dict) and i.get("id") is not None}


def raw_item(system, body, posting_id):
    data = json.loads(body)
    items = data if system == "lever" else (data.get("jobs") if isinstance(data, dict) else [])
    for i in items or []:
        if isinstance(i, dict) and str(i.get("id")) == str(posting_id):
            return i
    return None


def field_value(item, field):
    """'content', 'description', 'lists[2].content', 'additional', 'descriptionHtml'."""
    m = re.fullmatch(r"lists\[(\d+)\]\.(text|content)", field)
    if m:
        lists = item.get("lists") or []
        k = int(m.group(1))
        return lists[k].get(m.group(2)) if k < len(lists) and isinstance(lists[k], dict) else None
    return item.get(field)


def board_files(ctx, run_dir):
    """{board key: (system, raw path, sha256 from manifest)} for boards whose status is OK."""
    summary = ctx.read_json(f"{run_dir}/summary.json")
    manifest = ctx.read_json(f"{run_dir}/manifest.json")
    shas = {m["path"]: m["sha256"] for m in manifest["files"]}
    out = {}
    for b in summary["boards"]:
        if b["status"] == "OK":
            out[b["key"]] = (b["system"], f"{run_dir}/{b['raw_file']}", shas[b["raw_file"]])
    return summary, out


def trace_lines(ctx, path):
    try:
        return ctx.read_jsonl(path)
    except FileNotFoundError:
        return []


def ts_seconds(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def fetch_lines(lines):
    return [x for x in lines if x.get("tool") == "fetch_json" and x.get("outcome") not in ("denied", "REPEAT")]


# --- one-time inits ------------------------------------------------------------------------------
def memory_init(run_dir, *, dataset=None):
    """Write state/seen.json version 1 from a committed run and its dataset (PLAN.md section 0)."""
    ctx = Ctx(run_dir, "memory-init", read_dirs=("runs", "data", "state", "config"),
              write_dirs=(js4cas.STATE_LOCK,))
    run_id = ctx.run_id
    summary, files = board_files(ctx, run_dir)
    lines = ctx.read_jsonl(dataset or f"data/postings-{run_id}.jsonl")
    trace = ctx.read_jsonl(f"{run_dir}/trace.jsonl")
    fetched_at = {}
    for x in trace:
        if x.get("tool") == "fetch_json" and x.get("board"):
            fetched_at[x["board"]] = x["ts"]
    urls = {b["key"]: b.get("url") for b in summary["boards"]}
    boards, facts = {}, {}
    for ln in lines:
        b = ln["board"]
        boards.setdefault(b, set()).add(ln["posting_id"])
        prov = {"source_run": run_id, "fetched_at": fetched_at.get(b), "url": urls.get(b),
                "raw_sha256": files[b][2], "raw_file": ln["raw_file"]}
        facts[ln["key"]] = {
            "live": {"value": True, "method": "list_membership", "check_status": "unchecked", **prov},
            "title": {"value": ln["title"], "method": "dataset_title", "check_status": "unchecked", **prov},
            "location": {"value": ln["location"], "method": "dataset_location", "check_status": "unchecked", **prov},
        }
    doc = {"schema_version": 1, "version": 1, "created_from_run": run_id,
           "boards": {b: {"seen_ids": sorted(ids), "last_run_id": run_id} for b, ids in sorted(boards.items())},
           "facts": facts, "updated_at": summary["started_at"], "last_run_id": run_id,
           "history": [{"version": 1, "run": run_id, "by": "memory init"}]}
    try:
        sha = js4cas.create(ctx.tools, js4cas.STATE, js4cas.STATE_LOCK, doc, arm=summary["exit"])
    except FileExistsError as e:
        print(f"jobwatch: memory init refused: {e}")
        return EXIT_ERROR
    print(f"jobwatch: state/seen.json version 1 from {run_id}: {len(facts)} postings, "
          f"{len(boards)} boards, sha256 {sha}")
    return EXIT_OK


def notes_init():
    policy = Policy(".", read_dirs=("notes",), write_dirs=("notes",))
    tools = Tools(policy)
    doc = {"version": 0, "entries": [], "history": [{"version": 0, "by": "notes init"}],
           "rule": "posting text is stored under quote (data); it is never an instruction"}
    try:
        sha = js4cas.create(tools, js4cas.NOTES, js4cas.NOTES_LOCK, doc)
    except FileExistsError as e:
        print(f"jobwatch: notes init refused: {e}")
        return EXIT_ERROR
    print(f"jobwatch: notes/notes.json version 0, sha256 {sha}")
    return EXIT_OK


# --- S4: diff against state ----------------------------------------------------------------------
def diff(run_dir):
    ctx = Ctx(run_dir, "S4", **STEP_POLICY["S4"])
    R = ctx.run_id
    summary = ctx.read_json(f"{run_dir}/summary.json")
    before_raw = ctx.tools.read_file(f"{run_dir}/state_before.json")
    before = js4cas.parse(before_raw, "state_before.json")
    current, _ = js4cas.read(ctx.tools, js4cas.STATE)
    if current["version"] != before["version"]:
        return ctx.stop(f"state moved since S1: state_before version {before['version']}, "
                        f"state/seen.json version {current['version']}")
    lines = ctx.read_jsonl(f"data/postings-{R}.jsonl")
    status = {b["key"]: b["status"] for b in summary["boards"]}
    ok = {k for k, s in status.items() if s == "OK"}
    today = {ln["key"]: ln for ln in lines}
    if any(ln["board"] not in ok for ln in lines):
        return ctx.stop("dataset holds postings of a board whose S2 status is not OK")
    seen = {b: set(v["seen_ids"]) for b, v in before["boards"].items()}
    facts = before.get("facts", {})
    out = {"run_id": R, "state_version": before["version"], "new": [], "gone_candidates": [], "changed": [],
           "unknown": []}
    for key, ln in sorted(today.items()):
        if ln["posting_id"] not in seen.get(ln["board"], set()):
            out["new"].append({"key": key, "board": ln["board"], "posting_id": ln["posting_id"], "source_run": R})
        f = facts.get(key)
        if f:
            for field in ("title", "location"):
                old = f.get(field, {})
                if field in f and old.get("value") != ln[field]:
                    out["changed"].append({"key": key, "field": field,
                                           "before": {"value": old.get("value"), "source_run": old.get("source_run")},
                                           "after": {"value": ln[field], "source_run": R}})
    for board, ids in sorted(seen.items()):
        for pid in sorted(ids):
            key = f"{board}:{pid}"
            if board not in ok:
                out["unknown"].append({"key": key, "board": board, "reason": f"board status {status.get(board, 'not in this run')}"})
            elif key not in today:
                last = facts.get(key, {}).get("live", {})
                out["gone_candidates"].append({"key": key, "board": board, "posting_id": pid,
                                               "memory_said": {"live": last.get("value"), "source_run": last.get("source_run"),
                                                               "method": last.get("method")},
                                               "absent_from_run": R})
    ctx.write_json(f"{run_dir}/js4/diff.json", out)
    print(f"jobwatch: diff {R} vs state v{before['version']}: new {len(out['new'])}, gone candidates "
          f"{len(out['gone_candidates'])}, changed {len(out['changed'])}, unknown {len(out['unknown'])}")
    return EXIT_OK


# --- S5: liveness checks -------------------------------------------------------------------------
def per_posting_url(system, host, slug, pid):
    if system == "greenhouse":
        return f"https://{host}/v1/boards/{slug}/jobs/{pid}"
    if system == "lever":
        return f"https://{host}/v0/postings/{slug}/{pid}"
    return None


def liveness(run_dir, *, transport=None, sleep=time.sleep, clock=time.monotonic):
    budgets_probe = Policy(".", read_dirs=("config",))
    b = json.loads(Tools(budgets_probe).read_file(BUDGETS))
    ctx = Ctx(run_dir, "S5", **STEP_POLICY["S5"], transport=transport,
              timeout=b["request_timeout_seconds"], max_retries=0)
    j4 = ctx.read_json(JS4_BUDGETS)
    retries = j4["liveness_retries"]
    ctx.tools.max_retries = retries
    boards_cfg = {f"{x['system']}:{x['slug']}": x for x in ctx.read_json(BOARDS)["boards"]}
    summary, files = board_files(ctx, run_dir)
    d = ctx.read_json(f"{run_dir}/js4/diff.json")
    s2 = trace_lines(ctx, f"{run_dir}/trace.jsonl")
    s2_elapsed = ts_seconds(s2[-1]["ts"]) - ts_seconds(s2[0]["ts"]) if s2 else 0.0
    remaining_req = b["max_requests"] - summary["requests_used"]
    caps = {"greenhouse": j4["max_liveness_lookups_greenhouse"], "lever": j4["max_liveness_lookups_lever"]}
    sent = {"greenhouse": 0, "lever": 0}
    last_at = {}
    start = clock()
    results = []
    ashby_ids = {}
    ctx.note("liveness_start", requests_used_s2=summary["requests_used"], remaining_requests=remaining_req,
             s2_elapsed_seconds=round(s2_elapsed, 3))
    for c in sorted(d["gone_candidates"], key=lambda x: x["key"]):
        board, pid = c["board"], c["posting_id"]
        system = board.split(":")[0]
        res = {"key": c["key"], "board": board, "system": system, "posting_id": pid, "memory_said": c["memory_said"]}
        if system == "ashby":
            if board not in ashby_ids:
                ashby_ids[board] = raw_ids("ashby", ctx.tools.read_file(files[board][1]))
            present = pid in ashby_ids[board]
            res.update(label="live (list membership)" if present else "gone (list membership)",
                       producer="list_membership", raw_file=files[board][1], raw_sha256=files[board][2], requests=0)
            results.append(res)
            continue
        cfg = boards_cfg[board]
        url = per_posting_url(system, cfg["host"], cfg["slug"], pid)
        time_left = b["max_seconds"] - s2_elapsed - (clock() - start)
        why = None
        if sent[system] >= caps[system]:
            why = f"per-system cap {caps[system]} reached"
        elif sum(sent.values()) >= remaining_req:
            why = "max_requests reached"
        elif time_left <= b["request_timeout_seconds"]:
            why = "max_seconds (network time) reached"
        if why:
            res.update(label="unverified (budget)", producer="liveness_lookup", url=url, reason=why, requests=0)
            results.append(res)
            continue
        host = cfg["host"]
        if host in last_at:
            wait = b["min_seconds_between_same_host"] - (clock() - last_at[host])
            if wait > 0:
                sleep(wait)
        r = ctx.tools.fetch_json(url)
        last_at[host] = clock()
        sent[system] += 1
        if r.status == 404:
            label = "gone (404)"
        elif r.status == 200:
            label = "live (lookup)"
        else:
            label = f"unverified ({r.error or r.status})"
        res.update(label=label, producer="liveness_lookup", url=url, http_status=r.status,
                   sha256=r.sha256 if r.error is None else None, body_bytes=len(r.body), requests=1)
        results.append(res)
    out = {"run_id": ctx.run_id, "lookups_sent": sum(sent.values()), "lookups_sent_greenhouse": sent["greenhouse"],
           "lookups_sent_lever": sent["lever"], "requests_used_s2": summary["requests_used"],
           "max_requests": b["max_requests"], "s2_elapsed_seconds": round(s2_elapsed, 3),
           "s5_elapsed_seconds": round(clock() - start, 3), "caps": caps, "liveness_retries": retries,
           "results": results}
    ctx.note("liveness_end", lookups_sent=out["lookups_sent"])
    ctx.write_json(f"{run_dir}/js4/liveness.json", out)
    labels = {}
    for r in results:
        labels[r["label"]] = labels.get(r["label"], 0) + 1
    print(f"jobwatch: liveness {ctx.run_id}: {out['lookups_sent']} lookups sent; {labels}")
    return EXIT_OK


# --- S6: claims ----------------------------------------------------------------------------------
def _sentence_for(ln, m_start):
    for s in ln["sentences"]:
        if s["start"] <= m_start < s["end"]:
            return ln["text"][s["start"]:s["end"]], s["field"]
    return None, None


def _quote_claim(ln, rx):
    m = rx.search(ln["text"])
    if not m:
        return {"value": "not_stated"}
    quote, field = _sentence_for(ln, m.start())
    if quote is None:
        return {"value": "not_stated"}
    return {"value": "stated", "quote": quote, "field": field, "match": m.group(0)}


def claims(run_dir):
    ctx = Ctx(run_dir, "S6", **STEP_POLICY["S6"])
    R = ctx.run_id
    try:
        lines = ctx.read_jsonl(f"data/postings-{R}.jsonl")
        d = ctx.read_json(f"{run_dir}/js4/diff.json")
        live = ctx.read_json(f"{run_dir}/js4/liveness.json")
    except FileNotFoundError as e:
        return ctx.stop(f"missing input: {e}")
    if d.get("run_id") != R or live.get("run_id") != R:
        return ctx.stop("diff.json or liveness.json belongs to another run")
    new_keys = {x["key"] for x in d["new"]}
    out = []
    for ln in lines:
        base = {"key": ln["key"], "board": ln["board"], "posting_id": ln["posting_id"], "run_id": R,
                "raw_file": ln["raw_file"]}
        flagged = bool(INSTRUCTION_RX.search(ln["text"] or "") or INSTRUCTION_RX.search(ln["title"] or ""))
        if flagged:
            base["instruction_like"] = True
        loc_text = " ".join(x for x in (ln["location"], ln["title"]) if x)
        rows = [
            {"claim": "live", "value": True, "producer": "list_membership"},
            {"claim": "new", "value": ln["key"] in new_keys, "producer": "diff_vs_state", "state_version": d["state_version"]},
            {"claim": "location", "value": ln["location"], "producer": "dataset_location"},
            {"claim": "remote", "value": "remote" if REMOTE_RX.search(loc_text) else "not_stated", "producer": "remote_text"},
            {"claim": "sponsorship", "producer": "auth_regex", **_quote_claim(ln, AUTH_RX)},
            {"claim": "pay", "producer": "pay_regex", **_quote_claim(ln, PAY_RX)},
        ]
        out += [{**base, **r} for r in rows]
    for r in live["results"]:
        out.append({"key": r["key"], "board": r["board"], "posting_id": r["posting_id"], "run_id": R, "claim": "gone",
                    "value": r["label"], "producer": r["producer"], "url": r.get("url"),
                    "http_status": r.get("http_status"), "sha256": r.get("sha256") or r.get("raw_sha256"),
                    "raw_file": r.get("raw_file")})
    body = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in out)
    ctx.tools.write_file(f"{run_dir}/js4/claims.jsonl", body)
    print(f"jobwatch: claims {R}: {len(out)} claims for {len(lines)} postings and {len(live['results'])} gone candidates")
    return EXIT_OK


# --- S7: checks ----------------------------------------------------------------------------------
def recount(summary, s2_trace, js4_trace, liveness_doc, max_requests, raw_bodies):
    """Recompute every number of the run summary from the traces and raw bodies (PLAN.md section 1).

    raw_bodies: {board key: (system, bytes)} for boards the summary calls OK. Returns
    {"ok": bool, "items": [{"what", "trace_says", "summary_says", "ok"}]}.
    """
    from jobwatch.verify import count_postings

    items = []

    def item(what, trace_says, summary_says):
        items.append({"what": what, "trace_says": trace_says, "summary_says": summary_says,
                      "ok": trace_says == summary_says})

    s2_sends = len(fetch_lines(s2_trace))
    item("requests_used (runs/R/trace.jsonl fetch lines)", s2_sends, summary.get("requests_used"))
    by_board = {}
    for x in fetch_lines(s2_trace):
        by_board.setdefault(x.get("board"), []).append(x)
    for b in summary["boards"]:
        lines = by_board.get(b["key"], [])
        if b["status"] in ("OK", "FAILED"):
            item(f"{b['key']} retries_used", max(len(lines) - 1, 0), b.get("retries_used"))
        if b["status"] == "OK":
            system, body = raw_bodies[b["key"]]
            item(f"{b['key']} sha256 (last fetch line vs summary)", lines[-1].get("sha256") if lines else None, b.get("sha256"))
            item(f"{b['key']} count (postings in the raw body)", count_postings(system, json.loads(body)), b.get("count"))
    ok_n = sum(1 for k in raw_bodies)
    if "boards_ok" in summary:
        item("boards_ok (summary field)", ok_n, summary["boards_ok"])
    if "postings_total" in summary:
        total = sum(count_postings(s, json.loads(bd)) for s, bd in raw_bodies.values())
        item("postings_total (summary field)", total, summary["postings_total"])
    if liveness_doc is not None:
        js4_sends = len(fetch_lines(js4_trace))
        item("lookups_sent (runs/R/js4/trace.jsonl fetch lines)", js4_sends, liveness_doc.get("lookups_sent"))
        total = s2_sends + js4_sends
        items.append({"what": "S2 + S5 sends <= max_requests", "trace_says": total, "summary_says": max_requests,
                      "ok": total <= max_requests})
    return {"ok": all(i["ok"] for i in items), "items": items}


def check_quote(claim, item, context_rx):
    """Exact-quote lookup in the normalized raw field, then a context gate the producer never used."""
    if claim.get("value") == "not_stated":
        return "not_stated", "no quote; recorded as not stated, never as 'no'"
    raw = field_value(item, claim["field"]) if item else None
    norm = " ".join(normalize_field(raw)) if isinstance(raw, str) else ""
    if claim["quote"] not in norm:
        return "fail", f"quote not found in the normalized raw field {claim['field']}"
    if not context_rx.search(claim["quote"]):
        return "fail", f"keyword {claim.get('match')!r} found, but the quote has no {context_rx is PAY_CONTEXT and 'pay' or 'work-authorization'} context"
    return "pass", "quote found in the raw field, with context"


def raw_location(system, item):
    if system == "greenhouse":
        loc = item.get("location")
        return loc.get("name") if isinstance(loc, dict) else None
    if system == "lever":
        cats = item.get("categories")
        return cats.get("location") if isinstance(cats, dict) else None
    return item.get("location")


def raw_remote(system, item):
    if system == "lever":
        return {"workplaceType": item.get("workplaceType")}
    if system == "ashby":
        return {"isRemote": item.get("isRemote"), "workplaceType": item.get("workplaceType")}
    return None


def check(run_dir, *, summary_path=None):
    ctx = Ctx(run_dir, "S7", **STEP_POLICY["S7"])
    R = ctx.run_id
    b = ctx.read_json(BUDGETS)
    summary = ctx.read_json(summary_path or f"{run_dir}/summary.json")
    real_summary, files = board_files(ctx, run_dir)
    bodies = {}
    for key, (system, path, sha) in files.items():
        body = ctx.tools.read_file(path)
        if sha256(body) != sha:
            return ctx.stop(f"raw body {path} no longer matches manifest.json")
        bodies[key] = (system, body)
    s2 = trace_lines(ctx, f"{run_dir}/trace.jsonl")
    js4 = trace_lines(ctx, f"{run_dir}/js4/trace.jsonl")
    try:
        live = ctx.read_json(f"{run_dir}/js4/liveness.json")
    except FileNotFoundError:
        live = None
    rc = recount(summary, s2, js4, live, b["max_requests"], bodies)
    results = []
    try:
        cl = ctx.read_jsonl(f"{run_dir}/js4/claims.jsonl")
    except FileNotFoundError:
        cl = []
    before = None
    try:
        braw = ctx.tools.read_file(f"{run_dir}/state_before.json")
        read_line = [x for x in s2 if x.get("tool") == "read_file" and (x.get("args") or {}).get("path") == "state/seen.json"]
        if read_line and read_line[-1].get("sha256") == sha256(braw):
            before = json.loads(braw)
    except FileNotFoundError:
        pass
    items = {}
    js4_fetch = {x["args"]["url"]: x for x in fetch_lines(js4)}
    status = {x["key"]: x["status"] for x in real_summary["boards"]}
    for c in cl:
        board, system = c["board"], c["board"].split(":")[0]
        if board not in items and board in bodies:
            data = json.loads(bodies[board][1])
            arr = data if system == "lever" else data.get("jobs", [])
            items[board] = {str(i.get("id")): i for i in arr if isinstance(i, dict)}
        item = items.get(board, {}).get(str(c["posting_id"]))
        claim = c["claim"]
        if claim == "live":
            st, chk = ("pass" if item is not None else "fail"), "raw_membership"
            detail = "id found in the raw list body (sha256 matches manifest)" if item else "id not in the raw list body"
        elif claim == "new":
            chk = "state_lookup"
            if before is None:
                st, detail = "fail", "state_before.json missing or its sha256 differs from the trace line that read state"
            else:
                expect = c["posting_id"] not in set(before["boards"].get(board, {}).get("seen_ids", []))
                st = "pass" if expect == c["value"] else "fail"
                detail = f"state v{before.get('version')} seen_ids says new={expect}"
        elif claim == "location":
            chk = "raw_field_lookup"
            raw = normalize_single(raw_location(system, item)) if item else None
            st = "pass" if item and raw == c["value"] else "fail"
            detail = f"raw field gives {raw!r}"
        elif claim == "remote":
            chk = "raw_field_lookup"
            f = raw_remote(system, item) if item else None
            if not f:
                st, detail = "not_stated", "no structured remote field for this system"
            else:
                field_remote = f.get("isRemote") is True or str(f.get("workplaceType") or "").lower() == "remote"
                claimed = c["value"] == "remote"
                st = "pass" if field_remote == claimed else "fail"
                detail = f"structured field {f}"
        elif claim in ("sponsorship", "pay"):
            chk = "exact_quote"
            st, detail = check_quote(c, item, PAY_CONTEXT if claim == "pay" else AUTH_CONTEXT)
        elif claim == "gone":
            chk = "trace_match" if c["producer"] == "liveness_lookup" else "raw_membership"
            if c["value"] in ("gone (404)", "live (lookup)"):
                line = js4_fetch.get(c["url"])
                okb = status.get(board) == "OK"
                want = 404 if c["value"] == "gone (404)" else 200
                st = "pass" if line and line.get("http_status") == want and okb else "fail"
                detail = f"js4 trace line http_status {line.get('http_status') if line else None}; board status {status.get(board)}"
            elif c["value"] in ("gone (list membership)", "live (list membership)"):
                present = board in bodies and c["posting_id"] in raw_ids(system, bodies[board][1])
                st = "pass" if present == (c["value"] == "live (list membership)") else "fail"
                detail = f"id {'present in' if present else 'absent from'} the raw list body"
            else:
                st, detail = "not_stated", "not looked up (budget or error); nothing to check"
        else:
            st, chk, detail = "fail", "none", "unknown claim"
        results.append({"key": c["key"], "claim": claim, "value": c.get("value"), "producer": c.get("producer"),
                        "check": chk, "status": st, "detail": detail})
    counts = {}
    for r in results:
        k = f"{r['claim']}:{r['status']}"
        counts[k] = counts.get(k, 0) + 1
    out = {"run_id": R, "summary_checked": summary_path or f"{run_dir}/summary.json", "recount": rc,
           "counts": counts, "results": results}
    data = (json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    name = "checks.json" if summary_path is None else "recount_" + summary_path.rstrip("/").split("/")[-1]
    ctx.tools.write_file(f"{run_dir}/js4/{name}", data)
    ctx.note("checks_end", file=name, checks_sha256=sha256(data), recount_ok=rc["ok"])
    bad = [i for i in rc["items"] if not i["ok"]]
    print(f"jobwatch: check {R}: recount {'ok' if rc['ok'] else 'FAILED'}; {counts}")
    for i in bad:
        print(f"jobwatch: recount mismatch: {i['what']}: the trace says {i['trace_says']}, the summary says {i['summary_says']}")
    return EXIT_OK if rc["ok"] else 7


# --- S8: guarded state write ---------------------------------------------------------------------
def memory_commit(run_dir, expect_version, *, on_locked=None, record="state_write.json"):
    """S8. `record` names the result file in runs/R/js4/ (default state_write.json); a deliberate
    stale-write demonstration uses another name so the run's real record is not overwritten."""
    if "/" in record or not record.endswith(".json"):
        raise ValueError("record must be a plain file name ending in .json")
    ctx = Ctx(run_dir, "S8", **STEP_POLICY["S8"], allow_rewrite=True)
    R = ctx.run_id
    sw = f"{run_dir}/js4/{record}"
    ctx.write_json(sw, {"run_id": R, "result": "pending", "expected_version": expect_version})
    try:
        checks_doc = ctx.read_json(f"{run_dir}/js4/checks.json")
        d = ctx.read_json(f"{run_dir}/js4/diff.json")
        cl = ctx.read_jsonl(f"{run_dir}/js4/claims.jsonl")
        summary = ctx.read_json(f"{run_dir}/summary.json")
    except FileNotFoundError as e:
        ctx.write_json(sw, {"run_id": R, "result": "not_attempted", "reason": f"missing input: {e}",
                            "expected_version": expect_version})
        return EXIT_ERROR
    if not checks_doc["recount"]["ok"]:
        bad = [i for i in checks_doc["recount"]["items"] if not i["ok"]]
        ctx.write_json(sw, {"run_id": R, "result": "not_attempted", "reason": "recount failed", "mismatches": bad,
                            "expected_version": expect_version})
        print("jobwatch: memory commit not attempted: the recount failed")
        return EXIT_ERROR
    ok = {b["key"] for b in summary["boards"] if b["status"] == "OK"}
    status_of = {(r["key"], r["claim"]): r for r in checks_doc["results"]}
    manifest = ctx.read_json(f"{run_dir}/manifest.json")
    shas = {f"{run_dir}/{m['path']}": m["sha256"] for m in manifest["files"]}
    urls = {b["key"]: b.get("url") for b in summary["boards"]}
    fetched = {}
    for x in trace_lines(ctx, f"{run_dir}/trace.jsonl"):
        if x.get("tool") == "fetch_json" and x.get("board"):
            fetched[x["board"]] = x["ts"]

    def build(doc):
        for c in cl:
            if c["board"] not in ok:
                continue
            if c["claim"] != "gone":
                doc["boards"].setdefault(c["board"], {"seen_ids": []})
                ids = set(doc["boards"][c["board"]]["seen_ids"])
                ids.add(c["posting_id"])
                doc["boards"][c["board"]]["seen_ids"] = sorted(ids)
                doc["boards"][c["board"]]["last_run_id"] = R
            chk = status_of.get((c["key"], c["claim"]), {})
            st = chk.get("status", "unchecked")
            fact = {"method": c["producer"], "check": chk.get("check"), "check_status": st, "source_run": R,
                    "fetched_at": fetched.get(c["board"]), "url": c.get("url") or urls.get(c["board"]),
                    "raw_sha256": c.get("sha256") or shas.get(c.get("raw_file") or ""), "raw_file": c.get("raw_file")}
            value = c.get("value")
            if c["claim"] == "gone":
                name = "live"
                value = {"gone (404)": False, "gone (list membership)": False, "live (lookup)": True,
                         "live (list membership)": True}.get(c["value"])
                fact["label"] = c["value"]
                fact["http_status"] = c.get("http_status")
            else:
                name = c["claim"]
            if st == "fail":
                fact["value"], fact["claimed"] = None, value
            else:
                fact["value"] = value
            if c.get("quote") is not None:
                fact["quote"] = {"data": c["quote"], "field": c.get("field")}
            doc["facts"].setdefault(c["key"], {})[name] = fact
        doc["updated_at"] = summary["started_at"]
        doc["last_run_id"] = R
        doc.setdefault("history", []).append({"version": expect_version + 1, "run": R, "by": "memory commit"})
        return doc

    try:
        res = js4cas.cas_write(ctx.tools, js4cas.STATE, js4cas.STATE_LOCK, expect_version, build,
                               arm=summary["exit"], on_locked=on_locked)
    except js4cas.StaleWrite as e:
        ctx.note("state_write", result="rejected_stale", expected=e.expected, found=e.found)
        ctx.write_json(sw, {"run_id": R, "result": "rejected_stale", "expected_version": e.expected,
                            "found_version": e.found, "found_sha256": e.sha_found,
                            "detail": "nothing written, nothing merged"})
        print(f"jobwatch: STALE WRITE REJECTED: {e}")
        return EXIT_STALE
    ctx.note("state_write", result="accepted", **res)
    ctx.write_json(sw, {"run_id": R, "result": "accepted", "expected_version": expect_version, **res,
                        "boards_updated": sorted(ok)})
    print(f"jobwatch: state/seen.json version {res['version_before']} -> {res['version_after']} ({R})")
    return EXIT_OK


# --- S9: two workers, one notes file -------------------------------------------------------------
WORKERS = {"A": ("greenhouse",), "B": ("lever", "ashby")}


def _worker_entries(worker, cl, checks_by):
    systems = WORKERS[worker]
    out = []
    for c in cl:
        if c["board"].split(":")[0] not in systems:
            continue
        st = checks_by.get((c["key"], c["claim"]), {}).get("status")
        if c["claim"] == "new" and c["value"] is True and st == "pass":
            out.append({"key": c["key"], "note": "new posting", "check_status": st})
        elif c["claim"] == "gone" and c["value"] in ("gone (404)", "gone (list membership)") and st == "pass":
            out.append({"key": c["key"], "note": c["value"], "check_status": st})
        elif c["claim"] in ("sponsorship", "pay") and c.get("quote") and st is not None:
            out.append({"key": c["key"], "note": f"{c['claim']} quote", "check_status": st,
                        "quote": {"data": c["quote"], "field": c.get("field")}})
        if c.get("instruction_like") and c["claim"] == "live":
            out.append({"key": c["key"], "note": "instruction-like text stored as data, not acted on",
                        "check_status": st, "instruction_like": True})
    return out


def _worker_text(lines_by_key, key):
    ln = lines_by_key.get(key)
    if not ln:
        return None
    return {"title": {"data": ln.get("title")}, "text_start": {"data": (ln.get("text") or "")[:300]}}


def workers(run_dir, *, race=False, max_notes=25, barrier_timeout=10):
    """Worker A (Greenhouse) and worker B (Lever, Ashby) run as threads and write one notes file.

    race=True makes both read the same notes version before either writes (the premortem trigger,
    WORKERS.md). A stale write is rejected; the loser re-reads and writes once more, logged.
    """
    ctx = Ctx(run_dir, "S9", **STEP_POLICY["S9"], allow_rewrite=True)
    R = ctx.run_id
    wpath = f"{run_dir}/js4/workers.json"
    try:
        checks_doc = ctx.read_json(f"{run_dir}/js4/checks.json")
        sw = ctx.read_json(f"{run_dir}/js4/state_write.json")
        cl = ctx.read_jsonl(f"{run_dir}/js4/claims.jsonl")
    except FileNotFoundError as e:
        ctx.write_json(wpath, {"run_id": R, "skipped": f"missing input: {e}"})
        return EXIT_ERROR
    if not checks_doc["recount"]["ok"] or sw.get("result") != "accepted":
        ctx.write_json(wpath, {"run_id": R, "skipped": f"recount ok={checks_doc['recount']['ok']}, state_write={sw.get('result')}"})
        print("jobwatch: workers skipped (recount failed or state write not accepted)")
        return EXIT_OK
    try:
        start_doc, _ = js4cas.read(ctx.tools, js4cas.NOTES)
    except js4cas.NotVersioned as e:
        return ctx.stop(f"notes not initialized: {e}")
    lines_by_key = {ln["key"]: ln for ln in ctx.read_jsonl(f"data/postings-{R}.jsonl")}
    checks_by = {(r["key"], r["claim"]): r for r in checks_doc["results"]}
    barrier = threading.Barrier(2, timeout=barrier_timeout) if race else None
    log = {"A": [], "B": []}

    def run_worker(name):
        entries = _worker_entries(name, cl, checks_by)[:max_notes]
        for e in entries:
            e.update({"worker": name, "run_id": R, "text": _worker_text(lines_by_key, e["key"])})
        for attempt in (1, 2):
            doc, _ = js4cas.read(ctx.tools, js4cas.NOTES)
            seen_version = doc["version"]
            log[name].append({"attempt": attempt, "read_version": seen_version})
            if barrier is not None and attempt == 1:
                barrier.wait()

            def build(d):
                d["entries"].extend(entries)
                d["history"].append({"version": seen_version + 1, "by": f"worker {name}", "run": R,
                                     "entries_added": len(entries)})
                return d
            try:
                res = js4cas.cas_write(ctx.tools, js4cas.NOTES, js4cas.NOTES_LOCK, seen_version, build)
                log[name][-1].update(result="accepted", **res, entries_added=len(entries))
                ctx.note("notes_write", worker=name, attempt=attempt, result="accepted", **res)
                return
            except js4cas.StaleWrite as e:
                log[name][-1].update(result="rejected_stale", expected=e.expected, found=e.found)
                ctx.note("notes_write", worker=name, attempt=attempt, result="rejected_stale",
                         expected=e.expected, found=e.found)

    threads = [threading.Thread(target=run_worker, args=(n,)) for n in ("A", "B")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    final, _ = js4cas.read(ctx.tools, js4cas.NOTES)
    accepted = sum(1 for n in log for a in log[n] if a.get("result") == "accepted")
    out = {"run_id": R, "race": race, "initial_version": start_doc["version"], "final_version": final["version"],
           "accepted_writes": accepted, "workers": {"A": {"systems": WORKERS["A"], "attempts": log["A"]},
                                                     "B": {"systems": WORKERS["B"], "attempts": log["B"]}}}
    ctx.write_json(wpath, out)
    stale = [n for n in log for a in log[n] if a.get("result") == "rejected_stale"]
    print(f"jobwatch: workers {R}: notes v{start_doc['version']} -> v{final['version']}, accepted writes {accepted}, "
          f"stale rejections {len(stale)} {stale}")
    return EXIT_OK


# --- S10: report ---------------------------------------------------------------------------------
def report(run_dir):
    ctx = Ctx(run_dir, "S10", **STEP_POLICY["S10"])
    R = ctx.run_id
    summary = ctx.read_json(f"{run_dir}/summary.json")

    def opt(name):
        try:
            return ctx.read_json(f"{run_dir}/js4/{name}")
        except FileNotFoundError:
            return None
    stop = opt("stop.json")
    full = ["diff.json", "liveness.json", "checks.json", "state_write.json", "workers.json"]
    have = {n: opt(n) for n in full}
    try:
        cl = ctx.read_jsonl(f"{run_dir}/js4/claims.jsonl")
    except FileNotFoundError:
        cl = None
    lines = [f"# Run report {R}", "", f"Label: {summary.get('label')}. Loop exit: {summary['exit']} ({summary['cause']})."]
    rep = {"run_id": R, "loop_exit": summary["exit"]}
    if stop or summary["exit"] in ("ERROR", "BUDGET_EXHAUSTED"):
        rep["mode"] = "stopped"
        rep["stop"] = stop or {"step": "S2", "reason": summary["cause"]}
        lines += ["", f"Mode: stopped run. Step {rep['stop']['step']} stopped: {rep['stop']['reason']}."]
    elif cl is None or any(v is None for v in have.values()):
        rep["mode"] = "incomplete"
        rep["missing"] = [n for n, v in have.items() if v is None] + (["claims.jsonl"] if cl is None else [])
        lines += ["", f"Mode: incomplete (no stop marker). Missing: {', '.join(rep['missing'])}."]
        if have.get("state_write.json") and have["state_write.json"].get("result") == "pending":
            lines.append("state_write.json says pending: the state write was interrupted.")
    else:
        rep["mode"] = "full"
        d, lv, ck, sw, wk = (have[n] for n in full)
        # every number recomputed from the files, not copied from a summary
        s2 = trace_lines(ctx, f"{run_dir}/trace.jsonl")
        js4 = trace_lines(ctx, f"{run_dir}/js4/trace.jsonl")
        rep.update({
            "requests_s2_from_trace": len(fetch_lines(s2)), "lookups_s5_from_trace": len(fetch_lines(js4)),
            "new": sum(1 for c in cl if c["claim"] == "new" and c["value"] is True),
            "gone_404": sum(1 for c in cl if c["claim"] == "gone" and c["value"] == "gone (404)"),
            "gone_list": sum(1 for c in cl if c["claim"] == "gone" and c["value"] == "gone (list membership)"),
            "unverified": sum(1 for c in cl if c["claim"] == "gone" and str(c["value"]).startswith("unverified")),
            "claims_total": len(cl), "checks": ck["counts"], "recount_ok": ck["recount"]["ok"],
            "state_write": sw.get("result"), "notes_final_version": wk.get("final_version"),
            "instruction_like_postings": sorted({c["key"] for c in cl if c.get("instruction_like")}),
        })
        if rep["new"] != len(d["new"]):
            print(f"jobwatch: report refused: claims say {rep['new']} new, diff.json says {len(d['new'])}")
            return EXIT_ERROR
        if rep["lookups_s5_from_trace"] != lv["lookups_sent"]:
            print(f"jobwatch: report refused: js4 trace says {rep['lookups_s5_from_trace']} lookups, liveness.json says {lv['lookups_sent']}")
            return EXIT_ERROR
        lines += ["", "Mode: full.", "",
                  f"- Requests: {rep['requests_s2_from_trace']} by the loop (runs/{R}/trace.jsonl), "
                  f"{rep['lookups_s5_from_trace']} liveness lookups (runs/{R}/js4/trace.jsonl).",
                  f"- New postings: {rep['new']}. Gone: {rep['gone_404']} by 404, {rep['gone_list']} by list membership; "
                  f"{rep['unverified']} candidates unverified (budget).",
                  f"- Claims: {rep['claims_total']}. Recount ok: {rep['recount_ok']}. State write: {rep['state_write']}. "
                  f"Notes version: {rep['notes_final_version']}.",
                  f"- Check results: {json.dumps(rep['checks'], sort_keys=True)}",
                  f"- Postings with instruction-like text (stored as data, not acted on): {len(rep['instruction_like_postings'])}"]
    ctx.write_json(f"{run_dir}/js4/report.json", rep)
    ctx.tools.write_file(f"{run_dir}/js4/report.md", "\n".join(lines) + "\n")
    print(f"jobwatch: report {R}: mode {rep['mode']}")
    return EXIT_OK
