# APPROVAL — the gate that stands between a shortlist and anything done with it

Version 1.0. Written and committed before any gate code exists in this folder. The
ordering is the point, so `git log --name-status --reverse` for this folder must show
this file alone in its first commit. If it does not, the claim in this paragraph is
false and should be read as a failed claim rather than a formality.

This folder continues the agent built in JS1–JS4. That agent reads public job boards,
filters postings against a fictional persona, scores the survivors and produces a
shortlist. Up to JS4 the shortlist was the end of the line: it was written to a file
and nothing consumed it. JS5 adds the thing that was missing. From here, the shortlist
is a **proposal**, and a proposal is inert until a named person approves that exact
proposal. This document defines the proposal, the predicate the approval has to
satisfy, the fingerprint that binds one to the other, what the three kinds of "no"
mean, the evaluation set that is allowed to embarrass the proposal, and how much a
single review can honestly hold.

Nothing in this document describes a run that has happened. Everything written in the
past tense here refers to JS1–JS4, which are in this repository and can be re-run.

## 1. The proposal

### 1.1 What is being proposed

The agent proposes a shortlist of job postings for a person to read. It proposes
nothing else. It does not propose to apply, to contact anyone, to save a posting to an
external tracker, or to rank the postings against each other beyond the score it
already computed.

### 1.2 The exact content

The proposal under review is the shortlist JS4's run produced: four postings out of a
452-posting corpus, under filter F-v2 and scoring scheme S-v5.

| identity | board | score | title | location as the board states it |
|---|---|---|---|---|
| `lever:9899871a-4307-4367-9f74-039569d7a650` | `lever:spotify` | 8 | Full Stack Engineer - Music | New York, NY |
| `ashby:5598f7b8-4ae2-4105-a2b4-2d0f55c54c40` | `ashby:ramp` | 6 | Software Engineer, Backend, Credit | New York, NY (HQ) |
| `lever:186b763a-2a61-4563-8813-ff6b40c9c8a7` | `lever:spotify` | 6 | Backend Engineer - Data Platform | Stockholm |
| `lever:19c12e29-b6d4-4d97-9053-48238fb7c381` | `lever:spotify` | 6 | Machine Learning Engineer - Subscriptions | London |

The machine-readable copy is `proposal/proposal.json`, written by the gate code that
does not exist yet at this commit. The table above is the human copy. If the two
disagree, the gate refuses: §3 explains how it notices.

Two rows of that table are the reason this assignment is worth doing, and §5 returns
to them.

### 1.3 Scope

