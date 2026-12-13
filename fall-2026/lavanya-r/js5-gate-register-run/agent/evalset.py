"""The evaluation set: postings Lavanya labelled "skip" or "fit", run through
the agent's own no-Claude decision path, to report a skip rate and where the
agent and her labels disagree.

    python3 -B -m agent.evalset --set eval/set.json

eval/set.json is a list of entries (format: eval/README.md):
    id, source ("raw" | "seeded"), ats, board, posting_id, posting (seeded
    only), label ("skip" | "fit"), reason, category

The decision path is the one JS4 used before Claude saw anything:
  1. liveness: if out/liveness/_index.json has a direct GET for the posting
     and it said "gone", the posting is skipped (rule "dead").
  2. worker A: agent.filter.evaluate with config/filter.json. Only verdict
     "keep" is kept (worker A's kept list, agent/workers.py sample()); a
     "reject" or "cannot_tell" is skipped, with the rules that fired.
Worker B (Claude) is NOT run here. There is no duplicate check in the JS4
code (agent/corpus.py only refuses two postings with the same key), so a
duplicate is decided by the steps above like any other posting.

Writes out/eval/results.json and out/eval/results.md.
"""

import argparse
import json
import pathlib
import sys

from agent import corpus, filter as flt

ROOT = pathlib.Path(__file__).resolve().parent.parent
DUPLICATE_NOTE = "no duplicate check exists in the JS4 code"


class EvalSetError(ValueError):
    pass


def load_liveness(root=ROOT):
    p = pathlib.Path(root, "out", "liveness", "_index.json")
    if not p.exists():
        return {}
    return {r["key"]: r for r in json.loads(p.read_text())}


class RawIndex:
    """Postings from every LIVE run's raw folder (runs/*-live/raw), newest
    first, loaded on first use. The *-seeded folders are replays of a live
    run, so a posting is credited to the live run it was collected in."""

    def __init__(self, root=ROOT):
        self.runs = sorted((d for d in pathlib.Path(root, "runs").glob("*-live")
                            if (d / "raw").is_dir()), reverse=True)
        self._cache = {}

    def _posts(self, run):
        if run not in self._cache:
            self._cache[run] = {p["key"]: p for p in corpus.load(run)}
        return self._cache[run]

    def find(self, key):
        for run in self.runs:
            p = self._posts(run).get(key)
            if p is not None:
                return p, run.name
        raise EvalSetError(f"{key}: not found in any runs/*/raw folder "
                           f"({', '.join(r.name for r in self.runs) or 'none'})")


def posting_for(entry, raw_index):
    key = f"{entry['ats']}/{entry['board']}/{entry['posting_id']}"
    if entry["source"] == "seeded":
        p = dict(entry["posting"])
        p.setdefault("key", key)
        return p, "seeded"
    if entry["source"] == "raw":
        return raw_index.find(key)
    raise EvalSetError(f"{entry.get('id')}: source must be 'raw' or 'seeded'")


def decide(posting, liveness, cfg=None, skills=None):
    live = liveness.get(posting.get("key"))
    if live and live.get("direct") == "gone":
        return {"agent_decision": "skipped", "rule": "dead",
                "detail": live.get("detail", ""), "filter": None}
    rec = flt.evaluate(posting, cfg, skills)
    if rec["verdict"] == "keep":
        return {"agent_decision": "kept", "rule": "filter keep",
                "detail": f"score {rec['score']} >= {rec['threshold']}",
                "filter": rec}
    if rec["verdict"] == "cannot_tell":
        rule = "cannot_tell: " + ",".join(rec["cannot_tell_because"])
    else:
        rule = ",".join(rec["rejected_by"])
    return {"agent_decision": "skipped", "rule": rule,
            "detail": f"score {rec['score']}", "filter": rec}


def run(entries, raw_index, liveness, cfg=None, skills=None):
    rows = []
    for e in entries:
        if e.get("label") not in ("skip", "fit"):
            raise EvalSetError(f"{e.get('id')}: label must be 'skip' or 'fit'")
        posting, where = posting_for(e, raw_index)
        d = decide(posting, liveness, cfg, skills)
        agent_says = "skip" if d["agent_decision"] == "skipped" else "fit"
        rows.append({"id": e["id"], "source": e["source"], "from": where,
                     "key": posting.get("key"),
                     "title": posting.get("title", ""),
                     "category": e.get("category", ""),
                     "label": e["label"], "reason": e.get("reason", ""),
                     "agent_decision": d["agent_decision"], "rule": d["rule"],
                     "detail": d["detail"], "match": agent_says == e["label"]})
    n = len(rows)
    skipped = sum(r["agent_decision"] == "skipped" for r in rows)
    totals = {
        "evaluated": n, "skipped": skipped,
        "skip_rate": round(skipped / n, 4) if n else None,
        "false_keeps": [r["id"] for r in rows
                        if r["label"] == "skip" and r["agent_decision"] == "kept"],
        "false_skips": [r["id"] for r in rows
                        if r["label"] == "fit" and r["agent_decision"] == "skipped"],
        "seeded": sum(r["source"] == "seeded" for r in rows),
        "duplicate_check": DUPLICATE_NOTE,
    }
    return {"rows": rows, "totals": totals}


def to_md(result, set_path="eval/set.json"):
    t = result["totals"]
    rate = "n/a" if t["skip_rate"] is None else f"{t['skip_rate']:.0%}"
    out = [f"# Evaluation set results (`{set_path}`)", "",
           "Decision path: liveness record, then worker A (FILTER rules). "
           "Claude (worker B) was not run. " + DUPLICATE_NOTE + ".", "",
           f"- evaluated: {t['evaluated']} ({t['seeded']} seeded)",
           f"- skipped by the agent: {t['skipped']} -> skip rate {rate}",
           f"- false keeps (labelled skip, agent kept): "
           f"{', '.join(t['false_keeps']) or 'none'}",
           f"- false skips (labelled fit, agent skipped): "
           f"{', '.join(t['false_skips']) or 'none'}", "",
           "| id | source | posting | category | label | agent | rule | match |",
           "|---|---|---|---|---|---|---|---|"]
    for r in result["rows"]:
        src = "**seeded**" if r["source"] == "seeded" else f"raw ({r['from']})"
        title = r["title"].replace("|", "\\|")
        out.append(f"| {r['id']} | {src} | `{r['key']}` {title} | "
                   f"{r['category']} | {r['label']} | {r['agent_decision']} | "
                   f"{r['rule']} | {'yes' if r['match'] else '**no**'} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", default="eval/set.json")
    ap.add_argument("--out", default="out/eval")
    a = ap.parse_args(argv)
    entries = json.loads(pathlib.Path(ROOT, a.set).read_text())
    try:
        result = run(entries, RawIndex(ROOT), load_liveness(ROOT))
    except EvalSetError as e:
        print(f"eval set error: {e}", file=sys.stderr)
        return 2
    out = pathlib.Path(ROOT, a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    (out / "results.md").write_text(to_md(result, a.set))
    print(to_md(result, a.set))
    return 0


if __name__ == "__main__":
    sys.exit(main())
