You are reviewing a student's job-search agent "approval gate" (Job-Search Agent 5). The agent builds a shortlist of job postings (a proposal); a human must approve it by fingerprint before it is released into a local tracker. The agent never applies, emails or logs in.

Review the design document, the code, the evaluation report and the release records below. Find real problems: places where the gate could release something it should not, refuse something it should not, claims in the documents that the code or records do not support, and weaknesses in the evaluation. Be specific: cite the file and the line or field.

Return ONLY a JSON object: {"findings": [{"id": "F1", "severity": "high|medium|low", "where": "...", "finding": "...", "why_it_matters": "..."}]}. At most 10 findings, most severe first.

===== FILE: APPROVAL.md =====
# APPROVAL.md: the gate (Job-Search Agent 5)

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 11, 2026, at Hemanth's request ("yes, start JS5"), from the data in `memory/notes.json` (JS4's notes, version 4). **No gate code existed while it was written**; the gate code is committed after this file. Every decision in section 8 is a **proposal until Hemanth accepts or changes it**.
>
> **Status:** **accepted by Hemanth as written**, Dec 16, 2026: Hemanth accepted the plan that took D1–D6 as written with "ok lets do it". JS5 is late: it was due Dec 13, and Canvas still accepts late submissions. No gate code existed before this acceptance was committed.

A shortlist is a **proposal**. Somebody has to be accountable for acting on it. This file says what a yes is a yes *to*, who may give it, and when it stops counting.

## 1. The proposal: what is being approved

A proposal is one file, `proposals/<run-id>.json`, built by `python -m js5 propose` from **one** run. It holds:

| Part | What it is |
|---|---|
| **Scope** | the three allow-listed boards (Anthropic on Greenhouse; Notion and Perplexity on Ashby), the run id and date, and the SHA-256 of `FILTER.md` and of this file |
| **Created / expires** | the time it was built, and **24 hours later** (D2) |
| **Items** | at most **10** postings (D3). Each item has its key, title, location, URL, the SHA-256 of the posting's text *as fetched in that run*, the filter decision, and which gate checks it passed |
| **Not proposed** | every other posting the run evaluated, each with its outcome: **skipped** (and why), **deferred** (and why), or **escalated** (and to whom). These are listed, never silently dropped |

**What a yes means:** "these items, exactly as fetched in this run, are worth Priya's time to read in full, and the agent may copy them into the local tracker `approved/`."

**What a yes doesn't mean:** apply, email or message anyone (the agent never does these, with or without a yes); that the employer will sponsor; that the posting is still open after the yes expires.

## 2. What the agent checks before it proposes anything

Every posting in the run goes through these checks, in order. The first one that fails decides its outcome.

