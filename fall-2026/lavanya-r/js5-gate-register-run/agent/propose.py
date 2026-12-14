"""JS5: turn one day run's shortlist into an approval proposal.

The shortlist is JS4's: postings worker A kept AND worker B said yes to in
that run, in A's score order (agent/claims.py shortlist()). Nothing is
fetched and Claude is not called here; every field comes from the run's
saved raw responses, the notes file and the saved liveness checks.

    python3 -B -m agent.propose --run runs/<stamp>-live \
        --boards-config config/boards.json --out out/proposal/<date>.json

Each item has the fields agent/approval.py fingerprints:
    company             the board name
    title, url          the posting's own (Greenhouse absolute_url,
                        Lever hostedUrl, Ashby jobUrl; via agent/corpus.py)
    location            every location the posting names, "; "-joined
    employment_type     Ashby employmentType, Lever categories.commitment,
                        a Greenhouse metadata field named like "employment
                        type"; else None
    status              "closed" if a saved direct GET said gone; "open" if
                        the posting is in the run's raw listing and any saved
                        direct GET said live; else "unknown"
    authorization_text  the posting's sentences that contain a phrase from
                        any of config/approval.json's refuse, yes, escalate
                        or defer phrase lists, joined; "" if none
    description         the plain text the filter reads (corpus "text")
    reason              worker A's score and matched words, plus worker B's
                        verdict and reason
    workplace_type      Ashby / Lever structured workplaceType (Remote,
                        Hybrid, OnSite) or None; used by the gate's location
                        rule, NOT fingerprinted (review finding 2)
"""

import argparse
import gzip
import json
import pathlib
import re
import sys

from agent import approval, corpus
from agent.claims import shortlist as js4_shortlist

ROOT = pathlib.Path(__file__).resolve().parent.parent
PERSONA = "Priya Nair (fictional)"
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


# ------------------------------------------------------------------ fields
def employment_type(ats, raw_job):
    if not raw_job:
        return None
    if ats == "ashby":
        return raw_job.get("employmentType")
    if ats == "lever":
        return (raw_job.get("categories") or {}).get("commitment")
    if ats == "greenhouse":
        for m in raw_job.get("metadata") or []:
            if "employment" in str(m.get("name", "")).lower():
                v = m.get("value")
                return ", ".join(v) if isinstance(v, list) else v
    return None


INITIALISM_END = re.compile(r"(?:^|\s)(?:[A-Za-z]\.){2,}$")   # "U.S." is not a sentence end


def sentences(text):
    out = []
    for line in (text or "").splitlines():
        pieces = [s.strip() for s in SENTENCE_END.split(line) if s.strip()]
        merged = []
        for s in pieces:
            if merged and INITIALISM_END.search(merged[-1]):
                merged[-1] = f"{merged[-1]} {s}"
            else:
                merged.append(s)
        out.extend(merged)
    return out


def authorization_text(text, config):
    phrases = [ph for k in ("refuse_phrases", "yes_phrases", "escalate_phrases",
                            "defer_phrases") for ph in config.get(k, [])]
    hits = [s for s in sentences(text) if approval._phrase_hit(s, phrases)]
    return " ".join(dict.fromkeys(hits))


def status(key, listing_keys, liveness):
    direct = (liveness.get(key) or {}).get("direct")
    if direct == "gone":
        return "closed"
    if key in listing_keys and direct in (None, "live"):
        return "open"
    return "unknown"


def reason(notes, key, run):
    v = notes["notes"].get(key, {})
    a = [n for n in v.get("A", []) if n["run"] == run]
    b = [n for n in v.get("B", []) if n["run"] == run]
    parts = []
    if a:
        parts.append(f"worker A {a[0]['verdict']} ({a[0]['reason']}; "
                     f"matched: {a[0]['quote']})")
    if b:
        parts.append(f"worker B {b[0]['verdict']}: {b[0]['reason']}")
    return " | ".join(parts)


# ------------------------------------------------------------------ inputs
def raw_jobs(run_dir):
    """key -> the posting's raw JSON object, from the run's 200 bodies."""
    out = {}
    for f in sorted(pathlib.Path(run_dir, "raw").glob("*.body.gz")):
        m = corpus.RAW_NAME.match(f.name)
        if not m:
            continue
        ats, board = m.groups()
        data = json.loads(gzip.decompress(f.read_bytes()))
        for j in (data if ats == "lever" else data["jobs"]):
            out[f"{ats}/{board}/{j['id']}"] = j
    return out


def load_liveness(path):
    p = pathlib.Path(path)
    if not p.exists():
        return {}
    return {r["key"]: r for r in json.loads(p.read_text())}


def run_date(run_dir):
    gate = pathlib.Path(run_dir, "gate.json")
    if gate.exists():
        obs = json.loads(gate.read_text()).get("observed_at")
        if obs:
            return obs[:10]
    m = re.search(r"(\d{4}-\d{2}-\d{2})T", pathlib.Path(run_dir).name)
    if not m:
        raise SystemExit(f"cannot tell the run date of {run_dir}")
    return m.group(1)


def boards_scope(boards_config):
    cfg = json.loads(pathlib.Path(boards_config).read_text())
    return [f"{b['ats']}/{b['board']}" for b in cfg["boards"]]


# ------------------------------------------------------------------ build
def build_items(keys, posts, raws, notes, run, liveness, config):
    listing = set(posts)
    items = []
    for k in keys:
        p = posts[k]
        items.append({
            "company": p["board"],
            "title": p["title"],
            "url": p["url"],
            "location": "; ".join(p["locations"]),
            "employment_type": employment_type(p["ats"], raws.get(k)),
            "status": status(k, listing, liveness),
            "authorization_text": authorization_text(p["text"], config),
            "description": p["text"],
            "reason": reason(notes, k, run),
            "workplace_type": (raws.get(k) or {}).get("workplaceType")
                              if p["ats"] in ("ashby", "lever") else None,
            "key": k,
        })
    return items


def make(run_dir, boards_config, notes, liveness, config, created_at):
    run_dir = pathlib.Path(run_dir)
    run = f"runs/{run_dir.name}"
    posts = {p["key"]: p for p in corpus.load(run_dir)}
    keys = js4_shortlist(notes, run)
    missing = [k for k in keys if k not in posts]
    if missing:
        raise SystemExit(f"shortlisted keys not in {run}'s raw listing: {missing}")
    items = build_items(keys, posts, raw_jobs(run_dir), notes, run,
                        liveness, config)
    scope = {"boards": boards_scope(boards_config),
             "search_date": run_date(run_dir), "persona": PERSONA}
    return approval.build_proposal(items, scope, created_at,
                                   expires_hours=config["expiry_hours"],
                                   max_items=config["max_items"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--boards-config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--notes", default=str(ROOT / "memory/notes.json"))
    ap.add_argument("--liveness", default=str(ROOT / "out/liveness/_index.json"))
    ap.add_argument("--created-at", default=None,
                    help="ISO time; default now (UTC)")
    a = ap.parse_args(argv)
    config = approval.load_config()
    notes = json.loads(pathlib.Path(a.notes).read_text())
    created = a.created_at or approval.fmt_time(approval._now())
    p = make(a.run, a.boards_config, notes, load_liveness(a.liveness),
             config, created)
    approval._dump(p, a.out)
    print(f"proposal: {len(p['shortlist'])} shortlisted, {len(p['queue'])} "
          f"queued; search_date {p['scope']['search_date']}; fingerprint "
          f"{p['fingerprint']}; written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
