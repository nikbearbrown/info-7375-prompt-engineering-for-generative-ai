# 05 — Gates: every human approval, and what the approver saw

*Drafted by Claude Code on 2026-12-20. A gate is listed with what the person actually saw at the moment of the yes. Where
nobody said yes, the row says so. Approvals cannot be generated as text, so none is written here on anyone's behalf.*

| # | Gate | Who | What they saw | State |
|---|---|---|---|---|
| G1 | The build's scope | Varnika, in Claude Code's question dialog, about 14:50 | four questions, each with its options and a one-line description: local commits; close JS5's gaps; a live run today; who runs the README | **answered**: local commits only, close the gaps, run today, no stranger ([CONTRACT.md](../CONTRACT.md), "Who chose what") |
| G2 | The three follow-up settings | Varnika asked "what to select?", then said **"please do everything on your own"** (about 14:54) | Claude Code's recommendation for each, in chat | **delegated, not decided**: the controlled failure, the held-out size and pass line, and A1 at apply are Claude Code's choices |
| G3 | Today's live fetch (4 GET requests) | covered only by G2 | nothing fetch-specific | **ran without a per-fetch yes.** APPROVAL.md v1.2 asks for one; this is a deviation, recorded here and in [../SOURCES.md](../SOURCES.md) |
| G4 | **The shortlist gate**: proposal `b34b48a4f40fe933…` of run `2026-12-20T200432Z`, 10 postings | **only Varnika**, at her own terminal: `python3 -m final.gate decide 2026-12-20T200432Z` | the review sheet, [../runs/2026-12-20T200432Z/review-sheet.md](../runs/2026-12-20T200432Z/review-sheet.md), which shows everything the fingerprint covers; `decide` prints each item again before asking | **pending: no decision.** Expires 2026-12-21T20:04:44Z |
| G5 | The re-check fetch after a decision | Varnika | — | not needed while G4 is pending |
| G6 | `final.gate apply` | **only Varnika**, at her terminal, typing her name (A1b) | the apply output: every condition with PASS or FAIL | not run (nothing decided) |
| G7 | Publishing: `git push`, Canvas, the recording link | **only Varnika** | the folder and the commit hash | not done by Claude Code |

**What a yes at G4 is bound to.** The fingerprint covers the scope (run, boards, persona hash, filter, flag v4, gate),
the 10 items (each posting's raw JSON hash), `created_at` and `expires_at` ([../APPROVAL.md](../APPROVAL.md) section 3).
`decide` writes the decision file and logs its SHA-256; `apply` refuses unless the file's bytes still match that hash
(A1a), apply itself runs at her terminal (A1b), the proposal is unchanged (A2), it has not expired (A3), and every
approved posting is still on the board, unchanged, in a fetch made after her decision (A7).

**While review is pending:** nothing is written. The 35 queued postings wait with the status "waiting, not approved".
They are never approved by this proposal. After expiry the proposal cannot be decided (A3); a new fetch makes a new one.

**The last real human gate decisions in this agent's record** were Varnika's, on 2026-12-13, through JS5's gate (3
approve, 7 escalate; then a reviewed recovery decision). They are kept in [../data/js5-run/](../data/js5-run/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json).
JS5's gate checked her terminal only at `decide`, and the trail audit cannot bind that file to its log entry
([../FINDINGS.md](../FINDINGS.md) F6). Today's gate has been exercised only by tests and SEEDED runs.
