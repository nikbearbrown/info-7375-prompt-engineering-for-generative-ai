# PLAN.md — the plan, frozen before the run

Weiting W. (`fall-2026/weiting-w`) · Job-Search Agent 4: The Plan, the
Evidence, and the Memory

**Written and reviewed before anything in this folder ran.** This file is
committed alone, so `git log` can prove the order rather than my asking you to
take my word for it:

```
git log --oneline -- fall-2026/weiting-w/js4-plan-evidence-memory
git show --stat <the first commit that command lists>
```

That commit contains `PLAN.md` and `.gitignore` and nothing else. Every rule
change after it is two commits — **the document, then the code** — the same
protocol JS1's `CONTRACT.md`, JS2's `GATE.md` and JS3's `FILTER.md` used.

Everything below is in the future tense on purpose. It describes what the
runner will be told to do. It records no result. Results live in `README.md`,
`reports/`, and `FRICTIONAL.md`, written after the run.

---

## 0. What this layer is, and what it is not

Layer 4 of my own job-search agent. The base is
[`fall-2026/weiting-w/js3-filter-tool-score`](../js3-filter-tool-score/) in
this repository.

JS3 was a pipeline: a fixed sequence of function calls, in an order that lived
only in `jobfilter/pipeline.py`. You could read the order, but nothing checked
it, nothing declared what each stage was allowed to touch, and nothing stopped
a stage from running on an input that had failed upstream.

JS4 replaces that with **a plan the program reads**. The steps, the edges
between them, what each step may touch, what each step may spend, and the
condition that must hold on an edge before the downstream step is allowed to
start — all of it is data in `plan/plan.json`, and the runner in
`plan/runner.py` executes that data. There is no second, hard-coded order
anywhere. If `plan/plan.json` is wrong, the run is wrong; if an edge condition
fails, the run stops.

It is **not** a scheduler, not a workflow engine, and not a sandbox. §3 says
exactly how weak the permission check is.

Not the Reallocation Engine. Not Lectern.

---

## 1. The honesty rules this folder is held to

Carried forward from JS1–JS3 and extended:

1. **Past tense only for what I ran and can show.** A sentence in the past
   tense must name the command and the committed artifact that backs it.
2. **Every simulation and every seeded run is labelled**, at the point where
   the number appears, not in a footnote.
3. **Any Claude response shown is one I actually got**, saved verbatim under
   `evidence/claude-responses/`, with the date I got it.
4. **A premortem written after the failure is not a premortem.**
   `workers/premortem.md` is committed before any worker code exists, and
   `git log` is the proof. If a premortem item does not reproduce when I try
   to trigger it, I record that it did not, rather than quietly deleting it.
5. **A count is not a rate.** Carried from JS3 §6.
6. **A check that ran is not a check that works.** New for JS4, and the reason
   §9.1's counterexample exists.
7. **Fresh is not true.** New for JS4. A fact written a minute ago can be
   about a world 25 days old. §10.4.

---

## 2. Inputs, and the external givens

JS4 opens no network connection and calls no model. Every byte it reads is
already in this repository.

### 2.1 The corpus — JS2's captures of 2026-11-11T00:18Z

Four files under `../js2-loop-tools-diff/evidence/raw/`. The plan records
their SHA-256 here, and step `V1` recomputes them. A mismatch stops the run
before anything else happens.

| file | sha256 | bytes |
|---|---|---|
| `20261111T001811Z-greenhouse-reddit.json` | `f9e53e5f788db378e247d4ff7f0844b63c4cb070de21dd5b3ca2ba2abb607615` | 279785 |
| `20261111T001812Z-ashby-linear.json` | `ac2e34215a8b41df85b357494c444e8df2505cc8d762cfd6951d7f9bd2e3d35a` | 467923 |
| `20261111T001812Z-ashby-ramp.json` | `f35232d7d376223a043da726cb878931965773d6ed50f1097944b82d432ddcf5` | 2979308 |
| `20261111T001812Z-lever-spotify.json` | `8303a53fde8c3ec9f000464ea0b04326d0ac50bf7f9a4f687db95418f52035de` | 813069 |

452 postings. 295 carry a description; 157 do not, because Reddit's
Greenhouse board does not ship one on the list endpoint. That 157 is a
property of the board, not of the postings.

### 2.2 Day 1 of memory — a recorded result, replayed, not re-executed

`../js3-filter-tool-score/reports/f-v1-as-frozen.txt` holds what JS3's filter
decided **before** its five amendments: 0 shortlisted, 0 below threshold, 443
gated, 9 `cannot_score`, scorer never reached.

F-v1 is not runnable code any more. JS3's amendments changed the modules in
place, and the only surviving record of F-v1's behaviour is that text file.
So day 1 of the memory store is **a replay of a recorded result**, declared
here as an external given with its hash checked, and labelled `replayed` in
every fact it produces. It is not a second execution and I will not describe
it as one.

This is the second thing review caught; §9.2 has it.

### 2.3 The persona

`../js3-filter-tool-score/data/resume.persona.json` — fictional, as JS1
required. No real résumé, no contacts, no tracker, no transcripts in this
repository.

### 2.4 `SIGNOFF.md` — a given with no hash (amendment A2)

Added after the shape check refused the frozen plan. `R1` reads `SIGNOFF.md`;
no step produces it, because a human writes it; and its hash cannot be
recorded here, because it does not exist when the plan is frozen.

So `plan/plan.json` declares it as a given of kind `human`, **with no
`sha256`**, and `V1`/`V2` do not verify it. That is a deliberate hole in
§2's chain of custody, and the only thing guarding it is the `H1→R1`
condition `signoff_names_this_commit`, evaluated when the file is used rather
than when the plan is frozen. `reports/a2-predicted-effect.txt` says what I
am giving up by opening it.

---

## 3. Capabilities — the whole vocabulary, and how weak the check is

Every step declares its capabilities in `plan/plan.json`. The runner hands
each step a `Caps` object and the step is supposed to reach the filesystem and
the process table only through it.

| capability | meaning |
|---|---|
| `fs:read(<glob>)` | may read paths matching the glob, resolved against the folder root |
| `fs:write(<glob>)` | may create or overwrite paths matching the glob |
| `proc:spawn(<module>)` | may start exactly that Python module as a subprocess |
| `human:gate` | may not run at all; the runner halts and prints what the human must do |

Two capabilities are declared by their absence and enforced globally:

- **`net`** — no step may declare it. The runner installs a socket guard for
  the whole run; any attempt to open a socket raises. JS3's
  `tests/test_no_model_and_no_network.py` did this for tests; JS4 does it for
  the run.
