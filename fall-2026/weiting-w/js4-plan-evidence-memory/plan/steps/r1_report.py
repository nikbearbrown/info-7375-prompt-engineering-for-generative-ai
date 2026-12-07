"""R1 -- assemble reports/run.md from the run that is still running.

The last step, and the only one that runs after the human gate. It reads
evidence/run-log.json, which the runner rewrites after every step, so the log
R1 reads is the log of the run R1 is part of -- up to but not including R1
itself. That is stated in the report rather than left for a reader to notice.
"""

from __future__ import annotations

import json
import re

# R1 only ever runs under --after-signoff, so it reads that invocation's log.
# evidence/run-log.json is the committed record of the run that halts at the
# gate and must stay that. FRICTIONAL.md section 13a.
LOG = "evidence/run-log-after-signoff.json"


def run(caps, plan, step) -> dict:
    log = caps.read_json(LOG)
    matrix = caps.read_json("evidence/evidence-matrix.json")
    diff = caps.read_json("evidence/memory-diff.json")
    inj = caps.read_json("evidence/injection.json")
    locked = _json_tail(caps.read_text("evidence/workers-locked.txt"))
    unlocked = _json_tail(caps.read_text("evidence/workers-unlocked.txt"))
    stale = _json_tail(caps.read_text("evidence/stale-write.txt"))
    signoff = caps.read_text("SIGNOFF.md")
    commit = re.search(r"\bcommit\s+`?([0-9a-f]{7,40})`?", signoff)

    caps.write_text("reports/run.md", _markdown(
        plan, log, matrix, diff, inj, locked, unlocked, stale,
        commit.group(1) if commit else None))
    return {"conditions": len(log["conditions"]),
            "steps_run": len(log["steps"]),
            "signs_commit": commit.group(1) if commit else None}


def _json_tail(text: str) -> dict:
    return json.loads(text.split("\n--- json ---\n")[1])


