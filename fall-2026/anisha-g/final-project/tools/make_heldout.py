"""FINAL PROJECT: build the HELD-OUT candidate set from the dec21 live run, by a fixed rule, before any tuning.
The agent's decision is hidden so Anisha's labels are blind. Postings in the development set (eval/dev/) are excluded.
Rule: up to 4 filter-v1.2 keeps over all listed postings, the 6 highest-scoring rejects, 3 at random (seed 20261221),
and 2 that disappeared today (direct GET said gone).  Usage: python3 tools/make_heldout.py dec21"""
import gzip, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4.filter import load_filter, evaluate
run = sys.argv[1] if len(sys.argv) > 1 else "dec21"
dev = set(json.loads(Path("eval/dev/candidates_ids.json").read_text())["rows"])
today = {}
for w in "AB":
    with gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f: p = json.loads(line); today[p["id"]] = p
cfg = load_filter("filters/filter_v1.2.json")
ev = [evaluate(p, cfg) for pid, p in sorted(today.items()) if pid not in dev]
keeps = [d["id"] for d in ev if d["status"] == "kept"][:4]
rej = sorted([d for d in ev if d["status"] != "kept"], key=lambda d: (-d["score"], d["id"]))
top = [d["id"] for d in rej[:6]]
rest = sorted(set(today) - dev - set(keeps) - set(top))
rnd = random.Random(20261221).sample(rest, 3)
lc = json.loads(Path(f"out/{run}/live_checks.json").read_text())
gone = [x["id"] for x in lc if x["result"] == "gone" and x["id"] not in dev][:2]
mem = json.loads(Path("state/versions/seen.v0004.json").read_text())["data"]
ids = keeps + top + rnd + gone
random.Random(7).shuffle(ids)          # mixed so position does not reveal the group
def link(pid):
    ats, slug, jid = pid.split(":", 2)
    return f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{jid}" if ats == "greenhouse" else f"https://api.lever.co/v0/postings/{slug}/{jid}"
rows = []
for i, pid in enumerate(ids, 1):
    if pid in today:
        p = today[pid]; rows.append(f"| {i} | `{pid}` | {p['title']} | {p.get('location') or '—'} | listed today | [open]({p.get('url') or link(pid)}) | | |")
    else:
        x = next(x for x in lc if x["id"] == pid)
        rows.append(f"| {i} | `{pid}` | {(mem.get(pid) or {}).get('title')} | — | NOT listed today; its own URL returned {x['http']} on 2026-12-21 | [open]({link(pid)}) | | |")
Path("eval/heldout").mkdir(parents=True, exist_ok=True)
Path("eval/heldout/candidates_ids.json").write_text(json.dumps({"run": run, "rule": __doc__.split("Rule: ")[1].split("  Usage")[0], "rows": ids}, indent=1))
head = f"""# HELD-OUT candidates (final project): which ones must the agent SKIP?
**Filled by Claude Code (facts only), from the live run of 2026-12-21.** Set aside before any tuning; none of these are in my development set (`eval/dev/`). The agent's decision is **hidden**, so my labels are blind.
- **Picked by a fixed rule** (`tools/make_heldout.py`): up to 4 filter keeps, the 6 highest-scoring rejects, 3 at random (seed 20261221), 2 that disappeared today; shuffled.
- **Persona** (fictional): Nadia Okafor, Boston, MA; data / BI / analytics / product analyst; at most 3 years; MS Information Systems, May 2027.
- **I fill the last two columns.** "Must skip?" = YES / NO. "Reason" = my words.

| # | Posting id | Title | Location (board field) | Listed today? | Link | Must skip? | Reason (my words) |
|---|---|---|---|---|---|---|---|
"""
Path("eval/heldout/candidates.md").write_text(head + "\n".join(rows) + "\n")
print(f"{len(ids)} held-out rows: keeps {len(keeps)}, top rejects {len(top)}, random {len(rnd)}, gone {len(gone)}")
