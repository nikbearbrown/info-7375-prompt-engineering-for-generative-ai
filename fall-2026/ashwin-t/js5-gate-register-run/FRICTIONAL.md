# FRICTIONAL.md (JS5)

Each entry below the date line is my own text, typed by me in the Claude Code chat and pasted verbatim by Claude
Code. Claude Code adds only the date line and the evidence pointer.

## 2026-12-13, after the first JS5 live run (my prediction: `MY-WORDS.md` §1; run `runs/2026-12-13T18-56-41Z-live/`)

> I underestimated the number of postings removed within seven days and expected HubSpot to remain more stable. This showed me why historical memory should be used for comparison rather than treated as evidence of current availability

Evidence: predicted 55–70 hubspotjobs and 10–20 gone; the run found 51 and 35 gone (klaviyo 12, hubspotjobs 23).

## 2026-12-13, the supervised run (gate show, approve, SIMULATED 404 trigger, recovery, release)

> I initially struggled with the literal `RUN_ID` and accidentally ran the show command twice. I accepted the fix that makes an invalid run ID return a clear refusal instead of crashing. The recovery also helped me understand why approval must be tied to a specific fingerprint rather than carried forward automatically.

Evidence: the fix is commit `7ef88450`; the two `shown` events (19:20:04Z and 19:20:14Z) and the rest of the run are
in `approvals/gate-log.jsonl`; record in `CONTROLLED-FAILURE.md`.

## 2026-12-13, correction after the review (finding F15)

> I initially confused the 35 postings that were not observed with confirmed removals. Only two returned a 404, which taught me that a missing posting does not necessarily mean it is closed.

Evidence: the run report says "not observed (needs recheck)" for 12 + 23 postings and shows 2 individual 404s
(`runs/2026-12-13T18-56-41Z-live/report.md`); review finding F15 in `review/2026-12-13-claude-review/reply.md`. My
first entry above is left unchanged.

## 2026-12-13, the interactive approval (runs `2026-12-13T22-20-40Z-live` and `2026-12-13T23-01-39Z-live`)

> I initially entered only 10 of the required 12 fingerprint characters, then entered a name that did not match the configured approver. The proposal eventually expired. I accepted the interactive approval change because it reduced the risk of unintended approval. My second attempt succeeded after a fresh collection and approval.

Evidence: the interactive-only change `b64f0c50`; the refusals at 22:22:55Z, 23:00:34Z and 23:01:17Z, and the approval at
23:05:41Z, in `approvals/gate-log.jsonl`; runs committed in `5c811a21` and `ab075f24`.

## 2026-12-13, evaluation limitations

> I accepted the sponsorship fix and changed the conflicting location rule from KEEP to DEFER. P4 still passes despite the unrealistic salary, E6 is still rejected, and sponsorship remains unknown for the released posting. These limitations are why I chose Narrow rather than Ship.

Evidence: the sponsorship fix `0f6c6078` (F3); the R5 decision `6f7353a0`; `eval/RESULT-v3.md` (P4 kept, E6 skipped);
`runs/2026-12-13T23-01-39Z-live/released-shortlist.md` (sponsorship unknown).

## 2026-12-13, approval attribution (finding F12; typed in chat shortly before 18:15 ET, pasted verbatim by Claude Code)

> I approved the first two proposals and asked Claude to execute the commands. For the third proposal, I completed the approval myself directly in my terminal. This gave me a better understanding of how the fingerprint, expiry and approval checks work in practice.

Evidence: the first two `approved` events (19:13:11Z, 19:20:56Z) and the third (23:05:41Z, with `entry` and `tty`) in
`approvals/gate-log.jsonl`; my F12 correction `d7c858ae`; the interactive-only change `b64f0c50`.

## 2026-12-13, decisions and unresolved limitations (typed in chat shortly before 18:32 ET, pasted verbatim by Claude Code)

> I decided not to fix P4 and E6 just to improve the evaluation score. The salary issue and the Engineer II restriction are genuine limitations that should remain visible. I also noticed that the liveness budget of two does not fully support my review budget of five. These are reasons why I chose Narrow instead of Ship.

Evidence: `eval/RESULT-v3.md` (P4 kept, E6 skipped); `config/budgets.json` (`"liveness": {"initial": 2, ...}`) and
APPROVAL.md A6 (five); the PLANTED attention demo `evidence/attention-overflow-8-2026-12-13T22-16-23Z/`; the decision in
`packet/transfer-reflection.md`.

## 2026-12-13, approval and accountability (typed in chat shortly before 18:32 ET, pasted verbatim by Claude Code)

> During the F12 review, I initially mixed up assistance with wording, ownership of decisions and execution of commands. I learned that these need to be recorded separately. I made the approval decisions, reviewed the statements and later completed the interactive approval myself. The record should accurately distinguish my contribution from the assistance I received.

Evidence: my F12 ruling and its correction `d7c858ae` (`packet/audit-note.md` §3); the approvals at 19:13:11Z and
19:20:56Z (commands run by Claude Code) and 23:05:41Z (typed by me) in `approvals/gate-log.jsonl`; the "Who acted"
column in `packet/plan.md`.

## 2026-12-13, a change I rejected (my own words, typed in chat on 2026-12-13 shortly before 19:36 ET and pasted verbatim by Claude Code)

> I decided against changing the P4 salary rule simply to make the evaluation pass. Fixing the rule around an already known answer would not demonstrate how well it handles unseen cases. I preferred keeping the limitation visible and reflecting it in my Narrow decision.

Evidence: P4 is still kept in [eval/RESULT-v3.md](eval/RESULT-v3.md); the P4 salary rule is unchanged in
`config/filter.json`; the decision in [packet/transfer-reflection.md](packet/transfer-reflection.md).
