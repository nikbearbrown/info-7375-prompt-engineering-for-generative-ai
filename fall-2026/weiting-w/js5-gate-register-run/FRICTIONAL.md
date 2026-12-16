# FRICTIONAL

What went wrong while building this, in the order it went wrong. Each entry names what
pinned it, so a reader can check rather than take my word.

## 1. The dead posting was not in the corpus, which was the point

`eval/build_cases.py` failed on its first run with `case E1: identity
greenhouse:7954598 is not in JS4's corpus`. E1 is the dead-posting case: a posting live
on 2026-10-31 and gone by 2026-11-11. Its absence from the 2026-11-11 corpus **is** the
case, and I had written the loader to read every case from that corpus.

The error was the correct answer to the wrong question. Fixed by reading E1 from JS4's
day-1 capture instead, with the reason written into the source where the identity is
pinned. Pinned by: `eval/build_cases.py`'s `E1_IDENTITY` comment, and the case's
`source` field in `eval/cases.json`.

## 2. A test I wrote caught a claim I had written

APPROVAL.md §5 case E6 said the captured corpus contains **no** real work-authorization
statement. I had grepped for visa language, found only false positives, and wrote the
claim. `tests/test_findings.py` then asserted it and failed on its first run with two
postings.

One is genuine — a Singapore posting requiring the right to work there and stating no
sponsorship is available. One is a false positive of a different kind: an employment
counsel role whose *duty* is setting sponsorship policy. Both are gated at
`G1_title_block`, so neither body is read by anything downstream, which is a narrower
and truer version of the same point.

The claim is corrected in APPROVAL.md §10 and §5 is left as written, because a document
whose wrong claims are quietly replaced has no record of having been wrong. Pinned by:
`tests/test_findings.py::test_the_corpus_contains_exactly_one_real_authorization_restriction`,
and the commit whose message says the test found it.

## 3. Two predictions revised before running, one that should not have been

`eval/cases.json`'s predictions were written before the gate code. Two were revised
before the run, both after reading the posting the search actually selected rather than
the one I had assumed: E1's source (entry 1 above), and E4, which turned out to be a
Finance role the filter gates before any pay claim is made. Predicting `propose` for a
posting I could already see would be gated would have been manufacturing a wrong
prediction, which is worse than being wrong.

What I did *not* fix in time: E2 names two postings and the case file split it into E2a
and E2b, changing the denominator from six to seven after APPROVAL.md §5 was committed.
That is the protection the early commit was bought for, and I spent it. Recorded in
APPROVAL.md §5.0 rather than smoothed over. Found by the reviewer, finding 10.

## 4. Two of my own link citations were wrong

`packet/linkcheck.py` opened every "contains" citation on its first run and rejected
six. Four were relative paths one level short — `../js3-...` from inside `packet/`,
which resolves inside the JS5 folder. One named `jobfilter/scorer.py` where the file is
`jobfilter/score.py`. A link checker that only resolved paths would have passed the
first four and silently accepted the fifth as a broken link rather than a wrong claim.

Pinned by: `reports/linkcheck.md`, which reports its own remaining failures rather than
hiding them.

## 4a. A test was manufacturing a record

`review_sheet.py` overwrote one file, so building the narrowed proposal would have
destroyed the sheet read before refusing the first one. Fixed by also writing
`out/review_sheet-<short fingerprint>.md`.

That fix then caused a worse thing, which I found by looking at what `out/` contained
after a test run rather than by being told: `tests/test_attention_budget.py` feeds the
tool a 13-item padded proposal, so it was leaving behind
`out/review_sheet-6b63c2fc.md` — a stamped sheet that looks exactly like a real
reading of a proposal nobody ever proposed, sitting in the one directory whose whole
job is to be a trustworthy record. For a few minutes I thought the fingerprint was
machine-dependent, because the Mac and the container had produced different stamps for
the same proposal; they had not, and the extra file was the test's.

The helper now removes any stamped file the run did not already have. Pinned by:
`tests/test_attention_budget.py::_run_review_sheet`.

## 4b. The command sequence I published did not work

Before handing the supervised run over, I rehearsed the exact command block from
`README.md` in a throwaway copy of the folder instead of assuming it worked. It did
not.