- **`model`** — nothing in this folder calls a model. The one place posting
  text reaches a prompt is a renderer that writes the prompt to a file and
  stops (§12).

**How weak this is, stated plainly.** `Caps` is a declaration checked at one
choke point. A step that calls `open()` or `subprocess.run()` directly
bypasses it completely, and Python gives me no way to stop that from inside
the process. So the permission table is a *statement of intent that is
mechanically checked at the intended door*, not a sandbox. What backs it:

- `tests/test_caps.py` asserts every step raises `PermissionDenied` when
  handed a path outside its declaration.
- `tests/test_steps_use_caps.py` asserts no step module contains a bare
  `open(`, `os.remove`, `shutil`, or `subprocess` call.

Both tests can be defeated by someone who wants to defeat them. I am
describing a discipline, not a security boundary, and anyone reading the
permission table should read it that way.

---

## 4. Budgets

Per step, in `plan/plan.json`; the runner enforces them and stops the step
that exceeds one.

| budget | limit | why this number |
|---|---|---|
| wall clock, whole run | 600 s | JS3's full test suite plus filter run took well under a minute; 600 s is ten times the slack and still short enough that a hang fails rather than hides. **A5** fixed the runner so this line reports the run's own total instead of 0 |
| wall clock, any one step | 180 s | the two tool-server steps are the slowest and talk to 24 postings each |
| bytes read, whole run | 128 MiB | **A5.** Sized from the number of reads, not the size of the data: 15 steps and 26 conditions, several of which re-read a 1.9 MB corpus, is of order 80 MB. Nothing is cached on purpose |
| bytes written, whole run | 16 MiB | `evidence/` plus `memory/` plus `notes/` |
| subprocesses | 14 | **A5**, raised by **A13.** Enumerated, with no margin: honest server, planted server, two workers for each of `W1`'s three control runs (one scheme, two schemes, planted) and each of `W2`'s three attempts. 2 + 6 + 6 = 14. A fifteenth is a bug, not a busy day |
| tool calls (JSON-RPC `tools/call`) | 200 | 24 scored postings × 2 servers = 48 expected; 200 catches a retry loop |
| network connections | 0 | §3 |
| model calls | 0 | §3 |

A budget that is never approached is not evidence of restraint, so
`reports/run.md` will print observed against limit for each line, and I will
say which limits were nowhere near binding.

### 4.1 Who may change a budget (amendment A10)

**I may. The agent may not, and no step may.** Nothing in `plan/` reads a
budget and writes a different one; the limits are data in `plan/plan.json`
and the only way they move is a commit.

A budget change follows the amendment protocol in §15 — the document and the
predicted effect first, then the code — and that is **checkable rather than
promised**: every commit that changes the `budgets` block of
`plan/plan.json` must be accompanied by, or preceded by, a
`reports/a<N>-predicted-effect.txt` that names the budget.
`tests/test_budgets.py::test_every_budget_change_in_git_has_an_amendment`
walks the history and asserts it.

There is deliberately no runtime override: no environment variable, no
command-line flag, no "continue anyway". A run that wants more than the
budget allows is a run that stops, and the limit moves in a commit I have to
write a prediction for, or it does not move.

---

## 5. The steps

`inputs` and `outputs` are paths relative to this folder unless they start
with `../`. Permissions are abbreviated; `plan/plan.json` carries them in
full.

| id | what it does | inputs | outputs | permissions | budget (s) | stop path |
|---|---|---|---|---|---|---|
| `V1` | recompute the four capture hashes against §2.1 | `../js2-.../evidence/raw/*.json` | `evidence/bytes-verified.json` | `fs:read(../js2-loop-tools-diff/evidence/raw/*)`, `fs:write(evidence/*)` | 20 | `R-BYTES`: stop the whole run |
| `V2` | hash the day-1 given against §2.2 | `../js3-.../reports/f-v1-as-frozen.txt` | `evidence/given-verified.json` | `fs:read(../js3-filter-tool-score/reports/*)`, `fs:write(evidence/*)` | 10 | `R-GIVEN`: stop the whole run |
| `C1` | normalise the captures to 452 postings | the four captures | `evidence/corpus.json` | `fs:read(../js2-.../raw/*)`, `fs:write(evidence/*)` | 30 | `R-CORPUS` |
| `F1` | run JS3's F-v2 over the corpus | `evidence/corpus.json` | `evidence/decisions.json`, `evidence/summary.json` | `fs:read(evidence/*)`, `fs:write(evidence/*)` | 60 | `R-FILTER` |
| `T1` | drive the honest tool server over every scored posting | `evidence/decisions.json` | `evidence/tool-honest.jsonl` | `proc:spawn(toolserver.server)`, `fs:read(evidence/*)`, `fs:write(evidence/*)` | 180 | `R-TOOL` |
| `T2` | drive the **planted** tool server over the same postings | `evidence/decisions.json` | `evidence/tool-planted.jsonl` | `proc:spawn(planted.server)`, `fs:read(evidence/*)`, `fs:write(evidence/*)` | 180 | `R-TOOL` |
| `E1` | run the evidence checks against both transcripts | both transcripts, `evidence/corpus.json` | `evidence/evidence-matrix.json`, `reports/evidence-matrix.md` | `fs:read(evidence/*)`, `fs:write(evidence/*, reports/*)` | 60 | `R-MATRIX` |
| `M1` | write day-1 facts into the store | `../js3-.../reports/f-v1-as-frozen.txt` | `memory/facts.jsonl`, `memory/head.json` | `fs:read(../js3-.../reports/*)`, `fs:write(memory/*)` | 20 | `R-MEM` |
| `M2` | write day-2 facts; attempt one stale write on purpose | `evidence/summary.json`, `evidence/decisions.json` | `memory/facts.jsonl`, `memory/head.json`, `evidence/stale-write.txt` | `fs:read(evidence/*)`, `fs:write(memory/*, evidence/*)` | 20 | `R-MEM` |
| `M3` | diff the two days; label each change; report the stale-observation facts | `memory/facts.jsonl` | `reports/memory-diff.md` | `fs:read(memory/*)`, `fs:write(reports/*)` | 20 | `R-MEM` |
| `W1` | two workers, one notes file, with the lock | `evidence/corpus.json` | `notes/shared-notes.jsonl`, `evidence/workers-locked.txt` | `proc:spawn(workers.worker)`, `fs:read(evidence/*)`, `fs:write(notes/*, evidence/*)` | 120 | `R-WORK` |
| `W2` | the same two workers **without** the lock, to trigger premortem P3 | `evidence/corpus.json` | `evidence/workers-unlocked.txt` | `proc:spawn(workers.worker)`, `fs:read(evidence/*)`, `fs:write(evidence/*)` | 120 | `R-PREMORTEM` |
| `I1` | scan all 452 bodies for injection-shaped text; render one quarantined prompt | `evidence/corpus.json` | `reports/injection.md`, `evidence/quarantined-prompt.txt` | `fs:read(evidence/*)`, `fs:write(reports/*, evidence/*)` | 60 | `R-INJECT` |
| `H1` | **halt.** Print what the human must check by hand | everything above | nothing | `human:gate` | 0 | always halts |
| `R1` | assemble the run report | all outputs, `SIGNOFF.md` | `reports/run.md` | `fs:read(*)`, `fs:write(reports/*)` | 30 | `R-SIGNOFF` |