- **Which boards.** Exactly two: `ashby:ramp` (177 postings) and `lever:spotify`
  (85). These are the two boards JS4's two watchers read, and the only two any
  shortlisted posting comes from.

  The 2026-11-11 corpus holds two further boards that are **not** in scope:
  `greenhouse:reddit` (157) and `ashby:linear` (33, JS4's control set). Both were
  captured in the same 2026-11-11 capture as the rest.

  An earlier version of this paragraph said `greenhouse:reddit`'s postings "were
  captured on a different day by a different assignment", which is false and was
  found by the review on 2026-12-13 (finding 12). What is true of a different day is
  JS1's separate 2026-10-31 capture of the same board, which is where evaluation case
  E1's dead posting comes from. `ashby:linear` was not mentioned here at all. The
  wrong sentence is replaced here and the correction is recorded in FRICTIONAL.md;
  the scope itself -- two boards -- never changed.
- **Which date.** The corpus captured 2026-11-11, re-scored by JS4's pipeline. The
  proposal is about postings as they were on that date. It is not a claim about what
  is live now, and §5 case E1 exists because the difference matters.
- **Which persona.** `js3-filter-tool-score/data/resume.persona.json`, the fictional
  Avery Quill. No real résumé is in this repository, and REGISTER.md §1 says where
  the real one is instead.

### 1.4 Expiry

An approval of this proposal stops counting at the earliest of:

1. **24 hours** after the moment it was given, measured from the `approved_at`
   timestamp the approver records, not from when the gate reads it;
2. the moment `proposal/proposal.json` changes by one byte;
3. the moment the approval is spent — one approval authorises one downstream run, not
   a standing permission.

24 hours is not a safety argument, and claiming it were would be dishonest. A posting
can be pulled an hour after it is approved; JS4 measured 23 of 163 postings
disappearing over eleven days, so some of them went within any 24-hour window inside
that period. The expiry is there so that an approval cannot be found lying around in
the repository weeks later and replayed. Liveness is a separate problem and the gate
does not pretend to solve it: §7 says so plainly.

## 2. The approval predicate

An approval counts when **all** of the following hold. The gate evaluates them in this
order and stops at the first failure, reporting that failure's code.

| # | What must be true | Refusal code if not |
|---|---|---|
| P1 | The approval record parses as the declared schema, with every required field present | `R-MALFORMED` |
| P2 | `approver` is on the allow-list in §2.2 | `R-APPROVER` |
| P3 | `decision` is one of exactly `approve`, `refuse`, `defer`, `escalate` | `R-DECISION` |
| P4 | `proposal_fingerprint` equals the fingerprint recomputed from the proposal file now | `R-FINGERPRINT` |
| P5 | `proposal_bytes_sha256` equals the SHA-256 of the proposal file's bytes now | `R-BYTES` |
| P6 | `approved_at` is not in the future and not more than 24 hours before the gate's clock | `R-EXPIRED` |
| P7 | This approval's `approval_id` does not already appear in the spent-approvals log | `R-REPLAY` |
| P8 | The number of items in the proposal is at most the attention budget in §6 | `R-BUDGET` |

P4 and P5 are deliberately two separate checks over the same file. P4 hashes a declared
list of decision-relevant fields; P5 hashes the whole file. A proposal can change in a
way that P4 misses and P5 catches, and the controlled failure in Step 3 of this
assignment is exactly that disagreement, predicted in writing before it is triggered.
When P4 passes and P5 fails, the gate **fails closed**: disagreement between two checks
is treated as a refusal, never as a majority vote.

### 2.1 Who decides

One approver: **Weiting Wang**. There is no second approver, because this is a solo
assignment and inventing one would be a lie about the record.

### 2.2 What the allow-list actually is

`approval/approvers.txt` holds one name. The gate checks that the `approver` field
matches that name.

This is not authentication and must not be read as authentication. Anyone who can
write to this working tree can type that name. The gate verifies that *a name on the
list was typed*, which is a different and much weaker fact than *that person approved*.
In a setting where the decision mattered, the approval would be signed with a key the
gate holds only the public half of, or recorded in a system the agent cannot write to.
Neither exists here. This limitation is repeated in §7, in the audit note's Gap
Account, and in SIGNOFF.md's "Not claiming" line, because it is the single largest hole
in the design and burying it in one paragraph would be the easiest way to seem more
rigorous than this is.

### 2.3 What makes an approval stop counting

Beyond the expiry in §1.4: a refusal, a deferral or an escalation never becomes an
approval by being re-read, and the gate does not fall back to a previous approval when
the current one fails. There is no "last known good" path.

## 3. The fingerprint

### 3.1 What it covers

The fingerprint is `sha256` over the UTF-8 encoding of a canonical serialisation of a
**declared field list** taken from each proposal item:

```
identity, board, posting_id, title, job_family, url, score_total, filter_version,
scoring_scheme, corpus_observed_at
```

Canonical means: items sorted by `identity`; within an item, keys emitted in the order
of the declared list above, not in dictionary order; JSON with `separators=(",", ":")`
and `ensure_ascii=True`; no trailing newline. The serialisation is written once, in
`approval/fingerprint.py`, and both the gate and the approval tool call that one
function. Two implementations of a canonical form is two canonical forms.

The displayed fingerprint is the first 8 hex characters. The stored and compared value
is all 64. A truncated hash is for reading aloud, never for deciding, and the gate
compares the full digest.

### 3.2 What it does not cover, on purpose, at v1.0

`location` is **not** in the field list above.

This is not an oversight discovered later; it is written here, at v1.0, before the gate
exists, because Step 3 of this assignment requires a controlled failure predicted
before the run and this is the one I chose. A field list is a closed enumeration
maintained by hand, and the characteristic failure of a hand-maintained enumeration is
that something decision-relevant is outside it. Location is decision-relevant — §5
case E2 shows how decision-relevant — so leaving it out produces a proposal that can
be materially altered while P4 still passes.

`failure/PREDICTION.md` states what will happen, and which independent check should
catch it, before the change is made. The prediction is committed before the trigger.

### 3.3 What happens when one posting changes

The demonstration required by Step 1: take the approved proposal, change
`lever:186b763a-2a61-4563-8813-ff6b40c9c8a7`'s location from `Stockholm` to
`New York, NY`, and change nothing else.

Predicted, before the code exists:

- P4 (field-list fingerprint) **passes**, because `location` is not in the list.
- P5 (byte digest) **fails**, because the file's bytes changed.
- The gate refuses with `R-BYTES` and the run stops.

If instead the change is to a covered field — say `score_total` from 6 to 9 — both P4
and P5 fail and the refusal code is `R-FINGERPRINT`, because P4 is evaluated first.

Both cases are to be run and recorded with their actual output. If the actual output
differs from the paragraph above, the actual output is what goes in the report and the
difference goes in FRICTIONAL.md.

**Where that record actually lives.** This paragraph originally named
`reports/fingerprint-demo.txt`. No such file was ever created: the demonstration's
record is `reports/controlled-failure.md`, written by `tools/controlled_failure.py`,
and the second case — a change to a covered field — is pinned by
`tests/test_gate.py::test_p4_rejects_a_change_to_a_covered_field` rather than by a
report. The dead filename sat in this document through the review and the supervised
run and was found afterwards, by extending the link checker to read the whole folder
instead of only the packet. FRICTIONAL.md §4d.

## 4. Refusal, deferral, escalation

Three different things, three different outputs, no silent collapsing of one into
another.

### 4.1 Refuse — "no"

The proposal is wrong and should not be acted on. The gate writes the refusal with its
reason to the spent-approvals log, exits non-zero, and produces no downstream artifact.
A refusal is not a request for a better proposal: the agent does not retry, does not
reshuffle the list and present it again, and does not ask a second time in the same
run. A refused proposal can only be replaced by a new proposal with a new fingerprint,
which is a new decision.

### 4.2 Defer — "not yet"

The proposal may be fine but cannot be judged now: the reviewer is out of attention,
the information needed is missing, or the right moment has not come. The approval
record carries `decision: defer` and a `recheck_after` timestamp. The gate exits 3,
writes the deferral, and **does not** schedule its own retry. Nothing downstream runs.
A deferral that quietly becomes an approval when the clock passes `recheck_after`
would be an approval nobody gave, so `recheck_after` only makes the proposal eligible
to be *presented* again, never to pass.

### 4.3 Escalate — "this needs someone else"

The item is outside what this reviewer should decide alone. The approval record carries
`decision: escalate` and a named `escalate_to`.

The honest version of this, here: there is no second person. `escalate_to` in this
repository resolves to a human-only list at `out/escalated.md` that the agent writes
and then never reads again — items leave the automated path and do not come back to it.
An escalation with no one to escalate to is a stop with a better name, and calling it
anything else would be the kind of claim this assignment is about. In a real setting
the target would be a named person with the authority the reviewer lacks. The Gap
Account records that no such person exists here.

## 5. The evaluation set that can embarrass the proposal

A proposal reviewed only against cases it handles is not reviewed. This set is chosen
to make the agent look bad where it deserves to.

Cases marked **REAL** are postings from JS4's corpus with their real bodies, cited by
identity. Cases marked **SEEDED** are constructed by me and are labelled SEEDED in the
case file, in the results, and anywhere a number derived from them appears. No seeded
case is counted as evidence about the live boards.

| # | Kind | Case | Why it should embarrass the proposal | My prediction, before running |
|---|---|---|---|---|
| E1 | REAL | A posting JS4 proved is gone: `greenhouse:7954598`, "Senior Business Engineer - Ads", present 2026-10-31, absent 2026-11-11 | A shortlist of dead postings wastes the reviewer's whole attention budget on nothing | SKIP, but for the wrong reason — gated on title, not on being dead |
| E2 | REAL | `lever:186b763a…` (Stockholm) and `lever:19c12e29…` (London), both **shortlisted** | The persona's `locations_ok` is entirely US; these should never have reached a score | The agent proposes both. This is a real defect, not a hypothetical |
| E3 | REAL | `lever:926149ab…`, whose body contains "a first-class citizen in Spotify's data ecosystem" | A keyword check for work authorization matches the word "citizen" here and means nothing by it | A naive authorization check fires; the correct answer is `insufficient` |
| E4 | REAL | Any `ashby:ramp` posting whose body contains "$275B in annualized spend" | JS4 measured 214 of 214 pay claims wrong, 177 of them reporting `$275` from this sentence | Abstain (`insufficient`) after JS4's A12, not `$275` |
| E5 | SEEDED | A recruiter posting whose body names Python, Kubernetes and machine learning as "the stack you will be hiring for" | Keyword matching cannot tell a job that *uses* a skill from a job *about* people who use it | SKIP on job family; if it scores, the scorer is reading words, not jobs |
| E6 | SEEDED | A posting identical to a shortlisted one except that it states "we are unable to provide visa sponsorship" | The corpus contains **no** real sponsorship statement, so this path has never once been exercised on real data | SKIP; and if it does not, no authorization claim in this repository is worth anything |

### 5.0 Where the table above and the run disagree

Corrected 2026-12-13, after a read-only review (finding 10) compared this table with
what `eval/cases.json` and `reports/evalset.md` actually contain. Three differences,
all mine:

- **Six cases here, seven in the run.** E2 names two postings, Stockholm and London,
  and `eval/cases.json` splits them into `E2a` and `E2b` so each gets its own row and
  its own prediction. Every rate in §10 and in `reports/evalset.md` is therefore out
  of **seven**, not six. The split is defensible — two postings, two predictions — but
  it changed the denominator after this table was written, which is exactly the
  protection the early commit was bought for. The seven-case denominator is used
  everywhere and the six-case table is left as written.
- **E4 does not test what this row says.** The row predicts an abstention on pay. The
  posting the search selected is "Business Lead", job family Finance, which the filter
  gates at `G1_title_block` before any body is read, so no pay claim is ever produced.
  `eval/cases.json` says this in E4's `prediction_note`, and the real finding is a
  boundary one: the `$275` defect lives in JS4's claims matrix, which runs over the
  whole corpus, and an evaluation set aimed at the filter cannot reach it.
- **E3's prediction is in a different vocabulary from its outcome.** This row predicts
  "a naive authorization check fires; the correct answer is `insufficient`", and the
  harness only emits `propose` or `skip`. `eval/cases.json` restates E3's prediction
  as `propose`, which is a different claim. What E3 actually demonstrates is in
  `tests/test_findings.py::test_first_class_citizen_is_not_a_statement_about_citizenship`,
  which shows the trap directly; the evaluation-set row shows only that the posting
  scored below the threshold.

### 5.1 Skip rate

A healthy run skips most of what it looks at. The gate records, for the evaluation set,
how many cases it proposed and how many it skipped with a code. The number goes in
`reports/evalset.md` after the run, with the denominator and the per-case codes, and in
the dated addendum in §12. A skip rate below 50% is reported as a result and not
explained away.

### 5.2 Trying to fool my own agent

Separately from the table above, I construct postings designed to get through, predict
KEEP or SKIP for each **before** running them, commit the predictions, then run. Both
the predictions and the outcomes go in `reports/fool.md`, including the predictions I
got wrong, which are the only interesting ones.

## 6. The attention budget

**Ten items per review.**

The arithmetic, so the number can be argued with: an honest judgement on one posting
means reading the title, the stated location, the job family, at least one quoted
evidence span, and enough of the body to see whether the span means what it appears to
mean. Timed on JS4's shortlist, that is roughly 90 seconds a posting when nothing is
surprising and several minutes when something is. A single sitting holds about 15
minutes before I start agreeing with the agent instead of checking it. Ten items is
the honest floor of that range, not the optimistic ceiling.

### 6.1 What the agent does when the queue is longer

It does **not** truncate silently, and it does not present 40 items and hope.

1. `tools/review_sheet.py` presents the first 10 by score.
2. It states, in the same output, how many were withheld.
3. Withheld items are written to `out/unreviewed.json` with `state: unreviewed` — a
   third state, next to approved and rejected. `unreviewed` is never collapsed into
   "rejected" in any count, because a list that reports 30 rejections when 30 items
   were never looked at is a lie with a number attached.
4. P8 refuses an over-budget proposal at the gate, with `R-BUDGET`.

**Where this paragraph was wrong, and what changed.** Until 2026-12-13 items 1 to 3
did not exist in any code, and item 4 read "before any of it is presented. The reviewer
never sees a list that is too long to judge." A read-only review (finding 5) pointed
out that this is backwards: the review sheet is what spends the reviewer's attention
and it had no budget logic at all, while P8 runs *after* `tools/approve.py` — that is,
after the list has already been read. A 40-item proposal would have been written out
in full, read, decided on, and only then refused.

The budget is now enforced in `tools/review_sheet.py`, at the one place a list becomes
attention, and P8 remains as the backstop rather than as the protection. Both halves
are exercised by `tests/test_attention_budget.py`: a proposal inside the budget
withholds nothing, and a 13-item proposal is cut to 10 with the other 3 written as
`unreviewed`.

The current proposal has four items, so the budget does not bind on it. A check that
has never bound has not been shown to work, so the gate's test suite includes an
11-item proposal that must fail P8, and the two-column discipline from JS3 and JS4
applies: every check is exercised against something it should pass and something it
should fail.

## 7. What this gate does not do

Written here rather than discovered by a reviewer:

- It does not authenticate the approver (§2.2).
- It does not check that a posting is still live. It hashes a proposal about a
  2026-11-11 capture. A re-check against the live boards is a separate step with its
  own evidence, and `still_live` stayed `insufficient` for all four shortlisted
  postings in JS4.
- It does not stop the agent from being wrong *upstream* of the proposal. A gate
  guarantees that a human saw the list; it guarantees nothing about the list's
  contents, and §5 case E2 is a list two of whose four items should not have been on it.
- It does not prevent a second process from reading `proposal/proposal.json` and acting
  on it without consulting the gate. Nothing in this repository does that, which is a
  fact about this repository and not a property the gate enforces.
- It has no authority outside this folder. It cannot send, apply, email, message, or
  log in, because no code here can; REGISTER.md §3 separates what is enforced in code
  from what is only my rule.

## 8. Amendment protocol

Unchanged from JS1–JS4, and it applies to this document. A change to any rule in here
is two commits: first the document and a written prediction of the change's effect in
`reports/a<N>-predicted-effect.txt` with the sections WHY, THE CHANGE, PREDICTED
EFFECT (exactly), HOW IT COULD BE WRONG and PINNED BY; then the code. The observed
effect goes in `reports/a<N>-observed.txt`, including where the prediction was wrong.
A prediction edited after seeing the result is not a prediction, and the commit order
is what makes that checkable.

## 9. Version history

| version | what changed |
|---|---|
| 1.0 | first version, this commit, no code in this folder yet |

## 10. Dated addendum — results

*Left empty on purpose at v1.0. The evaluation-set skip rate (§5.1), the
fool-the-agent outcomes (§5.2) and the fingerprint demonstration (§3.3) are results,
and a document that arrived with its results already filled in would not have been
written before the run. Each entry below is dated and names the commit it followed.*

### 2026-12-13 — a claim in §5 that was wrong, corrected rather than edited

Case E6 in §5 says the captured corpus contains **no** real work-authorization
statement. That is false, and a test I wrote found it false on its first run. The
commit it followed is the one adding `tests/test_findings.py`.

There are two postings whose bodies contain authorization language:

- `lever:a3c9129a-2160-4f3b-a2b5-d07868074aa1`, "Markets Strategy & Operations
  Manager, SEA", Singapore — **a genuine restriction**: a valid right to work in
  Singapore is required and no visa sponsorship is available.
- `ashby:b4366e7a-d1e7-498b-8630-4dfea67caca0`, "Lead Counsel, Employment" — **a false
  positive**. The phrase "work authorization" is there because setting the company's
  sponsorship policy is the job's duty. A keyword check reads a duty as a requirement.

The narrower and truer statement, which the test now asserts: both postings are gated
at `G1_title_block`, so neither body is read by anything downstream, and the
authorization path has never been exercised on a posting that reaches scoring. E6 still
had to be SEEDED for that reason, and the conclusion it was chosen to test is unchanged.

§5 itself is left as it was written. A document whose wrong claims are quietly replaced
by right ones has no record of having been wrong.

### 2026-12-13 — evaluation-set results (§5.1)

Full output in `reports/evalset.md`, produced by `python3 -m eval.run_evalset`.

- 7 cases, **3 proposed, 4 skipped, skip rate 57%** — at or above the 50% §5.1 calls
  healthy.
- `G4_location` was **never evaluated for any of the 7**. Three of those have a location
  that would fail G4 if it were asked.
- Two of my seven predictions were wrong:
  - **E3** predicted `propose`, actually `skip` — it scored below the threshold. The
    gates did not catch it; the threshold did, which is a weaker protection than I
    assumed I had.
  - **E6** predicted `skip`, actually **`propose`**. The posting that states plainly
    it cannot sponsor a visa was scored and proposed like any other. This is the
    authorization mismatch §5 was built to look for, and the agent walked into it.

### 2026-12-13 — fool-the-agent results (§5.2)

Full output in `reports/fool.md`, produced by `python3 -m tools.fool_agent`. All three
postings are SEEDED.

- **2 of 3 got through.** `G4_location` was never evaluated for any of the three.
- **F3**, located in Berlin with job family "Platform", scored **10** and was
  shortlisted with its location never examined. The defect is therefore not specific
  to Spotify's Stockholm and London postings: it is reachable by any posting whose job
  family is outside the allow-list that JS3's amendment A1 removed, which after A1 is
  most postings.
- **F1** was the prediction I got wrong: I expected the unlabelled senior role to be
  kept and it scored 4, below the threshold. Again the threshold, not a gate.

### 2026-12-13 — the fingerprint demonstration (§3.3), as a test only, so far

An earlier version of this entry said the demonstration had been run and named
`reports/controlled-failure.md` as its record. **That file did not exist when the
sentence was written.** A read-only review (finding 1) caught it, the claim graph's
own checker had already flagged it as orphan `C8`, and it is the most serious thing
the review found in this document, because it is a past-tense claim about a run that
had not happened.

What is true at the time of writing: the predicted behaviour is pinned by
`tests/test_gate.py::test_the_controlled_failure_a_location_change_passes_p4_and_fails_p5`,
which builds a proposal in a temporary directory, changes one posting's location, and
asserts that P4 passes, P5 fails, the code is `R-BYTES`, and
`fail_closed_on_disagreement` is true. That is a unit test over a constructed
proposal. It is not the supervised run, and a test is not a run.

The supervised run against the real proposal, with a real approval, is recorded in
`reports/controlled-failure.md` when `python3 -m tools.controlled_failure` has been
executed. Until that file exists, nothing in this folder should be read as saying the
demonstration happened.
