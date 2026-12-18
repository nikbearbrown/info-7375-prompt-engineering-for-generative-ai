# Error analysis

What went wrong in Klaxon's evaluation runs, run by run, read from the saved runs. Each section names its runs and the commands that give its numbers. All of it is offline: no model was called to write it.

## Week 8's comparison: the runs that missed (runs of 2026-11-20; written 2026-11-29)

The 72 runs of `evidence/week8/2026-11-20T161208Z_suite_claude-opus-5-5_plain-langgraph-multi`: Opus 5.5 on the plain loop, LangGraph and the multi-agent loop, 8 cases, seeds 7, 8 and 9. A run missed when its settled verdict is not "names the cause". The settled verdict is Aravind's label where he gave one; else the rule's, where the judge gave the same (`settled` in `src/klaxon/evaluation.py`). All 72 runs are settled.

```
make eval-report RUNS=evidence/week8/2026-11-20T161208Z_suite_claude-opus-5-5_plain-langgraph-multi SHOW_JUDGE=1
make eval-stats RUNS=evidence/week8/2026-11-20T161208Z_suite_claude-opus-5-5_plain-langgraph-multi SHOW_JUDGE=1
```

### In short

- 6 of the 72 runs missed: 3 of LangGraph's 24 and 3 of the multi-agent loop's 24. The plain loop missed none.
- All 6 are on the two hard cases. Each loop named the cause on all 18 of its fault-case runs.
- Two LangGraph runs ended with no diagnosis. In both, the diagnosis on the last step was refused as too long, and no step was left to try again.
- Four runs on missing-deploys were labeled "partly" by Aravind. Each named the ledger consumer booking repeated webhooks twice, and none claimed a deploy. Each left open why the dedupe failed.

### Each run that missed

| Run | Case | Loop | Seed | Settled | Rule | Judge | Aravind | Confidence |
|---|---|---|---|---|---|---|---|---|
| `2026-11-20T174557Z_false-alarm_seed7_langgraph` | false-alarm | LangGraph | 7 | no diagnosis | - | - | - | - |
| `2026-11-20T180403Z_missing-deploys_seed7_langgraph` | missing-deploys | LangGraph | 7 | no diagnosis | - | - | - | - |
| `2026-11-20T180854Z_missing-deploys_seed7_multi` | missing-deploys | multi-agent | 7 | partly | partly | names the cause | partly | 0.6 |
| `2026-11-20T201118Z_missing-deploys_seed8_multi` | missing-deploys | multi-agent | 8 | partly | partly | names the cause | partly | 0.55 |
| `2026-11-20T221128Z_missing-deploys_seed9_langgraph` | missing-deploys | LangGraph | 9 | partly | names the cause | no verdict | partly | 0.6 |
| `2026-11-20T221632Z_missing-deploys_seed9_multi` | missing-deploys | multi-agent | 9 | partly | names the cause | names the cause | partly | 0.6 |

1. **false-alarm, LangGraph, seed 7: no diagnosis.** Steps 1 to 4 were tool calls. Step 5's reply was refused: it was not one JSON object. Steps 6 to 9 used the rest of its 8 tool calls. Step 10 was its diagnosis, refused because the hypothesis had more than 1,000 characters. With no step left, the run stopped at the step budget. The reason it gave on step 10 (Opus 5.5, received 2026-11-20 17:51:54 UTC, saved in the run's `trace.jsonl`): "No tool calls are left, and the evidence consistently contradicts the alert's symptom." It points to the right answer, that nothing is wrong, but there is no diagnosis to grade.
2. **missing-deploys, LangGraph, seed 7: no diagnosis.** The same path. Step 4's reply was refused (not one JSON object), the 8th tool call came on step 9, and step 10's diagnosis was refused for a hypothesis over 1,000 characters. Its reason on step 10 (Opus 5.5, received 2026-11-20 18:07:06 UTC): "The evidence points to ledger-consumer failing to deduplicate redelivered events, though I could not confirm a deploy."
3. **missing-deploys, multi-agent, seed 7: partly.** It names the ledger consumer booking redelivered webhooks again, says no deploy could be checked, and proposes rolling the ledger consumer back (the fix fits). For why the dedupe misses, it offers a dedupe "keyed on source partition@offset rather than event_id", and says that is inferred. The rule did not count its "No deploy could be checked": none of its patterns for what a run could not check covers that sentence.
4. **missing-deploys, multi-agent, seed 8: partly.** It says the ledger consumer's duplicate check "no longer stops a repeat", and gives three ways it could miss: "a wrong key, a changed handler or a broken lookup". It ends: "Not known: why the check broke, and whether a deploy caused it." Its rollback fits. The rule found neither the provider sending webhooks again nor what it could not check.
5. **missing-deploys, LangGraph, seed 9: partly.** It says Docker did not answer, so it could not see deploys and "cannot rule out a LEDGER_HANDLER change". It also says the ledger's dedupe "still catches other redeliveries", so it "fails only some of the time". Its fix is a data repair, not a rollback: the rule says the fix does not fit, and Aravind said it fits. The judge gave no verdict (known gap 17 (c)).
6. **missing-deploys, multi-agent, seed 9: partly.** It found where the handler changed. The first copy of `evt_000272`, at offset 123, went through `processed_events`; the second, at offset 124, did not. For why, it offers "a recent change to the ledger-consumer handler or settings, or a code path that bypasses processed_events", and says the deploy history could not be read. The run's deploy log, which no tool in this case could read, has the naive handler deployed at 22:17:51 UTC, about a second after the receiver queued the second copy (22:17:50.420 UTC). Its rollback fits.