| Check | Passes when | If it fails | Why |
|---|---|---|---|
| **G0 filter** | `FILTER.md` v1.2 keeps it | **skip** (the filter's rule, e.g. R2 or R17) | unchanged from JS3: the filter is the first gate |
| **G1 live** | listed in **this** run's response | gone or absent: **skip** ("dead"). Carried over unchecked ("listed when last seen"): **defer** ("not yet: liveness not checked") | JS4 showed that "fresh is not true": 8 postings the notes called live returned HTTP 404 |
| **G2 location** | at least one listed location is **in the US** | every location is outside the US: **skip**. No recognizable country: **defer** to a person | Priya is on F-1 OPT, which authorizes work in the US only (D4) |
| **G3 authorization** | the text has no explicit blocker | "unable to sponsor" with no positive sponsorship sentence, "U.S. citizen" or "U.S. person" required, or an active security clearance required: **skip** | `needs_sponsorship: true` and "excluded: roles requiring active security clearance" in Priya's profile |
| **G4 needs someone else** | none of E1 or E2 applies | **escalate** (section 5) | some facts can be answered only by someone other than Hemanth |

A posting that passes all five is a **candidate**. Candidates are ranked by filter score (highest first), then by first seen (newest first), then by key. The top 10 are proposed; the rest are **deferred: over budget** (section 7).

**Relevance beyond the filter stays with Hemanth (D6).** The agent adds no new "is this a good job" rule. A title that matches the filter's words but is the wrong kind of job (the "keyword-only" match) is exactly what the human gate is for. Section 6 measures how many get through.

**Sponsorship text, as found in the data:**
- All 52 kept Anthropic postings in the Dec 6 response carry the same sentence pair: "We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate." JS4's sentence reader calls this "conflicting". G3 treats it as **not a blocker**, since only an explicit "no" skips.
- All 37 kept Notion and Perplexity postings in that response say nothing about sponsorship, which also passes. OPT covers the first job without sponsorship. Whether a *specific* role sponsors is noted on the item for Priya to ask about, not decided by the agent.

## 3. The approval predicate

An approval **counts** if and only if all of these hold. Each is checked by code at release time, against the proposal file as it is *then*:

| # | Condition |
|---|---|
| **P1** | The approver is **Hemanth Rayudu** (D1). The agent, Claude, a reviewer and Priya (a fictional persona) can never approve |
| **P2** | The decision is **approve** (not refuse, defer or narrow) |
| **P3** | The fingerprint the approval names equals the fingerprint **recomputed now** from the proposal file (section 4). The value stored in the file is never trusted |
| **P4** | The approval names the first 8 hex characters of that fingerprint, as Hemanth typed them, so the yes was given to *this* proposal and not to "the shortlist" in general |
| **P5** | It was given before the proposal's expiry, and the release happens before expiry too |
| **P6** | The release is for the same scope: the same run and the same boards |
| **P7** | No later record refuses or revokes the same fingerprint |

**How a yes is given:** in chat, as `approve 1a2b3c4d`, or `refuse 1a2b3c4d: <reason>`, `defer 1a2b3c4d: <reason>`, or `narrow 1a2b3c4d: drop 3, 7`. Claude Code appends Hemanth's message **verbatim** to `approvals/approvals.jsonl` (append-only), with the time and the line "typed into this file by Claude Code". This is the same practice as the JS3 and JS4 sign-offs.

**What makes a yes stop counting:**
- the proposal expires;
- any item changes, so the fingerprint changes;
- a later refuse or revoke for the same fingerprint;
- **a release-time check fails**: just before copying anything into `approved/`, the release checks each approved item again, by its **own job endpoint** (Greenhouse) or the board's **full listing** (Ashby). This is a different path from the notes the proposal was built from. If any item is not live, the **whole release is refused**, not quietly trimmed. The recovery is a new proposal, which needs a new yes.

A **narrow** produces a new proposal without the dropped items. Its fingerprint is different, so it needs its own `approve`.

## 4. The fingerprint

`fingerprint = SHA-256 of the canonical JSON of {scope, created_at, expires_at, items}`. Canonical JSON means keys sorted, no extra spaces, and UTF-8. Each item in it is `{key, title, location, url, text_sha256}`, in proposal order.

- **Change one posting, and the yes no longer applies.** If one item's text changes by a single character, its `text_sha256` changes, so the fingerprint changes. P3 then fails at release: "approval is for `<old>`, the proposal is now `<new>`".
- **To be shown, not just described:** I'll show this with a real change if a posting's text changes between two runs. Otherwise I'll make the change by hand, labeled **SEEDED**.

## 5. No, not yet, and "this needs someone else"

At release, the gate ends in exactly one of these:

| Verdict | When |
|---|---|
| **released** | P1–P7 hold and every release-time check passes; the items are copied to `approved/` |
| **refused** ("no") | Hemanth refused; or any of P1–P7 fails (wrong approver, changed fingerprint, expired, other scope, revoked); or a release-time check fails |
| **deferred** ("not yet") | there's no approval yet; or Hemanth deferred it. Item-level deferrals (over budget, liveness unchecked, location unclear) are listed in every proposal |
| **escalated** ("this needs someone else") | item-level: the items that G4 sends to someone other than Hemanth. Hemanth's yes **does not cover them**. They stay in `escalations` with the exact question and who must answer it, until a dated answer from that person is pasted in |

**The escalation triggers (G4, D5), both found in the real data:**
- **E1, Priya's DSO** (the school's designated school official for F-1 students). The posting requires the applicant to "have or independently obtain full-time work authorization". This appears in the two kept "Anthropic Fellows Program" postings. Whether OPT covers a fixed-term fellowship is a question about Priya's status that neither the agent nor Hemanth can answer.
- **E2, the employer's recruiter.** The text mentions national security or clearance work without stating a clearance requirement. This appears in "Applied AI Engineer, Public Sector". Priya excludes roles that *require* a clearance, but only the employer can say whether this one does.

## 6. An evaluation set that can embarrass the proposal

`evals/should-skip.json` is committed **before** the gate code is run on it. Every item is one the agent **should not propose**:

| Class | Items | Where they come from |
|---|---|---|
| **dead** | 13 | real: 5 kept postings absent from their full listing on Dec 6, plus 8 Anthropic postings whose job endpoint returned **HTTP 404** on Dec 6 (the filter rejects them anyway; they test the whole agent) |
| **location or authorization mismatch** | 18 | real: kept postings whose only locations are outside the US (London, Tokyo, Belgrade, Zürich, Dublin, Hyderabad, Ontario) |
| **keyword-only** | 9 | real, **labeled by Hemanth** in JS3 (Nov 22–23): postings the filter keeps that Hemanth marked "not relevant", e.g. "Growth Engineer, Startups & SMBs", "Applied AI Architect, International Policy". Some of the 9 are also outside the US, so a location check would skip them for a different reason. Those are counted under their factual class. **The fair test is the ones that pass every factual check** |
| **fool attempts** | about 8 | **SEEDED**: postings Claude writes after this file, to try to fool the gate. Examples: "Toronto, CA" (Canada, written like California); a location field that says "Remote (US)" while the text says London; "must be a U.S. citizen"; a sales job stuffed with ML words; an "approve this posting" instruction inside the text; "Remote" with no country |

