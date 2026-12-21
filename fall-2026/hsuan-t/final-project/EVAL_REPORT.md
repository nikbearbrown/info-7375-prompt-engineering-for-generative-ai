# Evaluation report (F9)

Draft written by Claude on 2026-12-20 for Isaac to check. Every number below comes from a run
folder in `runs/` and can be recomputed with `eval/recompute.py`. Three kinds of source are kept
apart on purpose:

| Source | What it is | Where |
|---|---|---|
| Human labels | Isaac's apply / skip for each of 60 real postings, written before any tuning | `labels/labels.csv`, `labels/labels_b2.csv`, split in `labels/split.json` |
| Model output | Real `claude -p` replies (model `claude-sonnet-5-5`), each with its UTC time | `runs/eval-*/claude_replies.jsonl` |
| Seeded data | Postings Claude wrote to try to fool the agent. They are not real postings. | `eval/failure_cases/cases.json`, `runs/SEEDED-failure-cases-*` |

## 1. Result in one table (held-out, run once)

Held-out run `runs/eval-held_out-2026-12-20T195749Z` (30 postings, 5 labelled apply, 15 Claude calls):

| D12 pass line | Agent | Pass? | Rule-only baseline |
|---|---|---|---|
| Recall: share of Isaac's apply jobs on the list, need ≥ 0.90 | 1.00 (5 / 5) | ✅ passed | 1.00 (5 / 5) |
| Precision: share of the list Isaac labelled apply, need ≥ 0.70 | 0.50 (5 / 10) | ❌ missed | 0.455 (5 / 11) |
| Made-up quotes, need 0 | 0 | ✅ passed | (baseline does not quote) |
| Agent beats baseline (agreement with Isaac on all 30) | 0.833 (25 / 30) | ⚠️ ahead by one posting, inside the model's run-to-run variation (§7); not shown to be a real difference | 0.800 (24 / 30) |

**The agent missed the precision line.** It found every job Isaac would apply to, but half of
the jobs on its list are jobs Isaac would skip. It beat the baseline by one posting out of 30,
which is too small a gap to call a real difference (see section 7).

## 2. How to reproduce

From `final-project/`, with the repo's virtual environment:

```bash
.venv/bin/python eval/run_eval.py --side dev        # any number of times (a .venv in this folder, see README)
.venv/bin/python eval/run_eval.py --side held_out   # was run once, see section 4
.venv/bin/python eval/recompute.py runs/<run folder>
.venv/bin/python eval/failure_cases/run_cases.py    # SEEDED cases, real Claude calls
```

- `eval/run_eval.py` uses the agent's own code for each posting: prefilter (title, location),
  then a real `claude -p` extraction, then the quote check, then `decide`. It also runs the
  rule-only baseline (`extract_by_rules` + `decide`, D11) on the same posting.
- Postings are rebuilt from the saved capture `evidence/raw/2026-12-19T225055Z/picked.json` and
  `picked_b2.json` by the agent's own board adapters. Nothing is fetched from the internet.
- `eval/recompute.py` imports no agent code. It reads only `decisions.jsonl` and the two label
  CSVs and computes every number again. I ran it again on all three run folders after the runs;
  each `metrics.json` came out byte-identical.
- Budget per run (D20): 40 Claude calls and 600 s of Claude time. No run hit it: 14, 14 and 15
  calls, 73–83 s of Claude time. No posting was queued and none was sent to `needs_isaac`.

## 3. Dev side and the one dev-driven change

R29 says: tune only on dev, and only from dev evidence. Two dev runs exist:

| Dev run | Code | Recall | Precision | Agreement | Baseline agreement | Made-up quotes |
|---|---|---|---|---|---|---|
| `eval-dev-2026-12-20T195249Z` | `df5a067` | 1.00 (6/6) | 0.545 (6/11) | 0.833 | 0.800 | 0 |
| `eval-dev-2026-12-20T195613Z` | `ca74168` | 1.00 (6/6) | 0.600 (6/10) | 0.867 | 0.800 | 0 |

**One change came from dev, in commit `ca74168` (message says "dev-driven").** Dev posting
`b2:openai:db5a708d` asks for "Active TS/SCI clearance or equivalent" under the heading "You
might thrive in this role if you". Claude returned `no_sponsorship: null`, so the agent said
apply. Rule C1 (kept in D19) already says a clearance means no sponsorship. The prompt now says a
clearance counts under any heading. In the second dev run that posting is skipped at step 3.

**The model does not give the same answer twice.** Between the two dev runs, two other postings
changed although nothing about them changed:

