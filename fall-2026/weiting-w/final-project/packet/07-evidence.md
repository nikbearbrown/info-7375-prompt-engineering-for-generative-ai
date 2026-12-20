# 07 — Evidence

Every number here comes from a file in this folder. Four kinds of evidence are kept
apart, because they prove different things.

## Commit order (code inspection: `git log`)

| commit | what | why the order matters |
|---|---|---|
| `884d7f91` | 37 cases, the dev/held-out split, my own held-out cases | the tests exist before any code |
| `c67ef993` | `CONTRACT.md`, `packet/06-premortem.md` | the contract and the predicted failure exist before any code |
| `e0a2862d` | `stringwatch/`, `tests/`, demo fixture | code enters the repository third |
| `35c8fa9c` | Amendment A1 (Claude drives the loop), `CONTRACT.md` §11 | written down before the live runs |
| `f2641c98` | 15 hard cases, committed alone | their answers were fixed before any suggester ran on them |

Limit: git shows when files entered the repository, not when they were written. See
[`FRICTIONAL.md`](../FRICTIONAL.md).

## Fixture output (deterministic; anyone can re-run)

**Tests.** `python3 -m pytest -q` → `57 passed` at `e0a2862d` (Linux, Python 3.13; and on my Mac, below). After amendment A1 (the Claude driver, CONTRACT.md §11) and the fixes found in live runs: `67 passed`. After amendment A2 (real projects, CONTRACT.md §12): `69 passed`. After amendment A3 (the audit fixes, §13): `78 passed`. After A2 the dev, held-out and all-cases splits and the wrong versions below were run again as a regression check: same results.

**Evaluation, rule suggester** (`python3 eval/run_eval.py <split>`, run on commit `e0a2862d`):

| split | cases | passed | deliberate failure cases passed | expected findings matched | false positives on clean cases |
|---|---|---|---|---|---|
| dev | 22 | 22 | 5/5 | 14/14 | 0 of 8 clean cases |
| held-out | 15 | 15 | 3/3 | 11/11 | 0 of 5 clean cases |
| my own held-out | 8 | 8 | (none marked) | 7/7 | 0 of 2 clean cases |

Raw: [`eval/results/dev-rule.json`](../eval/results/dev-rule.json),
[`eval/results/heldout-rule.json`](../eval/results/heldout-rule.json),
[`eval/results/heldout_mine-rule.json`](../eval/results/heldout_mine-rule.json).
Held-out and my own held-out were run once, after the code commit, and not changed after.

**Can the evaluation say no?** A perfect score means little if a wrong checker would also
get it, so `python3 eval/wrong_versions.py` runs the same 37 cases against six
deliberately wrong checkers ([`evidence/wrong-versions.txt`](../evidence/wrong-versions.txt)):

| version | passed of 37 |
|---|---|
| real checker | 37 |
| W1 comments scanned as code | 36 |
| W2 no Unity built-in tags | 36 |
| W3 always suggests the closest name | 31 |
| W4 names compared without case | 33 |
| W5 a concatenation read as its first string | 36 |
| W6 verifier off, suggester invents names when unsure | 31 |
| control: same inventing suggester, verifier on | 37 |

Every wrong version fails at least one case. W1, W2 and W5 are each caught by exactly one
case: remove that case and the evaluation could no longer see that mistake.

**Controlled failure** ([`evidence/controlled-failure.txt`](../evidence/controlled-failure.txt)):
predicted in [`06-premortem.md`](06-premortem.md) before any code; triggered with a saved
answer that maps `Hut` to `Hurting`; the verifier rejected it, the report shows `Hut` with
"(no single answer)" and lists the rejected suggestion. Prediction held.

## Hard cases: where the rule cannot answer