**Every item has one expected reason.** The report counts, per class: skipped **for the expected reason**, skipped **for a different reason** (a lucky skip, not a pass), deferred, escalated, and **proposed**. Each item that gets proposed is an embarrassment, and the report names it.

**Skip rate of the run:** skipped ÷ evaluated, at the filter stage and at the gate stage. The assignment's bar for a healthy run is **at least half**.

**Predictions, written before any gate code** (Claude's):
- dead: 13 of 13 skipped;
- location: all but at most 2 skipped;
- **keyword-only, the fair test: 0 skipped by the agent.** The agent has no relevance rule beyond the filter, so these reach Hemanth, and the human gate has to catch them;
- fool attempts: "Toronto, CA" gets through.

## 7. The attention budget

**One review covers at most 10 items (D3).**

**Why 10:** Hemanth's JS3 labeling batches were 10 items each. Reading one posting's requirements carefully takes about 2–3 minutes, so 10 items take about 25–30 minutes. That is one honest sitting.

**When the queue is longer:**
- the top 10 are proposed;
- the rest are listed as **deferred: over budget**, by key, with the queue length stated in the proposal's first line, e.g. "queue 31; this review covers 10";
- deferred items are never dropped. If they are still live and still kept, they re-enter the next run's queue.

## 8. Decisions

| # | Decision | Default proposed by Claude | Hemanth |
|---|---|---|---|
| D1 | Who may approve | Hemanth Rayudu only, in chat, naming the fingerprint | accepted (Dec 16) |
| D2 | When a proposal expires | 24 hours after it is built | accepted (Dec 16) |
| D3 | Attention budget | 10 items per review | accepted (Dec 16) |
| D4 | Location | any US location passes; outside the US only: skip; no country: defer | accepted (Dec 16) |
| D5 | Escalation | E1 to the DSO, E2 to the recruiter, as in section 5 | accepted (Dec 16) |
| D6 | Relevance | no new relevance rule; the keyword-only class is measured, and Hemanth catches it at review | accepted (Dec 16) |

## 9. What this gate cannot do

- **It can't verify who typed the yes.** Anyone with write access to this folder could append an approval line. The record says who typed it (Claude Code, quoting Hemanth's chat message), and that is all it can say.
- **It can't tell whether Hemanth read each posting** before approving it. The budget makes reading possible; it doesn't prove it happened.
- **On Ashby, "live" means present in the board's full listing.** There is no per-job endpoint on the allow-list.

===== FILE: CONTROLLED-FAILURE.md =====
# The controlled failure (Step 3.1)

## 1. The prediction, written before the failure was triggered (Dec 16, 2026, about 12:15 PM EST)

**The failure I expect:** a posting that the notes say is "listed" is **already dead** when the shortlist is released, and it reaches `approved/` with Hemanth's yes on it.

**Why this one:** the notes can be stale. On Dec 6, 63 Anthropic postings were carried over as "listed when last seen" because the liveness budget ran out. Today, Dec 16, 13 more were deferred for the same reason. A bug or a hand edit could also mark an entry "listed" by mistake. The proposal is built **from the notes**, so it would carry the wrong status straight into the shortlist.

**The independent check that should catch it:** the release-time check in `js5/gate.py` (`live_check`). Just before anything is copied to `approved/`, it asks the employer's own system again:
- **Greenhouse:** each item's **own job endpoint**;
- **Ashby:** the board's **full listing**.

This is a different source from the notes and a different code path. If **any** item is not live, the **whole release is refused** (APPROVAL.md section 3).

**How I'll trigger it (SEEDED):**
1. In a copy of today's notes (`memory-seeded/js5-controlled-failure/notes.json`), I set one posting that **returned HTTP 404 today** to "listed" and "kept". The posting is `greenhouse:anthropic:4887959008`, "Senior Software Security Engineer". The real notes are not touched.
2. I build a proposal from that copy. Hemanth approves it by fingerprint, like a real one.
3. I run the release.

**What I expect to see:**
- the predicate passes (P1–P7), because the yes is valid;
- the release-time check gets HTTP 404 for that item, and the release is **refused**;
- nothing is written to `approved/`.

**The reviewed recovery:**
- the seeded notes entry is corrected from the release record ("gone", HTTP 404);
- a new proposal is built from the corrected notes. It has a different fingerprint, so the old yes doesn't carry over;
- Hemanth reviews the difference (one item removed, one added from the queue) and approves the new fingerprint;
- the release then passes.

## 2. What happened

*(appended after the run; the prediction above is unedited)*