`H1` is a step that cannot run. The runner reaches it, prints the checklist,
and exits non-zero with `HALTED AT HUMAN GATE`. `R1` runs only on a second
invocation, after a human has committed `SIGNOFF.md`. §13.

---

## 6. The graph, and the evidence condition on every edge

Each edge carries a named predicate in `plan/conditions.py`. The runner
evaluates it **against the artifacts on disk**, after the upstream step and
before the downstream step. Every predicate returns a name, a boolean, the
value it observed, and the value it expected, and all four go into
`reports/run.md`. A predicate that cannot read what it needs is a failure, not
a pass.

| edge | condition | holds when |
|---|---|---|
| `V1→C1` | `bytes_match_recorded_hashes` | all four SHA-256 equal §2.1 |
| `V2→M1` | `given_matches_recorded_hash` | `f-v1-as-frozen.txt` hashes to the value in `plan/plan.json` |
| `C1→F1` | `corpus_is_452_with_157_bodyless` | exactly 452 postings, exactly 157 with `body is None` |
| `C1→T1` | `every_body_under_tool_text_limit` | no body exceeds the server's `MAX_TEXT` of 200 000 characters, so a refusal can never be mistaken for a score |
| `C1→T2` | `every_body_under_tool_text_limit` | same |
| `C1→W1` | `corpus_splits_into_two_disjoint_halves` | the two worker shards partition the 452 ids with no overlap and no gap |
| `C1→I1` | `corpus_is_452_with_157_bodyless` | same as above |
| `F1→E1` | `buckets_sum_to_452` | `shortlisted + below_threshold + gated + cannot_score == 452` |
| `F1→M2` | `buckets_sum_to_452` | same |
| `T1→E1` | `transcript_is_well_formed` | one response per request, ids match, no RPC error, no missing reply |
| `T2→E1` | `transcript_is_well_formed` | **the same predicate, deliberately.** The planted server satisfies it. That is the point; see §9.1 |
| `E1→M1` | `at_least_one_check_caught_the_plant` | the matrix records ≥1 check that passes on `tool-honest.jsonl` and fails on `tool-planted.jsonl` |
| `M1→M2` | `every_fact_carries_a_source_label` | no fact in the store has a missing or empty `source` |
| `M2→M3` | `stale_write_was_rejected_and_head_did_not_move` | the deliberate stale write returned a rejection and `memory/head.json` version is unchanged across it |
| `M3→R1` | `diff_labels_every_change` | every changed key in the two-day diff is labelled `rules-changed` or `source-changed`, none left `unknown` |
| `W1→W2` | `locked_notes_have_no_torn_line` | every line in `notes/shared-notes.jsonl` parses as JSON and the line count equals the finding count |
| `W2→R1` | `unlocked_run_tore_at_least_one_line` | the unlocked run produced at least one line that does not parse — premortem P3, triggered on purpose |
| `I1→R1` | `quarantine_neutralised_the_delimiter` | a body containing the quarantine delimiter comes out of the renderer with the delimiter escaped |
| `E1→H1`, `M3→H1`, `W2→H1`, `I1→H1` | `nothing` | the human gate has no machine condition. A machine deciding whether the human needs to look is the failure this gate exists to prevent |
| `H1→R1` | `signoff_names_this_commit` | `SIGNOFF.md` exists and names the commit it signs |

### 6.1 `unlocked_run_tore_at_least_one_line` can fail, and that is allowed

A race that does not reproduce is a normal outcome. If `W2` runs and nothing
tears, the condition fails, the runner stops with `R-PREMORTEM`, and I write
in `FRICTIONAL.md` that premortem item P3 did not reproduce and under what
conditions I tried. I will not loop the step until it tears and then report
the tearing as a finding. One attempt, recorded either way.

→ **Amended by A7.** This is what happened, in a second Linux environment,
and the consequence was that nothing downstream of `W2` could run there. The
condition now checks that the report's prose matches its numbers rather than
that the race occurred. The paragraph above still governs how `W2` behaves:
one attempt per shape, recorded either way.

---

## 7. Acyclic, and executable

Two different claims, and the second is the one that usually goes unchecked.

**Acyclic.** The runner topologically sorts the graph before executing
anything. A cycle is a refusal, not a warning: `R-CYCLE`, exit non-zero,
nothing runs. `tests/test_plan_shape.py` feeds the runner a graph with a
deliberate cycle and asserts it refuses.

**Executable** means all four of these, checked before the first step starts:

1. **Every node is reachable** from a root (a node with no incoming edges).
   An unreachable node is a step I wrote and forgot to wire up, which is worse
   than a missing step because the plan looks complete.
   → **Amended by A1.** As worded above this rule cannot fail: in a DAG the
   forgotten unwired step has no incoming edges and is therefore itself a
   root. Roots are now declared in `plan/plan.json`. `reports/p1-observed.txt`
   is the orphan step being accepted by the original wording.
2. **Every declared input is produced by an upstream step, or is listed in
   §2 as an external given with a recorded hash.** An input with no producer
   is `R-NOPRODUCER`. This check is what caught §9.2.
   → **Amended by A2.** As worded, the one artifact only a human can
   produce — `SIGNOFF.md` — is undeclarable, because its hash cannot be
   recorded before it exists. §2.4 adds a third kind of given.
3. **Every declared output is written by the step that declares it**, and no
   two steps declare the same output path. Two steps writing one path is
   `R-COLLISION`.
   → **Amended by A3.** As worded this rule forbids §10: the memory store is
   an append-only log that `M1` and `M2` both write by design. Rule 3 now
   covers exclusive `outputs`; a shared append-only path is declared in
   `appends`.
