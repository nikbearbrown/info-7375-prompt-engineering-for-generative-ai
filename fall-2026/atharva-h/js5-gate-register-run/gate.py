"""The JS5 human approval gate, as APPROVAL.md v1.2 decides it.

    python3 gate.py review runs/<proposal run>     one interactive sitting (Atharva only, in a real terminal)
    python3 gate.py revoke runs/<proposal run> KEY revoke an approval (interactive)
    python3 gate.py status runs/<proposal run>     which recorded decisions still authorize action (read-only)

What it does, by APPROVAL.md section:
- s3 fingerprint: each item is hashed over everything material that the gate shows (canonical JSON, sorted
  keys, UTF-8, fixed separators, SHA-256). The proposal is hashed over the scope plus the item fingerprints
  in key order. The raw file's SHA-256 is kept beside each item as provenance, outside the fingerprint.
- s4 refuse/defer: assess() returns offer, refuse, or defer, with every reason. The gate never approves.
- s5 attention budget: at most 10 items per sitting. The rest stay unreviewed.
- s8.1 no interactive terminal means no decision. A terminal does not prove who typed: the typed name and
  fingerprint prefix are Atharva's self-attestation, not identity authentication.
- s8.4 the proposal's fetch time and a sitting's verification fetch time are separate facts. Expiry is
  computed only from the proposal's fetch.
- s8.6 before a decision leads to action, everything is rechecked, including a successful, non-suspect
  sitting-start verification that still contains the posting.
- s9 Q1/Q2: the first 12 characters of the fingerprint are typed; the in-scope boards are re-fetched at the
  start of each sitting.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

import checks
import diff
import filter as F
import loop
import snapshot
from policy import Policy, PolicyViolation
from tracing import Trace, TracingTools

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_VERSION = "1.0"
FILTER_VERSION = F.VERSION
# s8.5: the normalization is JS3's text.py code (commit 6c2dde8), as copied into JS4 at b9d74894 and into JS5
# unchanged. The pinned hash is of this folder's text.py bytes. If text.py changes, every fingerprint rule
# changes, so the gate refuses to run until this pin (and the gate version) is deliberately updated.
TEXT_PY_SHA256 = "5b605b75229ffc5448cd17b9c082aeb2f27a4f150a760369277a345f996615c2"
NORMALIZATION = "text.py@" + TEXT_PY_SHA256[:12]
EXPIRY_HOURS = 24
ATTENTION_BUDGET = 10
PREFIX_CHARS = 12
APPROVALS = "state/approvals.jsonl"
PAUSE_FILE = "state/PAUSED"  # REGISTER.md: while this file exists, nothing is collected and nothing enters the tracker
TRACKER = "state/tracker.jsonl"
BUDGETS = {"boards": 15, "requests": 35, "collection_seconds": 180}  # JS4's collection budgets, unchanged


class GateError(Exception):
    pass


# ---------------------------------------------------------------- time and hashing

def utc_now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def text_py_sha256():
    with open(os.path.join(HERE, "text.py"), "rb") as f:
        return sha256(f.read())


def check_not_paused(tools, before):
    """REGISTER.md 'who can pause': Atharva creates state/PAUSED (any content) to stop the agent. Checked
    before any collection request and before any tracker write."""
    if os.path.lexists(os.path.join(tools.policy.root, PAUSE_FILE)):
        raise GateError(f"paused: {PAUSE_FILE} exists, so nothing was done {before}. Delete it to resume.")


def check_normalization_pin():
    actual = text_py_sha256()
    if actual != TEXT_PY_SHA256:
        raise GateError(f"text.py changed (sha256 {actual[:12]}, pinned {TEXT_PY_SHA256[:12]}): the fingerprint "
                        "rules depend on it, so make a new gate version and a new proposal")


# ---------------------------------------------------------------- s4: the gate's rules

SENTENCE = re.compile(r"(?<=[.!?])\s+|\n")
AUTH = re.compile(checks.VISA_WORD.pattern + r"|right to work|authori[sz]ed to (?:work|be employed)|"
                  r"sponsorship for employment|employment (?:visa|authori[sz]ation)", re.I)
_VISA = r"(?:visa\s+|immigration\s+|employment\s+visa\s+)?"
SPONSOR_REFUSES = [re.compile(p, re.I) for p in (
    r"\b(?:do|does|will|can)\s*(?:not|n't)\s+(?:currently\s+)?sponsor\b",
    r"\b(?:do|does|will|can)\s*(?:not|n't)\s+(?:currently\s+)?(?:provide|offer|support)\s+(?:any\s+)?" + _VISA + r"sponsorship\b",
    r"\b(?:unable|not able)\s+to\s+(?:provide\s+|offer\s+|support\s+)?" + _VISA + r"sponsor(?:ship)?\b",
    r"\bcannot\s+(?:provide\s+|offer\s+|support\s+)?" + _VISA + r"sponsor(?:ship)?\b",
    r"\bsponsorship\s+(?:is|will)\s+not\s+(?:be\s+)?(?:available|offered|provided)\b",
    r"\bnot\s+eligible\s+for\s+" + _VISA + r"sponsorship\b",
    r"\bno\s+" + _VISA + r"sponsorship\b",
    r"\bwithout\s+(?:the\s+need\s+for\s+)?(?:current\s+or\s+future\s+|present\s+or\s+future\s+|now\s+or\s+in\s+the\s+future\s+)?"
    + _VISA + r"sponsorship\b",
)]
SPONSOR_HEDGES = [re.compile(p, re.I) for p in (
    r"\bdoes\s+not\s+anticipate\s+(?:providing|offering)\s+" + _VISA + r"sponsorship\b",
    r"\b(?:may|might)\s+(?:not\s+)?(?:be\s+able\s+to\s+)?(?:provide\s+|offer\s+)?" + _VISA + r"sponsor",
    r"\bcase[- ]by[- ]case\b",
    r"\blimited\b[^.]{0,30}\bsponsor",
    r"\b(?:aren't|are\s+not|isn't|is\s+not)\s+able\s+to\s+(?:\w+\s+)?sponsor[^.]{0,40}\b(?:every|all)\b",
)]
SPONSOR_OFFERS = [re.compile(p, re.I) for p in (
    r"\bwe\s+(?:do\s+)?sponsor\s+visas?\b",
    r"\bwill\s+sponsor\b",
    r"(?<!not )\b(?:visa\s+)?sponsorship\s+(?:is\s+)?(?:available|offered|provided)\b",
)]
# s4 escalation: a named status whose fit to Riley's situation is a question for a DSO or an immigration attorney
STATUS = re.compile(r"\b(?:STEM OPT|OPT|CPT|F-1|TN|E-3|EAD|H-1B transfer|cap[- ]exempt)\b")


def sponsorship(text):
    """{'status': refuses | ambiguous | offers | unknown, 'quotes': [...]}. A sentence counts only when it, or
    the sentence before it, has a visa or work-authorization word (JS4 v1.3: not 'company-sponsored events')."""
    sents = [s.strip() for s in SENTENCE.split(text or "") if s.strip()]
    found = {"refuses": [], "ambiguous": [], "offers": []}
    for i, s in enumerate(sents):
        window = (sents[i - 1] + " " if i else "") + s
        if not AUTH.search(window):
            continue
        if any(rx.search(s) for rx in SPONSOR_HEDGES):
            found["ambiguous"].append(s)
        elif any(rx.search(s) for rx in SPONSOR_REFUSES):
            found["refuses"].append(s)
        elif any(rx.search(s) for rx in SPONSOR_OFFERS):
            found["offers"].append(s)
    if found["ambiguous"]:
        return {"status": "ambiguous", "quotes": found["ambiguous"] + found["refuses"] + found["offers"]}
    if found["refuses"] and found["offers"]:
        return {"status": "ambiguous", "why": "conflicting lines", "quotes": found["refuses"] + found["offers"]}
    if found["refuses"]:
        return {"status": "refuses", "quotes": found["refuses"]}
    if found["offers"]:
        return {"status": "offers (not a promise for Riley)", "quotes": found["offers"]}
    return {"status": "unknown (silence is never 'will sponsor')", "quotes": []}


def us_location(posting, verdict):
    places = verdict.get("places") or {}
    us_country = (posting.get("country") or "").strip().lower() in F.US_COUNTRY
    if us_country or any(v == "us" for v in places.values()):
        return {"status": "US established", "quote": "; ".join(k for k, v in places.items() if v == "us")
                or posting.get("country")}
    return {"status": "US not established", "quote": "; ".join(f"{k} ({v})" for k, v in places.items()) or "no location"}


def assess(posting, verdict, context):
    """The gate's own output for one posting: offer, refuse, or defer, with every reason.

    context: board_status ('ok' | 'suspect'), present (bool), liveness (None or an HTTP status from a saved
    fixture), c1 ('pass' | 'fail' | None), c3 (list of C3 results). 'Approve' is never an output (s8.3)."""
    text = posting.get("text") or ""
    spon = sponsorship(text)
    loc = us_location(posting, verdict)
    pay = checks.pay_claim(posting)
    refuse, defer, escalate = [], [], []
    if context.get("board_status") == "suspect":
        refuse.append("board snapshot is suspect: no claim about this posting is trusted")
    if not context.get("present", True):
        refuse.append("absent from a successful current board response (not proof it is closed)")
    if context.get("liveness") in (404, 410):
        refuse.append(f"posting URL returned HTTP {context['liveness']} (saved fixture)")
    if context.get("c1") == "fail":
        refuse.append("C1 failed: the id is not in the saved raw response")
    bad = [r for r in context.get("c3") or [] if r["result"] != "pass"]
    if bad:
        refuse.append("C3 failed: " + "; ".join(f"{r['what']} {r['quote']!r} not in the text" for r in bad))
    if spon["status"] == "refuses":
        refuse.append("the text rules out sponsorship: " + " | ".join(spon["quotes"]))
    if loc["status"] != "US established":
        defer.append("US location not established: " + loc["quote"])
    if spon["status"] == "ambiguous":
        defer.append("sponsorship wording is ambiguous" + (f" ({spon['why']})" if spon.get("why") else "")
                     + ": " + " | ".join(spon["quotes"]))
    statuses = sorted(set(STATUS.findall(text)))
    if statuses and spon["status"] != "refuses":
        escalate.append(f"names {', '.join(statuses)}: whether that covers Riley is a question for a DSO "
                        "(student status) or an immigration attorney (visa advice). No legal conclusion here.")
        defer.append("escalation needed (see escalate)")
    alone = "refuse" if refuse else "defer" if defer else "offer"
    in_proposal = verdict["verdict"] == "keep"
    output = alone if in_proposal else "refuse"
    reasons = ([] if in_proposal else [f"not in the proposal: filter v{FILTER_VERSION} rejected "
                                       f"({', '.join(verdict['rejected_by']) or 'score ' + str(verdict['score'])})"])
    return {"output": output, "reasons": reasons + refuse + defer, "gate_rules_alone": alone,
            "escalate": escalate,
            "labels": {"location": loc, "sponsorship": spon,
                       "pay": pay if pay["status"] != "not stated" else {"status": "not stated"}}}


# ---------------------------------------------------------------- s3: items, fingerprints, the proposal

def scope_of(run_id, boards, collected_utc):
    return {"run_id": run_id, "collected_utc": collected_utc, "boards": sorted(snapshot.board_key(b) for b in boards)}


def material(posting, verdict, assessment, scope, expires_utc):
    """Everything material shown for a posting (s3, Atharva's answer 9)."""
    return {"board": posting["board"], "id": str(posting["id"]), "title": posting.get("title"),
            "location": posting.get("location"), "locations": list(posting.get("locations") or []),
            "country": posting.get("country"), "url": posting.get("url"), "text": posting.get("text") or "",
            "verdict": verdict["verdict"], "score": verdict["score"], "rejected_by": verdict["rejected_by"],
            "title_signal": verdict["title_signal"], "skills": verdict["skills"],
            "gate_output": assessment["output"], "gate_reasons": assessment["reasons"],
            "escalate": assessment["escalate"], "labels": assessment["labels"],
            "filter_version": FILTER_VERSION, "gate_version": GATE_VERSION, "normalization": NORMALIZATION,
            "run_id": scope["run_id"], "scope": scope, "expires_utc": expires_utc}


def item_fingerprint(mat):
    return sha256(canonical(mat))


def proposal_fingerprint(scope, items):
    return sha256(canonical({"scope": scope, "items": [i["fingerprint"] for i in sorted(items, key=lambda i: i["key"])]}))


def evidence_context(tools, posting, board_entry, system):
    """C1 against the saved raw file (json.loads, not the parser) and C3 against the parsed text."""
    present = str(posting["id"]) in checks.raw_ids(system, tools.read_bytes(board_entry["raw"]))
    return {"board_status": board_entry["status"], "present": present, "c1": "pass" if present else "fail",
            "c3": checks.c3_quotes([posting], {})}


def build_item(posting, verdict, context, scope, fetched_utc, raw, raw_sha256):
    expires = iso(parse_iso(fetched_utc) + dt.timedelta(hours=EXPIRY_HOURS))
    a = assess(posting, verdict, context)
    mat = material(posting, verdict, a, scope, expires)
    return {"key": posting["key"], "fingerprint": item_fingerprint(mat), "material": mat,
            "provenance": {"raw": raw, "raw_sha256": raw_sha256, "proposal_fetched_utc": fetched_utc}}


def verify_integrity(proposal):
    """Recompute every fingerprint from the stored material. A hand-edited proposal fails here."""
    for i in proposal["items"]:
        if item_fingerprint(i["material"]) != i["fingerprint"]:
            raise GateError(f"{i['key']}: stored fingerprint does not match its material")
        if i["material"]["scope"] != proposal["scope"]:
            raise GateError(f"{i['key']}: scope differs from the proposal's")
    if proposal_fingerprint(proposal["scope"], proposal["items"]) != proposal["proposal_fingerprint"]:
        raise GateError("proposal fingerprint does not match its items")


def version_problems(mat):
    out = []
    if mat["filter_version"] != FILTER_VERSION:
        out.append(f"filter version {mat['filter_version']} is not the current {FILTER_VERSION}")
    if mat["gate_version"] != GATE_VERSION:
        out.append(f"gate version {mat['gate_version']} is not the current {GATE_VERSION}")
    if mat["normalization"] != NORMALIZATION:
        out.append(f"normalization {mat['normalization']} is not the current {NORMALIZATION}")
    return out


# ---------------------------------------------------------------- collection (proposal and verification)

def collect_boards(tools, trace, run_dir, boards, reference_counts, sleep=None, now=utc_now):
    """Fetch each board once (JS3's fetch_board, JS4's budgets) and record an absolute UTC time for each
    successful fetch (s8.4). Returns {board key: snapshot entry} with status ok, suspect, or failed."""
    check_not_paused(tools, "before collection")
    kwargs = {"sleep": sleep} if sleep else {}
    r = loop.Run(tools, budgets={"boards": BUDGETS["boards"], "requests": BUDGETS["requests"],
                                 "seconds": BUDGETS["collection_seconds"]}, **kwargs)
    results, fetched = {}, {}
    for board in boards:
        key = snapshot.board_key(board)
        try:
            r.start_board()
            postings, reason = r.fetch_board(board, f"{run_dir}/raw")
        except loop.BudgetExhausted as e:
            trace.event("budget exhausted", board=key, reason=str(e))
            break
        results[key] = {"status": "ok" if postings is not None else "failed", "reason": reason}
        if postings is not None:
            fetched[key] = iso(now())
        trace.event("board", board=key, status=results[key]["status"], reason=reason)
    for e in r.trace:
        trace.event("http " + e.pop("event"), **{k: v for k, v in e.items() if k != "t"})
    snap = snapshot.fresh(tools, run_dir, os.path.basename(run_dir), boards, results)
    for key, entry in snap.items():
        entry["fetched_utc"] = fetched.get(key)
        if entry["status"] == "ok":
            why = diff.suspect(reference_counts.get(key, 0), len(entry["ids"]))
            if why:
                entry["status"], entry["suspect_reason"] = "suspect", why
    return snap


# ---------------------------------------------------------------- the decision log and the tracker

def read_jsonl(tools, path):
    try:
        return [json.loads(line) for line in tools.read_text(path).splitlines() if line.strip()]
    except FileNotFoundError:
        return []


def append_jsonl(tools, path, obj):
    target = tools.policy.check_write(path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n")


def record(tools, entry, source):
    """s8.2: a decision line. Only an interactive sitting may write to the real state/ folder; fixture
    decisions go only to a test root. The separate path is the isolation; 'source' is only for audit."""
    if source != "interactive" and os.path.realpath(tools.policy.root) == os.path.realpath(HERE):
        raise PolicyViolation("refused: a non-interactive decision can never be written to the real state/approvals.jsonl")
    entry = dict(entry, source=source)
    append_jsonl(tools, APPROVALS, entry)
    return entry


def revoked(log, key, fingerprint):
    return any(e.get("decision") == "revoke" and e["key"] == key and e["fingerprint"] == fingerprint for e in log)


def authorizes(entry, item, proposal, log, now, verification=None):
    """(True, []) if this recorded approval still authorizes action, else (False, reasons). s2 and s8.6."""
    why = []
    if entry.get("decision") != "approve":
        why.append(f"the decision is {entry.get('decision')!r}, not approve")
    if entry["fingerprint"] != item["fingerprint"]:
        why.append("the item fingerprint changed")
    if entry["proposal_fingerprint"] != proposal["proposal_fingerprint"]:
        why.append("the proposal fingerprint changed")
    if entry["run_id"] != proposal["scope"]["run_id"] or item["material"]["scope"] != proposal["scope"]:
        why.append("a different run or scope")
    if now >= parse_iso(item["material"]["expires_utc"]):
        why.append(f"expired at {item['material']['expires_utc']}")
    why += version_problems(item["material"])
    if revoked(log, entry["key"], entry["fingerprint"]):
        why.append("revoked by Atharva")
    if verification is not None and verification.get("status") != "eligible":
        why.append(f"sitting-start verification: {verification.get('status')} ({verification.get('why', '')})")
    return (not why), why


# ---------------------------------------------------------------- s9 Q2: the sitting-start verification

def verify_items(tools, trace, sitting_dir, proposal, items, boards_cfg, sleep=None, now=utc_now):
    """Re-fetch the boards of the given items and decide, per item: eligible, refused, suspended, or changed.
    The verification fetch time is recorded separately and never extends the proposal's expiry (s8.4)."""
    by_key = {snapshot.board_key(b): b for b in boards_cfg}
    needed = sorted({i["material"]["board"] for i in items})
    counts = proposal.get("board_counts", {})
    snap = collect_boards(tools, trace, sitting_dir, [by_key[k] for k in needed], counts, sleep=sleep, now=now)
    out = {}
    for item in items:
        mat, board = item["material"], item["material"]["board"]
        entry = snap.get(board, {"status": "failed", "reason": "not fetched"})
        base = {"verification_fetched_utc": entry.get("fetched_utc"), "verification_raw": entry.get("raw"),
                "proposal_fetched_utc": item["provenance"]["proposal_fetched_utc"]}
        if entry["status"] == "failed":
            out[item["key"]] = dict(base, status="suspended", why=f"board fetch failed: {entry.get('reason')}; not proof it is gone")
            continue
        if entry["status"] == "suspect":
            out[item["key"]] = dict(base, status="refused", why=f"board snapshot suspect: {entry['suspect_reason']}")
            continue
        fresh = {str(p["id"]): p for p in entry["postings"]}
        if mat["id"] not in fresh:
            out[item["key"]] = dict(base, status="refused", why="absent from a successful, non-suspect response")
            continue
        p = fresh[mat["id"]]
        v = F.evaluate(p, FILTER_VERSION)
        ctx = evidence_context(tools, p, entry, by_key[board]["system"])
        a = assess(p, v, ctx)
        rebuilt = item_fingerprint(material(p, v, a, proposal["scope"], mat["expires_utc"]))
        if rebuilt != item["fingerprint"]:
            out[item["key"]] = dict(base, status="changed", why="content or evidence changed: a new proposal is needed; "
                                    "the old decision does not count", new_fingerprint=rebuilt)
        elif a["output"] != "offer":
            out[item["key"]] = dict(base, status="refused", why="; ".join(a["reasons"]))
        else:
            out[item["key"]] = dict(base, status="eligible")
    return out


# ---------------------------------------------------------------- the interactive sitting

class TerminalIO:
    def isatty(self):
        return sys.stdin.isatty() and sys.stdout.isatty()

    def ask(self, prompt):
        return input(prompt)

    def say(self, text=""):
        print(text)


def load_approver():
    """config/approver.json is personal and kept local (REGISTER.md); config/approver.example.json shows its shape."""
    path = os.path.join(HERE, "config", "approver.json")
    if not os.path.exists(path):
        raise GateError("config/approver.json is missing: copy config/approver.example.json and put the approver's name")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def name_ok(typed, approver):
    squash = lambda s: re.sub(r"[^a-z]", "", (s or "").lower())  # noqa: E731
    return squash(typed) in {squash(n) for n in approver["accepted_names"]}


def queue(items, verification, decided_keys):
    """s5: eligible, undecided items ordered by score, then the newest collection time, then the posting id."""
    eligible = [i for i in items if verification.get(i["key"], {}).get("status") == "eligible" and i["key"] not in decided_keys]
    eligible.sort(key=lambda i: i["key"])
    eligible.sort(key=lambda i: i["provenance"]["proposal_fetched_utc"], reverse=True)
    eligible.sort(key=lambda i: i["material"]["score"], reverse=True)
    return eligible[:ATTENTION_BUDGET], eligible[ATTENTION_BUDGET:]


def show(io, item, n, total):
    m = item["material"]
    io.say("=" * 78)
    io.say(f"[{n}/{total}] {m['title']}   ({item['key']})")
    io.say(f"Location: {m['location']}   Offices: {'; '.join(m['locations'])}   URL: {m['url']}")
    io.say(f"Filter v{m['filter_version']}: {m['verdict']} score {m['score']}  title signal {m['title_signal']!r}  skills {sorted(m['skills'])}")
    io.say(f"Gate v{m['gate_version']}: {m['gate_output']}   expires {m['expires_utc']}")
    for k, lab in m["labels"].items():
        io.say(f"  {k}: {json.dumps(lab, ensure_ascii=False)}")
    for e in m["escalate"]:
        io.say(f"  ESCALATE: {e}")
    io.say("-" * 78)
    io.say(m["text"])
    io.say("-" * 78)
    io.say(f"Fingerprint: {item['fingerprint']}")


def review(tools, run_dir, io, boards_cfg, source="interactive", now=utc_now, sleep=None, clock=time.monotonic):
    """One sitting. Returns the sitting summary. Writes the decision log and the tracker only through record()
    and append_jsonl(), and only after the full set of rechecks (s8.6)."""
    if not io.isatty():
        raise GateError("no interactive terminal: nothing was shown and nothing was recorded (APPROVAL.md s8.1)")
    check_normalization_pin()
    proposal = json.loads(tools.read_text(f"{run_dir}/proposal.json"))
    verify_integrity(proposal)
    for i in proposal["items"]:
        problems = version_problems(i["material"])
        if problems:
            raise GateError(f"{i['key']}: {'; '.join(problems)}: make a new proposal")
    approver = load_approver()
    log = read_jsonl(tools, APPROVALS)
    pfp = proposal["proposal_fingerprint"]
    decided = {e["key"] for e in log if e.get("proposal_fingerprint") == pfp and e.get("decision") in ("approve", "refuse", "defer")}
    t = now()
    live = [i for i in proposal["items"] if i["material"]["gate_output"] == "offer"
            and t < parse_iso(i["material"]["expires_utc"]) and i["key"] not in decided]
    expired = [i["key"] for i in proposal["items"] if i["material"]["gate_output"] == "offer"
               and t >= parse_iso(i["material"]["expires_utc"])]
    sitting_id = t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ") + "_sitting"
    n = 1
    while os.path.lexists(os.path.join(tools.policy.root, "runs", sitting_id)):  # never reuse a run folder
        n += 1
        sitting_id = t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ") + f"_sitting-{n}"
    sitting_dir = f"runs/{sitting_id}"
    check_not_paused(tools, "before the sitting")
    tools.make_run_dir(sitting_dir)
    trace = Trace()
    verification = verify_items(tools, trace, sitting_dir, proposal, live, boards_cfg, sleep=sleep, now=now) if live else {}
    shown, left = queue(live, verification, decided)
    summary = {"sitting": sitting_id, "proposal_run": proposal["scope"]["run_id"], "proposal_fingerprint": pfp,
               "started_utc": iso(t), "attention_budget": ATTENTION_BUDGET, "expired_offers": expired,
               "verification": verification, "shown": [], "unreviewed": [i["key"] for i in left], "decisions": []}
    io.say(f"Proposal {proposal['scope']['run_id']}  fingerprint {pfp}")
    io.say(f"{len(shown)} item(s) to review this sitting; {len(left)} more stay unreviewed (budget {ATTENTION_BUDGET}).")
    for n, item in enumerate(shown, 1):
        summary["shown"].append(item["key"])
        show(io, item, n, len(shown))
        started = clock()
        choice = io.ask("Decision: [a]pprove, [r]efuse, [d]efer, [s]kip (leave unreviewed), [q]uit: ").strip().lower()[:1]
        if choice == "q":
            summary["unreviewed"] += [i["key"] for i in shown[n - 1:]]
            break
        if choice not in ("a", "r", "d"):
            summary["unreviewed"].append(item["key"])
            continue
        decision = {"a": "approve", "r": "refuse", "d": "defer"}[choice]
        typed_name = io.ask("Your name: ").strip()
        typed_prefix = io.ask(f"First {PREFIX_CHARS} characters of the fingerprint: ").strip().lower()
        seconds = round(clock() - started, 1)
        if not name_ok(typed_name, approver):
            io.say("Name not accepted: nothing recorded for this item.")
            summary["unreviewed"].append(item["key"])
            continue
        if len(typed_prefix) < PREFIX_CHARS or not item["fingerprint"].startswith(typed_prefix):
            io.say("Fingerprint prefix does not match: nothing recorded for this item.")
            summary["unreviewed"].append(item["key"])
            continue
        entry = {"decision": decision, "key": item["key"], "fingerprint": item["fingerprint"],
                 "proposal_fingerprint": pfp, "run_id": proposal["scope"]["run_id"], "name": typed_name,
                 "typed_prefix": typed_prefix, "decided_utc": iso(now()), "review_seconds": seconds,
                 "sitting": sitting_id, "verification": verification[item["key"]],
                 "provenance": item["provenance"],
                 "identity_note": "local self-attestation (typed name and fingerprint prefix), not authentication"}
        if decision == "approve":
            ok, why = authorizes(entry, item, proposal, log, now(), verification[item["key"]])
            if not ok:
                io.say("Rechecks failed, nothing recorded: " + "; ".join(why))
                summary["unreviewed"].append(item["key"])
                continue
        if decision == "approve":
            check_not_paused(tools, "before the approval and tracker write")
        entry = record(tools, entry, source)
        log.append(entry)
        if decision == "approve":  # the tracker is written here, in the same process, after the decision (s2)
            append_jsonl(tools, TRACKER, {"event": "added", "key": item["key"], "title": item["material"]["title"],
                                          "url": item["material"]["url"], "fingerprint": item["fingerprint"],
                                          "approval_line_sha256": sha256(canonical(entry)), "added_utc": entry["decided_utc"],
                                          "expires_utc": item["material"]["expires_utc"], "source": source,
                                          "meaning": "for Riley to read in full; not an application, not a sponsorship claim"})
        summary["decisions"].append({"key": item["key"], "decision": decision, "review_seconds": seconds})
        io.say(f"Recorded: {decision}.")
    summary["finished_utc"] = iso(now())
    tools.write_text(f"{sitting_dir}/sitting.json", json.dumps(summary, indent=1, sort_keys=True))
    tools.write_text(f"{sitting_dir}/trace.jsonl", trace.jsonl())
    return summary


def revoke(tools, run_dir, key, io, source="interactive", now=utc_now):
    if not io.isatty():
        raise GateError("no interactive terminal: nothing was recorded (APPROVAL.md s8.1)")
    proposal = json.loads(tools.read_text(f"{run_dir}/proposal.json"))
    verify_integrity(proposal)
    item = next((i for i in proposal["items"] if i["key"] == key), None)
    if item is None:
        raise GateError(f"{key} is not in this proposal")
    typed_name = io.ask("Your name: ").strip()
    typed_prefix = io.ask(f"First {PREFIX_CHARS} characters of the fingerprint: ").strip().lower()
    if not name_ok(typed_name, load_approver()) or len(typed_prefix) < PREFIX_CHARS or not item["fingerprint"].startswith(typed_prefix):
        raise GateError("name or fingerprint prefix not accepted: nothing recorded")
    entry = record(tools, {"decision": "revoke", "key": key, "fingerprint": item["fingerprint"],
                           "proposal_fingerprint": proposal["proposal_fingerprint"], "run_id": proposal["scope"]["run_id"],
                           "name": typed_name, "typed_prefix": typed_prefix, "decided_utc": iso(now())}, source)
    append_jsonl(tools, TRACKER, {"event": "revoked", "key": key, "fingerprint": item["fingerprint"],
                                  "revoked_utc": entry["decided_utc"], "source": source})
    return entry


SITTING_ID = re.compile(r"\d{4}-\d{2}-\d{2}T\d{6}Z_sitting(?:-\d+)?")


def support_problems(tools, entry, tracker_hashes):
    """FAILURE.md recovery: an approve line authorizes in status() only if the gate's own local records agree
    with it. These are consistency checks between local files: they are evidence that the files match each
    other, not proof of who wrote them (APPROVAL.md s8.1).
    - The tracker line: a sitting writes it in the same process as the approval, holding the SHA-256 of the
      exact approval line. A matching hash shows the two files agree; anyone able to edit both can make it match.
    - The sitting record: the line's sitting id must name a record whose own sitting id, proposal run, and
      proposal fingerprint equal the line's, and which holds exactly one decision for this posting: approve."""
    why = []
    if sha256(canonical(entry)) not in tracker_hashes:
        why.append("no tracker line whose approval hash matches this line")
    sitting = entry.get("sitting")
    if not isinstance(sitting, str) or not SITTING_ID.fullmatch(sitting):
        why.append("the line names no valid sitting")
        return why
    try:
        record = json.loads(tools.read_text(f"runs/{sitting}/sitting.json"))
    except FileNotFoundError:
        why.append(f"no sitting record for {sitting}")
        return why
    for field, line_field in (("sitting", "sitting"), ("proposal_run", "run_id"), ("proposal_fingerprint", "proposal_fingerprint")):
        if record.get(field) != entry.get(line_field):
            why.append(f"the sitting record's {field} does not match the line's {line_field}")
    found = [d.get("decision") for d in record.get("decisions", []) if d.get("key") == entry["key"]]
    if found != ["approve"]:
        why.append(f"the sitting record {sitting} holds {found or 'no decision'} for this posting, not exactly one approve")
    return why


def status(tools, run_dir, now=utc_now):
    """Read-only. Which recorded approvals still authorize action, and which tracker lines have no matching
    gate-written approval (a hand-edited log is not authority). Since the controlled failure (FAILURE.md),
    an approve line authorizes here only if a tracker line's hash matches it and its sitting record agrees
    with it: evidence that the local files are consistent, not proof of who wrote them."""
    proposal = json.loads(tools.read_text(f"{run_dir}/proposal.json"))
    verify_integrity(proposal)
    items = {i["key"]: i for i in proposal["items"]}
    log = [e for e in read_jsonl(tools, APPROVALS) if e.get("run_id") == proposal["scope"]["run_id"]]
    tracker = read_jsonl(tools, TRACKER)
    approval_hashes = {sha256(canonical(e)) for e in log}
    tracker_hashes = {t.get("approval_line_sha256") for t in tracker if t.get("event") == "added"}
    rows = []
    for e in log:
        if e.get("decision") != "approve":
            rows.append({"key": e["key"], "decision": e.get("decision"), "authorizes": False})
            continue
        ok, why = authorizes(e, items[e["key"]], proposal, log, now()) if e["key"] in items else (False, ["not in proposal"])
        why = why + support_problems(tools, e, tracker_hashes)
        ok = not why
        rows.append({"key": e["key"], "decision": "approve", "authorizes": ok, "why_not": why,
                     "note": "liveness is rechecked only at the start of a sitting"})
    orphans = [t["key"] for t in tracker if t.get("event") == "added" and t["key"] in items
               and t.get("approval_line_sha256") not in approval_hashes]
    log_without_tracker = [e["key"] for e in log if e.get("decision") == "approve"
                           and sha256(canonical(e)) not in {t.get("approval_line_sha256") for t in tracker}]
    return {"proposal_run": proposal["scope"]["run_id"], "rows": rows, "tracker_lines_without_gate_approval": orphans,
            "approvals_without_tracker_line": log_without_tracker}


def main(argv):
    if len(argv) < 2 or argv[0] not in ("review", "revoke", "status"):
        print(__doc__)
        return 2
    policy = Policy(root=HERE)
    tools = TracingTools(policy, Trace())
    boards = json.load(open(os.path.join(HERE, "config", "boards.json")))["boards"]
    run_dir = os.path.relpath(os.path.abspath(argv[1]), HERE)
    try:
        if argv[0] == "review":
            s = review(tools, run_dir, TerminalIO(), boards)
            print(json.dumps({k: s[k] for k in ("sitting", "shown", "decisions", "unreviewed", "expired_offers")}, indent=1))
        elif argv[0] == "revoke":
            print(json.dumps(revoke(tools, run_dir, argv[2], TerminalIO()), indent=1))
        else:
            print(json.dumps(status(tools, run_dir), indent=1))
    except (GateError, PolicyViolation) as e:
        print(f"gate: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