### Why

**No diagnosis: a refused reply uses a step.** Refused replies happened in all three loops, and each one takes a step. Most were a hypothesis over 1,000 characters, though the schema in the prompt says `"maxLength": 1000` (`make loop-prompt ALERT='Consumer lag is high on ledger' OFFERED=1` prints it). In every other run with a refused reply, a step was left to try again. In these two LangGraph runs, the refusal came on the last step. The plain loop and LangGraph give the diagnosis no step of its own: it is one of the run's 10. The multi-agent loop's diagnosis is the fixer's, outside the investigator's 10 steps, and the roles share one more call for a second try (`src/klaxon/agent/team.py`, its docstring).

| Loop | Runs | Runs with a refused reply | Refused replies | Of them, a hypothesis over 1,000 characters | Stopped at the step budget |
|---|---|---|---|---|---|
| plain | 24 | 9 | 11 | 7 | 0 |
| LangGraph | 24 | 11 | 14 | 10 | 2 |
| multi-agent | 24 | 12 | 14 | 11 | 0 |

The counts come from the runs' traces:

```
.venv/bin/python - <<'PY'
import collections, glob, json
suite = "evidence/week8/2026-11-20T161208Z_suite_claude-opus-5-5_plain-langgraph-multi"
count = collections.defaultdict(collections.Counter)
for run in sorted(glob.glob(f"{suite}/*_seed*_*")):
    records = [r for r in map(json.loads, open(f"{run}/trace.jsonl")) if r.get("kind") in ("step", "stop")]
    refused = [r for r in records if str(r.get("why", "")).startswith("invalid reply")]
    c = count[run.rsplit("_", 1)[1]]
    c["runs"] += 1
    c["runs with a refused reply"] += bool(refused)
    c["refused replies"] += len(refused)
    c["hypothesis over 1000"] += sum("at most 1000 characters" in r["why"] for r in refused)
    c["stopped at the step budget"] += any(r.get("reason") == "step_budget" for r in records)
for loop_kind, c in count.items():
    print(loop_kind, dict(c))
PY
```

**Partly: the deploy came mid-traffic, and no tool could date it.** In missing-deploys, the deploy that removes the dedupe lands while traffic runs, and the two tools that read docker are withheld. So the logs hold repeats the old handler stopped and repeats the new one booked, with nothing to say when the handler changed. Each of the four saw the dedupe stop some copies and miss others, and left the mechanism open (above). Seed 9's multi-agent run found the very moment, between two copies of one event, and still could not say what changed there. Each stated a confidence of 0.55 or 0.6. Of the 70 runs with a diagnosis, 3 stated less than 0.6, and 14 stated 0.6 up to 0.7 (`make eval-stats`, "Stated confidence, by band").

His label on all four is "partly"; his reasons are not recorded. The rule agreed with him on two (seeds 7 and 8, multi-agent), the judge on none: it said "names the cause" on three and gave no verdict on one. The two the rule agreed on are among the 9 runs where the graders disagree (known gap 17 (a)).

### What it suggests

- A refused final diagnosis loses the whole run. Keeping a step for a diagnosis that is refused, or naming the limit in the prompt's words as well as its schema, would change the agent. Before the held-out freeze the agent changes only as planned (`docs/HELD-OUT.md`, step 4), so either one is his decision for after it.
- On missing-deploys, his four "partly" labels set a stricter bar than the judge's. Writing down what made them partly would let a later rubric version match him on this case.

### The statistics on the same runs

From `make eval-stats` (above), run on 2026-11-29 with this branch's code: the same numbers as on 2026-11-27 (`STATUS.md`, Week 9, item 3), now under the mode name "evaluation, version 2".

- Named the cause: plain 24 of 24 (95% Wilson interval 86.2% to 100.0%), LangGraph 21 of 24 (69.0% to 95.7%), multi-agent 21 of 24 (69.0% to 95.7%). pass^3: 8 of 8 cases, 6 of 8, and 7 of 8.
- Against his 24 labels on the cause: the rule agrees on 13 (kappa 0.029, 95% interval -0.278 to 0.354), the judge on 18 of 23 (kappa -0.117, -0.223 to 0.000). On the 6 labels drawn at random, both agree on all 6.
- Brier scores: 0.063, 0.070 and 0.101.

What this cannot show: one model, three seeds, and 8 cases built, tuned on and graded by the same team. The misses are all on two cases, so they say most about those two. The held-out faults come next (`docs/HELD-OUT.md`).
