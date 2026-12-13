# 9. Audit note

Previous: [artifact](artifact.md). Next: [transfer-reflection](transfer-reflection.md).

Chapter 15's order: predict the reviewer's findings first, then get the review, then judge each finding
myself, then write what a reviewer of that kind could not reach. `scripts/review_packet.py` refuses to
run until §1 is committed exactly as written.

## 1. My predictions (before the review)

Three specific findings I expect, each with a location, a reason, and whether I expect it to be genuine.
At least one names a seam between two artifacts.

<!-- PREDICTIONS START -->
SALONI-WRITES: three predictions, for example in this form:
P1 — where: … | what the reviewer will say: … | genuine or false positive, and why I think so: …
P2 — …
P3 — (a seam: two files that each look fine but disagree) …
Model label and date of the review you are about to run: claude-sonnet-5-5, 2026-12-13.
<!-- PREDICTIONS END -->

## 2. The review

`python3 scripts/review_packet.py`: one `claude -p` call, no tools, the packet pasted in as data; the
reply saved unedited in `review/claude-review-<stamp>.json` with the model label the CLI reported.
Prompt: `prompts/review_packet_v1.md`.

| # | where | finding (short) | evidence located? | genuine / false positive | my reasoning | action: revise / defend / acknowledge |
|---|---|---|---|---|---|---|
| R1 | | | | | | |

SALONI-WRITES: one row per finding. Open the file and section the reviewer names before you judge.
"Accept everything" and "reject everything" are both failures.

## 3. Scoring the predictions

| prediction | matched / partly / missed | note |
|---|---|---|
| P1 | | |
| P2 | | |
| P3 | | |

## 4. Failed cases and corrections already recorded

- The first live proposal (`P-20261213T151416Z-live-1`) had two defects that I/Claude Code found on its
  review sheet: accented place names, and ties sorted so that only OpenAI postings could be proposed.
  Both were fixed, and the proposal is now refused by the rules-version check ([APPROVAL §10](../APPROVAL.md)).
- One orphan claim was removed from Claude's draft report ([CLAIMS §3](../CLAIMS.md)).
- The controlled failure and its recovery: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md).

## 5. Gap Account

For each gap: would a better prompt, a second run, a different reviewer or more evidence close it
(**contingent miss**), or does it turn on what kind of reviewer this is (**structural gap for this
review**)? Name who could close it.

SALONI-WRITES: at least one of each kind. Material you can draw on (your call which are real):
- the reviewer only read the packet, not the code or the run outputs (contingent: give it the code);
- the reviewer and the draft-writer are the same model family, and so is whoever wrote the SYNTHETIC
  cases (correlated blind spots: a second Claude pass will not close it);
- whether an "Applied AI Architect" role is worth Priya's time is a judgment from your own job-search
  experience, not stated in the packet;
- you bear the cost of a wrong shortlist and the reviewer does not;
- whether the escalation should go to an international-student advisor and not you depends on
  something only you know about your own situation.

## 6. Sign-off

The sign-off is [SIGNOFF.md](../SIGNOFF.md), the last thing this audit says.
