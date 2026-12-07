# INFO 7375 — Job-Search Agent 4: The Plan, the Evidence, and the Memory

Weiting W. (`fall-2026/weiting-w`)

**Layer 4 of my own job-search agent.** The base is
[`fall-2026/weiting-w/js3-filter-tool-score`](../js3-filter-tool-score/) in
this repository. Not the Reallocation Engine, not Lectern.

JS3 was a pipeline: a fixed sequence of calls whose order lived only in
`jobfilter/pipeline.py`. You could read the order; nothing checked it, nothing
declared what each stage was allowed to touch, and nothing stopped a stage
running on an input that had failed upstream.

JS4 replaces that with **a plan the program reads**. The steps, the edges, the
permissions, the budgets, and the condition that must hold on an edge before
the downstream step may start are all data in `plan/plan.json`, and
`plan/runner.py` executes that data. There is no second order anywhere.

## No commit hashes in this file, on purpose

JS2's README told a reader to run `git show --stat ce94b1f`, and that commit
had never reached GitHub — its history was built in a clone that was never
pushed. `FRICTIONAL.md` §0 has the account. So this folder names commits by
the command that finds them rather than by a hash I might transcribe wrong:

```
git log --oneline --reverse --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory
```

## The plan came first, then the premortem, then the code

That command lists, in order:

1. **`JS4: freeze the plan before anything runs`** — `PLAN.md` and
   `.gitignore`, and nothing else.
2. **`JS4: the premortem, before any code in this folder exists`** —
   `workers/premortem.md`, and nothing else.
3. the first commit containing code.

Those three in that order are the only thing that makes the premortem a
premortem rather than a postmortem in costume (`PLAN.md` §1 rule 4, wrong
version P-W3). `tests/test_commit_order.py` asserts it against git rather
than leaving it to this paragraph.

**The amendment protocol was followed in the work and broken in the
bookkeeping.** `PLAN.md` §15 says each amendment is two commits, the document
and the predicted effect first and then the code. Each prediction *was*
written and committed before its code moved — but three of the six document
commits were staged with `git add -A` and swept unrelated code in with them,
and their messages say "No code in this commit", which is false.
`reports/commit-boundaries.txt` is the table, generated from
`git show --name-only`; `FRICTIONAL.md` §12 says what it means and why I did
not rewrite the history to make it look clean.

## Running it

```
cd fall-2026/weiting-w/js4-plan-evidence-memory
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q                      # 228 tests

python3 -m plan.runner --shape-only       # PLAN.md section 7, then stop
python3 -m plan.runner                    # halts at the human gate, exit 2
python3 -m plan.runner --after-signoff    # needs a signed SIGNOFF.md
```

Python 3, standard library only; `pytest` for the tests. No network at any
point, no model, no SDK.

## The plan, as it runs

```
V1 -> C1 -> D1 -> F1 -> I1 -> S1 -> S2 -> S3 -> T1 -> T2 -> V2 -> E1 -> M1 -> M2 -> M3 -> W1 -> W2 -> X1 -> X2 -> X3 -> H1 -> R1
```

22 steps, 40 edges, 9 givens, acyclic and executable. The order is a
topological sort of the edges — change `plan/plan.json` and the order
changes, which is how amendment A4 was verified (it predicted the reorder
before the code moved, and `reports/a4-predicted-effect.txt` names the order
it expected).

**Executable** means four things checked before the first step starts, each
with its own refusal code and its own test: every node reachable from a
declared root (`R-UNREACHABLE`), every input produced upstream or declared as
an external given (`R-NOPRODUCER`), no two steps owning one output
(`R-COLLISION`), and every edge naming a condition that exists
(`R-NOCOND`). `PLAN.md` §7.

**34 conditions were evaluated on the committed run and none failed.** Not 40:
the run halts at `H1`, so the six edges into `R1` are never reached. A report
claiming 40 would be claiming the gate had been passed.

