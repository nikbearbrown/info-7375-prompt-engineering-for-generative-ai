# SIGNOFF.md — UNSIGNED

**This file is a checklist, not a sign-off.** It names no commit, so
`plan/runner.py` refuses to run `R1` and `reports/run.md` does not exist.
That refusal is captured in `evidence/signoff-refused.txt`, and it is the
gate working rather than a gap in the folder.

PLAN.md §13.4 says a sign-off has to name four things. Three of them are
facts about what a person did at a keyboard, and nobody else can supply them.
So the lines below are blank on purpose.

---

## Who wrote what, before anyone signs anything

Everything in this folder was written in one session with Claude (Opus 5),
and every commit says so in a `Co-Authored-By` line. The checklist below was
drafted by Claude. **The answers are not**, and the point of the gate is that
they cannot be.

---

## 1. The commit this signs

> Fill in: `I sign commit <hash>`, using the hash of the commit you actually
> read. Leave it blank and the runner refuses — that is the test.

I sign commit ____________

## 2. Commands I ran myself, and what I saw

| # | command | what I saw |
|---|---|---|
| 1 | `python3 -m pytest -q` | |
| 2 | `python3 -m plan.runner --shape-only` | |
| 3 | `python3 -m plan.runner` | |
| 4 | `python3 -m plan.runner --after-signoff` | |
| 5 | `git log --oneline --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory` | |

Command 5 is the one that matters most, because it is the only check that
`PLAN.md` really was committed before the premortem and the premortem before
the code. Everything else in this folder could be true of a folder that was
written backwards.

## 3. Numbers in README.md I checked against an artifact, and how

| claim in README.md | artifact | how I checked it |
|---|---|---|
| 4 checks, 2 separate the planted server | `reports/evidence-matrix.md` | |
| two workers agreed on 20 of 20 and were right about 0 | `evidence/workers-locked.txt` | |
| 0 injection hits in 295 bodies | `reports/injection.md` | |
| 67 of 75 day-2 facts are stale by their own declaration | `reports/memory-diff.md` | |
| the unlocked append tore only with two writes per record | `evidence/workers-unlocked.txt` | |

## 4. What I am NOT signing off on

> PLAN.md §13.4: "An unqualified sign-off would be the dishonest version."
> This section is the one that makes the other three mean anything. Some
> candidates are already known and listed below; add or remove as you decide.

- [ ] **That the permission table is a sandbox.** It is a declaration checked
      at one door (PLAN.md §3), and `W1`/`W2` start subprocesses that are
      outside that door entirely. `tests/test_steps_use_caps.py` asserts the
      gap exists.
- [ ] **That the captures are what the four boards served on 2026-11-11.**
      The chain of custody starts at JS2's disk. PLAN.md §9.3.
- [ ] **That `K3` and `K4` check anything about the number.** They are blind
      to this plant and the matrix says so.
- [ ] **That the filter underneath is any good.** JS3 measured it and the
      answer was that rejecting every posting unread does about as well.
      PLAN.md §13.2.
- [ ] **That a step wrote only what it declared.** Nothing checks that.
      PLAN.md §15, A4.
- [ ] **That `--after-signoff` was typed by a person.** Nothing can verify
      that. `evidence/signoff-refused.txt` ends on this point.

---

## How to finish this

```
cd fall-2026/weiting-w/js4-plan-evidence-memory
python3 -m pytest -q                       # expect: all pass
python3 -m plan.runner                     # expect: HALTED AT HUMAN GATE, exit 2
#   read the four reports the checklist names, then fill in this file
python3 -m plan.runner --after-signoff     # writes reports/run.md, exit 0
```