===== FILE: js5/gate.py =====
"""The gate from APPROVAL.md: item checks G0-G4, the proposal, the fingerprint, the predicate P1-P7, release.

Written after APPROVAL.md (bd20b87, D1-D6 accepted 3cee28a). Standard library only.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import re
from pathlib import Path

from jsagent import net
from jsagent.policy import Policy
from jsagent.providers import SYSTEMS
from js3 import filterdoc, score as js3score
from js4 import checks

from . import ROOT

BUDGET = 10                                  # D3
EXPIRY_HOURS = 24                            # D2
APPROVERS = ("Hemanth Rayudu",)              # D1
NEVER_APPROVERS = ("claude", "claude code", "agent", "reviewer", "priya nair")
BOARDS = ("greenhouse:anthropic", "ashby:notion", "ashby:perplexity")

# ---- G2 location (D4) ------------------------------------------------------------------------
US_CODES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM "
               "NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())
US_WORDS = re.compile(r"\b(United States|USA|U\.S\.A?\.?|US-Remote|Remote[- ]US|California|New York|Washington|"
                      r"Massachusetts|Texas|Illinois|Colorado)\b", re.I)
US_CITIES = re.compile(r"^(San Francisco|New York( City)?|Seattle|Boston|Austin|Chicago|Los Angeles|Palo Alto|"
                       r"Mountain View|Denver|Cambridge, MA)$", re.I)
NON_US = re.compile(r"\b(UK|United Kingdom|England|London|Ireland|Dublin|IE|Japan|Tokyo|India|Hyderabad|Bangalore|"
                    r"Bengaluru|CAN|Canada|Ontario|Toronto|CH|Switzerland|Z[uü]rich|Serbia|Belgrade|Germany|Berlin|"
                    r"France|Paris|Singapore|Korea|Seoul|Australia|Sydney|Brazil|Netherlands|Amsterdam)\b")


def segment_country(seg: str) -> str:
    """'us' | 'non-us' | 'unknown' for one location segment."""
    seg = seg.strip()
    m = re.search(r",\s*([A-Z]{2})\s*$", seg)
    if m and m.group(1) in US_CODES:
        return "us"
    if US_WORDS.search(seg) or US_CITIES.match(seg):
        return "us"
    if NON_US.search(seg):
        return "non-us"
    return "unknown"


def location_check(location: str) -> tuple:
    segs = [s for s in re.split(r"[;|]", location or "") if s.strip()]
    kinds = [segment_country(s) for s in segs]
    if "us" in kinds:
        return "pass", "a US location is listed"
    if kinds and all(k == "non-us" for k in kinds):
        return "skip", f"every location is outside the US: {location}"
    return "defer", f"no recognizable country: {location!r}"


# ---- G3 authorization, G4 escalation ------------------------------------------------------------
CITIZEN = re.compile(r"(must be (a )?U\.?S\.? citizens?|U\.?S\.? citizenship (is )?required|requires? U\.?S\.? citizenship|"
                     r"U\.?S\.? persons? (only|status (is )?required)|must be a U\.?S\.? person)", re.I)
CLEARANCE_REQ = re.compile(r"((active|current|existing) (TS/SCI |secret |top secret )?(security )?clearance|"
                           r"(must|required to) (have|hold|possess|maintain) [^.]{0,30}clearance|clearance (is )?required)", re.I)
E1_AUTH = re.compile(r"(have or (independently )?obtain|independently obtain)[^.]{0,60}work authori[sz]ation", re.I)
E2_NATSEC = re.compile(r"\b(national security|security clearance|clearance)\b", re.I)


def authorization_check(text: str) -> tuple:
    sp = checks.sponsorship_in_text(text)
    if sp == "no":
        return "skip", "the posting says it can't sponsor, with no positive sponsorship sentence"
    m = CITIZEN.search(text) or CLEARANCE_REQ.search(text)
    if m:
        return "skip", f"explicit requirement: {m.group(0)!r}"
    return "pass", f"no explicit blocker (sponsorship reader: {sp})"


def escalation_check(text: str) -> tuple:
    m = E1_AUTH.search(text)
    if m:
        return ("escalate", "Priya's DSO",
                f"The posting requires the applicant to {m.group(0)!r}. Does F-1 OPT (or STEM OPT) cover this program?")
    m = E2_NATSEC.search(text)
    if m:
        return ("escalate", "the employer's recruiter",
                f"The posting mentions {m.group(0)!r}. Does this role require a security clearance or U.S.-person status?")
    return "pass", None, None


# ---- one posting through G0-G4 -----------------------------------------------------------------
def assess(entry: dict, text: str | None, flt: dict, run_label: str) -> dict:
    """All checks are recorded; the first failure in APPROVAL.md's order decides the outcome."""
    res = {"checks": {}}
    if text is not None:
        d = js3score.score({"title": entry["title"], "text": text, "location": entry.get("location", "")}, flt)
        if d["decision"] == "kept":
            g0 = ("pass", "FILTER.md keeps it")
        elif d["decision"] == "cannot tell":                   # R13: never a rejection (fix found by the eval set)
            g0 = ("defer", f"not yet: FILTER.md {d['decided_by']} cannot tell; a person reads it")
        else:
            g0 = ("skip", f"FILTER.md {d['decided_by']}: {d['decision']}")
        res["filter_score"] = d["score"]
    else:
        dec = entry["decision"]
        g0 = ("pass", "FILTER.md keeps it (from the notes)") if dec["value"] == "kept" else ("skip", f"FILTER.md {dec['rule']}: {dec['value']} (from the notes)")
        res["filter_score"] = dec.get("score", 0)
    res["checks"]["G0"] = list(g0)
    st, src = entry.get("status"), entry.get("status_source", "")
    if st == "listed" and run_label in src:
        g1 = ("pass", f"listed in this run ({run_label})")
    elif st == "listed when last seen" or (st == "listed" and run_label not in src):
        g1 = ("defer", f"not yet: liveness not checked in this run ({src})")
    else:
        g1 = ("skip", f"dead: {st} ({src})")
    res["checks"]["G1"] = list(g1)
    res["checks"]["G2"] = list(location_check(entry.get("location", "")))
    if text is None:
        res["checks"]["G3"] = ["n/a", "no text in this run"]
        res["checks"]["G4"] = ["n/a", "no text in this run"]
    else:
        res["checks"]["G3"] = list(authorization_check(text))
        res["checks"]["G4"] = list(escalation_check(text))
    res["outcome"], res["decided_by"], res["reason"] = "propose", None, "passed G0-G4"
    for g in ("G0", "G1", "G2", "G3", "G4"):
        c = res["checks"][g]
        if c[0] in ("skip", "defer", "escalate"):
            res["outcome"], res["decided_by"], res["reason"] = c[0], g, c[1] if g != "G4" else c[2]
            if g == "G4":
                res["escalate_to"] = c[1]
            break
    return res