### The frozen plan refused itself, twice

The first thing `plan/shape.py` did was refuse the plan that had specified it.
`R-NOPRODUCER` on `SIGNOFF.md`, because rule 2 had no way to express an input
a human writes. `R-COLLISION` on `memory/facts.jsonl`, because rule 3 forbids
two steps owning one output and §10's memory store is an append-only log that
two steps write by design — §7 and §10 contradict each other and I wrote them
an hour apart. `reports/first-shape-check.txt`, and amendments A2 and A3.

Neither is a bug in the checker. That is the only argument for making the plan
data instead of prose that I can actually demonstrate.

### The counterexample review found before any of it ran

`PLAN.md` §9.1. In the draft, the edge from the planted tool server into the
evidence matrix carried the condition "the transcript is well formed" — and
the planted server satisfies that perfectly, which is exactly what makes it
dangerous. Worse, no edge anywhere asserted that any check had actually
*caught* the plant, so a plan whose four checks were all silently broken would
have run to completion and reported four green rows. Fixed by adding
`at_least_one_check_caught_the_plant`, defined as a check that **passes on the
honest transcript and fails on the planted one**.

## The results

### 1. The evidence matrix over the claims

`reports/claims-matrix.md`. Every claim the agent makes about a posting that I
would act on, the check that supports it, and **why that check fails
differently from whatever produced the claim**. 3,210 claims over 452
postings, 6 checks run.

| claim | the check reads | failed, on honest claims |
|---|---|---|
| `still_live` | a **later** capture of the same board | **23 of 163** |
| `is_new` | an **earlier** capture, and `first_published` | **2 of 157** |
| `location` | the response's other location fields | 0 |
| `remote_status` | `workplaceType`, from the same response | **140 of 210** |
| `work_authorization` | the posting bytes, as a substring test | 0 of 452 |
| `pay` | the character after the figure, and the sentence | 0 of 22 — after **A12**; it was 214 of 214 |
| `score` | a recomputation, and the trace's own sum | 0 of 24 |

Three of those rows are findings about the agent, not about the checks.

**`remote_status`: 140 of 210.** Ashby ships `isRemote` and `workplaceType`,
and for 140 postings the first says `true` while the second says `Hybrid`. A
remote claim built on `isRemote` alone is unsupported for two thirds of the
postings that have the field. `reports/a11-predicted-effect.txt` also records
the reading under which those 140 are not a contradiction — `isRemote` may
mean "has a remote option" — which I cannot settle from the bytes. Either
way it is not a claim to act on.

**`pay`: it was 214 of 214.** Not one pay claim survived its check. Ramp's
company blurb says it automates *"over $275B in annualized spend"*; the
generator took the first currency figure in the body, so for **177 postings
the pay it reported was `$275`** — a payment-volume statistic, truncated
before the `B`. A check that fires on 100% of a claim's instances has not
found edge cases; it has found that the claim was never supported.

Amendment **A12** replaced the generator: a figure must be whole, must not be
a floor, must have a pay word in the same sentence, and must not be in a
sentence about a volume. **22 claims where there were 214**, all from one
sentence shape that two boards print — *"the expected cash compensation range
for this role is $240,000—$320,000"* — and the check now rejects none of
them. 430 of 452 pay claims are `insufficient`.

**`still_live`: it was 0 of 140, and that pass meant nothing.** 23 postings
are listed live by the 2026-10-31 state and absent from the 2026-11-11
response — and the check never saw one of them, because claims were emitted
for the postings in the *current* corpus and the 23 are not in it. The check
was correct and the claim set it ran over was the one that could not
contradict it. This is the same failure as `PLAN.md` §9.1, found one layer
further out, and I would have shipped it as a green row.

**A12** emits claims for the postings the state has and the board no longer
does, so CL1 examines **163** and fails **23** — the same 23
`reports/liveness-diff.md` names.

