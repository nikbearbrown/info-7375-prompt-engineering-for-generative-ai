# Sign-off: Job-Search Agent 5

In the brief's template, written from the record on 2026-12-11; I read every line before I signed. Each line points to its record.

```text
Sign-off — Job-Search Agent 5

Checked:      - A changed posting cancels my yes: my own test, tests/test_aravind_gate.py (posting 2's
                description changes after my yes; the use is refused, the queue stays empty, all three
                postings come back to me).
              - The queue holds exactly what I approved: live day 1 (4 approved, 1 deferred, 4 queued) and
                the independent checker, tools/check_approval.py, 6 passed, 0 failed.
              - A yes expires: live day 3, my unused yes refused as expired on 2026-12-11, nothing written.
              - The independent checker catches a queue edited by itself: the controlled failure, triggered on
                purpose, with my prediction locked first (js5/CONTROLLED-FAILURE.md).
              - The skip rate: 12 of 20 cards skipped, against my 20 labels frozen before scoring
                (tools/score_eval.py, js5/eval/2026-12-07T044944Z/RESULTS.md).
              - Every claim in js5/REPORT.md traced to its record: tools/claim_graph.py, 17 of 17 supported.

How:          - By hand: my labels, my decisions on live days 1 and 3, my prediction, my verdicts on the
                outside review's 14 findings, my Gap Account.
              - By my own test: tests/test_aravind_gate.py (the case and the change are mine; I had
                opened the gate's code before I wrote them).
              - By recomputation: the independent checker (written from APPROVAL.md by separate sessions that never
                opened the gate's code), the claim graph, the evaluation scorer.
              - With Claude's help: the gate's code and tests, every checker and tool, the drafts of the
                documents from my notes, the red-team attack, the outside review.

Cleared by:   - APPROVAL.md 1.0, 1.1, 1.2 and 1.3: me, each version (2026-12-06, 12-07, 12-09, 12-09).
              - Each decision at the gate: me (live day 1, 2026-12-08; live day 3, 2026-12-09).
              - REGISTER.md and its changes: me.
              - The recovery from the controlled failure: me ("C: both", 2026-12-09).
              - The outside review's findings: me, all 14 judged genuine.
              - The push, the course PR and the Canvas upload: me, still to clear.

Not checked:  - Whether I read each posting closely: the clock measures time, and I used AI assistance on
                live day 1.
              - The boards' terms of use: read by a model on 2026-12-09, not by a lawyer; robots.txt not read.
              - Whether a clearance or export-control posting really excludes someone in Jane's situation:
                only the employer and Northeastern's Office of Global Services can say.
              - A queued posting is never checked again after it is queued (known gap 1).
              - Struck-through text can read as its opposite (known gap 2).
              - The filter on postings outside the 20 cards.
              - What lies outside the repo: my private folder, Claude Code's transcripts, whether deletions
                in the register happen.
              - A reviewer who did not build the project: no classmate or TA has reviewed it.

Not claiming: - That any posting in Jane's queue is open today, or a good job for her.
              - That the filter is right: it disagreed with my labels on 5 of 20 cards.
              - Protection against someone who can edit files on this laptop: a decision edited together
                with the queue passes the independent checker.
              - Authentication: the approver is a typed name and a code, not a login.
              - That anyone was contacted: Jane is fictional, and nobody was.

Signed or withheld: Signed, Aravind Sundaravadivelu, 2026-12-11

Corrected 2026-12-12: the How line on my own test said "By a test I wrote before reading Claude's
code". I had opened job_agent/approval.py before I wrote my part, so it now says so.

Signed again, Aravind Sundaravadivelu, 2026-12-12
```

Records: [APPROVAL.md](../APPROVAL.md), [REGISTER.md](../REGISTER.md), [LIVE-DAY-1.md](LIVE-DAY-1.md),
[LIVE-DAY-3.md](LIVE-DAY-3.md), [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md),
[RESULTS.md](eval/2026-12-07T044944Z/RESULTS.md), [CLAIM-GRAPH.md](CLAIM-GRAPH.md),
[packet/audit-note.md](../packet/audit-note.md) (the findings, my verdicts and the Gap Account).
