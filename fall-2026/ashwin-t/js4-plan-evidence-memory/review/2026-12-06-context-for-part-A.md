# Context Claude Code gave Ashwin before Part A (2026-12-06)

Ashwin asked Claude Code for "context answers" to edit. Claude Code declined to draft answers, because in JS2
"drafted by Codex, approved by me" lost points. It gave only the facts below. This is a copy of that chat message
(its heading markup simplified). Ashwin's own answers are in `MY-DECISIONS.md` Part A.

**A1, what a run is for.** PLAN §1 says: a source-backed report of relevant postings for Supriya, a comparison with
the last collection, and a proposed memory update. In code, the only network calls are GETs to
`boards-api.greenhouse.io` for klaviyo and hubspotjobs. Memory changes only after S7 approval, and there is no
apply, email, message or login code anywhere.

**A2, budgets.** The 12 requests break down as:
- 2 board lists, plus 2 retries;
- 2 single-posting liveness rechecks, plus 2 retries;
- 2 rechecks of remembered postings, plus 2 retries.

The 120 s limit is shared by S1–S6. For scale: JS2's live run took 5.1 s for 6 boards, and on Nov 9 klaviyo's list
was about 2.8 MB and hubspotjobs' about 2.1 MB. The cost of the limit: only 2 postings per run get an individual
liveness check; the rest are marked "observed-only". The limits live in `config/budgets.json`, and PLAN §6 says
changes go through Ashwin, with a §10 entry.

**A3, stop or continue.** The code stops with no proposal on:
- invalid config, state or notes (exit 3);
- a failed after-render audit (exit 4);
- a failed or truncated board (exit 1, partial; under the current rule).

It carries on but marks a claim unknown when:
- no pay range is found ("insufficient");
- sponsorship wording is found, but its meaning isn't checked;
- a posting is listed but wasn't rechecked ("observed-only").

**A4, the counterexample.**

| Option | Without the change | Where the build covers it |
|---|---|---|
| R1 | A pay range changed after S4 checked it (e.g. $150,000 shown as $160,000) reaches the report as checked | S6 audit, `test_planted_pay_160000_is_caught` |
| R6 | Replaying Nov 9 over newer memory reverses the diff: newer postings show as "removed", closed ones as "new" | Not built yet; the seeded second day would add it |
| R7 | A truncated list (3 postings where 150 were remembered) marks 147 postings gone | `test_truncated_nonempty_list_is_frozen_not_removed` |

**A5, the review points.** What each one changed in the build:
- **R1:** added S6, the after-render audit.
- **R2:** versioned the shared notes; the watchers race on them.
- **R3:** lock-busy and killed-holder tests.
- **R4:** only 2 individual liveness checks per run.
- **R5:** the checker reads raw bytes without the producer's code.
- **R6:** not built yet.
- **R7:** a drop of more than 20% freezes the board.
- **R8:** JS1's 156 ids, labeled "remembered-seen", ids only.
- **R9:** posting text is stored as JSON strings, with a forged-record test.
- **R10:** run-level, board-level and claim-level failures are now separate.
- **R11:** filter pinning and hashed approvals.

R1–R5 and R7–R11 were built and tested by Claude Code, not by Ashwin. He can reject any of them; that changes what
gets built.

**A6, the second observation.** The candidates:
- JS2's saved Nov 9 responses (both boards, real, 27 days before 2026-12-06), used as the first observation, with
  today's live run replayed as the second;
- JS1's saved Oct 31 response (klaviyo only).

PLAN §7 requires mode "seeded" in the manifest, a SEEDED banner in the report, a separate seeded memory, and source
dates that never go backwards.

**A7, a failed board.**
- **Save nothing (current rule):** the safest option. But if a board keeps failing, memory never moves, which is what
  JS2 was marked down for.
- **Save the healthy board:** the code already keeps a failed board's records unchanged in the proposal, so only the
  "partial runs can't be approved" rule would change. The catch is that the two boards would then be remembered
  from different times. Each board records its own last complete observation.