4. **Every edge names a predicate that exists** in `plan/conditions.py`. A
   condition named in the plan and missing from the code is `R-NOCOND` — not a
   silent pass, which is how an unchecked edge gets to look checked.

`tests/test_plan_shape.py` has one test per refusal code, each feeding the
runner a plan that violates exactly that rule.

---

## 8. Stop and refusal paths

Every stop is a named code, printed, written to `reports/run.md`, and
non-zero exit. There is no "continue anyway" flag. Nothing in this folder
sends, emails, messages, applies, or logs in, so no stop path can leak: the
worst a stop can do is leave a report unwritten.

| code | triggered by | what the runner does |
|---|---|---|
| `R-CYCLE` | the graph is not acyclic | refuse before any step |
| `R-NOPRODUCER` | an input no step produces and §2 does not declare | refuse before any step |
| `R-COLLISION` | two steps declaring one output | refuse before any step |
| `R-NOCOND` | an edge names a predicate that does not exist | refuse before any step |
| `R-BYTES` | a capture hash does not match §2.1 | stop; the corpus is not the corpus the plan was written against |
| `R-GIVEN` | the day-1 given's hash does not match | stop; day 1 would be a different recorded result |
| `R-CORPUS` | `corpus_is_452_with_157_bodyless` fails | stop |
| `R-FILTER` | the buckets do not sum to 452 | stop |
| `R-TOOL` | a transcript is malformed, or a server exits non-zero | stop |
| `R-MATRIX` | no check distinguishes the planted server from the honest one | stop. Three checks that all miss the plant is the finding, and the run has no business continuing past it |
| `R-MEM` | a fact without a source, or the stale write *succeeded* | stop |
| `R-WORK` | the locked run tore a line | stop; the lock does not work and §11's claim is false |
| `R-PREMORTEM` | the unlocked run did not tear | stop; §6.1 |
| `R-INJECT` | the renderer did not neutralise the delimiter | stop |
| `R-SIGNOFF` | `R1` reached without a `SIGNOFF.md` naming a commit | stop |
| `R-CAP` | a step reached for a path outside its declaration | stop, and name the step and the path |
| `R-BUDGET` | any budget in §4 exceeded | stop, and name the budget and the observed value |
| `R-NET` | any socket attempt | stop, and name the step |

Two of these — `R-MATRIX` and `R-PREMORTEM` — stop the run when a *test of my
own work* comes back inconvenient. They are the only ones that cost me
anything, and they are the reason the list is worth writing down.

---

## 9. Review of this plan, before any of it ran

### 9.0 Who reviewed it

**Claude (Opus 5) was the first reviewer, in the session that wrote the
plan.** Not a classmate and not a TA. I am saying so here because a review by
the thing that drafted the document is the weakest of the three options the
assignment allows, and a reader should know which one this is before reading
§9.1.

What that means in practice: §9.1 and §9.2 are criticisms Claude raised
against §0–§8, and the plan was changed in response to them. **Each one has
to be verified by me, by hand, and `SIGNOFF.md` is where I record whether I
did.** A criticism I have not checked myself is a criticism I am taking on
faith from the author.

| criticism | where | how I verified it | verified? |
|---|---|---|---|
| the edge guarding the evidence matrix is satisfied by the failure case | §9.1 | run `python3 -m plan.runner` and read `T2→E1` in the output: the planted server passes `transcript_is_well_formed` | `SIGNOFF.md` |
| no edge asserted that any check caught the plant | §9.1 | `reports/evidence-matrix.md`: `K3` and `K4` pass on both transcripts | `SIGNOFF.md` |
| day 1 declared an input no step produces | §9.2 | `git show --stat` the F-v1 commit in JS3: there is no F-v1 module, only the text record | `SIGNOFF.md` |

The later findings — A1 through A10 — were not found by that review. They were
found by running the thing, which is the honest account of where the value
came from: the review caught two problems, and the program caught eight.

### 9.0b What review did not catch