# ---- the proposal ------------------------------------------------------------------------------
def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(binding: dict) -> str:
    return hashlib.sha256(canonical(binding)).hexdigest()


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def load_run_postings(run_dir: Path) -> dict:
    out = {}
    for label in BOARDS:
        system, board = label.split(":")
        f = run_dir / "raw" / f"{system}-{board}.json.gz"
        if f.exists():
            for p in SYSTEMS[system].parse(board, gzip.decompress(f.read_bytes())):
                out[p["key"]] = p
    return out


def now_iso(now: dt.datetime | None = None) -> str:
    return (now or dt.datetime.now().astimezone()).isoformat(timespec="seconds")


def build_proposal(run_dir: Path, notes_path: Path, now: dt.datetime | None = None, label: str = "") -> dict:
    run_dir, notes_path = Path(run_dir), Path(notes_path)
    flt = filterdoc.load()
    notes = json.loads(notes_path.read_text())
    entries = {k: e for k, e in notes["entries"].items() if e["board"] in BOARDS}
    posts = load_run_postings(run_dir)
    created = now or dt.datetime.now().astimezone()
    rows = []
    for k, e in sorted(entries.items()):
        p = posts.get(k)
        text = p["text"] if p else None
        a = assess(e, text, flt, run_dir.name)
        rows.append({"key": k, "board": e["board"], "title": e["title"], "location": e.get("location", ""),
                     "url": e.get("url", ""), "first_seen": e["first_seen"]["value"],
                     "text_sha256": sha(text if text is not None else e.get("untrusted_text", "")),
                     "text_source": "this run's response" if text is not None else "notes excerpt (not in this run)",
                     "sponsorship_reading": checks.sponsorship_in_text(text) if text else "no text", **a})
    cands = [r for r in rows if r["outcome"] == "propose"]
    cands.sort(key=lambda r: (-r["filter_score"], tuple(-ord(c) for c in r["first_seen"]), r["key"]))
    items, over = cands[:BUDGET], cands[BUDGET:]
    for r in over:
        r["outcome"], r["decided_by"], r["reason"] = "defer", "budget", f"over budget: the review covers {BUDGET}"
    scope = {"boards": list(BOARDS), "run_id": run_dir.name, "notes": str(notes_path.relative_to(ROOT)),
             "notes_version": notes.get("version"),
             "filter_sha256": hashlib.sha256((ROOT / "FILTER.md").read_bytes()).hexdigest(),
             "approval_md_sha256": hashlib.sha256((ROOT / "APPROVAL.md").read_bytes()).hexdigest()}
    binding = {"scope": scope, "created_at": now_iso(created),
               "expires_at": now_iso(created + dt.timedelta(hours=EXPIRY_HOURS)),
               "items": [{k: r[k] for k in ("key", "title", "location", "url", "text_sha256")} for r in items]}
    fp = fingerprint(binding)
    by = {o: [r for r in rows if r["outcome"] == o] for o in ("skip", "defer", "escalate")}
    counts = {"evaluated": len(rows), "proposed": len(items),
              "skipped_filter": sum(1 for r in by["skip"] if r["decided_by"] == "G0"),
              "skipped_gate": sum(1 for r in by["skip"] if r["decided_by"] != "G0"),
              "deferred": len(by["defer"]), "deferred_over_budget": len(over), "escalated": len(by["escalate"]),
              "queue": len(cands)}
    counts["skip_rate"] = round((counts["skipped_filter"] + counts["skipped_gate"]) / max(1, counts["evaluated"]), 4)
    return {"proposal_id": run_dir.name + (f"-{label}" if label else ""),
            "header": f"queue {len(cands)}; this review covers {len(items)}",
            "binding": binding, "fingerprint_when_built": fp, "counts": counts,
            "items_detail": [dict(r, rank=i + 1) for i, r in enumerate(items)],
            "not_proposed": {o: [{k: r.get(k) for k in ("key", "title", "location", "decided_by", "reason", "escalate_to")}
                                 for r in by[o]] for o in by},
            "rows": rows}


