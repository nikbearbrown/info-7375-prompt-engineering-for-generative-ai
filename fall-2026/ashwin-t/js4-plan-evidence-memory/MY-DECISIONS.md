# My decisions, in my own words: Ashwin Thankachan

Claude Code wrote only the questions in this file (2026-12-01). Every answer is mine, typed by me. Short answers
are fine. Each part is committed **before** the event it is about, and the commit order is the evidence.
Answer in plain sentences; don't paste AI text here.

---

## Part A: the plan, before the first live run (PLAN.md gate)

*Commit before running `python3 -m agent4 run`.*

A1. In one or two sentences: what is one run of my agent for, and what does it never do?

> 

A2. Budgets: the plan allows 12 requests and 120 seconds per run. Why are those enough, or too few, for two boards
plus rechecks? Who may change them, and what would make me change them?

> 

A3. Stop or continue: name one situation where the agent must stop and propose nothing, and one where it
continues but marks a claim as unknown. Why is each the right call?

> 

A4. The counterexample that changed the plan: which one do I choose (R1 report pay, R6 replay backwards, or R7
truncated list), and what exactly would have gone wrong without the change?

> 

A5. The review: for at least three of R1–R11, say in my own words why I accept or reject it. Is there any I
would have argued with?

> 

A6. Two days: it is now 2026-12-06, the extended deadline day, so only one live day is possible. What do I use as the
second observation, and how is it labeled so nobody mistakes it for a live change? (PLAN §7 allows a seeded
second run.)

> 

A7. If one board fails during a real run (timeout, error, truncated list) and the other board is fine: should the
run still save memory for the healthy board, keeping the failed board's old records unchanged and reporting the
failure, or should it save nothing at all? PLAN v2 §5 currently says save nothing. In JS2 the TA took a point off
because no real run could ever save state. What do I decide, and why?

> 

---

## Part B: my own premortem, before a second trigger

*Commit before the trigger runs. The first premortem (PREMORTEM.md P1–P4) was written by Claude Code, so it
does not count as mine.*

B1. Which failure do I want to trigger? Pick one:

- (a) two seen-state proposals made from the same memory revision, using today's real run;
- (b) the two-watcher race again, on today's live responses;
- (c) something else I name.

> 

B2. Before it runs: what exactly do I predict will happen (which writes succeed, which are rejected, which
revision the file ends at), and what will my design **not** catch?

> 

---

## Part C: hand checks, after the live run

*Write the "expected" column before opening the source.*

C1. Pick two shortlisted postings from the run's `report.md`. For each one, open its job page in a browser and
compare the pay and location with the report. Write what I found.

| Posting key | What the report says | What the employer page says | Match? |
|---|---|---|---|
| | | | |
| | | | |

C2. Pick one posting the report says is gone (an HTTP 404 recheck). Open its URL. What did I see?

> 

---

## Part D: which checks count as independent (evidence matrix)

For each claim, answer yes or no, and why: does the check fail differently from whatever produced the claim?

| Claim | Check | Independent? | Why, in my words |
|---|---|---|---|
| Still live | separate per-job request | | |
| New | set recomputation from the memory snapshot | | |
| Location | raw field read without the producer's parser | | |
| Remote | raw location field | | |
| Sponsorship wording | quote found in the raw text | | |
| Pay | amounts found in the raw compensation text | | |

D2. Why does deciding which check counts as independent stay with me and not with Claude?

> 

## Part E: the two watchers

E1. Are my two watchers independent? Same code, different boards: what does that make them, and what can't they
catch together?

> 

## Part F: Frictional

Add dated entries to `FRICTIONAL.md` in my own words: what I tried, what surprised me, what I accepted, changed
or rejected from Claude, and what is still unresolved. Link commits or files.

## Part G: sign-off

Filled in `SIGNOFF.md` last, after I run the tests myself.