`approval.gate --run` records the approval as spent, and `tools/controlled_failure.py`
asks the gate about the untouched proposal as its own step 1 and requires `APPROVED`.
With `--run` before it, step 1 returns `REFUSED / R-REPLAY` and the script stops
without triggering anything — so `reports/controlled-failure.md` would have been
written as an aborted run and claim `C8` would have stayed an orphan. The predicates
were all working correctly; the *order I published* was wrong.

Fixed three ways: the block now reads approve, `--check`, the demonstration, `--run`,
with the reason written next to it; the script prints a specific explanation when it
sees `R-REPLAY` rather than a generic "stopping here"; and two tests pin the behaviour
so the order cannot drift back —
`test_an_approval_consumed_by_run_cannot_be_reused_by_the_failure_demo` and
`test_check_does_not_consume_an_approval`.

Writing the second of those exposed a third thing. `gate.evaluate`'s paths were default
arguments (`proposal_path: pathlib.Path = PROPOSAL`), and Python evaluates defaults once
at definition, so a test pointing `gate.PROPOSAL` at a temporary directory was silently
read against the real one. It now resolves the module attributes at call time. A test
that passes while reading the wrong file is the same failure mode as a check that never
runs.

And a fourth, in the report itself: §4's conclusion was a hard-coded sentence saying
the posting "moved from Stockholm to New York", while §2 — generated from the actual
change — said New York to Stockholm. The two sections of the same report contradicted
each other, because one was computed and one was written from memory of an earlier
rehearsal. Both are computed now.

## 4c. A help text left behind by its own fix

Making `--approver` required (review finding 6) left the four example commands printed
at the bottom of every review sheet still showing the old form without it. The approver
read the sheet, and anything copied from it would have failed on paste. Caught because
she pasted the sheet back to me and I read the bottom of it, not because a test noticed
— nothing tests printed help text against the parser it describes.

Fixed, with the reason printed next to the commands, and the end-of-sequence ordering
from §4b printed there too so the correct order travels with the instructions rather
than living only in README.

## 4d. The supervised run produced a report citing a file that has never existed

The run finished exactly as predicted, and then I read the report it wrote instead of
only its verdict. Two things in it were false:

- §8 said "`AUDIT.md`'s Gap Account says what that is worth." **There is no
  `AUDIT.md`.** The audit note is `packet/09-audit-note.md`, and the same dead name
  was also sitting in `REGISTER.md` §2 and in `approval/approvers.txt` — written
  early, when I expected a top-level audit file, and never updated when the audit note
  went into the packet instead.
- §7 said `location` is outside the field list "at fingerprint v1.0" and that moving it
  in "raises the version to v1.1". Amendment A1 had already raised it to v1.1 hours
  earlier. The sentence was hard-coded prose in the generator, so it kept asserting a
  version the code no longer had. It now reads `fp.FINGERPRINT_VERSION`.

The reason none of this was caught is the interesting part: `packet/linkcheck.py` read
`packet/*.md` and nothing else. A link checker whose blind spot is "every file outside
one directory" is precisely the kind of check this assignment is about — it had been
reporting 33 links and 28 citations clean while three documents pointed at a file that
has never existed.

It now reads every `.md`, `.txt` and `.py` in the folder and resolves every backticked
filename, with `packet/known_absent.json` holding the names that are referenced on
purpose — sibling-folder files, files the supervised run produces, names quoted
*because* they are wrong — each with a reason, so "deliberately absent" is a visible
declaration rather than a silent exception.

Turning it on surfaced one more thing nobody had noticed: **APPROVAL.md §3.3 promised
that the fingerprint demonstration would be recorded in
`reports/fingerprint-demo.txt`, and that file was never created.** The content went
into `reports/controlled-failure.md`. A broken promise in the specification document,
made before any code existed, surviving the review and the run, found by a checker
written to catch a different broken reference.

## 4e. I overwrote a captured record, and then falsified one

Two separate things, in the one file whose entire purpose is to hold captured output
instead of remembered numbers.