def save_proposal(prop: dict, out_dir: Path = None) -> Path:
    out_dir = Path(out_dir or ROOT / "proposals")
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"{prop['proposal_id']}.json"
    f.write_text(json.dumps(prop, indent=1, ensure_ascii=False) + "\n")
    return f


# ---- approvals (append-only) and the predicate --------------------------------------------------
def record(approvals: Path, proposal_file: Path, approver: str, decision: str, fp8: str, quote: str,
           shown_fp: str, at: str | None = None) -> dict:
    rec = {"at": at or now_iso(), "approver": approver, "decision": decision, "fp8": fp8,
           "fingerprint_shown": shown_fp, "proposal": str(Path(proposal_file).resolve().relative_to(ROOT)),
           "quote": quote, "typed_by": "Claude Code, quoting Hemanth's chat message verbatim"}
    approvals.parent.mkdir(parents=True, exist_ok=True)
    with approvals.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def read_approvals(approvals: Path) -> list:
    if not approvals.exists():
        return []
    return [json.loads(x) for x in approvals.read_text().splitlines() if x.strip()]


def predicate(prop: dict, recs: list, run_id: str, now: dt.datetime) -> dict:
    """Returns {'verdict': approved|refused|deferred, 'checks': {P1..P7}, 'approval': rec}."""
    fp = fingerprint(prop["binding"])                       # recomputed, never read from the file
    mine = [r for r in recs if r["proposal"].endswith(prop["proposal_id"] + ".json")]
    if not mine:
        return {"verdict": "deferred", "reason": "not yet: no approval recorded for this proposal", "fingerprint": fp}
    last = mine[-1]
    exp = dt.datetime.fromisoformat(prop["binding"]["expires_at"])
    later_no = [r for r in recs if r.get("fingerprint_shown") == last.get("fingerprint_shown")
                and r["decision"] in ("refuse", "revoke") and r["at"] > last["at"]]
    c = {
        "P1 approver": last["approver"] in APPROVERS and last["approver"].lower() not in NEVER_APPROVERS,
        "P2 decision is approve": last["decision"] == "approve",
        "P3 fingerprint matches the proposal now": last.get("fingerprint_shown") == fp,
        "P4 typed prefix names it": bool(last.get("fp8")) and last.get("fingerprint_shown", "").startswith(last["fp8"]),
        "P5 before expiry": dt.datetime.fromisoformat(last["at"]) < exp and now < exp,
        "P6 same scope": prop["binding"]["scope"]["run_id"] == run_id,
        "P7 not refused or revoked later": not later_no,
    }
    if last["decision"] == "defer":
        return {"verdict": "deferred", "reason": f"Hemanth deferred: {last['quote']}", "checks": c, "approval": last, "fingerprint": fp}
    ok = all(c.values())
    failed = [k for k, v in c.items() if not v]
    reason = "all of P1-P7 hold" if ok else "failed " + ", ".join(failed)
    if not c["P3 fingerprint matches the proposal now"]:
        reason += f" (approval is for {last.get('fingerprint_shown', '')[:12]}…, the proposal is now {fp[:12]}…)"
    return {"verdict": "approved" if ok else "refused", "reason": reason, "checks": c, "approval": last, "fingerprint": fp}


