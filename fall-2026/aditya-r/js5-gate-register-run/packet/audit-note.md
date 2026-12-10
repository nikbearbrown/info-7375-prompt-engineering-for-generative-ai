# Audit note: predictions, the review, judgments, the Gap Account, and the sign-off

*Packet document 9 of 10. Its job: record predictions **before** the critique; record the reviewer's actual findings; judge each one, with located evidence; say what this kind of reviewer could never reach; and end with the sign-off.*
- **Reviews:** the whole packet, from the [brief](brief.md) to the [transfer-reflection](transfer-reflection.md).

## 1. Predictions, before the review (Claude Code, 2026-12-10)

- **When they were written:** before any reviewer saw the packet. The commit that adds this section comes before the commit that adds `review/`; see [SOURCES](../SOURCES.md).
- **Who made them:** Claude Code. Aditya did not make them.
- **The reviewer they are about:** a separate Claude Code agent (another instance of the same model family), reading the frozen candidate packet. The prompt did not point it to these predictions. *Corrected after review RF6:* they were inside the folder it reviewed, and it opened `packet/*.md`, so **the review was not blind to them.**

| # | Predicted finding (location) | Why I expect it | I expect it to be… | This prediction is wrong if… |
|---|---|---|---|---|
| AP1 | **Same-author dependence.** The frozen eval expectations, the screen and the checker are all Claude Code's ([APPROVAL.md §13](../APPROVAL.md#13-the-evaluation-set-written-to-embarrass-the-proposal); [`js5/checker.py`](../js5/checker.py) docstring; [pre-mortem PM-9](pre-mortem.md)). So "17/19 agree" and "independent check" are weaker than they read. | it is the most visible structural weakness, and it is already admitted | **genuine**, already acknowledged | the reviewer accepts the checker as independent without comment |
| AP2 | **Seam, artifact ↔ eval set.** The [artifact](artifact.md) presents covered items as "worth Priya's reading time", while eval row P05 shows the screen includes a non-engineering job ([evidence §4](evidence.md#4-the-frozen-evaluation-set)). A covered item therefore carries no fit guarantee, and the artifact should say a human read is what makes it one. | it relates two documents that each look fine alone | **genuine** (partly addressed: the artifact's "does not say" list never mentions P05) | the reviewer does not connect P05 to the artifact or the brief |
| AP3 | **The recovery is a revert.** The controlled-failure "correction" only removes the planted reader ([`evidence/controlled_failure/README.md` §7](../evidence/controlled_failure/README.md#7-containment-and-recovery)). | a skeptical reader attacks "recovered with review" first | **genuine but already disclosed**: I would defend it with §7's "honest limit" | the reviewer calls the recovery substantive, or misses it |
| AP4 | **Unmeasured numbers presented as design.** The 7-day expiry and the budget of 5 are assumptions ([APPROVAL.md §4](../APPROVAL.md#4-expiry-and-timezone), [§11](../APPROVAL.md#11-attention-budget)). The expiry argument uses churn rates from one board (Databricks). | the numbers are argued, not measured | **genuine, minor** | the reviewer treats them as measured, or does not mention them |
| AP5 | **Seam, REGISTER ↔ the gate.** The decision record has no authentication: anyone can write `"reviewer": "aditya-r"` ([APPROVAL.md §7](../APPROVAL.md#7-how-a-decision-is-recorded)), yet [REGISTER §2](../REGISTER.md#2-owners-who-decides-who-can-pause) makes Aditya "the only reviewer". The authority is a convention, not an enforced control. | it connects two artifacts; acknowledged in §7, but not in the register | **genuine**; acknowledged in one place, not the other | the reviewer finds the authority claim adequately qualified in both |

**One prediction I expect to be a false positive** (stated so that it can fail):
- **AP6.** The reviewer will claim that the eval skip rate (52.6 %) and the screen's skip rate (78.9 %) are inconsistent, or cherry-picked.
- **Why I expect that to be false:** they have different populations, and both are reported with their denominators in [evidence §5](evidence.md#5-the-production-run-the-real-proposal).
- **This prediction is wrong if** the reviewer does not raise it, or raises it and is right about a flaw I missed.

## 2. The review

| | |
|---|---|
| Reviewer | a separate Claude Code general-purpose agent. It reported its model as `claude-opus-5-5`: **the same model family as the author**. |
| Date | 2026-12-10 (UTC) |
| Scope | the frozen candidate `bee196ae`, extracted with `git archive` (116 files, tree digest `a07658c4…`, unchanged after the review). It read every top-level document and the packet, and ran the tests, the scripts, the gate and its own reproductions in a copy. |
| Prompt | [`review/PROMPT.md`](../review/PROMPT.md), verbatim. It gave the rubric, the honesty rule and the privacy rule. It did not mention the predictions, and it did not coach the reviewer toward any finding. |
| Report | [`review/REVIEW_2026-12-10.md`](../review/REVIEW_2026-12-10.md), verbatim: 13 findings, RF1–RF13 |
| Not blind | the predictions (§1) were inside the folder it reviewed, and it opened them (RF6) |
| Authority | the reviewer can comment, but it cannot stop anything. The person who can halt or revise is Aditya ([REGISTER §2](../REGISTER.md#2-owners-who-decides-who-can-pause)). |

## 3. Findings, judgments and responses

**Who did what in the table below:**
- **"Checked by Claude"** is what Claude Code verified itself, so that Aditya need not take the reviewer's word for it.
- **"Response"** is Claude Code's proposal. Fixes are applied in a separate commit, after `fb09f8d5`, and each can be reverted.
- **None of the responses changes the proposal** (fingerprint `da9e8562…` is unchanged).
- **The genuine / false-positive column is Aditya's**, from his consolidated review, received 2026-12-10T04:59:23Z. He judged all 13 findings genuine (**G**) and kept the documented responses.
- **His own notes (verbatim):**
  - "For RF4, the finding establishes that network capability existed in the process; the reviewer reported no observed network use."
  - "For RF11, shared workplace cues limit the checker's independence, and the US-location claim needs its own evidence."
  - "RF13 was a minor documentation issue involving a generic home-path shorthand."
- **X1 (from RF3):** he chose to have the generator fixed. Rules S1.1 produce the corrected proposal `3c7397bd…`, which he left **unapproved** (§7 below).
- **Accepting all 13 is his judgment, after he ran three checks of his own (§6).** It is not a default the card preselected: the card left that column blank.

| ID | Finding (short) | Locator | Checked by Claude | Response (revise / defend / acknowledge) | Aditya: genuine or false positive |
|---|---|---|---|---|---|
| RF1 | a synthetic decision could create the real approval file through the CLI (`--registry`); G7 trusted `check.json` on disk | `js5/run.py` `cmd_gate` (before the fix) | **reproduced**: `APPROVED`, applied | **revise**: production-only CLI, checker re-run, `apply` refuses non-production results; 2 regression tests | **G** |
| RF2 | a refusal did not block a later approval | `js5/gate.py`; APPROVAL §10 | **reproduced**: `REFUSED` then `APPROVED` | **revise**: `REFUSED_EARLIER` (G6); regression test | **G** |
| RF3 | the checker was loosened after it failed the real proposal; "fixed" is overstated; "verbatim" is wrong for the 2 pay quotes | `evidence/first_checker_run/`; pre-mortem; evidence §3 | true as stated | **revise the wording** ("found, not fixed"). The **generator was left unchanged**, because fixing it changes the proposal. The choice is X1. | **G** |
| RF4 | "no network capability" is overstated: inherited `board.py` loads urllib/http/socket and defines `fetch` | README C11; action map row 11; REGISTER §3 | true (`board.py` imports `urllib.request`) | **revise**: narrowed to "no JS5 code path makes a request" | **G** |
| RF5 | "above the 50 % target" rests on the pending synthetic A1: without it, 8/19 = 42.1 % | README C03; evidence §4 | **recomputed** from `rows.csv` (`eval_without_A1`): R04, P01 → 8/19 = 42.1 % | **revise**: qualified in C03 | **G** |
| RF6 | the predictions were visible to the reviewer; the ordering was unverifiable | audit-note §1; SOURCES | true | **revise** §1's wording; commit table added to SOURCES §6. **Acknowledge**: this review is not blind to the predictions. | **G** |
| RF7 | the test-count claim is circular; the log was stale (54 vs 59) | CLAIMS C14; README C14 | true | **revise**: new log (62 tests); `check_claims` reads the newest log | **G** |
| RF8 | the review was described in the past tense before `review/` existed | README; SOURCES §4 | true at `bee196ae` | **acknowledge**; now resolved (`review/` exists) | **G** |
| RF9 | "review card" items X1/R1 were cited but no card was in the folder; the "hash in SOURCES" was missing; the expiry risk was not stated near the pending items | FRICTIONAL; REGISTER; APPROVAL Status | true | **revise**: the card is saved as [`review/REVIEW_CARD.md`](../review/REVIEW_CARD.md); commit table; expiry stated in README C15 | **G** |
| RF10 | prior labels are 11 keys, not 15; inputs beyond `scope.json`; decisions were accepted from any path | REGISTER D7; data-boundary; `cmd_gate` | true (11 = 9 dev + 2 A4) | **revise**: numbers and boundary corrected; the CLI requires `decisions/` | **G** |
| RF11 | the checker's strong cues are the screen's own signal definitions; "in the US" is not checked | `checker.py` ↔ `screen.py`; C07 | true | **revise** C07; **acknowledge** (Gap Account S3). The checker was not changed, because its outputs are part of the frozen failure record. | **G** |
| RF12 | doc errors: `propose --batch`, a nonexistent test file name, a missing script argument, the "–" in a title | APPROVAL §11; `checker.py`; evidence §1; artifact | true | **revise** (APPROVAL errata appended, original kept) | **G** |
| RF13 | a home-path shorthand in FRICTIONAL line 20 | FRICTIONAL entry 1 | true; it was the only one in our files | **revise**. (The review file quotes it verbatim and is left unchanged.) | **G** |

## 4. Predictions vs findings

**Contamination first:** the reviewer could read these predictions (RF6), so a "match" is weaker evidence than it would be from a blind review.

| Prediction | Result | Note |
|---|---|---|
| AP1, same-author dependence | **partly matched** (RF11) | it attacked the checker's shared signal definitions, not the shared authorship of the eval expectations |
| AP2, the artifact ↔ P05 seam | **missed** | the reviewer did not connect P05 to "worth reading" |
| AP3, the recovery is a revert | **missed** | RF3 is about the first checker run, not PM-1 |
| AP4, unmeasured expiry and budget | **missed** | RF9 raised the expiry *timing* risk, which is a different point |
| AP5, decision authority is only a convention | **partly matched** (RF1) | RF1 is a different and worse path: a synthetic registry, not a typed name |
| AP6, a skip-rate "inconsistency" (expected false positive) | **did not occur** | |

**What the reviewer found that I did not predict:** RF1 and RF2 are real gate defects, the most serious findings of the whole run. So are RF5 (the 50 % claim depending on A1) and RF4, RF7, RF9, RF10, RF12 and RF13.

**What this says about my predictions:** they aimed at weaknesses I had already written down. The reviewer found the ones I had not. That is the point of the exercise.

## 5. Gap Account

**Aditya's Gap Account (verbatim, 2026-12-10):**

> "The reviewer could reproduce a saved run and still have no way to know whether either Figma role is open now or worth my time. The reviewer could see the audit predictions. The 19 cases were hand-picked by the same author who built the screen. Keep those limits visible when interpreting the results."

*Claude Code's draft, which his account confirms and narrows, follows. G2 and S2 are the points he names. S3 and the eval's single author are what he calls "hand-picked by the same author".*

**Contingent misses.** A better prompt, another run, or more evidence would close these:

| Gap | What would close it | Status |
|---|---|---|
| G1. The commit order was unverifiable from the ZIP | review with `.git`, or run the `git log` command in SOURCES §6 | closable by Aditya or a TA now |
| G2. The review was not blind to the predictions | a re-review of `bee196ae` with §1 removed from the copy | **not done** |
| G3. Personal names in 1,154 posting texts | a name scan, or a human read | not done (REGISTER §1) |
| G4. CASE_SENSITIVE mode not checked by the reviewer | run it | Claude ran it on the trial ZIP; the final ZIP is to be run too |

**Structural gaps for this review.** These come from what this kind of reviewer is: the same model family, reading only the packet. A second pass by the same kind of reviewer would not close them.

| Gap | Why this reviewer cannot reach it | Who can, and with what |
|---|---|---|
| S1. Does the persona supplement (A1) describe the candidate Aditya means Priya to stand in for? | it is a choice about a fictional stand-in for Aditya's own situation, which the packet does not record | **Aditya**: his own judgment of what the persona should model |
| S2. Are two 5+-years Figma roles worth reading, when Figma "limits the number and frequency of applications"? | the stakes fall on the job seeker, not the reviewer: it bears nothing if the reading time or the application is wasted | **Aditya** (the escalation example in APPROVAL §10) |
| S3. Errors the screen, the checker, the eval expectations and the reviewer share, as one model family with one notion of "on-site" and "remote in the US" | a reviewer built like the author shares its blind spots | a differently built check: **Aditya reading the raw postings himself**, or another person |
| S4. Do the providers' terms permit republishing the captures? | needs the providers' terms of service, and a judgment the packet cannot make | **Aditya** (R1); course staff if in doubt |
| S5. Do the [Claude]-labeled FRICTIONAL entries match what happened in the session? | the transcript stays local by policy | **Aditya**, who has the transcript |

## 6. Sign-off — Job-Search Agent 5

*Assembled by Claude Code from Aditya's consolidated-review message, received 2026-12-10T04:59:23Z (2026-12-09 23:59:23 EST).*
- Every **Checked / Not checked / Not claiming / Signed or withheld** entry is his.
- The lines marked *(record)* state who ran what, as he asked ("Attribute the full test suite, the 15 claim recomputations, and the final ZIP checks to whoever actually ran them").

**Checked.** The three checks Aditya ran personally, in his terminal. It printed **2026-12-09 23:52:14 EST (-0500)** at the end (2026-12-10T04:52:14Z). A screenshot of that terminal is kept local and is not in the submission.
1. `python3 -m js5 show out/runs/production/proposal.json | tail -1`: "recomputed fingerprint da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e · fingerprint.txt matches".
2. The independent read of S50's compressed Ashby record, with no JS5 code: "Software Engineer, Early Career (AI) San Francisco, California True Hybrid True".
3. `python3 -m js5 failure | tail -6`: all six predictions held. He saw:
   - STALE for the original synthetic decision against the changed proposal;
   - CHECK_FAILED for the planted proposal;
   - `byte_identical_to_production=true` with PASS_WITH_FLAGS after recovery.

**How.**
- **By hand:** he ran commands that Claude Code wrote, and compared the output with the packet.
- **Mechanically:** the independent checker `js5/checker.py`.
- *(record)* **Run by Claude Code, not by Aditya:**
  - the full test suite (72 tests at the final commit; the newest log is in `evidence/test_runs/`);
  - the claim recomputations (`scripts/check_claims.py`; 20 at the final commit, where the card had said 15);
  - PM-2 and its recovery;
  - the final ZIP build and the clean-extraction checks.
- *(record)* **Run by separate Claude agents, not by Aditya:** the read-only review of `bee196ae`, and the PM-2 technical review.

**Cleared by.**

| Gate | Cleared by | Result |
|---|---|---|
| G-A, the proposal `da9e8562…` | **Aditya** | **DEFERRED** (`decisions/D-20261210-01.json`; gate output `evidence/decisions/`) |
| G-A, the corrected proposal `3c7397bd…` | nobody | **no decision, unapproved by his choice**. His DEFER, presented against it, is STALE. |
| G-B, the independent check | mechanical (`js5/checker.py`) | original: PASS_WITH_FLAGS; corrected: PASS |
| G-C, the defaults A1–A6 | **Aditya** | accepted for this supervised run |
| G-D, the register roles | **Aditya** | accepted: rules owner, sole human reviewer, the person authorized to pause |
| G-E, the PM-1 recovery | **Aditya** | accepted (his acceptance "applies only to PM-1") |
| G-E′, the PM-2 recovery | a separate Claude technical-review agent ([`review/PM2_REVIEW_2026-12-10.md`](../review/PM2_REVIEW_2026-12-10.md)) | it found the first fix incomplete (T1 high, T2 medium; T3–T8 low). The recovery was **revised**, and 5 regression tests fail before and pass after. **Not reviewed by Aditya.** The revision itself has not been re-reviewed. |
| G-F, the review findings | **Aditya** | RF1–RF13 all genuine |
| G-G, the sign-off | **Aditya** | **withheld** |

**Not checked:**
- present-day availability;
- permission to redistribute the captures;
- skip accuracy beyond the selected cases;
- a blind re-review.

*(record, also open elsewhere in the packet:)* personal names in posting texts (REGISTER §1); the PM-2 recovery by Aditya; anything outside the provenance manifest (PM-2 §8).

**Not claiming:** "I am not claiming the agent can select suitable jobs autonomously."

**Signed or withheld:** **WITHHELD — Aditya Raj, 2026-12-09 23:59:23 EST (2026-12-10T04:59:23Z)**, the time his decision message was received.

## 7. What changed after his reply (two histories kept apart)

| | Original (reviewed) | Corrected |
|---|---|---|
| rules | S1 | S1.1 (X1: every quote reproduces the source text) |
| proposal | `out/runs/production/`, `da9e8562…` | `out/runs/corrected/`, `3c7397bd…` |
| changed paths | — | 4: the two pay quotes, the label, `rules_version` |
| check | PASS_WITH_FLAGS (2 pay flags) | PASS |
| decision | **DEFERRED** by Aditya | **none**, unapproved |
| reproduce | `python3 -m js5 run` | `python3 -m js5 run --rules S1.1 --name corrected` |

Both proposals have the same coverage, the same dispositions for all 1,154 postings, and the same eval rows under both rule versions. The original failed check (`evidence/first_checker_run/`) and the PM-1 record are unchanged.
