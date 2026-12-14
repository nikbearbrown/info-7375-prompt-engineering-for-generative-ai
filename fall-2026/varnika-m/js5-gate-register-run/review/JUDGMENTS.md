# My judgments of the review findings

Varnika M · 2026-12-13, about 20:45 Eastern · review of candidate `d7290699`, saved verbatim in
[review-claude-2026-12-13.md](review-claude-2026-12-13.md) (raw: `review-raw.json`).

**How I judged.**
- **Findings 1–4:** I chose each judgment myself, from options Claude Code put to me. Each option came with what Claude Code
  had checked in the files.
- **Findings 5–10:** Claude Code checked each against the files, found each one true, and suggested "genuine" for all six.
  I answered "yes" to that suggestion. So for 5–10 the evidence check was Claude Code's, and the judgment to accept it was mine.
- I recounted nothing myself.

| # | Finding (short) | Evidence checked | My judgment | Response |
|---|---|---|---|---|
| 1 | The SEEDED recovery proposal says `source: "live"`; only the `--seeded` flag kept it out of `approved/` | `controlled-failure/recovery/proposal.json` scope has `source: "live"`; `gate.py` A4 tests only that | **genuine** | **fix**: a proposal with `derived_from` or `seeded` in its fingerprinted scope is SEEDED; `apply` refuses it without `--seeded` (A4) and never writes it to `approved/`; seeded applies use their own used-markers; new test |
| 2 | "Changed on the board" (A7) has no test or demo, though the README says so | the named test edits the proposal file (A2), not the board | **genuine** | **fix**: new test where the board's posting changes after my yes; README corrected |
| 3 | The dead posting's "caught by the re-check" is circular | selected for being absent from today's list, then re-checked against it; the gate's re-check never saw it | **genuine** | **fix the claim**: 8 → 7, all by the flag; the circularity is stated |
| 4 | F4 says "five" Security Systems Engineer postings and "19 of 19" for the flag | recounted by Claude Code: **4**, and the flag caught **15 of 19** | **genuine** | **fix the numbers**, with the correction visible |
| 5 | APPROVAL.md said "one live fetch"; three were made; the README's request count is wrong | 3 run records; 4 requests each including the 404 board = 9 + 3 | **genuine** | **amend in the open** (dated amendment, not a silent edit); fix the count |
| 6 | A1 is checked only at `decide`; `apply` trusts the decision file; REGISTER says "enforced by code" | `gate.apply` reads `decided_by` and `terminal` from the file | **genuine** | **fix the wording** in REGISTER and CLAIMS: a speed bump at decide only |
| 7 | My real apply's success is not among the recomputed claims; the checker never reads the gate log; `latest()` returns the first match | `claims_check.py` | **genuine** | **fix**: a claim recomputed from the gate log; `latest()` and the file pattern fixed |
| 8 | Human steps are claimed but not shown (fetch approvals only in `--note`; three applies in one second) | true: Claude Code ran the fetches and applies after my OK in chat; I typed both decisions | **genuine** | **fix**: SOURCES.md says exactly who ran each step |
| 9 | Files linked from the README do not exist (SOURCES, FRICTIONAL, packet 09, 10) | true at `d7290699` | **genuine (expected)** | they were planned for after the review; written now, and `js5.links` re-run |
| 10 | The premortem overstates C5; "as predicted" was Claude Code's prediction, not mine | `eval/constructed.json` says Claude Code wrote the expectations; C5 was never in a proposal | **genuine** | **fix** both sentences |

**No false positives.** The reviewer's "checked and sound" list (counts, fingerprint and expiry, A6, the re-check's
independence, the 14 tests, the SEEDED labels) agrees with what I know of the run.

## My predictions against the findings

| My prediction (written before the review, `d7290699`) | Did the reviewer find it? |
|---|---|
| 1. The agent may not always identify postings that need US work authorization or a clearance | **Yes, in part:** finding 4 shows the flag caught 15 of 19, not 19 of 19. Finding 10 touches C4 ("DoD SECRET credential") |
| 2. The 34 queued jobs might be treated as approved | **No.** The reviewer checked 44 = 10 + 34 and found nothing approving the queue |
| 3. APPROVAL.md and README.md might disagree about the re-check and the fingerprint | **Yes, at that exact seam, though not on the point I named:** finding 5. APPROVAL.md says one live fetch; the README shows three |

**What I did not predict:** the gate bug (finding 1) and the circular dead-posting test (finding 3). Both were in parts I
thought were finished.