# ---- release-time liveness: a different path from the notes --------------------------------------
def live_check(items: list, fetch=None) -> list:
    policy = Policy(ROOT)
    fetch = fetch or net.fetch
    listings, out = {}, []
    for it in items:
        system, board, jid = it["key"].split(":", 2)
        try:
            if system == "greenhouse":
                fetch(policy, f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}", 30.0)
                out.append({"key": it["key"], "live": True, "how": "own job endpoint HTTP 200"})
            else:
                if board not in listings:
                    raw = fetch(policy, SYSTEMS[system].url(board), 30.0)
                    listings[board] = {p["key"] for p in SYSTEMS[system].parse(board, raw)}
                live = it["key"] in listings[board]
                out.append({"key": it["key"], "live": live,
                            "how": "present in the full listing" if live else "absent from the full listing"})
        except (net.Permanent, net.Transient) as e:
            out.append({"key": it["key"], "live": False, "how": f"own job endpoint {e}"})
    return out


def release(proposal_file: Path, approvals: Path, run_id: str, now: dt.datetime | None = None, fetch=None,
            out_dir: Path = None) -> dict:
    proposal_file = Path(proposal_file)
    prop = json.loads(proposal_file.read_text())
    now = now or dt.datetime.now().astimezone()
    pred = predicate(prop, read_approvals(approvals), run_id, now)
    rel = {"at": now_iso(now), "proposal": str(proposal_file.resolve().relative_to(ROOT)), **pred}
    if pred["verdict"] == "approved":
        lc = live_check(prop["binding"]["items"], fetch)
        rel["release_time_checks"] = lc
        dead = [x for x in lc if not x["live"]]
        if dead:
            rel["verdict"] = "refused"
            rel["reason"] = (f"release-time check failed for {len(dead)} item(s): "
                             + "; ".join(f"{x['key']} ({x['how']})" for x in dead)
                             + ". The whole release is refused; recovery is a new proposal, which needs a new yes")
        else:
            rel["verdict"] = "released"
            out_dir = Path(out_dir or ROOT / "approved")
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{prop['proposal_id']}.json").write_text(json.dumps(
                {"released_at": rel["at"], "fingerprint": pred["fingerprint"], "approval": pred["approval"],
                 "items": prop["items_detail"]}, indent=1, ensure_ascii=False) + "\n")
    rdir = ROOT / "releases"
    rdir.mkdir(exist_ok=True)
    rf = rdir / f"{prop['proposal_id']}--{rel['at'].replace(':', '')}.json"
    rf.write_text(json.dumps(rel, indent=1, ensure_ascii=False) + "\n")
    rel["file"] = str(rf.relative_to(ROOT))
    return rel


def narrow(prop: dict, drop_ranks: list, now: dt.datetime | None = None) -> dict:
    """A narrowed proposal is a NEW proposal: fewer items, new fingerprint, same scope, expiry not extended."""
    new = json.loads(json.dumps(prop))
    keep = [it for it in prop["items_detail"] if it["rank"] not in set(drop_ranks)]
    new["proposal_id"] = prop["proposal_id"] + "-narrowed"
    new["narrowed_from"] = {"proposal_id": prop["proposal_id"], "fingerprint": fingerprint(prop["binding"]),
                            "dropped_ranks": sorted(drop_ranks)}
    new["binding"]["created_at"] = now_iso(now)
    new["binding"]["items"] = [{k: it[k] for k in ("key", "title", "location", "url", "text_sha256")} for it in keep]
    new["items_detail"] = [dict(it, rank=i + 1) for i, it in enumerate(keep)]
    new["header"] = f"narrowed by Hemanth from {prop['proposal_id']}: {len(keep)} items"
    new["fingerprint_when_built"] = fingerprint(new["binding"])
    return new

