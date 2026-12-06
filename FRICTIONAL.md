# FRICTIONAL — honest log

> **DRAFT for Ethan to rewrite in his own words.** Claude wrote this from the session record: the prompts are quoted as typed, and the
> facts and commits are real. Replace the wording, keep what's true, and remove anything you don't agree with.

## 1. Starting point and the plan before anything ran

I copied my submitted JS3 agent into a new local repo: the code, the 158 tests, FILTER.md v1.3 and the Nov 25 snapshot, without JS3's
write-ups. Then I asked Claude to "start by building the PLAN.md. Build it and ask questions to me for information is needed". It came
back with four questions, and I chose the recommended option on each:
- 40 liveness lookups
- a lost update as my premortem prediction
- "new" meaning not in memory
- memory holding every posting ID, with full facts only for the shortlist

## 2. Decisions I made on the draft

When I asked what edits I could make, Claude listed gaps it found on re-reading, and I asked it to explain each one:
- **The time budget (2a).** One run held both network steps, and the worst case (88 requests × 15 s) was three times the 420 s limit:
  no cycles, but not runnable. I asked "is A the best option as per this assignment and its requirements?" before choosing two runs.
- **The mass-disappearance threshold:** 50%.
- **The liveness sample:** "4b with c filling the rest". The postings I labeled in JS3 come first, then data titles.
- **Pay (5a):** relied on for nothing.

## 3. The review

I didn't know what the review session was, and asked "what is the review session?". A fresh Claude Code session reviewed v0.1 and
returned 19 criticisms of the plan. It also read the repo, which the plan said it wouldn't. Claude checked each factual claim, and they all held:
- JS2's permission policy blocked the plan's own steps
- the planted-error check had nothing to check
- **my 50% threshold was contradicted by my own data:** Samsara lost 46% of its postings in 25 days

I answered "accept the recommended, 11 = 80%, counterexample #11". At first that rested on Claude's checks. Later I went through all 19
myself, against the files and a copy of v0.1, and confirmed each one. One slip: the reviewer cited line 34 of the collector, and the
refusal is on line 35. I asked whether confirming all of them would look like rubber-stamping, so each row in §11 says what I saw. The permission change was 4a, after I asked what it meant and what "Day 1 and Day 2" meant.

## 4. The deadline

I first said the deadline was "8 Nov" and then corrected it to Dec 6, 11:59 pm. I asked Claude not to mention any extension in the
plan, and it removed a line that said the deadline had moved. I also told it "don't commit anything to github yet": every commit was
local, and the repo has no remote.

## 5. What the dry runs caught before any real request

Claude ran both runs in throwaway copies of the repo, with Day 1's saved files in place of the network:
- **Two real Palantir pay quotes were "not in the posting".** The filter cleans Lever text twice and the check cleaned it once. The
  report was refused, which is what should happen. The first regression test didn't reproduce the bug.
- **The report's board table was empty,** because board outcomes were never checked.

Both were fixed test-first before the real runs. The first fix made two checks share the filter's text, so they're less independent
than the plan claimed, and that's logged.

## 6. The real runs

- **Day 2:** 10 requests: 277 new, 293 dropped off the list. Kraken's board now answers 404.
- **31 lookups:** 19 postings that memory's Day-1 version lists are gone. One is the Zoox student Data Analyst posting I labeled not
  relevant in JS3.
- **The checks found three things I didn't expect:**
  - "Tel Aviv, IL" passes my F3 rule as Illinois
  - 68 of the 277 "new" postings are dated before Nov 25
  - Zoox states pay only in a structured field the text never mentions
- **The premortem:** my prediction came true with the rule off; with it on, the stale write was rejected and recomputed.
- **A second premortem.** Asked whether I could still write a "what would surprise me" line, I chose a new premortem instead: a worker
  killed mid-write. Its prediction (drafted with Claude; I adopted it) was committed before the trigger existed. All 7 points were
  right, including the weakness I predicted: a killed write leaves no trace in the log. One thing I didn't predict: the leftover
  temporary file is labeled version 2 but holds different content from the real version 2.

## 7. What I learned, and what is still open

⟨ETHAN: your own words. For example: a plan with no cycles can still be unrunnable; a check written by the same author as the
generator can quietly share its assumptions; "listed on Nov 25" is not "open today".⟩

**Traceability:** `git log --oneline` shows each step in order, from "PLAN.md v0.1" through "PLAN.md v1: the review…", the "Test
first" commits before each "Build" commit, the dry-run fixes, "Run A (real…)", "Run B (real…)" and "SEEDED runs". 216 tests.

**Still open:**
- F3's "IL" bug, which FILTER v1.3 doesn't fix
- whether reposts should count as new
- no dropped-off posting in the sample was still live
- the real run never produced a natural stale write
