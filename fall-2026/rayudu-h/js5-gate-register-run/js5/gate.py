"""The gate from APPROVAL.md: item checks G0-G4, the proposal, the fingerprint, the predicate P1-P7, release.

Written after APPROVAL.md (bd20b87, D1-D6 accepted 384d45f). Standard library only.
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

BUDGET = 15                                  # D3: 10 until Dec 16 12:5x PM; Hemanth: "D3 15 per review"
EXPIRY_HOURS = 24                            # D2
APPROVERS = ("Hemanth Rayudu",)              # D1
NEVER_APPROVERS = ("claude", "claude code", "agent", "reviewer", "priya nair")
BOARDS = ("greenhouse:anthropic", "ashby:notion", "ashby:perplexity")
APPLIED_AI = re.compile(r"applied\s*ai", re.I)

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


CA_PROVINCES = set("ON BC QC AB MB SK NS NB NL PE YT NT NU".split())
CANADIAN_CITIES = re.compile(r"^(Toronto|Vancouver|Montr[eé]al|Ottawa|Calgary|Edmonton|Winnipeg|Waterloo|Kitchener|"
                             r"Mississauga|Quebec City|Qu[eé]bec|Halifax|Burnaby|Markham)\b", re.I)


def segment_country(seg: str) -> str:
    """'us' | 'non-us' | 'unknown' for one location segment."""
    seg = seg.strip()
    m = re.search(r",\s*([A-Z]{2})\s*$", seg)
    if m and m.group(1) == "CA" and CANADIAN_CITIES.match(seg):      # H4 (Hemanth): "Toronto, CA" is Canada
        return "non-us"
    if m and m.group(1) in CA_PROVINCES:
        return "non-us"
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
                     r"U\.?S\.? persons? (only|status (is )?required)|must be a U\.?S\.? person|"
                     r"(authori[sz]ed|eligible) to work in the (U\.?S\.?|United States) without (visa )?sponsorship|"
                     r"(ITAR|export control)[^.]{0,60}(U\.?S\.? persons?|citizens?))", re.I)   # review F7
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
    if st == "listed" and run_label in src and text is None:      # review F8: G3/G4 can't run without text
        g1 = ("defer", f"not yet: listed per {src!r}, but its text isn't in this run's response, so G3/G4 can't run")
    elif st == "listed" and run_label in src:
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
    run_dir = Path(run_dir) if Path(run_dir).is_absolute() else ROOT / run_dir
    notes_path = Path(notes_path) if Path(notes_path).is_absolute() else ROOT / notes_path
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
    cands.sort(key=lambda r: (0 if APPLIED_AI.search(r["title"]) else 1,   # H5 (Hemanth): Applied AI first
                              -r["filter_score"], tuple(-ord(c) for c in r["first_seen"]), r["key"]))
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
    mine.sort(key=lambda r: dt.datetime.fromisoformat(r["at"]))   # review F3: by time, not file order
    last = mine[-1]
    exp = dt.datetime.fromisoformat(prop["binding"]["expires_at"])
    later_no = [r for r in recs if r.get("fingerprint_shown") == last.get("fingerprint_shown")
                and r["decision"] in ("refuse", "revoke")
                and dt.datetime.fromisoformat(r["at"]) > dt.datetime.fromisoformat(last["at"])]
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
                out.append({"key": it["key"], "live": True, "how": "own job endpoint answered without an HTTP error"})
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
