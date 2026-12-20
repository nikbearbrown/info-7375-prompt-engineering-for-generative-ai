# FRICTIONAL — the final project's log

Course guide: "AI can organize your notes; you must supply the actual experience." So this file has two parts. **Part 1
is Claude Code's account** of what it tried and what happened on 2026-12-20; it is not Varnika's experience and does not
claim to be. **Part 2 is Varnika's**, and only she can write it.

## Part 1 — Claude Code's account (2026-12-20, Eastern; every entry tied to a commit or a file)

**14:42–14:50 · Reading before building.** Read JS5 (README, SOURCES, FINDINGS, APPROVAL, gate code), Chapter 15 and the
brief. Expected to package JS5. Found instead that JS5's `apply` trusts whatever a decision file says
(`decided_by`, `terminal: true`): a hole JS5's own REGISTER admitted. Asked Varnika four scope questions; she chose
local commits, close the gaps, a live run today, no stranger. Copied JS5 unchanged: `fdd4817e`, 138 tests OK.

**14:52–14:54 · The follow-up questions were rejected.** A second question dialog (controlled failure, held-out size,
A1 at apply, and her prediction) was rejected; Varnika asked "what to select?". I explained each recommendation and asked
her to write the prediction herself. She replied "please do everything on your own". I recorded my three choices as
mine and told her which parts I would not do in her name (gate decisions, the signature, the narration, the push).

**14:55–14:58 · Gate before code.** Wrote CONTRACT.md, eval/PLAN.md, ten deliberate cases with expected outcomes, and my
controlled-failure prediction; committed with no `final/` folder (`0a8bdcdd`). Wrote 17 tests; all failed (`cb5c26d6`).

**14:58–15:01 · The JS5 open item was not what JS5 thought (F1).** Expected to fix a flag miss on "Active TS". Read the
four postings: each says the clearance "is a plus". The flag was right; JS5's selection rule was wrong. Kept the contract
item (D1/D2 still needed covering) and logged the reopening. v4 changed 2 of 1,057 development postings, both real
requirements v3 missed, neither on a shortlist (F2). `271c2f7a`, 155 tests.

**15:01–15:04 · The controlled failure.** First run: a syntax error in my own script (an unmatched bracket); fixed.
Second run: every step matched the prediction. The saved output carried temporary-folder paths; scrubbed them and ran
twice more to confirm identical output. Not predicted: the trail audit also fails JS5's genuine list, because JS5 never
logged a decision hash (F6). Reworded that message so it says why. `0fed5713`.

**15:04–15:08 · The held-out set, and a wrong explanation (F3, F5).** The fetch and the draw ran. S1 came back empty.
I wrote Amendment 1 saying every shortlist title had been seen in tuning, **without checking**, and committed it with
a commit message that also said "16" for a draw of 10. While checking why the evaluation called a posting Varnika
approved on 12-13 "not shortlisted", found the real cause: `ids` already hold full keys and my code prefixed them
again. Wrote Amendment 2 saying Amendment 1 was wrong; fixed the helper; added a regression test; redrew S1 only (1
item); labeled it after the commit. `b248a12a`, `0461697b`.
- **What I accepted from the judge:** all 17 labels as model output. **What I checked myself:** the DevOps posting's
  text (the clearance line is under "What We Value"), which confirmed the judge's FIT and the flag's error (F4).

**15:09–15:20 · Evidence and documents.** `final.evaluate` crashed on its first run (it read a key JS5's results file does not have), and `final.claims` crashed on its first run (a `%` applied to a path). After the fixes, the claims check failed two claims: `jobs/state/` had changed
(by design: it is the agent's memory) and one link pointed to `review/`, which did not exist yet. Corrected the claim's
wording; left the link until the review existed. Found that apply records named an absolute path on Varnika's machine
(F8); changed the gate to relative paths, did not edit existing evidence.

**Repeated friction: times.** I wrote estimated times into documents five times and had to correct each one from the
clock or the commit (F7).

**Unresolved:** the held-out set says little (11 items, 10 easy skips; H1 untested); the flag's section blindness (F4);
whether the boards permit storing whole responses publicly; who typed a decision (A1 is still a speed bump).

## Part 2 — Varnika's entries

*Not written yet. Only Varnika can write these. Prompts from the course guide:*

- Date and what I was working on:
- I tried / expected:
- What happened:
- What I did:
- What Claude contributed, and what I accepted, changed or rejected:
- What I understand now / still do not understand:
- Evidence and next step:
