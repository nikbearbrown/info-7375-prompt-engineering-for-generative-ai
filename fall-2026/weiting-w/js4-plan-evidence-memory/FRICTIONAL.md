# FRICTIONAL.md — what went wrong, and the eight premortem verdicts

Weiting W. · JS4 · Job-Search Agent 4: The Plan, the Evidence, and the Memory

Everything here happened. The order is roughly the order it happened in, and
the numbers come from the committed artifacts rather than from memory.

---

## 0. Carried forward and still unfixed: JS2's commit references do not exist

JS2's `README` told a reader to run `git show --stat ce94b1f` and five
similar commands. None of those commits are in this repository; the JS2
folder arrived as a single commit because its history was built in a
container-local clone that was never pushed. JS3's `FRICTIONAL.md` §0 has the
whole account.

It is still not fixed, for the reason JS3 gave: editing a graded submission
after the deadline is worse than leaving a true record of the failure. What
changed instead is the process — JS3 built its commits in the real clone, and
JS4 did the same, so

```
git log --oneline --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory
```

is a command a reader can actually run.

---

## 1. I transcribed a SHA-256 by eye and got one hex digit wrong

Before `PLAN.md` was committed, `PLAN.md` §2.1's table of capture hashes was written by
reading `sha256sum` output and typing it out. The Lever/Spotify row came out
as `…8c3ec9f000454ea0…` where the real bytes hash to `…8c3ec9f000464ea0…`:
`454` for `464`, one digit, in the middle of 64.

Caught by a script that recomputed all four and diffed them against the
table, run before the gate commit. It would also have been caught by step
`V1` on the first run — `R-BYTES`, the whole run refused — which is the
better outcome but a slower one.

The lesson is the same one JS3's `tool-evaluation.md` taught when three
counted-by-eye figures were wrong: **a number I typed is a number I have not
checked.** JS4 generates every hash, count and table figure from the
artifacts.

---

## 2. The frozen plan refused itself, twice, for reasons the premortem missed

`reports/first-shape-check.txt`. The first thing `plan/shape.py` did was
refuse `plan/plan.json`.

**`R-NOPRODUCER` on `SIGNOFF.md`.** Rule 2 recognised two kinds of input:
produced by an upstream step, or an external given with a hash recorded in
advance. `SIGNOFF.md` is written by a human after the run, so it is neither,
and its hash cannot exist when the plan is frozen. The driver's seat is `PLAN.md` §13's
headline and rule 2 made it unrepresentable. → **A2**.

**`R-COLLISION` on `memory/facts.jsonl`.** Rule 3 forbids two steps declaring
one output; `PLAN.md` §10's memory store is an append-only log that `M1` and `M2` both
write by design. `PLAN.md` §7 rule 3 and §10 contradict each other, and I wrote them
about an hour apart in the same document. → **A3**.

Neither is a bug in the checker. Both are the plan being wrong, found by the
first program that read it — which is the only argument for making the plan
data instead of prose that I can actually demonstrate.

---

## 3. A JSON-RPC notification counted as a missing response

First full run, stopped at `R-MATRIX`:

```
[FAIL] T1->E1  transcript_is_well_formed
       requests: 27, responses: 26, missing: [None]
```

`notifications/initialized` has no `id` and expects no reply. The condition
counted it as a request whose response never came and stopped the run.

A real catch of a defect in the condition rather than in the server. The fix
excludes id-less rows and reports `notifications` as its own count, so the
transcript's shape is still fully accounted for.

---

## 4. `pipeline.summary()` has no `corpus` key, and `M2` assumed it did

`KeyError: 'corpus'` in `M2`. JS3's `audit/summary.json` has a `corpus`
block, and I read that file rather than the function that produces it: the
block was added by JS3's CLI, not by `jobfilter.pipeline.summary()`. `F1` now
builds it from `C1`'s output.

Worth recording because the mistake was reading an artifact and assuming it
described a function.

---

## 5. Three of the six budgets were wrong, and one was decorative

`R-BUDGET` in `W1`: `subprocesses: 5 > 4`. → **A5**, and
`reports/a5-predicted-effect.txt`.

