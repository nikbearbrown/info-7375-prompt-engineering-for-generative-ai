# Pre-mortem (packet document 6/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** a failure you predict, written before you build it. It becomes the controlled failure: "Write down a failure you expect, trigger it on purpose, show the independent check that catches it, and show your reviewed recovery."

## [ARUNDHATI]

*My text, pasted verbatim by Claude Code; sent 2026-12-19 15:28 EST. Written before any build of the sponsor integration.*

### 1. One failure I expect
By December 20, 2026, I expect that integrating the sponsor matcher could produce incorrect employer matches, especially when companies have similar names or use different legal names.

### 2. How I would notice it
I would compare the agent's sponsor results against the original 80 Days dataset and manually verify the legal entity and dataset line. I would also run independent tests using synthetic employers to check that ambiguous matches are sent for human review instead of being selected automatically.

### 3. How I would recover
I would hold the affected postings, review the incorrect matches and fix the matching logic. Then I would rerun the relevant tests and verify the results against the source dataset before allowing those postings through approval. I would keep H1–H5 separate from development tests and use them only for the final held-out evaluation.

## [ARUNDHATI] — sharpened version

*My text, pasted verbatim by Claude Code; sent 2026-12-19 15:30 EST. I filled in a blank-line template Claude Code gave me (blanks only, no content); the failure, names, check and trigger are mine. Written before any build of the sponsor integration and before any trigger.*

### 1. Failure (specific enough to trigger)

> 2026-12-20: I expect my sponsor matcher to confuse two employers with similar names (SYNTHETIC: `NORTHSTAR TECHNOLOGIES INC` and `NORTHSTAR TECHNOLOGY GROUP INC`) and report the wrong legal entity as `record found`. The correct result should be `needs a person`, not an automatic match.

### 2. Independent check (works differently from the cause)

> I will prepare my own reference sheet using the original employer records from the 80 Days dataset. I will record the exact legal names and dataset line numbers before running the test. I will compare the agent's result against this sheet using the complete legal name and source line, rather than relying on name similarity. If the agent automatically selects one company when the evidence is ambiguous, the check fails.

### 3. How I will trigger it

> I will add both synthetic employer names to a test input and run the sponsor matcher. Then I will compare its output with my independently prepared reference sheet. The test passes only if the matcher returns `needs a person` instead of choosing one employer automatically.

## [ARUNDHATI] — final version (replaces the sharpened version above)

*My text, pasted verbatim by Claude Code; sent 2026-12-19 15:31 EST. Same blank-line template; content mine. Still before any build or trigger.*

### 1. Failure (dated)

2026-12-19: When my agent checks the employer name `NORTHSTAR TECHNOLOGIES INC` (SYNTHETIC), I expect `check_sponsor` to return `record found`, but the correct answer is `needs a person`, because another similar employer name, `NORTHSTAR TECHNOLOGY GROUP INC`, could be confused with it. The agent should not assume they are the same legal entity based only on name similarity.

### 2. Independent check

The check that catches it is my manually prepared reference sheet. It gets its correct answers from independently documented synthetic test cases that I define before running the matcher, not from the matcher or the 80 Days data. It compares the complete legal names and their expected outcomes, so it can catch an incorrect automatic match.

### 3. Trigger

I trigger it on purpose by putting both synthetic employer names into a test input, running `check_sponsor`, and comparing its output against my reference sheet. The test fails if the matcher automatically selects one company instead of returning `needs a person`.

**If it does not fail on its own** (my text, verbatim, sent 2026-12-19 15:32 EST):

If my matcher handles the look-alike employers correctly on its own, I will trigger the failure on purpose by switching off the November ambiguity safeguard for one test-only run. This setting will never be used in a real run. I will run the synthetic look-alike employer cases and check whether my independent reference sheet catches an incorrect `record found` result. After that, I will switch the safeguard back on, rerun the same cases, and confirm that the matcher returns `needs a person` and my check passes again.

## Revisions