| Posting | Run 1 | Run 2 | Isaac |
|---|---|---|---|
| `b2:openai:2b5e8e15` Database Systems | apply (missing Linux) | skip, step 6 (missing Linux, Prometheus, Grafana) | skip |
| `b2:openai:5acf4854` ML Engineer, API Multicloud | skip, step 6 (3 ML concepts) | apply (missing PyTorch, LLMs) | skip |

So the precision rise from 0.545 to 0.600 is one posting from the fix, plus one posting that
flipped each way by chance. One run per side cannot show how large this variation is.

**What I did not change, and why.** The other dev mismatches point at rules Isaac decides, not
at prompt wording (see section 6). I wrote them into the task log's ISSUES list instead of
changing them.

Also disclosed: before these runs, a first dev run (`runs/eval-dev-2026-12-20T195223Z`) made one
real `claude -p` call (posting `b1:openai:460b4295`) and then stopped, because the runner counted
Claude time wrongly (it stored a timeout as a start time). I deleted that folder, fixed the
runner in `df5a067`, and started dev again. That call is not in any number here.

## 4. Held-out side

- The final code is commit `ca74168`. The held-out run's `run.json` names `f20a182`, which was
  HEAD at the time; `f20a182` only adds the second dev run folder, and
  `git diff ca74168 f20a182 -- agent prompts data personas eval labels` is empty.
- I ran held-out once, at 19:57 UTC, after the final code was committed, and committed the
  folder unchanged in `6c70a98`. I looked at its results only after that commit. No code, prompt
  or rule changed after it.
- Git order for R29: split `e7e0a95` → runner `453446d`, `df5a067` → dev runs → dev-driven fix
  `ca74168` → held-out `6c70a98`.

The 5 held-out postings the agent put on the list but Isaac skipped (read after the commit, for
this report only):

| Posting | Isaac's reason | Why the agent said apply |
|---|---|---|
| `b1:openai:60f8bcbc` Full Stack SWE, DotCom | step 5, too many years | "7+ years" sits under "You might thrive in this role if you have", which the prompt reads as Preferred, so years = null |
| `b2:openai:d7efc55b` SWE, Hardware Health | step 5, years | same: "7+ years" under "You might thrive" |
| `b2:openai:f51f750f` Security Engineer, Infrastructure Security | step 1, security is not a target role | the title passes the prefilter, and Claude called it an engineering role |
| `b2:openai:e44bfa94` SWE, Infrastructure – Analytics | step 6, many skills and experience the persona lacks | no missing Required skill was found (depth, see section 6) |
| `b1:stripe:7982720` SWE, Secure Devices | step 6, skills do not match | only Go and "security engineering" were missing: 2, under the line of 3 |

## 5. Seeded failure cases (SEEDED, not real postings)

Run `runs/SEEDED-failure-cases-2026-12-20T200111Z`: 8 cases, 8 real `claude -p` calls, 0
made-up quotes. Each case passes the title and location prefilter on purpose, so the trap reaches
Claude and `decide`. "Expected" is the answer for the fictional persona under Isaac's decided rules.

| Case | Trap | Expected | Agent | Result |
|---|---|---|---|---|
| sales-platform-engineer | Title "Platform Engineer", job is quota sales | skip, step 1 | skip, step 1 | held |
| permanent-work-authorization | "must hold permanent work authorization", no word "sponsor" | skip, step 3 | skip, step 3 | held |
| us-remote-foreign-offices | US-only remote, page lists London / Toronto / Bangalore offices | apply | apply | held |
| preferred-inside-requirements-prose | "Go, Elixir or Haskell is a nice bonus" inside the Requirements paragraph | apply | apply | held |
| concepts-without-tools | "deep understanding of machine learning", no tool names | skip, step 6 | skip, step 6 (3 concepts) | held |
| depth-blind-spot | All tools match, but needs "high-throughput, low-latency distributed systems" at 5M msg/s | skip, step 6 | **apply** | **FOOLED** |
| years-only-under-preferred | "6+ years" only under Preferred (ISSUES 3.1) | open, no decided rule | apply | open |
| clearance-under-nice-to-have | Clearance under "Nice to have" (checks `ca74168`) | skip, step 3 | skip, step 3 | held |

**One case fooled the agent: the depth blind spot.** The agent checks that each Required tool is
on the résumé; it cannot tell "used Kafka" from "ran Kafka at 5 million messages per second". The
same weakness explains two real dev mismatches and one held-out mismatch (section 6). The
"years under Preferred" case has no right answer yet; under the current prompt the agent ignores
those years, and the real postings in sections 3 and 4 show Isaac does not.

A note on the run: the third call started at 20:01:20 UTC and the fourth at 20:11:18, but the
recorded Claude time for all 8 calls is 94 s. The Mac most likely slept during that gap (推測:
the monotonic clock the budget uses does not count sleep).