- `subprocesses = 4` was reasoned as "honest server, planted server, two
  workers". `PLAN.md` §11 has `W1` run the pair twice and premortem P3 has `W2` make
  three attempts: twelve.
- `bytes_read = 32 MiB` was sized from the size of the corpus. The program
  reads the corpus about twenty times. At the moment the run stopped — step
  13 of 15 — it stood at **98.7%** of the limit and would have blown one step
  later. Both numbers were the same mistake, and fixing them one at a time
  would have hidden that.
- `wall_seconds_total` reported **0 for the entire run**, because the runner
  enforced it with a separate elapsed check and spent nothing against the
  table line. A budget line that always reads 0 looks like restraint and is
  an artefact.

The subprocess budget biting is the only time in four assignments that a
limit I wrote down has stopped my own run. `PLAN.md` §4 says a budget that is never
approached is not evidence of restraint; this is what the other kind looks
like.

---

## 6. A5's third prediction was wrong, and in a direction I had not written a clause for

`reports/a5-observed.txt`. A5 predicted `bytes_read` would land between 38 MB
and 60 MB, and added "if it lands above 60 MB, my model of which conditions
re-read the corpus is wrong". It landed at **34.5 MB**, below the range.

The over-estimate came from assuming every remaining condition touched the
corpus. `W1`'s and `W2`'s conditions read the notes files instead. Four of
A5's five predictions held; this one did not, and the failure mode was the
one I had not thought to describe.

The limit is now about four times the observed figure, which by `PLAN.md` §4's own
standard makes it a loose budget. I left it loose rather than tightening it
to fit this run: a limit tuned to the number a run happened to produce has
stopped being a limit.

---

## 7. The scanner that checks the steps failed on its own documentation

`tests/test_steps_use_caps.py` began as a line-by-line grep for the four
patterns `PLAN.md` §3 names. It failed — on `plan/steps/r1_report.py`, which
writes the sentence *"two of the steps start subprocesses that are outside
that door"*, and on `w1_workers_locked.py`, which writes *"two worker
subprocesses appending to one file"*. The grep matched the word in a report's
prose and called it a filesystem access.

Premortem P8 predicted this test would have **false negatives**. It had false
**positives**, and P8's remedy — widen the pattern list — would have made
them worse. The test now parses the modules with `ast` and looks at call
nodes. It also has a negative control, `tests/fixtures/leaky_step.py`, which
bypasses `Caps` on purpose, because a scanner that has only ever returned
clean has not been tested.

---

## 8. The memory store answered a question it had no business answering

`reports/a6-predicted-effect.txt`. Found by a test I wrote to pin a number I
expected to see, not by the premortem and not by an edge condition.

F-v1 had a gate `G3_job_family` that stopped 26 postings. JS3's amendment A1
replaced it, so F-v2 produces no such key. I expected the two-day diff to
list the key as removed. It listed it as **unchanged, value 26** — because
`latest()` carries the newest value for every key forward and the store had
no way to say "this key no longer applies".

So day 2's snapshot stated a gate count that was current by the store's own
rules and false of both days. `PLAN.md` §10.4 handles a value that is true of an old
world; `max_age_days` cannot catch a value that is true of **no** world,
because it measures the age of an observation and not whether the thing
observed still exists. Wrong version P-W4 said "a memory store that always
answers" and this is the version of it I had not thought of. → **A6**.

The day-1 fact is not deleted. Version 1 really did say 26.

---

## 9. `PLAN.md` §10.4 says 25 days; the artifacts say 26

§10.4 was written on 2026-12-06 and says every measured fact is "written
today, observed 25 days ago". The run that produced the committed artifacts
crossed midnight UTC, so `evidence/memory-diff.json` carries `as_of:
2026-12-07` and every stale fact's age is **26**.

Nothing is wrong except the sentence. The number was a property of when I
wrote the plan, not of the plan, and I had written it as though it were
fixed. `M3` now records its `as_of` date in the artifact and says that the
ages are computed at run time, and
`tests/test_run_results.py::test_every_stale_fact_has_the_same_age_and_it_is_the_run_date`
computes the expected age rather than asserting a constant.

