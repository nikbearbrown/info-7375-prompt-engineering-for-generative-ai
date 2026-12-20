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
Second run: every predicted step matched (the review later pointed out that step 3b had no prediction, finding 7). The saved output carried temporary-folder paths; scrubbed them and ran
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

**15:22–15:32 · The clean-clone test found a real bug (F9) and two README gaps.** Cloned the committed repo into a
temporary folder and ran the README's commands with an empty environment. Run 1: I had also set proxy variables to a dead
port so that any network call would fail; 2 tests errored, because Python's default opener sent their local-server
requests to the proxy. The README now says to set `no_proxy`. Run 3, the folder alone as in the zip: the README called
the 3 outside links "earlier assignments", which was wrong. Run 4, Python 3.12.14, which the README's "3.9 or newer"
covered but nobody had run: `agent/tools.py` raised `OSError` after every complete body. Comparing `http.client` in
the two versions showed that 3.12 closes the response one read sooner than 3.9.
My first test **passed before the fix**, so it did not reproduce the bug. Rewrote it to copy 3.12's rule, saw it fail
(`b0d43d04`), added a one-line guard (`4d36b209`), and re-ran from a fresh clone on both versions. While saving proof of
the `no_proxy` advice, my own shell loop passed two variables as one word, and the result looked like the advice was
wrong. Re-ran with the variables written out; the advice holds ([STRANGER-RUN.md](STRANGER-RUN.md)).

**15:35 · Predictions, then the review.** Wrote three predictions into the audit note and committed them (`3345fb40`)
before the read-only review started on a frozen copy of that commit. This time I added `git log` to the snapshot,
because JS5's reviewer could not check commit order without it.

**Repeated friction: times.** I wrote estimated times into documents five times and had to correct each one from the
clock or the commit (F7).

**Unresolved:** the held-out set says little (11 items, 10 easy skips; H1 untested); the flag's section blindness (F4);
whether the boards permit storing whole responses publicly; who typed a decision (A1 is still a speed bump).

## Part 2 — Varnika's entries

*Written by Varnika in chat on 2026-12-20, about 16:50 Eastern; entered by Claude Code word for word.*

**Date and what I was working on:**

December 20, 2026. I was working on the final project for INFO 7375, a job-search agent that filters job postings and
prepares a shortlist for review.

**I tried / expected:**

I expected to package and finish the work from JS5. I wanted to close the remaining gaps and understand whether the
system was reliable enough to use.

**What happened:**

While working on the project, Claude Code found problems in the existing gate and other parts of the system. The
review also found 10 issues. Some of the findings challenged claims I had previously relied on, especially the
held-out evaluation and whether the gate could prove that I had personally made a decision.

**What I did:**

I chose the project scope and asked Claude Code to continue with the implementation. I read the 10 review findings and
its supporting checks. I agreed that all 10 were genuine, while noting that one part of finding 5 was not supported.

**What Claude contributed, and what I accepted, changed or rejected:**

Claude Code wrote most of the code, tests, evaluation documents and review responses. It also identified problems and
corrected claims that were too strong. I accepted the corrections and the test-first approach. I did not independently
review all the updated code and documents, so I am not claiming that I verified everything myself.

**What I understand now / still do not understand:**

I understand that passing tests does not prove that a system is safe or that every claim about it is correct. I also
understand that a gate can have checks but still fail to prove who actually made a decision. I still need to
understand the updated implementation better and verify its limitations myself.

**Evidence and next step:**

The project has 166 passing tests, 16 of 16 claims recomputed, and a review with 10 genuine findings. The next step is
to review the updated code and documents myself, make a real decision through the gate, and check whether the trail
audit passes.