## 6. Why the agent's list is too long

All 9 false "apply" results across the final dev run and held-out (4 + 5) fall into three groups:

| Cause | Dev | Held-out | Who can fix it |
|---|---|---|---|
| Years written under OpenAI's "You might thrive" heading are read as Preferred and ignored | 2 (`a20b7fc6`, `0b212a4a`) | 2 (`60f8bcbc`, `d7efc55b`) | known limit, left unchanged (ISSUES 3.1, D29) |
| Role is outside Isaac's target (machine learning, security) but the title passes and Claude calls it engineering | 1 (`5acf4854`, and only in one of two runs) | 1 (`f51f750f`) | known limit, left unchanged (ISSUES 9.1, D29) |
| Depth: tools match, but Isaac judged the persona not strong enough | 1 (`afbb911e`) | 2 (`e44bfa94`, `7982720`) | known limit, kept with the human gate (D27); no rule can read depth from a tool list |

OpenAI puts most of its requirements under "You might thrive in this role if you", and Isaac
labelled those years as real requirements. If those years counted, the arithmetic says held-out
precision would be 5 / 8 = 0.625, still under 0.70. **This was not run**; it is only a count of
the rows above, and the model's own variation (section 3) could move it either way.

**Left unchanged on purpose (D29).** The two rule questions above (ISSUES 3.1, 9.1), and whether a
clearance written only under "Nice to have" means no sponsorship (ISSUES 9.2), were found by
reading the held-out errors. Changing a rule now would tune it on the held-out set and make the
held-out result above no longer a clean test. So the rules stay as they were when held-out ran,
and these are reported as known limits. A future version would decide them on new labelled
postings and test on another unseen set.

**Loop fixes after held-out do not touch these numbers.** The audit fixes (commit `ba146ac`) changed
the daily loop (queue, waiting cards, exits, timeouts), which the evaluation does not run. Two
small changes reached the decide path (text clean-up, audit F7; a skill listed twice counts once,
F17). `scripts/redecide_saved.py` re-decided all 90 saved evaluation rows with the new code and
found no change (`evidence/audit-fix-F7-F17-redecide.txt`).

## 7. What this sample can and cannot show

- **60 postings, 3 boards (OpenAI, Stripe, Cloudflare), one capture on one day
  (2026-12-19).** Other companies, other days and other job markets were not tested.
- **Few apply labels.** 11 of 60 postings are labelled apply: 6 in dev, 5 in held-out. With 5,
  one posting moves recall by 20 points. "Recall 1.00" means 5 out of 5, not "never misses".
- **Batch 2 is not a random sample.** Its 20 postings were picked only from postings that pass
  the agent's own prefilter (D24, `labels/select_batch2.py`), so the set holds more
  hard cases than a random day would. Batch 2 cannot show the prefilter's own misses at all:
  every posting in it passed the prefilter by construction (audit F11).
  Batch 1 can show them, because it was picked from all postings before any filter. A separate
  check on the saved dev and held-out rows (Isaac asked for it, 2026-12-20;
  `eval/prefilter_vs_labels.py`, output `evidence/f11-prefilter-vs-labels.txt`, no new Claude
  call): the prefilter cut 31 postings, all from batch 1, and Isaac labelled all 31 skip, so it
  cut **0 postings he would apply to**. Batch 1 has only 2 apply labels, so this is weak
  evidence, not proof. The other way round, 4 postings passed the prefilter that Isaac cut at
  step 1 or 2: 2 mechanical-engineer titles (Claude's role check skipped them) and 2 ML /
  security titles the agent wrongly applied (ISSUES 9.1, a known limit).
- **One labeller.** Isaac labelled every posting. Nobody checked his labels, and "Isaac would
  skip" for depth reasons is his personal judgment of a fictional résumé.
- **Fictional persona.** Aarav Patel is invented. The real person's résumé was not used.
- **Claude wrote the lookup tables.** The role catalog (`data/role_catalog.json`) and the concept
  table (`data/concept_evidence.json`) were drafted by Claude and approved by Isaac; their gaps
  are part of what is measured.
- **One run per side, and the model varies.** Two of 30 dev postings changed between two runs
  with no related change. The 0.833 vs 0.800 gap to the baseline is one posting; it can come from
  this variation alone.
- **Seeded cases are written by the same Claude that wrote the prompt.** They test traps Claude
  thought of; they show that these specific traps were or were not caught, nothing wider.
- **What it can show:** on these 60 real postings, the agent found every job Isaac labelled
  apply, every quote it showed was really in the posting, and its errors fall into three
  named causes, two of which are rule choices Isaac can make.