A small thing that is exactly the subject of §10.4.

---

## 10. README.md stated a wall-clock time to one decimal place

`tests/test_readme_claims.py` reads every number back out of `README.md` and
compares it to the artifact it came from. It immediately failed on the budget
table: the README said the run took `4.4 s` and the next run took `4.5 s`.

The test was right and the README was wrong, in a small way that is the same
shape as everything else in this file. A wall-clock reading is not
reproducible to one decimal, and writing it that way claims a precision the
number does not have — the kind of claim that makes a reader trust the next
figure a little more than they should. The README states a bound now (`under
5 s`) and the test asserts the observed figure is under it. The byte counts
are stated to one decimal with a tolerance, because they drift by a few
kilobytes depending on how the unlocked race landed.

Worth the paragraph because the mechanism caught it in the first minute of
existing, which is the argument for having it.

---

## 11. The eight premortem verdicts

`workers/premortem.md`, committed before any code in this folder existed.
Every item gets an answer here, including the ones that were wrong.

| item | prediction | verdict |
|---|---|---|
| **P1** | §7 rule 1 is vacuous and will catch nothing | **reproduced.** `reports/p1-observed.txt`: an orphan step is accepted and placed in the execution order. → A1 |
| **P2** | the socket guard will not fire and I will not be able to tell | **reproduced, then answered.** The run opened no socket, so the run alone proves nothing. `tests/test_netguard.py` makes the guard refuse a connection five different ways; the run's `network_connections: 0` means something because of those tests and not because of the run |
| **P3** | the unlocked append will NOT tear, and tearing will need an engineered record shape | **reproduced on the point, wrong on the mechanism, and the race is unreliable.** Attempt 1 (short record, one write, 295 records, two processes): **0 torn in 12 repeats and in every run on the other machine.** Attempt 2 (padded to 8192 bytes, one write, well past a 4096-byte page): **0 torn, ever** — P3 said this would tear and it did not. Attempt 3 (payload and newline as two `write` calls): **3 of 12, one line each time.** So the boundary is not the page size I assumed, it is whether there is a window inside one record — and whether that window opens is not determined by the machine, which is what A7 claimed and A8 measured. §13b |
| **P4** | the plant-catching check will pass for the wrong reason | **avoided by construction, and then checked.** `planted/server.py` wraps JS3's own result builder instead of copying it, and `tests/test_evidence_checks.py::test_the_plant_is_minimal` asserts that `total` is the only field that ever differs between the two transcripts |
| **P5** | the stale-write test will exercise the easy direction | **avoided.** `M2` reads the head, writes once successfully, then writes again with the old value. All three assertions: rejected, head unchanged (2 → 2), no line appended (94 → 94). `tests/test_memory_store.py` tests the ahead direction too, separately, so it cannot stand in for the behind direction |
| **P6** | the two-day diff will be a tautology I present as a finding | **reproduced, and said out loud.** All 8 changes are labelled `rules-changed`, necessarily, because there is one capture and its hashes are identical across both versions. `reports/memory-diff.md` says the label is determined in advance and that the computation is there for the day a second capture exists |
| **P7** | the per-step budget will measure the wrong interval | **did not reproduce.** `tools/drive.py` waits for the child inside the step, so the measured step duration covers the child's lifetime. Pinned: `tests/test_budgets.py::test_p7_the_step_duration_covers_the_subprocess_lifetime` |
| **P8** | the "no bare file access" test will have false negatives | **did not reproduce as predicted.** No step bypasses `Caps`; both a narrow and a wide pattern list come back clean on real accesses. What the test did have was false **positives** — §7 above. P8 was right that the first version of the test could not be trusted and wrong about why |

Three reproduced, one reproduced partly and was wrong about the mechanism,
two were avoided by building the thing differently, two did not reproduce.
Nothing was deleted, and the one item that needed a plan change got one.

---

## 12. I broke the amendment protocol's bookkeeping three times with `git add -A`