**First, a sync deleted a capture.** `reports/environments.txt` gained its second block
— the Linux VM on the Mac — by being appended to on the Mac. The next time I pushed the
folder from the container, the tar overwrote it and block 2 was gone. I had written a
`cp` guard for exactly this and it did not help, because by then I had also edited the
file in the container, so the guard preserved the wrong copy. The file sat with blocks
1 and 3 and no 2, and the numbering said so, and I did not notice.

**Second, a bulk find-and-replace falsified a transcript.** Adding five tests took the
suite from 63 to 68, and I updated the count across the documents with a
replace-all. It also rewrote the approver's own pasted macOS output from
`63 passed, 1 warning in 0.45s` to `68 passed, 1 warning in 0.45s` — a line that is a
transcription of someone else's terminal. Nobody ran 68 tests on macOS. I caught it by
grepping the file after the replace rather than by any check, and it is the single
worst thing I did in this assignment: every other error here is a claim that outran its
evidence, and this one is a number changed to agree with a claim.

Both are repaired. Each block now carries the count the suite had when that block was
captured — 68, 61 and 63 — and the file says in its own header that a captured number
is not mine to update. `SIGNOFF.md` row 9 and `README.md` quote all three rather than
one, because one number across three captures taken hours apart is the shape of the
problem.

What should have caught it: nothing in this folder checks that a document's quoted
figures match the file they are quoted from. The claim graph checks that a cited string
is present; it cannot notice that a string was edited into presence. That gap is real
and is not closed.

## 4f. What the timestamps say about the reading, and why there are three approvals

Two things the spent log records that no document would otherwise admit.

**The two decisions on the two proposals were recorded in the same second.**
`approval/spent.jsonl` shows `A-0001` (refuse, the four-item list) and `A-0002`
(approve, the narrowed list) both at `2026-12-14T02:23:20`. The approver pasted the
whole command block at once, so the narrowed proposal's review sheet was printed to
her terminal between them and could not have been read in that second.

`packet/04-plan.md` step 5 says "a decision made without reading is not a decision",
so the honest version is this: the four-item sheet **was** read — it was read closely
enough to be pasted back, and the refusal names the two postings it found — and the
narrowed sheet is a strict subset of it, the same two New York postings with the same
scores and the same evidence spans, which she had already read. Nothing new appeared in
it. So the reading happened, and it happened before the refusal rather than between the
refusal and the approval, and the timestamps cannot show that. `SIGNOFF.md` row 10 now
says which sheet was read when instead of claiming both were read in order.

The general version is uncomfortable and worth keeping: a gate can record that a
decision was made and cannot record that anything was read. One second between two
decisions is visible in the log; ten seconds would not have looked wrong, and would
have been just as insufficient.

**There are three approvals for two proposals.** `A-0003` re-approves the same narrowed
proposal that `A-0002` already approved. The reason is §4d: the first run's report
cited `AUDIT.md`, which does not exist, and a fingerprint version that had already
changed, so the report had to be regenerated by the corrected script — and `A-0002` was
spent, so regenerating required a new decision.

That is not a defect in the record. It is P7 doing its job and charging for it: an
approval authorises one run, I needed a second run, and the cost was asking the approver
again and writing down why. The alternative — reusing `A-0002` — is exactly what
`R-REPLAY` exists to refuse.

## 5. I committed in two repositories and a reviewer read the wrong one

`git am` could not apply my patches on my Mac: another student's file in the repository
is modified in the working tree, which makes `git apply --index` refuse, and the mounted
filesystem also left `.git/index.lock` behind after a timeout. I switched to committing
directly on the Mac and kept the cloud container as a working copy.

The consequence: when the read-only review ran, the packet and the claim graph were
committed on my Mac and **not** in the container clone it read. Its finding 3 —
"untracked, not committed", and therefore the audit note's ordering claim is
unverifiable — was true of what it could see and false of the submitted history. I judged
it genuine as a process finding, because the reason a reviewer read a tree where my
ordering claim was false is something I did.

Pinned by: `git log --name-status --reverse` for this folder on the submitted
repository, which is the only place the ordering claim has ever been checkable.

## 6. The fourteen findings