The held-out cases are typos, which the rule already fixes. To see whether Claude adds
anything, I approved 15 harder cases before any suggester ran on them (commit `f2641c98`,
[`eval/build_hard_cases.py`](../eval/build_hard_cases.py)):
- 9 renames a Unity developer meets: an old name after a rename or a pipeline change
  (`_Color` vs URP's `_BaseColor`, `_BaseMap` vs `_MainTex`), another tutorial's naming
  (`IsOnGround` vs `IsGrounded`, `Movement` vs `Move`), a plural (`Enemies` vs `Enemy`).
  The right answer is the defined name.
- 6 traps where no defined name is right: a parameter never created (`Roll`), two
  possible answers (`Damaged`: `Hit` or `Hurt`), a layer name used as a tag's name. The
  right answer is no fix.

`Use → Interact` and `Boss → no fix` are my judgement calls, not facts.

| suggester | passed of 15 | right fixes given | wrong fixes given |
|---|---|---|---|
| rule | 6 | 0 | 0 |
| Claude (one call, after G1) | 15 | 9 | 0 |

Every name was reported as an error by both; the difference is only the fix. The rule
fails all 9 renames by giving no fix, which is safe but unhelpful. Claude gave the right
fix on all 9 and gave no fix on all 6 traps. Raw:
[`eval/results/hard-rule.json`](../eval/results/hard-rule.json),
[`eval/results/hard-claude.json`](../eval/results/hard-claude.json),
[`eval/results/hard-claude-raw.txt`](../eval/results/hard-claude-raw.txt); G1 record:
[`eval/results/g1-hard/gate-g1.json`](../eval/results/g1-hard/gate-g1.json). Fifteen cases
written by one person; 15/15 means "no failure seen here", not a rate.

## Real projects (deterministic; needs network to fetch them)

`python3 eval/real_project.py` fetches two complete public Unity game projects at pinned
commits (only the file types Stringwatch reads; nothing from them is committed here) and
runs the rule version on them. Results:
[`eval/results/real-project.json`](../eval/results/real-project.json).

| project | scripts | references read | errors on shipped code | unverifiable | calls not checked | planted typos reported | with right fix |
|---|---|---|---|---|---|---|---|
| Chop Chop (Apache-2.0) | 311 | 37 | 0 | 0 | 15 | 35/35 | 35/35 |
| Boss Room (Unity Companion License) | 204 | 29 | 0 | 22 | 31 | 21/21 | 2/21 |

On Windows with Git for Windows, which includes Git LFS, Boss Room's real `TagManager.asset`
is downloaded: there the run gave 0 findings and 21/21 planted typos with the right fix
([`STRANGER-RUN.md`](../STRANGER-RUN.md), run 2).

Numbers after Amendment A3. Before it, "calls not checked" was 2 and 1, because variable
arguments were dropped silently; now they are listed (13 and 22 of them are variables or
hash ids). Boss Room reads 5 more references, through same-file constants and
`FindGameObjectWithTag`.

- **Shipped code: no false errors.** A released game should have none, and the tool reports
  none. This is the false-positive check; it cannot show recall.
- **Planted typos: recall.** Each reference was broken in turn (two middle letters
  swapped), one at a time, in a fresh copy. All 56 were reported. In Boss Room only 2 got
  a fix, because its `TagManager.asset` is stored with Git LFS: the file on disk is a
  pointer, not the tags and layers. The tool now says those names are `unverifiable` and
  lists the file under "Index incomplete", instead of calling them errors.
- **What the real projects found in the tool**, all fixed under Amendment A2
  (`CONTRACT.md` §12): the budget stopped both runs after 100 of 204 to 311 scripts; the
  LFS pointer caused 16 false errors on Boss Room; `GetMask(new[] { ... })` was not read.
  A bug in the harness itself is in [`FRICTIONAL.md`](../FRICTIONAL.md).

## After the audit (Amendment A3)

An independent review found 21 problems ([`09-audit-note.md`](09-audit-note.md)). Nine
were fixed, each with a test. The review also showed that held-out case `input-01` was
wrong (Unity's Input System ignores case); it was corrected in its own commit.

| check after A3 | result |
|---|---|
| dev | 22 / 22 |
| held-out (rule), with `input-01` corrected | 15 / 15 |
| hard (rule) | 6 / 15, unchanged |
| audit cases, one per scanner fix ([`eval/cases/audit.json`](../eval/cases/audit.json)) | 7 / 7 (each fails on the code before A3) |
| wrong versions | all still caught; W4 (case ignored) now fails 3 cases, not 4, because one of its 4 was the wrong case |

The audit cases were written after the findings, by the same people who wrote the fixes,
so they show each fix works; they are not a held-out test.

## Model output (live Claude, `claude-sonnet-5-5`, 2026-12-19, on my Mac)

Not deterministic: a re-run may choose differently. Saved exactly as it came back.

**Run 1: the driver's answers came back cut off, and the guard stopped the run.**
One legal move, then three answers cut mid-sentence; no move number could be read, three
refusals in a row, exit `refused`
([`evidence/live-run-1-truncated-answers.trace.jsonl`](../evidence/live-run-1-truncated-answers.trace.jsonl)).
Fixed as described in [`FRICTIONAL.md`](../FRICTIONAL.md).

**Run 2: demo project, `--driver claude --suggester claude`** ([`evidence/live-run-2/`](../evidence/live-run-2/)).
- 5 driver choices, all legal, none refused; order chosen: PlayerController, EnemyHit,
  SwordGlow, ask the suggester, write the report. Each with a stated reason in `trace.jsonl`.
- Suggester: `Enemey→Enemy`, `_RimPowr→_RimPower`, `_GlowColour→_Glow_Color`; for `Hut` it
  answered `null` ("could be Hit or Hurt"). The verifier rejected nothing.
- The predicted failure (an invented name) **did not happen live**. It is shown only by the
  replayed answer above.

**Held-out, Claude suggester** (`python3 eval/run_eval.py heldout --suggester claude`, one
call for the split after G1):
15/15 passed, 11/11 expected findings, 0 false positives, 0 suggestions rejected by the
verifier. Its answers matched the rule suggester's on every case. Raw answer:
[`eval/results/heldout-claude-raw.txt`](../eval/results/heldout-claude-raw.txt); scores:
[`eval/results/heldout-claude.json`](../eval/results/heldout-claude.json); G1 record:
[`eval/results/g1-heldout/gate-g1.json`](../eval/results/g1-heldout/gate-g1.json).
On these cases Claude adds nothing over the rule. That is a finding, not a failure: the
cases are typos the rule already handles.

## Human observation

- [`evidence/macos-first-run.txt`](../evidence/macos-first-run.txt): my own run on macOS,
  Python 3.14: 57 tests passed; the demo report matched the one Claude produced on Linux.
- **G1 refused, then approved.** The first G1 request in run 2 showed every line of code
  with its trailing comment (`// planted: typo, should be Enemy`): the answer would have
  been sent to the model, and in a real project comments may hold things that should not
  leave the machine. I refused it
  ([`evidence/g1-refused.json`](../evidence/g1-refused.json),
  [`evidence/g1-refused-request.json`](../evidence/g1-refused-request.json)). Comments are
  now removed before anything is sent (`test_the_snippet_has_no_comments`); the new request
  got a new fingerprint, and I approved that one
  ([`evidence/live-run-2/gate-g1.json`](../evidence/live-run-2/gate-g1.json)).
- **G2 approved** after checking all five findings against the scripts and the defined names
  ([`evidence/live-run-2/gate-g2.json`](../evidence/live-run-2/gate-g2.json)); `report.md`
  now opens with "Reviewed by Weiting Wang".

## What this sample can and cannot show

- 37 + 8 + 15 short, synthetic cases on one fixture I control. They show the checker
  handles these patterns.
- Two real projects, both from Unity Technologies, both well kept. They show the tool does
  not flood a real project with false errors and catches typos planted in real code. They
  do not show how it does on messy projects, or on real (not planted) mistakes: none were
  found. Names defined only in scenes, prefabs or code (`Animator.StringToHash` tables,
  generated input classes) are not read.
- All three splits passed 100%. With 15 and 8 held-out cases, one more failure would move
  the score by 7 and 12 points; the result is "no failure seen in these cases", not a rate.
- My own 8 cases were written after reading the format guide and the list of defined names,
  so they test the same kinds of mistake the other cases do.

## Links out of this document

- `../evidence/wrong-versions.txt` -- contains `W6 verifier off, suggester invents names when unsure`
- `../evidence/controlled-failure.txt` -- contains `Rejected: suggested fix`
- `../evidence/macos-first-run.txt` -- contains `57 passed, 1 warning`
- `../evidence/g1-refused.json` -- contains `"decision": "refuse"`
- `../evidence/live-run-2/report.md` -- contains `**Reviewed** by Weiting Wang`
- `../eval/results/heldout-claude.json` -- contains `"passed": 15`
- `../eval/results/hard-claude.json` -- contains `"fixes_given_and_right": 9`
- `../eval/results/real-project.json` -- contains `"project": "boss-room"`
- `../evidence/review.md` -- contains `G2`