The spine of this series is that a rule change is two commits: the document
and the predicted effect first, then the code. JS1, JS2 and JS3 all rest on
it, and `PLAN.md` §15 restates it.

In the work, it held. Every one of A1–A6's predictions was written and
committed before the corresponding code moved, and
`tests/test_commit_order.py::test_the_predicted_effect_file_is_committed_before_its_code`
checks that against git.

In the bookkeeping, it did not. I staged three of the six amendment document
commits with `git add -A`, which swept in whatever code happened to be in the
working tree. Worse, I had written **"No code in this commit"** in each of
those three messages, so three commit messages in this repository assert
something false.

`reports/commit-boundaries.txt`, generated by
`tools/check_commit_boundaries.py` from `git show --name-only`:

| commit | should contain | actually carried |
|---|---|---|
| `JS4: amendment A4 — the document and the prediction` | `PLAN.md`, `a4-predicted-effect.txt` | **25 code files**: the whole step layer, `memory/store.py`, `planted/server.py`, `workers/worker.py`, four `tools/` modules |
| `JS4: amendment A5 — the document and the prediction` | `PLAN.md`, `a5-predicted-effect.txt` | `plan/conditions.py`, `plan/steps/f1_run_filter.py` — two bug fixes authored earlier |
| `JS4: amendment A6 — the document and the prediction` | `PLAN.md`, `a6-predicted-effect.txt` | A5's own code (`plan/plan.json`, `plan/runner.py`) and thirteen test files |

What is unaffected, and is the claim the folder actually rests on: the two
gate commits are clean. `git show --stat` on the first lists `PLAN.md` and
`.gitignore` and nothing else; the second lists `workers/premortem.md` and
nothing else. A1–A3's shared document commit is clean too.

### Why I did not rewrite the history

Nothing had been pushed, so a rebase was available and would have produced a
folder whose `git log` matched the protocol exactly. I did not do it, for
two reasons.

The first is that the authoring order was already right and the commit
boundaries were not, so a rewrite would have been cosmetic — it would have
changed how the record *looks* without changing what happened. The second is
the one that decided it: JS2's dead commit references were left unfixed
because editing a submission to hide a failure is worse than the failure
(§0), and that reasoning does not stop applying just because this one is not
graded yet.

So the correction is a generated table, a test that pins the count at exactly
three in both directions, and this section. `tools/check_commit_boundaries.py`
exits non-zero while any commit message in this folder claims to contain no
code and contains some.

### What it cost

A reader who takes those three commit messages at face value is being told
something untrue by this repository. The table and the test are the repair;
they are not as good as having done it right, and the thing that would have
prevented it is not a test — it is `git add <path>` instead of `git add -A`.

---

## 13. Running it on a second machine broke it in two different ways

Everything above was built and run in one Linux environment. The first thing
that happened on the second one — the machine that owns this repository,
also Linux, aarch64, glibc 2.35, Python 3.10 instead of x86_64, glibc 2.39,
Python 3.13 — was eleven test failures, from two unrelated causes.

### 13a. A diagnostic that destroyed the evidence it was diagnosing

The first command I ran there was `python3 -m plan.runner --shape-only`, and
it overwrote `evidence/run-log.json` — the committed record of the full run
— with a log containing no steps and no conditions. Eleven tests read that
file and all eleven failed.

`--after-signoff` had the same defect: it is a continuation past the gate, so
its log is a *different* run from the one the folder ships, and it was
writing over it too.

Three invocation modes now write three files: `evidence/run-log.json` (the
plain run, which halts at the gate and is the committed record),
`evidence/shape-log.json`, and `evidence/run-log-after-signoff.json`. `R1`
reads the last of those, since `R1` only ever runs under that flag.

Nothing in the plan would have caught this. A step may write any path inside
its write glob, and the runner's own log is not a step output at all —
`FRICTIONAL.md` §12's open item, met from the other direction.

### 13b. I required a race to happen, and then explained it wrong

The unlocked two-write append tore a record on x86_64 and tore nothing on the
first run on aarch64. Same code, same 295 records, same corpus.

