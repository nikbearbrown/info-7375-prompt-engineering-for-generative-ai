"""JS5: ask the gate whether the proposal may be released (APPROVAL.md sections 3-4). Every answer is appended to
out/<run>/gate_log.jsonl; on "release" it writes out/<run>/approved_shortlist_<fingerprint[:8]>.md.

    /usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-10                            # network: one lookup per reviewed posting
    /usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-10 --proposal <file> --out-dir out/seeded/...   # another proposal (SEEDED)
    /usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-10 --closed <key>=<closed key> --out-dir out/seeded/stale
        # SEEDED trigger: the lookup for <key> is a real request to the URL of <closed key>, a posting that has really closed
    /usr/bin/python3 -B scripts/js5_gate.py --run <date> --timeout <key>=0.001 --out-dir out/seeded/timeout
        # SEEDED trigger (FAILURE.md section 4): the lookup for <key> is a real request with the given timeout in seconds
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import pause  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from jsagent import gate  # noqa: E402
import js5_propose as P  # noqa: E402


def release_markdown(p, d, at):
    items = {i["key"]: i for i in p["shortlist"]}
    L = [f"# Approved shortlist ({p['scope']['snapshot']}, {p['scope']['filter_version']})", "",
         f"**SEEDED:** {p['SEEDED']}" if p.get("SEEDED") else "Not seeded: a real proposal.", "",
         f"Fingerprint `{d['fingerprint']}` · released {at} · every posting below answered 200 at release time.", "",
         "| # | Posting | Location | Score | Sponsorship | Link |", "|---|---|---|---|---|---|"]
    for n, k in enumerate(d["released"], 1):
        i = items[k]
        sp = (i.get("authorization") or {}).get("sponsorship", "not stated")
        L.append(f"| {n} | {i['title'].replace('|', '/')} | {i['location'].replace('|', '/')} | {i['score']} | {sp} | {i['url']} |")
    if p["escalated"]:
        L += ["", "**Held back, needs someone else:** " + "; ".join(f"{e['title']}: \"{e['quote'][:120]}\" ({e['ask']})" for e in p["escalated"])]
    if p["next_review"]:
        L += ["", f"**Waiting for the next review:** {len(p['next_review'])} posting(s) (attention budget {p['budget']})."]
    L += ["", "Sponsorship is information only (APPROVAL.md v1.1): offered earns +10; not offered, unclear or not stated never blocks."]
    return "\n".join(L) + "\n"


def make_lookup(live, log, closed, timeouts):
    """The release-time lookup, with the SEEDED substitutions (each labeled in the lookups file before its request)."""
    def lookup(key):
        if key in closed:
            with open(log, "a") as f:
                f.write(json.dumps({"key": key, "SEEDED": f"looked up at the URL of {closed[key]}, a posting that has really closed"}) + "\n")
            return live(closed[key])
        if key in timeouts:
            with open(log, "a") as f:
                f.write(json.dumps({"key": key, "SEEDED": f"looked up with a timeout of {timeouts[key]} s instead of the normal one"}) + "\n")
            return live(key, timeout=timeouts[key])
        return live(key)
    return lookup


def main():
    pause.refuse_if_paused(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--proposal")
    ap.add_argument("--approvals")
    ap.add_argument("--out-dir")
    ap.add_argument("--closed", action="append", default=[],
                    help="SEEDED: KEY=CLOSED_KEY, look KEY up at the URL of CLOSED_KEY (a posting that has really closed)")
    ap.add_argument("--timeout", action="append", default=[],
                    help="SEEDED: KEY=SECONDS, look KEY up with this request timeout (FAILURE.md section 4)")
    a = ap.parse_args()
    run = ROOT / "out" / a.run
    prop_path = Path(a.proposal).resolve() if a.proposal else run / "proposal.json"
    p = json.loads(prop_path.read_text())
    if p.get("DRY_RUN"):
        sys.exit("refused: a dry-run proposal is never released")
    approvals_path = Path(a.approvals) if a.approvals else run / "approvals.jsonl"
    approvals = [json.loads(l) for l in approvals_path.read_text().splitlines()] if approvals_path.exists() else []
    out = Path(a.out_dir).resolve() if a.out_dir else run
    out.mkdir(parents=True, exist_ok=True)
    budgets = json.loads((ROOT / "config" / "budgets.json").read_text())
    js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    live = P.Lookups(False, budgets, js4, out / "lookups_release.jsonl")
    seeded = dict(x.split("=", 1) for x in a.closed)
    seeded_timeout = {k: float(v) for k, v in (x.split("=", 1) for x in a.timeout)}
    lookup = make_lookup(live, out / "lookups_release.jsonl", seeded, seeded_timeout)

    now = datetime.now(timezone.utc)
    d = gate.decide(p, approvals, now, lookup, P.scope_of(ROOT / p["scope"]["snapshot"]))
    rec = {"at": now.isoformat(timespec="seconds"), "proposal": str(prop_path.relative_to(ROOT)), "seeded_closed": seeded, **d}
    if seeded_timeout:
        rec["seeded_timeout"] = seeded_timeout
    with open(out / "gate_log.jsonl", "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    if d["answer"] == "release":
        path = out / f"approved_shortlist_{d['fingerprint'][:8]}.md"
        if path.exists():
            path = out / f"approved_shortlist_{d['fingerprint'][:8]}_{rec['at'].replace(':', '')}.md"
        with open(path, "x") as f:
            f.write(release_markdown(p, d, rec["at"]))
        print(f"released: {path.relative_to(ROOT)}")
    print(json.dumps({k: d[k] for k in ("answer", "reasons", "released", "per_posting")}, indent=1))


if __name__ == "__main__":
    main()