A read-only Claude review on 2026-12-13 returned fourteen findings. I judged all
fourteen genuine. `packet/09-audit-note.md` §2 is the table of what each was and what I
did; `reports/review-reply.md` is the reply uncut.

The two that cost real work:

- **Finding 1.** Three documents said the controlled failure had been *run* and named a
  report file that did not exist. The claim graph's own checker had already flagged it
  as orphan `C8` and I shipped the text anyway. This is the worst thing in the review
  and it is a past-tense claim about a run that had not happened.
- **Finding 8.** `coverage_gaps` looked only at proposal items, so the top-level field
  `"narrowed"` entered the file in a later commit and escaped the fingerprint with no
  test failure. That is the same failure as the one I designed, arrived at by accident,
  in the same file, a few commits later — and it falsifies `failure/PREDICTION.md`
  §6.1's claim that the recovery "addresses the class rather than the instance". The
  sentence is left standing with the falsification recorded.

## 7. Amendment A1, and a test that refused to be updated

A1 (`reports/a1-predicted-effect.txt`, then the code, then
`reports/a1-observed.txt`) raised the fingerprint to v1.1 so the proposal's top-level
fields enter the digest.

Two things happened that the prediction did not cover. First, nothing in the folder had
ever called `coverage_gaps` with a whole proposal, because `proposal/build.py` checked
coverage one statement before the proposal object was finished — a check in the right
file at the wrong moment, which is a smaller version of the same mistake. Second,
`test_location_does_not_change_the_digest_at_v1_0` opened by asserting the version was
`v1.0`, with the message "must be replaced by the v1.1 test, not edited to agree with
the new behaviour". It failed, as designed. I replaced it and left a comment where it
stood, because a test written to refuse a quiet update should not be quietly updated.

A1's own test-count prediction was wrong: predicted 52, actual 59, because I counted the
tests the mechanism needed and forgot that each new check also needs a case it should
accept. Recorded in `a1-observed.txt`.

## 8. What I accepted, modified, and rejected from Claude

The full version is in `SOURCES.md`. The short version:

**Accepted:** the gate's eight-predicate structure, the two-digest design, amendment
A1's mechanism, all fourteen review findings.

**Modified:** E1's source and E4's prediction (entry 3). The attention budget of ten is
mine, timed on JS4's shortlist. Making narrowing a second proposal with its own
fingerprint, rather than an annotation on the first, is mine.

**Rejected:** closing the `location` fingerprint gap inside A1 — doing it in the same
commit would have destroyed the one ordering claim here that is checkable. And C19,
"because every proposal has to pass the gate, no posting outside the persona's
locations can reach a reviewer", which I kept in the claim graph specifically so the
checker could refuse it and then removed.

## 9. Traceability

| what | how to check it |
|---|---|
| the rule preceded the code | `git log --name-status --reverse -- fall-2026/weiting-w/js5-gate-register-run`; the first commit is `APPROVAL.md` alone |
| the failure prediction preceded the gate | the commit adding `failure/PREDICTION.md` and `eval/cases.json` touches no file under `approval/` |
| the reviewer prediction preceded the review | the commit adding `packet/09-audit-note.md` precedes the commit adding `reports/review-reply.md` |
| A1's prediction preceded A1's code | the commit adding `reports/a1-predicted-effect.txt` contains no `.py` file |
| the exact prompt and reply | `reports/review-prompt.txt`, `reports/review-reply.md`, both dated 2026-12-13 |
| which tests pass, where | `reports/pytest.txt`, `reports/environments.txt` |
| every claim's record | `graph/graph.md` |
| every packet link | `reports/linkcheck.md` |

## 10. What is still wrong at submission

- `G4_location` still does not run for a posting whose job family fails `G3`. The fix is
  in JS3's pipeline and is scoped, predicted and **not made**; `DECISION.md` §2.4 says
  why making it tonight would break the amendment protocol.
- `location` is still outside the fingerprint's field list, on purpose.
- `TOP_LEVEL_IN_MEANING` is another hand-maintained enumeration with the same defect as
  the one A1 patched. The class of failure moved up a level; it did not go away.
- No reviewer, including me, has read the 452-posting corpus. `SIGNOFF.md`'s "Not
  checked" list says so.