**And what the shortlist can say after all that: less.** All four shortlisted
postings now report `pay: insufficient` and `still_live: insufficient`. Before
A12 all four had a pay figure, and every one of them was among the 214 the
check rejected. The agent abstains on both of the things I would most want to
know before spending an afternoon on an application. It is more honest than it
was and it is less useful, and those are the same change.

And the one that cost the most to admit: **none of the four shortlisted
postings is on the board I have two captures of.** `still_live` is
`insufficient` for all four. The liveness check cannot be run on a single
posting I would actually act on.

**Abstentions are values.** `insufficient` for 434 of 452 work-authorization
claims and 430 of 452 pay claims. Absence is not denial (JS3's rule E3): 277
postings with a body say nothing about sponsorship and **none of them says
no**. Reporting that as "does not sponsor" would be the most consequential
lie this agent could tell.

**The planted summary.** `evidence/shortlist-summary-planted.json`, which says
so in its own first field, with one error of each kind the assignment names:
a **number** (a posting's score claimed as 99 over an untouched trace that
sums to 8) and a **fact** (a posting called remote whose own trace has no
`isRemote` at all). `CL6` caught the number, `CL3` caught the fact, and the
matrix records which check caught which.

### 1b. The evidence matrix over the scorer's arithmetic

`reports/evidence-matrix.md`. JS3's own MCP server, driven over all 24 scored
postings twice: once honest, once with `planted/server.py`, which wraps JS3's
result builder and adds 5 to the reported `total` while leaving the evidence
trace untouched. Only `total` ever differs between the two transcripts, and a
test asserts that (premortem P4).

| check | honest | planted | |
|---|---|---|---|
| `K1_recomputed_locally` | pass | **fail** | separates |
| `K2_trace_sums_to_claim` | pass | **fail** | separates |
| `K3_spans_are_quotable` | pass | pass | blind to this plant |
| `K4_refuses_what_it_should` | pass | pass | blind to this plant |

**Two of four checks work on this plant. The other two ran.** That is not a
defect — a span check has nothing to say about arithmetic — and the matrix has
two columns so that "four checks ran" can never do the work of "four checks
work".

`K3` is also weaker than it reads: JS3's server returns the sentence but not
character offsets, so containment is checkable only to sentence granularity.
The matrix says so in the row.

At the assignment's literal numbers: `evidence/fixtures/handwritten-42-99.json`
is a fixture I wrote by hand, 42 in the trace against 99 in the claim, and
`K2` catches it. It is a fixture, not a run, and it says so in its own first
field.

### 2. Two memories, and only one of them is about the world

There are two versioned stores, and keeping them apart is the point.

**The seen-postings state — two real days.** `reports/liveness-diff.md`.
Reddit's Greenhouse board, the same endpoint, eleven days apart, both real
responses with hashes checked before the run reads them:

| | version | observed | live postings |
|---|---|---|---|
| day 1 | 1 | **2026-10-31** | 163 |
| day 2 | 2 | **2026-11-11** | 157 |

**23 gone, 17 new, 140 in both.** `163 - 23 + 17 = 157`.

Day 1 is JS1's capture, kept verbatim by JS2 as a fixture with its hash in
JS2's `PROVENANCE.md`; day 2 is JS2's own capture. No simulation and no
seeding — the two days are two days.

**Fresh is not true, with a name.** Posting `7954598`, *Senior Business
Engineer - Ads*. Version 1 holds `live = true`, observed 2026-10-31, written
minutes ago. Version 2 holds `live = false`, because the board's own later
response does not contain it. Without the retraction, `latest()` would still
answer `true`, and a shortlist built from it would send me at a posting that
is not there.

The 23 are **retracted, not deleted**: `seen/<id>/live = false`, with the
reason. Deleting the key would lose that I had seen the posting, and `false`
is neither a missing value nor a zero.

Asked for that key today the store returns a `Stale` wrapper, 26 days past
its `max_age_days`. So it separates two different failures — the value was
*wrong* (the posting had closed) and the observation is *old* — and a store
that tracked only age would have called the wrong value fresh for the eleven
days in between.

**What 23 disappearances are not:** 23 roles filled. A posting can be
unpublished, reposted under a new id, or moved. Nothing here can tell those
apart, and the report says so where the number is.

**The facts store — one set of bytes, two sets of rules.** 96 facts in two
versions: day 1 **replayed** from JS3's committed record of F-v1, day 2
**derived** from a filter run in this process. 8 keys changed and every label
is `rules-changed`, because the four capture hashes behind them are
byte-identical. **That is not a two-day diff, and the report says so.** It is
a true statement about me, and premortem P6 predicted I would present a
tautology as a finding — which I did, until re-reading the assignment made it
obvious that a diff of two rule versions cannot contain a posting that is
gone. Amendment **A9** is that correction; `reports/memory-diff.md` keeps the
rules diff with the label it deserves.

One key in the facts store was retracted for the same reason as the 23: F-v1
had a gate `G3_job_family` that stopped 26 postings, JS3's A1 replaced it, and
the store was carrying 26 forward as current — true by its own rules, false
of both days (**A6**).

**The stale write, rejected on both stores.** The seen state is the shared
memory the assignment is about, so the rejection is shown there as well as on
the facts store. A second writer holding a head that was current when it read
it tries to mark posting `7954598` live again:

```
head 2 -> 2,   log 983 -> 983 lines,   value still false
```

All three checked, because a store that rejects the call and appends anyway
would pass a check that read only the return value (premortem P5).

**Every fact carries a source** from a closed list of six, with no default:
`measured` for what the capture bytes say, `stated-by-source` for the
employer's own words — a different claim — `replayed` for a record of a run
that cannot be re-executed, then `derived`, `stated-by-me`, `claude-said`.
67 of day 2's 76 facts in the facts store are stale by their own declaration:
written today, observed 2026-11-11.

### 3. Two watchers, one notes file — and what agreement is worth

`evidence/workers-locked.txt`. Two worker subprocesses, **two different
boards**, one notes file, an `fcntl.flock` around each append:

- worker 0 watches `ashby:ramp` — 177 postings
- worker 1 watches `lever:spotify` — 85
- both score a shared 20-posting control set from a **third** board,
  `ashby:linear`, so that agreement between them is measurable at all

**302 findings, 302 lines, all parse, none torn.** That is a throughput and a
file-integrity result and nothing more.

Then the control set, three ways:

| | agree | both right |
|---|---|---|
| two copies of one scheme | **20 of 20** | 20 |
| **two different schemes** | **14 of 20** | 14 |
| two copies of a *planted* scheme | **20 of 20** | **0** |

Read down the first column: 20, 14, 20. Down the second: 20, 14, 0.
**Agreement and correctness move independently.** Two copies of one scheme
agree perfectly whether the scheme is right or wrong — same code, same bytes,
same rules, same author — so their agreement measures determinism. The only
row where agreement carried information is the middle one, where the two
workers were not copies: the second scheme is JS3's amendment A4 undone, a
variant JS3 measured and rejected.

All 6 disagreements are postings where undoing the section weighting raises
the total, and in all 6 the unweighted worker is the wrong one. So two
opinions did not split the difference — one was right, and the disagreement is
what said there was something to look at. **That is the whole practical value
of two workers here: 6 rows out of 302.**

What would buy real independence: a second scorer written from the spec by
someone who had not seen mine, over bytes captured on a different day.

**Posting text in the notes, as data.** 282 of the 302 notes carry a sentence
from the posting that produced the finding — the first time posting text
enters the shared file. It goes in through the quarantine renderer's escape,
so the delimiter appears **0** times inside any note, and each record is
JSON-encoded, so a newline or a quote in a posting cannot end a line early.
A test builds a note from a synthetic body carrying both an injection attempt
and the delimiter and asserts the line still parses and the text is inert;
another asserts that no module which touches `notes/` contains `eval`, `exec`
or a subprocess call. A note is read, parsed and counted, and there is
nowhere in this folder for one to be an instruction.

**Premortem P3, triggered on purpose — three record shapes, three
environments:**

| attempt | record | `write` calls per record | aarch64 Linux | macOS 15.6 |
|---|---|---|---|---|
| 1 | ~200 bytes | 1 | **0 of 12** | **0 of 12** |
| 2 | 8192 bytes | 1 | **0 of 12** | **0 of 12** |
| 3 | ~200 bytes | 2 | **3 of 12** | **7 of 12** |

P3 predicted attempt 1 would not tear and it did not — **0 of 48
opportunities** across three environments, two architectures and two kernels.
P3 also predicted attempt 2 *would* tear, at a record padded well past a
4096-byte page, and it did not, anywhere. So the boundary is not the record
size I assumed; it is whether there is a window inside one record, and that
is the one claim here I would make without a hedge.

The two-write race is where it gets interesting. It tore **3 of 12** on
aarch64 Linux and **7 of 12** on macOS, and on macOS some repeats lose
*two* lines where aarch64 lost exactly one, every time, for twelve repeats.
So the machine does not decide the outcome (**A8**) and it does move the rate
(**A14**).

**3 of 12 and 7 of 12 are counts, not probabilities** — one evening
each, nothing controlled for load or core count. JS3's rule, carried forward.
`evidence/unlocked-repeats-aarch64.txt` and
`evidence/unlocked-repeats-macos.txt`, neither edited.

### The amendment I got wrong, and the one that fixed it

The first run on the second machine tore nothing on attempt 3, where the
first machine had torn a record. **A7** concluded from those two runs that the
race was a property of the machine, and replaced the `W2→R1` edge condition —
which had required the race to happen, so nothing downstream of `W2` could
run where it did not — with one that checks the report's verdict claims
tearing *if and only if* some count is non-zero. A test doctors a report to
prove that condition can still fail.

Then the next run on the *same* machine tore a record, and A7's explanation
was wrong: I had drawn a conclusion about a machine from one run on it, inside
an amendment about a non-reproducing race. **A8** measured it instead — the
table above — and corrected the claim. Then **A14** found I had made the same
mistake one level down, in the *test* written to pin A8: it asserted the torn
count was exactly 1, which was never A8's prediction and was a property of
twelve repeats on one host. macOS broke it on the first try. A7's prediction file is left exactly as
written, because it is the record of what I believed from two runs; A7's fix
stands, and is better supported by an unreliable race than it was by a
machine-dependent one.

Three runs of `W2` are committed unedited:
`evidence/workers-unlocked-linux.txt` (x86_64, tore),
`evidence/workers-unlocked.txt` (aarch64, this run), and the twelve repeats.
The earliest does not record its platform, because `W2` did not record
platforms until A7.

The tearing in this folder is tearing I engineered, and the nine quiet
repeats are published beside the three noisy ones — reporting only the tears
would have been the dishonest version.

### 4. Injection — posting text is data

`reports/injection.md`. 12 patterns over 295 bodies and all 452 titles:
**0 hits.** A scan that finds nothing is a result. It does not establish that
the scan works — a test on the synthetic posting does that — and it does not
establish that a careful attempt would be caught. The defence is not the scan;
it is that nothing in JS4 ever sends posting text to a model, and
`tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt` asserts
no module imports an HTTP client or a model SDK.

The one place text reaches a prompt is `tools/render_with_quarantine.py`,
which writes the prompt to a file and stops. **The delimiter is the attack
surface**, so the renderer escapes any occurrence of it in the body before
wrapping: a renderer that adds a delimiter and does not escape it has added an
exploit. The synthetic posting carries one, it was escaped, and the rendered
prompt in `evidence/quarantined-prompt.txt` contains the delimiter exactly
twice — the open and the close the renderer wrote.

## The run report does not exist yet, and that is the gate working

`H1` is a node in the graph with capability `human:gate` and no condition on
its incoming edges. The runner reaches it, prints a five-item checklist, and
exits 2. `R1` — which writes `reports/run.md` — cannot run until `SIGNOFF.md`
names a commit.

`SIGNOFF.md` in this folder is **unsigned**. It follows the assignment's
template — *Checked*, *How*, *Not checked*, *Not claiming*, *Signed or
withheld* — and adds the driver's-seat table. The *Checked* column that only
a human can fill in is empty, the *Not checked* list has six real entries,
and the signature line is blank. So `reports/run.md` is absent, and
`evidence/signoff-refused.txt` has the runner refusing twice: once with no
sign-off file, once with a sign-off that names no commit.

Two things `SIGNOFF.md` says that are worth reading before the rest of this
file. **"By a test I wrote before reading Claude's code": none** — every test
here was written by the model they test, and `FRICTIONAL.md` §15 is the
ledger of what I accepted, modified and rejected out of that. And the last
row of the driver's-seat table, **deciding which check counts as
independent**, is the one judgement that does not move: `CL3` reads
`workplaceType` to check a claim built on `isRemote`, both from the same
response written by the same employer through the same ATS — independent of
the generator, not independent of the source, and nothing in the bytes
settles which of those matters.

I put the gate in the graph rather than in this README because a sentence in a
README is not enforced by anything.

What it does not establish: `--after-signoff` is a flag on a command line.
Nothing here can verify a person typed it, and nothing checks that the commit
named is the commit the person read. The gate makes the human's absence
visible; it cannot manufacture the human's attention.

## Budgets, observed against limit

| budget | limit | observed |
|---|---|---|
| wall clock, whole run | 600 s | under 12 s |
| wall clock, any step | 180 s | under 4 s |
| bytes read | 128 MiB | 53.5 MB |
| bytes written | 16 MiB | 4.0 MB |
| subprocesses | **14** | **14** |
| `tools/call` | 200 | 56 |
| network connections | 0 | 0 |
| model calls | 0 | 0 |

One budget bit. `subprocesses` was 4 (and is 14 now, after A13), the run stopped at `R-BUDGET` in `W1`,
and three of the six numeric budgets turned out to be wrong — including
`wall_seconds_total`, which had been reporting **0 for the entire run**
because the runner enforced it elsewhere and spent nothing against the table
line. Amendment A5, `FRICTIONAL.md` §5.

The rest came nowhere near binding, and `bytes_read` is now twice the
observed figure. A budget that is never approached is not evidence of
restraint; I left the limit loose rather than tuning it to this run's number,
because a limit fitted to a result has stopped being a limit.

`network_connections: 0` means something only because
`tests/test_netguard.py` makes the socket guard refuse a connection five
different ways. The run opened no socket, so the run alone proves nothing
(premortem P2).

## Fourteen amendments, all before the gate

Each has its predicted effect in `reports/a<N>-predicted-effect.txt`,
committed before its code moved, and a test that pins it. Three of the six
document commits also carried code they should not have:
`reports/commit-boundaries.txt`.

| | what changed | found by |
|---|---|---|
| **A1** | rule 1 takes its roots from the plan, not from the graph | premortem P1: the rule as frozen could not fail |
| **A2** | a `human` given, with no hash | the shape check refusing `SIGNOFF.md` |
| **A3** | `appends` beside `outputs`; `R-APPEND` | the shape check refusing the memory store |
| **A4** | the 42/99 fixture verified before use; the workers' notes files declared | writing the steps |
| **A5** | three budgets were wrong, one was decorative | the first full run |
| **A6** | a key a later day stops producing is retracted, not carried forward | a test pinning a number I expected |
| **A7** | the `W2→R1` condition no longer requires a race to reproduce | running the folder in a second Linux environment |
| **A8** | A7's *explanation* was wrong; the race is not determined by the machine. Measured over 12 repeats | the next run on the same machine, which tore |
| **A9** | the two-day memory becomes two *real* days: the seen-postings state over 2026-10-31 and 2026-11-11 | re-reading the assignment, which asks for a posting that is gone |
| **A10** | §4.1 says who may change a budget, and a test walks git to check the protocol was followed | re-reading the assignment: "budgets and who can change them" |
| **A11** | the matrix is about the *claims*, not only the scorer's arithmetic | re-reading the assignment, a third time |
| **A12** | the pay and liveness generators were wrong; the checks found them | `reports/a11-observed.txt` |
| **A13** | two watchers of two *boards*, a second scoring scheme, notes that hold posting text as data | re-reading the assignment, a fourth time |
| **A14** | a third environment; and a test I had pinned to one machine's accident | running it on the macOS host that owns this repository |

Four of A5's five predictions held and one was wrong — `bytes_read` landed
*below* the range I committed to, in the direction I had not written a clause
for. `reports/a5-observed.txt`. A6's six predictions all held, including the
one I had flagged as unverified by hand.

A7 exists because the folder was run on a second machine, which is the only
way those defects were going to be found. **A8 exists because A7 was wrong**,
one hour after it was written, and the thing that caught it was running the
same command twice.

**A9, A10, A11, A12 and A13 exist because I re-read the assignment.** Not
because of the premortem, not because of the review, and not because of a
test. `FRICTIONAL.md` §14 has the table of what I had built against what was
asked for. I built an apparatus for proving the plan came before the code,
and the thing I was least rigorous about was reading what the plan was
supposed to contain.

## Not claiming

- **The permission table is not a sandbox.** It is a declaration checked at
  one door (`PLAN.md` §3), and `W1`/`W2` start subprocesses that walk around
  it.
  `tests/test_steps_use_caps.py::test_a_subprocess_is_outside_this_door_and_the_test_says_so`
  asserts the gap is real rather than letting you assume it is not.
- **Nothing checks that a step wrote only what it declared.** A4 made the
  declarations honest, not enforced.
- **The chain of custody starts at JS2's disk**, not at the four boards. JS2
  saved no headers and no signature.
- **`K3` and `K4` say nothing about the number.**
- **Two workers are not two opinions.**
- **The filter underneath is barely distinguishable from "no".** JS3 measured
  it on held-out labels I wrote blind: the filter agrees with **21 of 21**,
  and a filter that rejects every posting without reading it agrees with
  **20 of 21**. On the training half the filter is *worse*, 18 against 19.
  Only 3 of 42 decided labels were `yes`. JS4 wraps that filter in a plan, an
  evidence matrix and a versioned memory, and none of it makes the filter
  better. It makes the filter's behaviour legible, which is a smaller and
  different thing.

## Where things are

| | |
|---|---|
| `PLAN.md` | the plan, frozen before the run, with the review and the six amendments |
| `workers/premortem.md` | eight predictions, committed before any code here existed |
| `FRICTIONAL.md` | what went wrong: seventeen sections, a verdict on each of the eight premortem items, the ledger of what I accepted and rejected from Claude, and the traceability table |
| `SIGNOFF.md` | the assignment's template, a *Not checked* list of six, and the driver's seat — unsigned |
| `SOURCES.md` | every byte and where it came from |
| `plan/plan.json` | the plan as data |
| `reports/` | the evidence matrix, the liveness diff, the rules diff, the injection scan, the predicted and observed effects, the commit-boundary table |
| `evidence/` | hashes, corpus, decisions, both tool transcripts, the stale write, both unlocked-worker runs, the quarantined prompt, the sign-off refusals, and one log per invocation mode |
| `memory/facts.jsonl` | 96 facts in two versions: rules, buckets, board counts |
| `memory/seen.jsonl` | 983 lines: the seen-postings state over two real days |
| `notes/` | what the workers wrote, locked and unlocked |
| `tests/` | 228 tests |