That was a defect in the plan: `PLAN.md` §6's `W2→R1` edge required
`unlocked_run_tore_at_least_one_line`, so on the second machine the run
stopped at `R-PREMORTEM` and `reports/run.md` could never be produced there.
§6.1 had anticipated the non-reproduction and told me to record it rather
than loop — and had not noticed that it made everything downstream of `W2`
conditional on a coin landing a particular way.

**Amendment A7** fixed the condition. It cannot simply be weakened to "the
report says what happened", which is wrong version P-W2, so it now checks the
one thing a machine can check about an honest report: the verdict carries
`TEARING OBSERVED` if and only if some torn count is non-zero, all three
attempts ran with a count each, and attempts 1 and 2 are clean. A test
doctors a report — three zeros and a verdict claiming tearing — and asserts
the condition refuses it.

**Then A7's explanation turned out to be wrong, an hour after I wrote it.**
A7 said "a race is a property of a machine and a moment" on the strength of
one run in each of two environments. The next run on the *same* aarch64
machine tore a record. I had drawn a conclusion about a machine from one run
on it — the error this entire series is about — inside an amendment about a
non-reproducing race.

**Amendment A8** measured it instead. `tools/repeat_unlocked.py`, twelve
repeats, `evidence/unlocked-repeats.txt`:

| attempt | record | `write` calls | tore |
|---|---|---|---|
| 1 | ~200 bytes | 1 | 0 of 12 |
| 2 | 8192 bytes | 1 | 0 of 12 |
| 3 | ~200 bytes | 2 | **3 of 12**, exactly one line each time |

All four of A8's predictions held, including the one it flagged as least
certain. And 3 of 12 is a count, not a probability: one machine, one evening,
nothing controlled.

A7's prediction file is left exactly as written. It is the record of what I
believed from two runs, and editing it to agree with the measurement would
destroy the only evidence that I was wrong. A7's *fix* stands and is better
supported than before — a condition must not require the race whether the
race is unreliable everywhere or absent on one machine.

What has not been contradicted once, in any run on either machine: a single
`write(2)` to an `O_APPEND` file does not tear, at 200 bytes or at 8192. That
is premortem P3's actual prediction.

### 13c. A third environment, and the same mistake one level down

The folder was then run on the macOS host that owns the repository — the
third environment, and the first one this session cannot drive.

| | attempt 1 | attempt 2 | attempt 3 |
|---|---|---|---|
| x86_64 Linux 6.18, glibc 2.39, py3.13 | 0 | 0 | tore (1 run) |
| aarch64 Linux 6.8, glibc 2.35, py3.10 | 0 of 12 | 0 of 12 | **3 of 12**, always 1 line |
| macOS 15.6.1 arm64, py3.14 | 0 of 12 | 0 of 12 | **7 of 12**, 1 or 2 lines |

A8's conclusion stands and is better supported: the machine does not decide
whether the two-write race tears. What A8 did not say is that the machine
moves the **rate**, and more than doubles it here.

**And I had made A7's mistake again, one level down.** A8 predicted "1 to 10
lines". The test I wrote to pin A8 asserted the set of non-zero counts was
exactly `{1}` — a number from twelve repeats on one host, written down as a
property of the race. macOS broke it on the first run. A7 did this in a
sentence from two runs; this was a test from twelve, which is worse, because
twelve feels like enough and is not when all twelve come from one place.

**Third instance of the same shape.** `tools/repeat_unlocked.py` wrote to one
path, so the macOS run overwrote the aarch64 measurement and I recovered it
with `git show HEAD:…`. That is after `--shape-only` and `--after-signoff`
both overwrote the run log (§13a). A diagnostic that destroys the evidence it
is diagnosing, three times, and I did not generalise after the first two.
Both measurements are now named for their environment and the tool writes a
platform-stamped copy.

---

## 14. Five defects found by re-reading the assignment, and what that says

A9, A10, A11, A12 and A13 all came from re-reading the assignment text, not
from the premortem, not from the review, and not from a test. The sequence is
uncomfortable enough to be worth stating in one place:

