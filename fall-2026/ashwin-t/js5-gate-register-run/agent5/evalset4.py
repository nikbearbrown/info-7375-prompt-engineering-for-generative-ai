"""Evaluation v4: Ashwin's blind labels on postings he chose from one real run (eval/v4/CANDIDATES.md). Offline.

Reads eval/v4/LABELS-v4.md (committed before this runs), maps each #N to its posting key through CANDIDATES.md, and
compares it with what the run actually did: the inherited filter's decision (decisions.json) and, for a kept posting,
the gate's outcome (gate-proposal.json). Writes eval/v4/RESULT-v4.json and .md once; v1-v3 are never touched."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .canon import write_json

LABEL = re.compile(r"^\*\s*#(\d+)\s*[—-]\s*(KEEP|SKIP)\s*:\s*(.+)$")
ROW = re.compile(r"^\|\s*(\d+)\s*\|.*\|\s*`([^`]+)`\s*\|")


def parse_labels(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = LABEL.match(line.strip())
        if m:
            out[int(m[1])] = {"label": m[2], "reason": m[3].strip()}
    return out


def parse_candidates(text: str) -> tuple:
    run = re.search(r"run `([^`]+)`", text)
    keys = {int(m[1]): m[2] for m in (ROW.match(l) for l in text.splitlines()) if m}
    return (run[1] if run else None), keys


def evaluate4(root: Path) -> dict:
    root = Path(root)
    labels = parse_labels((root / "eval/v4/LABELS-v4.md").read_text(encoding="utf-8"))
    run_id, keys = parse_candidates((root / "eval/v4/CANDIDATES.md").read_text(encoding="utf-8"))
    run_dir = root / "runs" / run_id
    decisions = {d["key"]: d for d in json.loads((run_dir / "decisions.json").read_text())}
    prop_path = run_dir / "gate-proposal.json"
    prop = json.loads(prop_path.read_text()) if prop_path.exists() else {"reviewed": [], "deferred": []}
    gate_by_key = {i["key"]: i["gate"] for i in prop["reviewed"]}
    items = []
    for n in sorted(labels):
        key = keys[n]
        d = decisions[key]
        if d["decision"] != "KEEP":
            agent, mech, why = "SKIP", "filter", "; ".join(d["reasons"])
        elif key in gate_by_key:
            g = gate_by_key[key]
            agent = "KEEP" if g["outcome"] == "approvable" else "SKIP"
            mech, why = "filter+gate", f"{'; '.join(d['reasons'])}; gate {g['outcome']}: {g['why']}"
        else:
            agent, mech, why = "DEFER", "filter+gate", f"{'; '.join(d['reasons'])}; deferred: {prop.get('deferred_why', {}).get(key, '')}"
        items.append({"n": n, "key": key, "title": d.get("title"), "ashwin": labels[n]["label"],
                      "ashwin_reason": labels[n]["reason"], "agent": agent, "mechanism": mech, "agent_reasons": why,
                      "agree": agent == labels[n]["label"]})
    agent_skips = sum(i["agent"] != "KEEP" for i in items)
    return {"version": 4, "run_id": run_id, "n": len(items), "items": items,
            "agent_skips": agent_skips, "ashwin_skips": sum(i["ashwin"] == "SKIP" for i in items),
            "agree": sum(i["agree"] for i in items),
            "disagreements": [i["n"] for i in items if not i["agree"]]}


def render(r: dict) -> str:
    lines = [f"# Evaluation v4 (run `{r['run_id']}`)", "",
             "Written by `python3 -m agent5 eval4` from Ashwin's blind labels in [LABELS-v4.md](LABELS-v4.md) (committed "
             "first) and the run's saved decisions. Facts only. v1–v3 are unchanged.", "",
             "| # | Posting | Ashwin | Agent | Agree | Mechanism | Agent's reasons |", "|---:|---|---|---|---|---|---|"]
    for i in r["items"]:
        lines.append(f"| {i['n']} | `{i['key']}` {i['title']} | {i['ashwin']} | {i['agent']} | "
                     f"{'yes' if i['agree'] else '**no**'} | {i['mechanism']} | {i['agent_reasons']} |")
    lines += ["", f"- Agent skipped **{r['agent_skips']}/{r['n']}** ({r['agent_skips'] / r['n']:.0%}); "
                  f"Ashwin's labels skip {r['ashwin_skips']}/{r['n']}.",
              f"- Agreement: {r['agree']}/{r['n']}. Disagreements: "
              + (", ".join(f"#{n}" for n in r["disagreements"]) or "none") + ".", ""]
    return "\n".join(lines)


def run_eval4(root: Path) -> int:
    root = Path(root)
    out = root / "eval/v4/RESULT-v4.json"
    if out.exists():
        print("refused: eval/v4/RESULT-v4.json exists; earlier results are never overwritten")
        return 2
    if not (root / "eval/v4/LABELS-v4.md").exists():
        print("refused: eval/v4/LABELS-v4.md is missing (Ashwin's blind labels come first)")
        return 2
    r = evaluate4(root)
    write_json(out, r)
    (root / "eval/v4/RESULT-v4.md").write_text(render(r), encoding="utf-8")
    print(render(r))
    return 0