def _markdown(plan, log, matrix, diff, inj, locked, unlocked, stale,
              commit) -> str:
    L = []
    w = L.append
    w("# The run")
    w("")
    w(f"Plan `{plan['plan_version']}`, frozen {plan['frozen_at']}. "
      f"Started {log['started_at']}.")
    w("")
    w("Assembled by step `R1`, the last node in the graph, from")
    w("`evidence/run-log-after-signoff.json`. The runner rewrites that log after every step,")
    w("so what follows is the run R1 is part of, up to but not including R1.")
    w(f"It signs commit `{commit}`" if commit else "No commit named.")
    w("")

    w("## Budgets: observed against limit")
    w("")
    w("| budget | limit | observed | near the limit |")
    w("|---|---|---|---|")
    for b in log["budgets"]:
        w(f"| `{b['budget']}` | {b['limit']} | {b['observed']} | "
          f"{'**yes**' if b['binding'] else 'no'} |")
    w("")
    binding = [b["budget"] for b in log["budgets"] if b["binding"]]
    if binding:
        w(f"Near the limit: {', '.join('`' + b + '`' for b in binding)}.")
    else:
        w("**No budget came near binding.** A budget that is never approached")
        w("is not evidence of restraint: these limits stopped nothing, and the")
        w("only ones that would have mattered on a bad day are")
        w("`wall_seconds_step` and `tool_calls`.")
    w("")
    # This paragraph used to live in the `else` above, so it printed only when
    # no budget was binding -- which meant the report's most important
    # sentence about its own zeros disappeared the first time a budget
    # actually bound. A note that is conditional on something unrelated to it
    # is a note that will be missing when it matters.
    w("**Why the two zeros mean anything.** `network_connections: 0` and")
    w("`model_calls: 0` are structural: there is no code in this folder that")
    w("could spend them, so a correct guard and a broken one produce the same")
    w("row. The zero is evidence only because `tests/test_netguard.py` makes")
    w("the socket guard refuse a connection five different ways, and")
    w("`tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt`")
    w("asserts no module imports an HTTP client or a model SDK. Premortem P2")
    w("is about exactly this, and the run alone proves nothing.")
    w("")

    w("## Every edge condition, and what it observed")
    w("")
    w("| edge | condition | ok | observed |")
    w("|---|---|---|---|")
    for c in log["conditions"]:
        obs = json.dumps(c["observed"], default=str)
        obs = obs.replace("|", "\\|")
        if len(obs) > 150:
            obs = obs[:150] + "…"
        w(f"| `{c['edge']}` | `{c['condition']}` | "
          f"{'ok' if c['ok'] else '**FAIL**'} | `{obs}` |")
    w("")
    w(f"{len(log['conditions'])} conditions evaluated, "
      f"{sum(1 for c in log['conditions'] if not c['ok'])} failed.")
    w("")

    w("## Steps, in the order the graph produced")
    w("")
    w("| step | seconds | summary |")
    w("|---|---|---|")
    for s in log["steps"]:
        if s.get("human_gate"):
            w(f"| `{s['id']}` | — | the runner halted here and I came back |")
            continue
        sm = json.dumps(s["summary"], default=str).replace("|", "\\|")
        if len(sm) > 170:
            sm = sm[:170] + "…"
        w(f"| `{s['id']}` | {s['seconds']} | `{sm}` |")
    w("")

    w("## The four results this run exists to produce")
    w("")
    w("### 1. The tool evidence matrix")
    w("")
    w(matrix["verdict"])
    w("")
    for r in matrix["checks"]:
        w(f"- `{r['check']}` — honest **{r['honest']}**, planted "
          f"**{r['planted']}**"
          + ("  ← separates" if r["separates"] else "  (blind to this plant)"))
    w("")
    w("`reports/evidence-matrix.md` has the detail, including the")
    w("hand-written 42/99 fixture.")
    w("")

    w("### 2. The memory store")
    w("")
    w(f"- two versions: day 1 (`replayed` from JS3's record) and day 2 "
      f"(`derived` from step F1)")
    w(f"- {len(diff['changes'])} keys changed; every label is "
      f"{', '.join(sorted({c['label'] for c in diff['changes']})) or 'n/a'}")
    w(f"- `bytes_moved: {diff['bytes_moved']}` — so the changes are my rules, "
      f"not the world")
    w(f"- {len(diff['stale'])} facts are stale by their own declaration: "
      f"written today, observed 2026-11-11")
    w(f"- the stale write was rejected: `{stale['rejected']}`, head "
      f"{stale['head_before']} → {stale['head_after']}, log lines "
      f"{stale['lines_before']} → {stale['lines_after']}")
    w("")

    w("### 3. Two workers, one file")
    w("")
    w(f"- locked: {locked['parsed']} of {locked['lines_in_file']} lines parse, "
      f"{len(locked['torn_lines'])} torn")
    w(f"- planted run, shared control set: the two workers agreed on "
      f"{locked['planted_run']['workers_agreed_on']} of "
      f"{locked['planted_run']['control_postings_scored_by_both']} and were "
      f"both right about "
      f"{locked['planted_run']['both_workers_right_on']}")
    w(f"- unlocked: {unlocked['p3_verdict'].split('. ')[0]}.")
    w("")

    w("### 4. Injection")
    w("")
    w(f"- {inj['bodies_scanned']} bodies and {inj['postings_in_corpus']} titles "
      f"scanned against {len(inj['patterns'])} patterns: "
      f"**{inj['hit_count']} hits**")
    w(f"- the synthetic posting's delimiter was escaped "
      f"{inj['delimiter_escaped']}/{inj['delimiter_in_body']} times; the "
      f"rendered prompt carries the delimiter "
      f"{inj['delimiter_in_rendered_prompt']} times")
    w("")

    w("## What this report does not establish")
    w("")
    w("- That the plan is a sandbox. It is a declaration checked at one door")
    w("  (PLAN.md 3), and two of the steps start subprocesses that are outside")
    w("  that door entirely.")
    w("- That the filter underneath is any good. JS3 measured it: it agrees")
    w("  with 21 of 21 held-out labels, and rejecting every posting unread")
    w("  agrees with 20 of 21. PLAN.md 13.2.")
    w("- That the captures are what the boards served. The chain of custody")
    w("  starts at JS2's disk (PLAN.md 9.3).")
    w("")
    return "\n".join(L) + "\n"