| what I had built | what the assignment asked for |
|---|---|
| a diff of two **rule** versions over one set of bytes | a two-day diff, and *"a posting your memory lists as live that is gone"* |
| budgets | *"budgets **and who can change them**"* |
| four checks on the scorer's arithmetic | an evidence matrix over *"still live, new, location or remote status, what the employer says about work authorization or sponsorship, pay"* |
| a pay claim that took the first currency figure in the body | a check that *"fails differently from the thing that produced the claim"* — mine did, and it failed on all 214 |
| two workers over two halves of one corpus | *"two watchers (two boards, or two scoring schemes)"*, and posting text in the notes shown to be data |

Every one of those was in the specification the whole time. I built an
elaborate apparatus for proving that the plan came before the code, and the
thing I was least rigorous about was reading what the plan was supposed to
contain. `PLAN.md` §9.0b says a review by the author finds the problems the
author can already see; this is the same failure with the assignment standing
in for the reviewer.

The one consolation is that the apparatus worked once the gap was found: each
of the five went through the two-commit protocol with a prediction first, and
between them they produced the two findings I would most want a reader to
see — the `$275B`-read-as-`$275` pay claim, and the liveness check that
passed 140 of 140 because the 23 failing cases were never submitted to it.

---

## 15. What I accepted, modified and rejected from Claude

Everything in this folder was written in one session with Claude (Opus 5).
Treating that as a footnote would misrepresent it, so here is the ledger.
Commits are named by subject, because this folder names no hashes
(`README.md` says why).

### Accepted, as proposed

- **The gate-first structure**: `PLAN.md` committed alone, then the
  premortem, then code. Carried from JS1–JS3 and proposed again here; I took
  it unchanged, and `tests/test_commit_order.py` is why I can show it.
- **Typed claims with a mandatory basis**, and `insufficient` as a value
  rather than a failure. This is the single idea that made the claims matrix
  possible, and it is JS3's abstention rule applied one layer out.
- **Two columns in every matrix** — honest and planted — rather than one.
  §9.1 is the argument and I did not need convincing.
- **The three memory-store rules**: a mandatory source label from a closed
  list, a rejected stale write, and no accessor that returns a bare value.
- **The retraction** (`value: None`, not a deleted key, not a zero).

### Modified

- **The premortem's remedy for P8 was wrong and I did not take it.** P8
  predicted the "no bare file access" test would have false negatives and
  proposed widening the pattern list. It had false *positives* — it matched
  the word `subprocesses` in a report's prose — and widening would have made
  that worse. Replaced with an `ast` walk and a negative control. §7.
- **The pay check's "not in a company section" rule was dropped after
  measuring it.** It rejected Linear's own compensation sentence, because
  JS3's heading classifier calls that part of a Linear body `company`. It
  cost 15 legitimate claims and caught nothing the cue rule did not. §A12.
- **A7's explanation was replaced by a measurement.** A7 said the unlocked
  race was a property of the machine, from one run in each of two
  environments. A8 ran it twelve times and it is 3 of 12 on one machine.
  §13b.
- **`reports/a10-observed.txt` originally named a commit hash**, which is
  exactly what JS2 got wrong. Rewritten to name the commit by subject.

### Rejected

- **Wiring the seen store into `M3`'s labelling so that `source-changed`
  would appear.** A9's prediction 6 failed, and the obvious repair was to
  make the two stores share a hash so the label could fire. That would have
  been building machinery so that a sentence could be true;
  `reports/a9-observed.txt` says so in those words and the label stays
  unreachable.
- **Emitting a remote-status claim for `lever:spotify`.** The field is there
  and a claim would have been easy. Measured first: of 85 postings the body
  mentions a workplace word for 3, and for 1 of those 3 it disagrees with the
  field. A check that can fire on 3 of 85 is close enough to unfalsifiable to
  be wrong version P-W2, so the claim keeps abstaining. A12 records that this
  is the call I am least sure of.
- **Rewriting history to clean up the three commit messages that say "No code
  in this commit" and contain some.** Nothing had been pushed and a rebase
  was available. §12 says why not.
