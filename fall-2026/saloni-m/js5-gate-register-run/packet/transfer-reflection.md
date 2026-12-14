# 10. Transfer reflection and the decision

Previous: [audit-note](audit-note.md). Back to the [brief](brief.md).

Written in Chapter 15's two labelled parts, so my judgment can be told apart from the draft. Part A is
Claude Code's comparison of the four options against the recorded evidence. Part B is mine.

## Part A — what Claude produced (Memo A, 2026-12-13)

The same evidence, put against each option. The criteria are the chapter's; the weights are not
Claude's to choose.

| criterion | evidence (graph row) | ship | narrow | defer | stop |
|---|---|---|---|---|---|
| benefit | 1,769 postings reduced to 45 candidates and 8 reviewed at a time (C1–C2); dead postings never reach the tracker (C9; A9) | full | most of it | none yet | none |
| data exposure | public ads only; raw files hold posting text for 60 days (REGISTER D1) | as is | as is | — | retire `out/` |
| action consequence | one local CSV; I apply by hand (action map) | low | low | none | none |
| evidence strength | 13 leaks in 111 cases (C6), mostly SYNTHETIC (C8); 5 real leaks are all customer-facing "Applied AI" roles; of 14 real misses, 12 have no role word in the title (9 of them "…Engineer" titles such as "Software Engineer, Codex Core Agents") and 2 had one but fell below the threshold on the 5-years penalty | weak for "worth her time" | stronger if the claim is narrowed to "live, eligible, matches role words" | — | — |
| reversibility | a tracker row is deletable; an application is not | — | — | — | — |
| review labor | 8 items per review, 37 more queued (C1, queue file) | 5 reviews to clear one day's queue | fewer if narrowed (e.g. one board, or a role veto) | — | — |
| unresolved | C17 (no record can show what was read); sponsorship unstated on all 3 exported postings; C15/C16 and the controlled failure are now resolved (see evidence) | does not block the tracker; blocks applying until sponsorship is confirmed | — | — | — |

**Sensitivity:** if the export step were removed, nothing changes but convenience. If the evaluation
set had no SYNTHETIC cases, the leak count would fall from 13 to 5 and look better than it is. If A9
disagreed once on a real (not simulated) posting, the design already refuses the export.

## Part B — mine

SALONI-WRITES (each point needs a pointer to a record: a CLAIMS row, a file, a commit):

1. **The decision: ship / narrow / defer / stop**, for your own use of this agent tomorrow, and why.
   (Name the condition and owner if you defer; name what you cut if you narrow.)
2. **What you add that the packet could not show** (something only you know).
3. **Why the evidence should be trusted**, citing graph rows, not Claude's confidence.
4. **One task you will hand to an agent more readily after this work**, with the evidence behind it.
5. **One task you will keep practising yourself**, and why it has to stay practised.
6. **One decision that stays human**, whatever the evidence.
7. **One sentence of restraint:** what this packet does not establish.