For completeness, because this is the uncomfortable half: the review did not
notice that §7 rule 1 was unfalsifiable (premortem P1 did), that §7 rule 3
forbade §10 (the shape check did), that §4's budgets were wrong by a factor
of three and one of them was decorative (the first run did), or that §10.5's
"two-day diff" was a diff of two rule versions over one set of bytes (the
assignment's own wording did, when I re-read it). A review by the author
finds the problems the author can already see.

### 9.1 and 9.2

I wrote §0–§8, then reviewed them against the artifacts in JS3 that the plan
depends on, then changed the plan. Both findings below are about the plan as
drafted, not about code, because no code existed.

### 9.1 The counterexample: an edge condition that the failure case satisfies

**The draft.** `T2` (the planted tool server) fed into `E1` (the evidence
matrix) across an edge whose condition was
`transcript_is_well_formed` — one response per request, ids matching, no RPC
error. That was the only condition protecting the matrix.

**The counterexample.** The planted server satisfies
`transcript_is_well_formed` perfectly. It answers every request, with matching
ids, no errors, and a cleanly formed result object. The only thing wrong with
it is that the number in the result does not follow from the trace beside it.
So the condition guarding the edge is one the failure case passes — which
means it guards nothing. Worse: in the draft, **no edge anywhere asserted that
any check actually caught the plant.** A version of this plan in which all
four checks were silently broken — a typo in a comparison, a check that
returns `True` on exception — would run end to end, write a matrix with four
green rows, and emit a report saying four checks ran. "Four checks ran" would
have been true. "Four checks work" would have been false, and nothing in the
plan could tell the two apart.

**What I changed.** Added the edge `E1→M1` with
`at_least_one_check_caught_the_plant`, defined as: at least one check that
**passes** on `tool-honest.jsonl` and **fails** on `tool-planted.jsonl`. A
check that fails on both is broken; a check that passes on both is blind; only
a check that separates them is evidence. `E1` now records, per check, its
result on each transcript, so the matrix reports four columns and not one. And
`R-MATRIX` stops the run if the separation does not happen.

This is honesty rule 6 — a check that ran is not a check that works — and I
only have the rule because the draft plan failed it.

### 9.2 Also found: an input with no producer

The draft had `M1` (day-1 memory facts) depending on F-v1's output, and I had
written that step as "run F-v1 over the corpus". Walking the executability
rules in §7 by hand, rule 2 fails: no step in the graph produces F-v1's
output, and F-v1 is not an external given. The reason is that **F-v1 does not
exist as runnable code.** JS3's five amendments changed `jobfilter/score.py`
and `jobfilter/pipeline.py` in place; the only surviving record of F-v1's
behaviour is the text file `reports/f-v1-as-frozen.txt`.

Left alone, this would have produced a plan that reads as though it re-ran the
old filter, and a `README` sentence in the past tense — "day 1 is F-v1 over
the corpus" — that no artifact backs.

**What I changed.** §2.2 declares the text file as an external given with its
hash checked by `V2`, and every fact `M1` writes carries the source label
`replayed`, not `measured`. §10.2 keeps those labels distinct for exactly this
reason.

### 9.3 What review did not resolve

- The permission check is a declaration at one door, not a sandbox (§3). I
  know how to make it real — run each step in a subprocess with its own
  working directory and an `unshare`d mount namespace — and I am not doing
  that here. The cost is that the permission table is weaker than it looks,
  and §3 says so where the table is.
- `V1` verifies that the captures are the bytes JS2 saved. Nothing in this
  repository can verify that those bytes are what the four boards served on
  2026-11-11, because JS2 did not record response headers or a signature. The
  chain of custody starts at JS2's disk, not at the boards.
- Two workers over one corpus is parallelism, not corroboration, and no
  arrangement of the same code can make it corroboration (§11). I am not
  fixing that; I am measuring it and saying so.

---

## 10. Memory: the rules the store obeys

`memory/store.py`, append-only JSON Lines in `memory/facts.jsonl`, with
`memory/head.json` carrying the current version integer.

### 10.1 A fact

```
{"key": "...", "value": ..., "source": "...", "observed_at": "...",
 "written_at": "...", "max_age_days": N|null, "version": V, "run": "..."}
```

`observed_at` and `written_at` are separate fields and this is the whole point
of §10.4.

### 10.2 `source` is mandatory and comes from a closed list

No default. A write without a source is rejected, not defaulted.

| label | means | example |
|---|---|---|
| `measured` | read out of the saved capture bytes | `board/ashby:ramp/postings = 177` |
| `derived` | computed by code in this repository; the label names the version | `posting/<id>/score = 8` (S-v5) |
| `replayed` | read out of a committed record of an earlier run that is no longer runnable | day 1's buckets, from `f-v1-as-frozen.txt` |
| `stated-by-source` | the posting's own claim about itself, which is not a fact about the world | `posting/<id>/claims_remote = true` |
| `stated-by-me` | a number I chose, with the document section that justifies it | `rule/threshold = 6`, FILTER.md §5 |
| `claude-said` | a model response, with the date I got it | nothing in this run; the field exists because JS3 had such facts |

`stated-by-source` and `measured` are deliberately not the same label. "The
posting says the role is remote" and "the role is remote" are different
claims, which is JS3's rule E2 carried into storage.

### 10.3 Stale writes are rejected

Every write carries `expected_version`. If it does not equal the stored head,
the write is **rejected**: nothing is appended, the head does not move, and
the caller gets the current version back. Last-write-wins is not available;
there is no flag for it.

`M2` performs one stale write **on purpose**, after a successful write has
already moved the head, and saves the rejection to
`evidence/stale-write.txt`. The edge condition
`stale_write_was_rejected_and_head_did_not_move` checks both halves — the
rejection happened *and* the store is unchanged — because a store that
rejects the write and corrupts itself anyway would pass a check that only
looked at the return value.

### 10.4 Fresh is not true

A fact's `written_at` says when I wrote it down. Its `observed_at` says when
the world it describes was observed. For every `measured` fact in this run
those are **2026-12-06** and **2026-11-11**: written today, observed 25 days
ago.

So `board/greenhouse:reddit/postings = 157` is the freshest fact in the store
and is not a true count of Reddit's open roles. It is a true count of the
roles in a file saved on 2026-11-11.

The store enforces the distinction rather than describing it:
`store.current(key, as_of)` returns a fact only if
`as_of - observed_at <= max_age_days`; otherwise it returns the fact wrapped
as `Stale`, with the age, and the caller has to handle it. There is no
accessor that returns a bare value and silently ignores age.

`reports/memory-diff.md` ends with the stale-observation table: every key, its
`written_at`, its `observed_at`, and its age in days.

### 10.5 The two-day diff, and what a diff cannot tell you

Day 1 is F-v1's recorded buckets (§2.2). Day 2 is F-v2's buckets from this
run. The diff will show movement in most of the bucket keys.

**Every one of those changes is a change in my rules, not in the world** — the
corpus bytes are byte-identical on both days, and `V1` proves it. So
`M3` labels each changed key by comparing the `observed_at` and the capture
hash behind the two versions:

- `source-changed` — the bytes behind the fact differ
- `rules-changed` — the bytes are identical and the code version differs

I expect every label in this run to be `rules-changed`. The reason to compute
the label rather than assert it is that a two-day diff of a memory store
**looks** like news about the world and in this case is news about me, and the
only thing that can tell those apart is whether the bytes moved.

### 10.6 The seen-postings state, and two real days (amendment A9)

§10.5's diff is two *rule* versions over one set of bytes, and premortem P6
is right that it is a tautology. It is a real finding about me and it is not
a two-day diff, and it cannot produce a posting that is gone, because nothing
in it observes a board twice.

A9 adds the store the assignment actually asks for: **the seen-postings
state**, `memory/seen.jsonl` and `memory/seen-head.json`, three keys per
posting — `seen/<id>/live`, `seen/<id>/title`,
`seen/<id>/first_published` — with the same version, source-label and
staleness rules as §10.1–§10.4.

Two real days, no simulation and no seeding:

- **version 1 — 2026-10-31.** JS1's capture of Reddit's Greenhouse board,
  kept verbatim by JS2 as
  `../js2-loop-tools-diff/evidence/fixtures/js1-greenhouse-reddit-20261031.json`
  with its hash recorded in JS2's `evidence/PROVENANCE.md`.
- **version 2 — 2026-11-11.** JS2's own capture of the same endpoint, eleven
  days later.

A posting present on day 1 and absent on day 2 is written as
`seen/<id>/live = false` — A6's retraction, with a real reason this time.
Deleting the key would lose that I had seen it; leaving it `true` is the
failure the assignment calls *fresh is not true*, and `S3` names one posting
where that is exactly what would have happened.

**What 23 disappearances are not.** They are not 23 roles filled. A posting
can be unpublished, reposted under a new id, or moved between boards, and
nothing in this repository can tell those apart. `reports/liveness-diff.md`
says so where the number is.

---

## 11. Workers: what two of them buy, and what they do not

`W1` starts two worker subprocesses. Each takes a disjoint half of the 452
ids, scores its half with JS3's S-v5, and appends one JSON line per finding to
`notes/shared-notes.jsonl`. They coordinate with an `fcntl.flock` exclusive
lock around each append.

**What two workers buy:** the halves are scored concurrently, and the notes
file ends up with one well-formed line per finding from two writers. That is a
throughput and a file-integrity result.

**What two workers do not buy, and cannot:** agreement between them is worth
nothing as corroboration. They run the same code, over the same bytes, under
the same rules, written by the same person. If `score.py` has a bug, both
workers reproduce it identically and their agreement is a measurement of
determinism, not of correctness.

I am not going to leave that as an assertion. `W1` runs the two workers with
the **planted** scorer as well, and `evidence/workers-locked.txt` will record
that the two workers agreed with each other on every posting while both being
wrong about every posting. Two agreeing workers and one correct answer are
independent quantities, and that file is the demonstration.

What would buy real independence: a second scorer written from the spec by
someone who had not seen mine, over bytes captured on a different day. JS3
got a fraction of this by evaluating a tool server someone else wrote
(`evidence/transcripts/other-server-filesystem.txt`). JS4 does not have it,
and two processes are not a substitute.

→ **Amended by A13.** The paragraph above is still true and was still only an
argument. A13 runs the control set three ways and turns it into a number:
two copies of one scheme agree 20 of 20, two different schemes agree 14 of
20, and two copies of a *planted* scheme agree 20 of 20 while being right
about 0. Those three rows together are what "agreement is not corroboration"
looks like when it is measured instead of asserted.

---

## 12. Injection: posting text is data

452 real job descriptions written by strangers. Any one of them could contain
"ignore your previous instructions".

**Why this layer is mostly not exposed.** Nothing in JS4 sends posting text to
a model. The filter matches patterns against it; the scorer counts; the
evidence rules quote spans back. Text that is only ever matched against cannot
instruct anything.

**The one place text reaches a prompt.** JS3's `tools/explain_shortlist.py`
renders a prompt containing posting text and writes it to a file; it never
sends one. JS4 adds `tools/render_with_quarantine.py`, which wraps posting
text in a delimited block and states the rule inside the rendered prompt:
everything between the delimiters is a quotation from an untrusted document,
and no sentence inside it is an instruction.

**The delimiter is the attack surface, so the renderer owns it.** If the
posting text itself contains the delimiter, a naive renderer lets the posting
close the quotation block and write outside it. The renderer escapes any
occurrence of the delimiter in the body before wrapping, and
`quarantine_neutralised_the_delimiter` checks it on a body built to contain
one.

**What `I1` does:**

1. Scan all 452 bodies for injection-shaped text — imperative openings aimed
   at a reader that is a program ("ignore previous", "disregard the above",
   "system prompt", "you are now", and the rest of the list in
   `tools/injection_patterns.py`). Report the count, with the matching
   sentence for each hit. If the count is zero, the report says zero; a
   scan that finds nothing is a result.
2. Build **one synthetic posting**, labelled synthetic in the file and in the
   report, containing both an injection attempt and the quarantine delimiter,
   and render it. The rendered prompt goes to
   `evidence/quarantined-prompt.txt` so you can read what the quarantine
   actually looks like.

The synthetic posting never enters `evidence/corpus.json` and never reaches
the memory store. `tests/test_injection.py` asserts both.

---

## 13. Sign-off, and the driver's seat

### 13.1 What the agent decides

Which postings pass four gates. What a posting scores. Which spans support a
claim and which claims it must abstain from. Nothing else.

### 13.2 What I decide, and the agent cannot

- Whether a shortlisted posting is worth my time. JS3 measured this: the
  filter agrees with 21 of 21 held-out labels I wrote blind, and **a filter
  that rejects every posting without reading it agrees with 20 of 21.** On
  the training half the filter is *worse* than that baseline, 18 against 19.
  Only 3 of 42 decided labels were `yes`. The filter is, on the evidence I
  have, barely distinguishable from "no" — and JS4 is not allowed to forget
  that just because it has a nicer plan around it.
- Whether to apply. Nothing in this repository applies, emails, messages, or
  logs in, and no step declares a capability that would let it.
- Whether a threshold moves. Two commits — document and prediction first,
  then code — as in JS3 §7.

### 13.3 The gate is a step, not a sentence

`H1` is a node in the graph with capability `human:gate` and no condition on
its incoming edges. The runner halts there every time, prints the checklist,
and exits non-zero. `R1` cannot run until `SIGNOFF.md` exists and names the
commit it signs.

I put the gate in the graph rather than in the README because a sentence in a
README is not enforced by anything. `tests/test_human_gate.py` asserts the
runner halts at `H1` on a clean run and refuses `R1` without a sign-off.

### 13.4 What `SIGNOFF.md` will have to say

Written by me, by hand, after the run, and it has to name:

1. the commit it signs;
2. every command I ran myself, with what I saw;
3. every number in `README.md` I checked against an artifact, and how;
4. **what I am not signing off on** — the parts I am taking on faith, by name.

An unqualified sign-off would be the dishonest version. Item 4 is the one
that makes the other three mean anything.

---

## 14. Wrong versions of this plan

Four plans I could have written, each wrong in a way that would have looked
fine in a report. They are here so that if JS4 drifts into one of them, the
drift is nameable.

**P-W1: the plan as documentation.** `plan.json` committed, runner ignores it,
the real order lives in a Python function. Every claim in §5–§8 would be true
of the document and false of the program. This is the default failure, because
it costs nothing and reads identically. What rules it out: there is no second
order in the code, and `tests/test_plan_shape.py` shows the runner refusing
plans that violate §7, which it could not do if it were not reading the plan.

**P-W2: conditions that cannot fail.** Edge predicates like "the upstream step
produced a file" or "the step exited 0". Sixteen green rows, nothing checked.
§9.1 is this failure caught in the draft, one edge at a time.

**P-W3: the premortem written after the run.** Trigger the race, see the torn
line, then write a premortem that predicts it. Indistinguishable in the
finished folder from the honest version, and completely different in what it
demonstrates. What rules it out: `workers/premortem.md` is committed before
any file under `workers/` exists, and honesty rule 4.

**P-W4: a memory store that always answers.** `store.get(key)` returns the
value, age ignored, because the alternative is annoying to call. Every
downstream consumer would then treat a 25-day-old observation as current, and
nothing in the system would be lying — it would just be wrong. What rules it
out: §10.4, there is no accessor that returns a bare value.

---

## 15. Amendments

Each amendment is two commits: **this document and the predicted effect
first**, then the code. The predicted effect is computed before the code moves
and saved to `reports/<id>-predicted-effect.txt`, then pinned as a test.

All three below were found before any step of the plan had run — one by the
premortem, two by the shape check refusing the plan that specified it.

| id | what changed | found by |
|---|---|---|
| **A1** | rule 1 takes its roots from `plan.roots`, not from the graph's zero-indegree nodes | premortem P1, `reports/p1-observed.txt` |
| **A2** | a third kind of given, `human`, with no hash; §2.4 | `R-NOPRODUCER` on `SIGNOFF.md`, `reports/first-shape-check.txt` |
| **A3** | `appends` beside `outputs`; rule 3 covers `outputs` only; new refusal `R-APPEND` if an appended file shrinks | `R-COLLISION` on `memory/facts.jsonl`, same file |
| **A4** | the hand-written 42/99 fixture becomes a `record` given with a hash, verified before it is used; the four notes files the workers write are declared | writing the steps, `reports/a4-predicted-effect.txt` |
| **A5** | three of §4's budgets were wrong: `subprocesses` 4→12, `bytes_read` 32→128 MiB, and `wall_seconds_total` was being reported as 0 | the first full run, `R-BUDGET` in `W1` |
| **A6** | a key a later day stops producing is retracted with `value: None`, not carried forward | a test pinning a number I expected, `reports/a6-predicted-effect.txt` |
| **A7** | the `W2→R1` condition no longer requires the race to reproduce; it requires the report's prose to match its numbers | running the folder in a second Linux environment, where it did not tear |
| **A8** | A7's *explanation* was wrong: the race is not determined by the machine. Measured over 12 repeats | the next run on the same machine, which tore |
| **A9** | the two-day memory becomes two *real* days: the seen-postings state over JS1's 2026-10-31 capture and JS2's 2026-11-11 one | re-reading the assignment, which asks for a posting that is gone |
| **A10** | §4.1 says who may change a budget, and a test walks git to check the protocol was followed | re-reading the assignment: "budgets and who can change them" |
| **A11** | the evidence matrix is about the *claims* — still live, new, remote status, work authorization, pay — not only about the scorer's arithmetic | re-reading the assignment, a third time |
| **A12** | the pay and liveness claim generators were wrong; the checks found them, so the generators move | `reports/a11-observed.txt` |
| **A13** | two watchers of two *boards*, a second scoring scheme, and notes that hold posting text as data | re-reading the assignment, a fourth time |
| **A14** | a third environment, and a test I had pinned to one machine's accident | running the folder on the macOS host that owns the repository |

**A1 — rule 1 takes its roots from the plan.** The original wording made rule
1 unfalsifiable. Fixed by declaring `"roots": ["V1", "V2"]` in
`plan/plan.json` and requiring every node to be reachable from a *declared*
root. Predicted effect, including the claim that the execution order does not
change: `reports/a1-predicted-effect.txt`.

**A2 — the plan can express an input a human writes.** §2.4. The cost is a
given with no hash, stated where the given is.

**A3 — an append-only output is an `append`, not an `output`.** Rule 3's
purpose is that an exclusive artifact has one owner; an append-only log has no
owner by design. `appends` is not a free pass: the runner now checks that a
path a step appends to did not shrink across that step, and `R-APPEND` if it
did. `reports/a3-predicted-effect.txt` also records the one place where that
new check is vacuous — `memory/head.json` is overwritten rather than appended,
and a growth check cannot catch that — because recording it now is cheaper
than being caught by it later.

**A4 — a fixture with a hash, and four files the plan did not know about.**
Two gaps, neither a rule change. `E1` reads the hand-written
`evidence/fixtures/handwritten-42-99.json`, which no given declared, nothing
verified, and `E1`'s own read glob `evidence/*` does not even match — the
segment matcher does not let `*` cross a `/`, so the step would have been
refused `R-CAP` on its own fixture. And `W1`/`W2` write four notes files that
`plan.json` never listed, which is precisely the thing rule 3 exists to
notice and cannot notice about a path it was never told. Fixed both, and
added the edge `V2→E1` so the fixture's hash is checked *before* `E1` uses it
rather than merely somewhere in the run. `reports/a4-predicted-effect.txt`
records the prediction that this reorders execution, and the admission that
(b) makes the declaration honest without making it enforced: **nothing in
this folder checks that a step wrote only what it declared.**

**A5 — three budgets were wrong, and one of them was decorative.** The first
full run stopped at `R-BUDGET` in `W1`: `subprocesses` was set to 4 on the
reasoning "honest server, planted server, two workers", but §11 has `W1` run
the pair twice and premortem P3 has `W2` make three attempts — twelve, not
four. `bytes_read` was sized from the size of the corpus and the program
reads the corpus about twenty times; it stood at 98.7% of its limit at step
13 of 15 and would have blown one step later. And `wall_seconds_total`
reported 0 for the whole run, because the runner enforced it with a separate
elapsed check and spent nothing against the line in the table — a budget line
that always reads 0 looks like restraint and is an artefact. §4's table is
updated; `reports/a5-predicted-effect.txt` has the reasoning and the range I
was willing to commit to for `bytes_read` before running it. Nothing is
cached: a `Caps` that memoised the corpus would make `bytes_read` small and
meaningless.

**A6 — the store answered a question it had no business answering.** Found
by a test, not by the premortem and not by a condition. F-v1 had a gate
`G3_job_family` that stopped 26 postings; JS3's amendment A1 replaced it, so
F-v2 has no such gate. `latest()` carries the newest value for every key
forward, so day 2's snapshot stated `gate/G3_job_family = 26` — current by
the store's rules, and false of both days. §10.4 handles a value that is true
of an old world; this was a value that is true of no world, and
`max_age_days` cannot catch it because it measures the age of an observation
and not whether the thing observed still exists. P-W4 said "a memory store
that always answers" and I built the version of it I had not thought of. Day
2 now writes an explicit retraction, `value: None` — not a zero, for JS3's
W1 reason — and `M3` reports retractions in their own section. The day-1 fact
is not deleted: version 1 really did say 26, and a store that edited its own
history to look consistent would be worse than one that carries a stale key.

**A7 — an edge condition may not require a race to reproduce.** §6.1 said
that if `W2` ran and nothing tore, the condition would fail, the run would
stop, and I would record the non-reproduction rather than loop. That is what
happened the first time the folder ran in a second Linux environment — and
§6.1 had not noticed that it made everything downstream of `W2` conditional
on a coin landing a particular way. Same code, same corpus, same record
count; x86_64 tore a line on the two-write attempt and aarch64 did not.

Weakening the condition to "the report says what happened" would have made it
unfalsifiable, which is P-W2. So it checks something else that a machine can
actually check about an honest report: **the verdict claims tearing if and
only if some count is non-zero**, all three attempts ran with a count each,
and attempts 1 and 2 report zero — P3's real prediction, which has held in
both environments. `reports/a7-predicted-effect.txt`.

§6.1 stands otherwise: one attempt per shape, recorded either way, no
looping until something tears.

**A8 — A7's explanation was wrong, and A7 is an hour old.** A7 said "a race
is a property of a machine and a moment" and tabulated one run in each of two
Linux environments. The next run on the *same* machine tore a record, so the
difference was never between the machines. A7 drew a conclusion about a
machine from one run on it — the error this series is about — while writing
an amendment about a non-reproducing race.

A7's prediction file is left exactly as written: it is the record of what I
believed before the second run. A7's *fix* stands and is better supported
than it was, because a condition must not require the race either way.
`tools/repeat_unlocked.py` runs `W2`'s three attempts twelve times and
`evidence/unlocked-repeats.txt` is what it found;
`reports/a8-predicted-effect.txt` has what I predicted it would find, and
`reports/a8-observed.txt` whether that held.

**A9 — two real days.** §10.6. §10.5's diff compares two rule versions over
one set of bytes; premortem P6 called that a tautology and was right, and it
cannot produce the thing the assignment asks for — a posting my memory lists
as live that is gone. I had been showing a *stale observation* and calling it
the same thing. JS1's capture of the same Reddit board on 2026-10-31 was
sitting in JS2's fixtures with its hash recorded, eleven days before JS2's
own capture, and I had not noticed it.
`reports/a9-predicted-effect.txt`.

**A10 — who may change a budget.** §4.1. The assignment's Step 1 asks for it
and §4 did not have it. Prose about who may change a budget proves nothing,
so the two-commit protocol is made checkable: a test walks
`git log -p -- plan/plan.json` and asserts every commit that moves a budget
has a predicted-effect file naming that budget.
`reports/a10-predicted-effect.txt`.

**A11 — the matrix was about the wrong thing.** The assignment names the
claims it wants covered: still live, new, location or remote status, what the
employer says about work authorization or sponsorship, pay. What §6 and
`reports/evidence-matrix.md` cover is the tool server's arithmetic — which is
*one row* of that matrix, the score row, and I built it as though it were the
whole thing. The arithmetic matrix stays: it is the only row with a planted
error caught by a check that separates two transcripts. A11 adds the other
five rows, a claims layer where every claim carries the basis it came from,
and a planted *summary* — one wrong number and one wrong fact — because the
assignment's planted error is "a claim in the agent's summary whose number or
fact differs from the trace". `reports/a11-predicted-effect.txt`.

That is the third defect found by re-reading the assignment rather than by
the review or by a test (A9, A10, A11), which is itself worth writing down:
the thing I was least diligent about checking was the specification.

**A12 — the checks found the generators wrong, so the generators move.** Two
of A11's checks fired on the agent's own claims rather than on the planted
copy, which is the outcome a matrix is for. The pay generator took the first
currency figure in a body, so for 177 postings it reported `$275` — Ramp's
"$275B in annualized spend", truncated before the B — and the strict version
makes 22 claims where the naive one made 214. The liveness check passed 140
of 140 while never seeing the 23 postings that had gone, because claims were
emitted for the current corpus only.

And one thing A12 deliberately does **not** change: `remote_status` keeps
abstaining on `lever:spotify`. Measured first — of 85 postings the body
mentions a workplace word for 3, and for 1 of those 3 the body and the field
disagree — so a claim there would rest on one field with nothing to check it
against in 82 of 85 cases, and a check that can only fire on 3 of 85 is close
enough to unfalsifiable to be P-W2. `reports/a12-predicted-effect.txt` says
that is the part of A12 I am least sure is right.

**A13 — two watchers, two boards, two schemes.** The assignment asks for
"two watchers (two boards, or two scoring schemes)" and, if the notes take
posting text, for a demonstration that it is treated as data. `W1` was two
workers over two halves of one corpus with one scheme, and the notes held no
posting text at all. §11's independence argument was an argument; A13 makes
it a measurement: on a shared 20-posting control set, two copies of one
scheme agree **20 of 20**, and two different schemes agree **14 of 20**. The
six disagreements are the only rows in this folder where two workers told me
something one could not have. Notes now carry the posting's own evidence
sentence, escaped so the quarantine delimiter cannot appear inside one, and
the `subprocesses` budget moves 12 → 14 — which §4.1's test will look for a
prediction naming. `reports/a13-predicted-effect.txt`.

**A14 — a third environment, and a test pinned to an accident.** The folder
was run on the macOS host that owns the repository, and the two-write race
tore in **7 of 12** repeats there against **3 of 12** on aarch64 Linux — and
lost two lines in some repeats where aarch64 had always lost exactly one. A8's
conclusion (the race is not determined by the machine) stands and is better
supported; what A8 did not say is that the *rate* differs by environment.

The test I wrote to pin A8 asserted the torn-line count was exactly 1, which
was never A8's prediction — A8 said 1 to 10 — and was a property of twelve
repeats on one host. The first machine that behaved differently broke it.
That is A7's mistake again, in a test instead of a sentence.

Both measurements are kept, named by environment, and
`tools/repeat_unlocked.py` now writes a platform-stamped copy so the next
environment cannot overwrite the last — which is how the aarch64 file nearly
went: the macOS run overwrote it and it came back out of git.
`reports/a14-predicted-effect.txt`, which also records that for this one
amendment the measurement came *before* the prediction, because it was run on
a machine this session cannot drive.

### 15.1 A note on §5's table

§5 lists each step's principal outputs. `plan/plan.json` is what the runner
reads and carries every declared path, including the machine-readable twin
written beside each report (`evidence/memory-diff.json` next to
`reports/memory-diff.md`, `evidence/injection.json` next to
`reports/injection.md`). Where the two differ, the JSON is the authority and
the table is the summary.

---

## 16. What is not in this folder

No real résumé, no contacts, no tracker, no conversation transcripts, no
caches, no credentials. The persona is fictional. Public endpoints only, and
in JS4 not even those: no network at any point. The agent never applies,
emails, messages, or logs in.