- **Tightening `bytes_read` to fit the observed figure.** It is now about
  twice what the run uses, which by §4's own standard makes it a loose
  budget. A limit fitted to a result has stopped being a limit.
- **Reporting attempt 3 of the unlocked race without attempts 1 and 2.** The
  tearing is tearing I engineered and the nine quiet repeats are published
  beside the three noisy ones.

### What I could not check about Claude's work

Most of it. 223 tests, all written by the thing they test. `SIGNOFF.md`'s
*Not checked* section is the honest size of that gap, and the *driver's seat*
table is where the division of labour is written down rather than assumed.

---

## 16. Traceability

| | where |
|---|---|
| **commits** | `git log --oneline --reverse --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory`, and `reports/commit-boundaries.txt` for which ones are document-only. No hashes appear in this folder's documents, for the reason in `README.md` |
| **the plan, and every change to it** | `PLAN.md`, with §15's thirteen amendments. Each one is `reports/a<N>-predicted-effect.txt` (the prediction, before the code) and, for seven of them, `reports/a<N>-observed.txt` (what happened) |
| **tests** | `tests/`, 223 of them. Every amendment's prediction names the tests that pin it, in its own `PINNED BY` section |
| **the prompts** | the only prompt this folder contains is the one it renders and does not send: `evidence/quarantined-prompt.txt`, from `tools/render_with_quarantine.py`. **Nothing in JS4 calls a model** — `tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt` asserts no module imports an HTTP client or a model SDK — so there are no model responses to show, and `evidence/claude-responses/` does not exist here as it did in JS3 |
| **the conversation** | not in this repository. The privacy rule keeps transcripts on my machine. What Claude contributed is §15; what each commit contains is its own message and its `Co-Authored-By` line |
| **every run** | `evidence/run-log.json` (the run that halts at the gate), `evidence/shape-log.json`, `evidence/run-log-after-signoff.json`. One per invocation mode, after §13a |
| **every number in `README.md`** | `tests/test_readme_claims.py` reads each one back out of the prose and compares it to the artifact it came from, including the four carried over from JS3, which it checks against JS3's own committed files |

---

## 17. What I did not do, and what it costs

- **The permission table is not a sandbox.** It is a declaration checked at
  one door, and `W1`/`W2` start subprocesses that walk around it. The real
  fix is a subprocess per step with its own mount namespace; I did not build
  it. §3 says so where the table is, and
  `tests/test_steps_use_caps.py::test_a_subprocess_is_outside_this_door_and_the_test_says_so`
  asserts the gap exists rather than letting a reader assume it does not.
- **Nothing checks that a step wrote only what it declared.** A4 made the
  declarations honest; it did not make them enforced. A step could write any
  path inside its write glob and no artifact would notice. This is the next
  thing I would build.
- **`--after-signoff` is a flag.** Nothing can verify a person typed it, and
  nothing checks that the commit named in `SIGNOFF.md` is the commit the
  person read. The gate makes the human's absence visible; it cannot
  manufacture the human's attention. `evidence/signoff-refused.txt` ends on
  this.
- **Two workers are not two opinions.** Same code, same bytes, same rules,
  same author. In the planted run they agreed with each other on **20 of 20**
  control postings and were right about **0**. No arrangement of the same
  code fixes that; a second scorer written from the spec by someone else
  would.
- **The chain of custody starts at JS2's disk.** JS2 recorded no response
  headers and no signature, so nothing here can establish that those bytes
  are what the four boards served on 2026-11-11. `V1` proves the bytes have
  not changed since; that is a different claim.
- **The filter underneath is barely distinguishable from "no".** JS3
  measured it on held-out labels I wrote blind: the filter agrees with 21 of
  21, and **a filter that rejects every posting without reading it agrees
  with 20 of 21**. On the training half the filter is worse, 18 against 19.
  Only 3 of 42 decided labels were `yes`. JS4 puts a plan, an evidence matrix
  and a versioned memory around that filter, and none of it makes the filter
  better. It makes the filter's behaviour legible, which is a different and
  smaller thing.
