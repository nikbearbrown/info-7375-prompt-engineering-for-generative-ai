"""Who skipped what in one real run: the inherited filter, or the JS5 gate. Offline; reads only the run folder.

  filter  the run's decisions.json (JS3 filter v1.1): KEEP or REJECT, with the first reason
  gate    the run's gate-proposal.json: for the kept postings, refuse / defer / not yet / approvable
  sweep   the gate's own content rules applied to EVERY posting in the run, as if the filter had kept it:
          an explicit sponsorship restriction (F3, refuse) and conflicting location fields (R5, defer). Liveness
          is not swept: it needs one live request per posting, and the run rechecked only the kept ones.

Writes evidence/skip-split-<run_id>.json and .md; refuses if they exist."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from . import gate
from .canon import write_json


def _reason(d: dict) -> str:
    r = d["reasons"][0] if d.get("reasons") else ""
    return re.sub(r"\s*[0-9\"'(].*$", "", r).strip() or r


def split(root: Path, run_id: str) -> dict:
    run_dir = Path(root) / "runs" / run_id
    decisions = json.loads((run_dir / "decisions.json").read_text())
    status = json.loads((run_dir / "status.json").read_text())
    jobs = {}
    for bk, b in status["boards"].items():
        if b.get("usable") and b.get("source_raw"):
            for j in json.loads((run_dir / b["source_raw"]).read_bytes().decode("utf-8"))["jobs"]:
                jobs[f"{bk}/{j['id']}"] = (bk.split("/", 1)[1], j)
    kept = [d["key"] for d in decisions if d["decision"] == "KEEP"]
    rejected = [d for d in decisions if d["decision"] != "KEEP"]
    prop_path = run_dir / "gate-proposal.json"
    prop = json.loads(prop_path.read_text()) if prop_path.exists() else None
    gate_out = Counter()
    if prop:
        gate_out.update(i["gate"]["outcome"] for i in prop["reviewed"])
        gate_out.update({"deferred": len(prop["deferred"])})
    sweep = {"refuse: explicit sponsorship restriction (F3)": [], "defer: conflicting location fields (R5)": []}
    for d in decisions:
        board, job = jobs[d["key"]]
        it = gate.item_from_job(job, board, "not-checked")
        if gate.sponsorship_restriction(it["sponsorship"]):
            sweep["refuse: explicit sponsorship restriction (F3)"].append(d["key"])
        if gate.location_conflict(job, board):
            sweep["defer: conflicting location fields (R5)"].append(d["key"])
    kept_set = set(kept)
    n = len(decisions)
    gate_skips = sum(v for k, v in gate_out.items() if k != "approvable")
    return {"run_id": run_id, "evaluated": n,
            "filter": {"kept": len(kept), "skipped": len(rejected),
                       "skipped_by_first_reason": dict(Counter(_reason(d) for d in rejected).most_common())},
            "gate_on_kept": {"reviewed_or_deferred": len(kept), "outcomes": dict(gate_out), "skipped": gate_skips,
                             "proposal": "gate-proposal.json" if prop else None},
            "combined": {"skipped": len(rejected) + gate_skips, "skip_rate": round((len(rejected) + gate_skips) / n, 3),
                         "skipped_by_filter": len(rejected), "skipped_by_gate": gate_skips},
            "sweep_all_postings": {k: {"count": len(v), "of_which_filter_kept": len([x for x in v if x in kept_set]),
                                       "keys": v} for k, v in sweep.items()},
            "not_swept": "liveness (one live request per posting; the run rechecked only kept postings)"}


def render(r: dict) -> str:
    f, g, c, s = r["filter"], r["gate_on_kept"], r["combined"], r["sweep_all_postings"]
    lines = [f"# Filter skips and gate skips: run `{r['run_id']}`", "",
             "Written by `python3 -m agent5 skip-split` from the saved run (offline).", "",
             "| Stage | Evaluated | Skipped | Kept / approvable |", "|---|---:|---:|---:|",
             f"| Filter (JS3 v1.1, inherited) | {r['evaluated']} | {f['skipped']} | {f['kept']} |",
             f"| Gate (JS5), on the kept postings | {g['reviewed_or_deferred']} | {g['skipped']} | "
             f"{g['outcomes'].get('approvable', 0)} |",
             f"| **Both** | {r['evaluated']} | **{c['skipped']} ({c['skip_rate']:.1%})** | |", "",
             "Filter skips by first reason:", ""]
    lines += [f"- {k}: {v}" for k, v in f["skipped_by_first_reason"].items()]
    lines += ["", "Gate sweep: the gate's content rules on every posting, as if the filter had kept it:", ""]
    lines += [f"- {k}: {v['count']} (of which the filter kept {v['of_which_filter_kept']})" for k, v in s.items()]
    lines += ["", f"Not swept: {r['not_swept']}.", ""]
    return "\n".join(lines)


def run_split(root: Path, run_id: str) -> int:
    root = Path(root)
    out = root / "evidence" / f"skip-split-{run_id}"
    if (out.with_suffix(".json")).exists() or not (root / "runs" / run_id / "decisions.json").exists():
        print("refused: result exists or no such run")
        return 2
    r = split(root, run_id)
    write_json(out.with_suffix(".json"), r)
    out.with_suffix(".md").write_text(render(r), encoding="utf-8")
    print(render(r))
    return 0
