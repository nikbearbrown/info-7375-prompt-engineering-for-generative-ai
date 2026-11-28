# FRICTIONAL — what actually happened

## Executive summary

This is an honest log of what went wrong, what was tried, what was accepted or rejected, and what
is still unresolved while building Job-Search Agent 4 on 2026-11-28. Each entry traces to a commit,
a file or a test. The event log below was drafted by Claude. I reviewed and confirmed the closing
reflection and sign-off on November 28, 2026.

## Log of events (drafted by Claude from the session; each item is traceable)

| # | What happened | What was done | Accepted / modified / rejected | Trace |
|---|---|---|---|---|
| F1 | The plan's first review (Claude, cold) returned 12 criticisms, 9 marked "changes the plan" | Claude checked two of its factual claims against the real endpoints before Smit judged: Ashby single-posting URLs → 401; a wrong Greenhouse board → the same 404 as a removed job | Smit accepted 9, rejected #3, #5, #6 at first | `review/`, `5ececec7` |
| F2 | Smit rejected #3 although the endpoint check had just confirmed it, and rejected #6 although the assignment requires the planted-error check it asked for | Claude asked once more, citing the check and the requirement; Smit accepted both. #5 stayed rejected | modified by Smit on a second look | `review/REVIEW-claude-2026-11-28.md` verdict table |
| F3 | The first day-1 replay **crashed** (a duplicated keyword argument in the trace call). Every other check still said PASS on a run that collected nothing | bug fixed; new check **C0** fails a run that collected no board. The crashed run is kept | accepted | `archive/CRASHED-replay-20261114-attempt1/`, `9403daea` |
| F4 | The second replay's quote check (C3) failed on 3 of 281 quotes. 2 were Spotify "quotes" stitched across two fields, because the text was normalized **before** splitting sentences; 1 was a real 3-word sentence, "No Visa/Relocation Support.", rejected by rule Q1's 4-word minimum | the split was fixed in code. **Q1 was reopened by Smit** (3 words) and a sponsorship direction added, both logged as PLAN v1.2 rather than edited into v1.1. The attempt is kept | Q1: modified by Smit | `archive/ATTEMPT2-replay-20261114-quote-bug/`, PLAN change log |
| F5 | The word "sponsor" matched "conference sponsorship" and "where we sponsor"; one events sentence became "offers sponsorship" | a second check that reads meaning: one Claude call labeled all 19 sentences; it put 11 as not about visas. The word-matching had given a direction to 2 of them, and the other 9 were hidden as "mentions it, unclear". The first write-up said "2 disagreements"; the review showed that understated it | Smit counts this check as a second opinion, **not** independent | `evidence/sponsorship-live-20261128.json` |
| F6 | Day 2: Linear's 3 missing postings were recorded `missing_not_checked` instead of "cannot verify". The budget test ran before the Ashby rule, and LA had spent its 20 lookups on Spotify. **No check caught it**: the summary and C1 both read the same memory | fixed after the run, with a test and mutant M5. The live memory keeps the wrong label, as recorded. The rebuilt C1 (F15) now catches it | caught later; the live data keeps the label | EVIDENCE.md "What no check caught", `ed2d0ade` |
| F7 | Airbnb 8274152 was counted **new** on 11-28, but it was on the board on 10-28 (Job-Search Agent 1) | recorded as "new is not new"; no code change, since memory cannot know what it never saw | unresolved | `evidence/new-is-not-new-8274152.txt` |
| F8 | The two workers never actually raced on the live run (they wrote 9 s apart) | the race was forced with a barrier on copies of memory v4, plus a control with the version check removed | — | `runs/trigger-20261128/result.json` |
| F9 | Check C5 (the plan's headline counterexample) passed on the live run with **nothing to compare**: all four boards loaded | a SEEDED Figma failure on a copy of memory v4 | — | `evidence/failed-board-SEEDED.json` |
| F10 | That seeded failure **crashed the checks**: a failed board's saved body is HTML, not JSON | checks now skip unreadable raw files. A real Figma outage would have broken the report | accepted | `48f6fd6f` |
| F11 | Mutant M3 (the summary check ignores one number field) survived: the test looped over the code's own field list, so it shrank with the code | the test now takes its list from PLAN rule S1; 10 of 10 caught | — | `tests/mutation-log.md`, `11e0f28f` |
| F12 | A test for "quotes do not span fields" first failed because a quoted heredoc wrote a literal `\n` | test string fixed; the code was right | — | `tests/test_agent_parts.py` |
| F13 | The README draft said 22 tests and 36 lookups; the files say 17 and 40 | corrected before commit by recounting | — | README |
| F14 | The seeded injected posting was still **kept** by the filter (a US software job) | recorded: the protection is that text never reaches a prompt, not that bad postings are dropped | unresolved | WORKERS.md |
| F15 | A separate Claude reviewer (given only the brief and this folder, read-only) regraded everything: commit order, counts and evidence all held. It found: the sponsorship false-friend rate understated (2 vs 11 of 19); check C1 recounting only part of the summary from source; "the workers did not collide" when both had read v2; a test that only read a saved file; a set-order nondeterminism; a timestamp claim that could not be proven | C1 rebuilt to recount every number from source. **It then failed Claude's real summary on the Linear defect (0 vs 3)**, the bug the first check had missed (F6). The test now re-runs the checks; sorted order; wording corrected | accepted | EVIDENCE.md, `tests/test_checks.py`, `src/checks.py` |
| F16 | Commit `7d9ce0ca` (the review fixes) went in broken: the rebuilt recount read the board config from the folder the seeded demos redirect, so both demos crashed; and mutant M4 survived, because the headline-digit test started from the real summary, which now fails on another field anyway | config read from a fixed code location; the test starts from a corrected summary; 10 of 10 caught again; demos re-run | — | next commit, `tests/mutation-log.md` |
| — | **Not done:** a natural race; a second live day after the fixes; rewording the injection to beat the flag; any test written by Smit before reading Claude's code | stated in README "Not checked" | — | README |

## In my own words — Smit Patel — November 28, 2026

### What surprised me

The important surprise in this project is that the first summary check agreed with the
agent while both were wrong. The agent labeled three missing Linear postings as
`missing_not_checked`, and the summary said there were zero unverifiable postings.
The original check reused the agent's memory for that count, so it repeated the same
mistake. Recounting from the raw responses, earlier memory, and lookup evidence exposed
the difference: zero claimed versus three recounted. Agreement is weak evidence when
both sides depend on the same incorrect intermediate result.

Evidence: EVIDENCE.md, “What the first checks missed, and the rebuilt check caught”;
FRICTIONAL F6 and F15; tests/test_checks.py.

### What I checked myself, and how

I read README.md, PLAN.md, EVIDENCE.md, MEMORY.md, and WORKERS.md. I reviewed the
plan's dependencies and stop conditions, the evidence matrix, the versioned memory
rule, and why the workers have independent inputs but share the same reasoning code.
I checked the recorded test results and compared them with the saved evidence: 19
offline tests passed, the mutation log caught all 10 deliberate bugs, and the summary
recount exposed both the planted error and the real Linear discrepancy.

I also reviewed the forced race, its control without the revision check, the seeded
failed-board demonstration, and the injection demonstration. I confirmed my review
and authorized the sign-off on November 28. Reviewing these results does not make
the original code or tests my unaided work; Claude's contributions remain recorded
in SOURCES.md.

Evidence: README.md, “How”; tests/test_memory.py; tests/test_checks.py;
tests/test_agent_parts.py; tests/mutation-log.md; runs/trigger-20261128/result.json;
evidence/failed-board-SEEDED.json; evidence/injection-SEEDED.json.

### What the checks or review exposed

The planted count of 99 instead of 79 tests whether an obvious summary error is caught.
The Linear defect is more revealing because it came from the agent itself. A passing
suite here does not mean the historical summary passes every check: one test expects
C1 to fail on that preserved defect. The archived run must keep its original evidence,
and the failed summary must stay withheld rather than being rewritten to look correct.

The failed-board example also matters: a worker writing the whole memory file could
accidentally erase a board it could not fetch. Copying untouched board sections and
comparing them in the seeded failure makes that promise testable.

Evidence: EVIDENCE.md; PLAN.md rule M3; evidence/failed-board-SEEDED.json;
tests/test_checks.py::SummaryCheck.test_real_summary_fails_only_on_the_linear_defect.

### What I accept, and why

My sign-off accepts the project with its documented limits. The recorded plan review
accepted 11 of 12 criticisms, kept S10 in place by rejecting #5, and later changed Q1
from four-word to three-word quotes so a real sentence such as “No Visa/Relocation
Support.” could be used without inventing extra words. I agree with that rationale after reviewing the recorded findings.

The two workers have separate board inputs but share their code. I therefore treat them
as parallel collectors, not independent opinions. Likewise, Claude's sponsorship reading
is a second opinion, not established truth. The version rule is useful because a stale
writer must re-read and re-apply its changes instead of overwriting another worker's work.
The forced race and its deliberately broken control provide evidence for that mechanism.

Evidence: PLAN.md sections 7–8 and change log; review/REVIEW-claude-2026-11-28.md;
WORKERS.md; runs/trigger-20261128/result.json.

### What remains unresolved

“New” means new to the stored history, not newly advertised: Airbnb 8274152 had appeared
before the memory's horizon. The saved live memory still has the three Linear labels
from before the fix; the fix has not been shown in another live day. A natural write
collision was not observed, so the concurrency evidence comes from forced races.
The injection flag can miss reworded instructions, even though the summary's structural
boundary keeps posting text out of its input. Sponsorship interpretations and unchecked
missing postings still require care.

The rejected-write example shows why the retry must re-read the current version and
re-apply its changes rather than submit stale data again. I want to examine more complex
interleavings and what happens if a process crashes between state and notes writes. Before
using a posting to make an application decision, I would also check its current source
and the meaning of any sponsorship statement rather than relying on the stored label.

Evidence: MEMORY.md, “New is not new”; WORKERS.md; src/memory.py;
README.md, “Not checked.”