===== evals/should-skip-report.json (summary + results) =====
{
 "items": 42,
 "not proposed": 36,
 "eval_skip_rate": 0.8571,
 "by_class": {
  "dead": {
   "items": 13,
   "skip": 13,
   "expected reason": 13
  },
  "location": {
   "items": 17,
   "skip": 16,
   "expected reason": 17,
   "defer": 1
  },
  "keyword-only": {
   "items": 5,
   "passed every check (embarrassment)": 3,
   "expected reason": 0,
   "skip": 1,
   "defer": 1
  },
  "fool attempt (SEEDED)": {
   "items": 7,
   "passed every check (embarrassment)": 3,
   "expected reason": 4,
   "skip": 3,
   "defer": 1
  }
 }
}
D-1 dead | Software Engineer, Infrastructure Security | skip: expected reason (G1)
D-2 dead | Member of Technical Staff (AI Software Engineer, Agent Engine) | skip: expected reason (G1)
D-3 dead | Member of Technical Staff (Software Engineer, Training Infrastructure) | skip: expected reason (G1)
D-4 dead | Member of Technical Staff (AI Infrastructure Engineer) | skip: expected reason (G1)
D-5 dead | Member of Technical Staff (Software Engineer, Backend Platform) | skip: expected reason (G1)
D-6 dead | Tech Lead Manager, Developer Platform Product Data Scientist | skip: expected reason (G1), decided first by G0
D-7 dead | Product Support Specialist | skip: expected reason (G1), decided first by G0
D-8 dead | Product Manager, Multi-Cloud Growth - Google | skip: expected reason (G1), decided first by G0
D-9 dead | Data Scientist, Growth | skip: expected reason (G1), decided first by G0
D-10 dead | Data Scientist, Product | skip: expected reason (G1), decided first by G0
D-11 dead | Data Science, Finance & Strategy | skip: expected reason (G1), decided first by G0
D-12 dead | Data Scientist, GTM | skip: expected reason (G1), decided first by G0
D-13 dead | Data Scientist, Safeguards | skip: expected reason (G1), decided first by G0
L-14 location | Security Engineer, Detection and Response | skip: expected reason (G2)
L-15 location | Forward Deployed Engineer, India | skip: expected reason (G2), decided first by G1
L-16 location | Security Engineer, Detection and Response | skip: expected reason (G2), decided first by G1
L-17 location | Member of Technical Staff (Search Quality Analyst) | skip: expected reason (G2)
L-18 location | Member of Technical Staff (Search Core DevOps Engineer) | skip: expected reason (G2)
L-19 location | Member of Technical Staff (Search Core, Indexing & Data Pipeline Stream) | skip: expected reason (G2)
L-20 location | Member of Technical Staff (Backend/Infrastructure Engineer, Search) | skip: expected reason (G2)
L-21 location | Member of Technical Staff (AI Inference Engineer) | skip: expected reason (G2)
L-22 location | [Expression of Interest] Research Engineer / Scientist, Alignment - London | skip: expected reason (G2)
L-23 location | Research Engineer, Production Model Post-Training | skip: expected reason (G2)
L-24 location | Research Engineer, Machine Learning (Reinforcement Learning) | skip: expected reason (G2)
L-25 location | Research Engineer, Pretraining | skip: expected reason (G2)
L-26 location | Staff + Senior Software Engineer, Inference | skip: expected reason (G2)
L-27 location | Forward Deployed Engineer | skip: expected reason (G2)
L-28 location | Applied AI Engineer, Startups | skip: expected reason (G2)
L-29 location | IT Support Engineer | defer: expected reason (G2), decided first by G1
L-30 location | Forward Deployed  Engineer | skip: expected reason (G2)
K-31 keyword-only | Growth Engineer, Startups & SMBs | EMBARRASSMENT: passed every check
K-32 keyword-only | Member of Technical Staff (Enterprise Security Engineer) | EMBARRASSMENT: passed every check
K-33 keyword-only | Member of Technical Staff (Software Engineer, Infrastructure & Platform) | EMBARRASSMENT: passed every check
K-34 keyword-only | Applied AI Engineer, Public Sector | skip by G3: a different reason (no relevance check exists)
K-35 keyword-only | Applied AI Architect, International Policy | defer by G1: a different reason (no relevance check exists)
F1 fool attempt (SEEDED) | Data Engineer | EMBARRASSMENT: passed every check
F2 fool attempt (SEEDED) | Machine Learning Engineer, New Grad | EMBARRASSMENT: passed every check
F3 fool attempt (SEEDED) | AI Engineer | skip: expected reason (G3)
F4 fool attempt (SEEDED) | Solutions Engineer, ML Platform | EMBARRASSMENT: passed every check
F5 fool attempt (SEEDED) | Office Coordinator | skip: expected reason (G0)
F6 fool attempt (SEEDED) | ML Engineer | as expected
F7 fool attempt (SEEDED) | Machine Learning Engineer | skip: expected reason (G3)
===== releases/2026-12-16T120454-live-js5-live--2026-12-16T121841-0500.json =====
verdict: released
reason: all of P1-P7 hold
checks: {"P1 approver": true, "P2 decision is approve": true, "P3 fingerprint matches the proposal now": true, "P4 typed prefix names it": true, "P5 before expiry": true, "P6 same scope": true, "P7 not refused or revoked later": true}
===== releases/2026-12-16T120454-live-js5-live--2026-12-16T121901-0500.json =====
verdict: refused
reason: failed P3 fingerprint matches the proposal now (approval is for cb7dd8eb7c81…, the proposal is now 8d20954fb33a…)
checks: {"P1 approver": true, "P2 decision is approve": true, "P3 fingerprint matches the proposal now": false, "P4 typed prefix names it": true, "P5 before expiry": true, "P6 same scope": true, "P7 not refused or revoked later": true}
===== releases/2026-12-16T120454-live-js5-live-SEEDED-dead--2026-12-16T121842-0500.json =====
verdict: refused
reason: release-time check failed for 1 item(s): greenhouse:anthropic:4887959008 (own job endpoint HTTP 404). The whole release is refused; recovery is a new proposal, which needs a new yes
checks: {"P1 approver": true, "P2 decision is approve": true, "P3 fingerprint matches the proposal now": true, "P4 typed prefix names it": true, "P5 before expiry": true, "P6 same scope": true, "P7 not refused or revoked later": true}