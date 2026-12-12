# Live day 3: a yes left to expire (Wednesday 2026-12-09 to Friday 2026-12-11)

Added after the outside review (finding 6): live day 2 could not show a live refusal, because live day 1's yes was
used within minutes. This sitting makes a real decision and leaves it unused, so the gate's expiry can be shown on
the real records. It is also the first proposal under APPROVAL.md 1.3's limit of 3 postings. I ran `review` and `decide` in my own terminal.

| Step | When (ET) | What happened | Record |
|---|---|---|---|
| watchers | Wed 11:32 PM | W1 (OpenAI) finished; W2 ended incomplete, as designed (the made-up board answered HTTP 404); Verkada and Palantir were read | `runs/2026-12-10T043252.263740Z-W1/`, `runs/2026-12-10T043252.263798Z-W2/` |
| propose | Wed 11:32 PM | 3 postings (at most 3, rule 5 as of 1.3), 3 more waiting; fingerprint `d40294f1...` | `js5/approvals/p-2026-12-10T043259Z/proposal.json` |
| review and decide | Wed 11:35 to 11:41 PM | defer 1 (Palantir "Software Engineer - Environment Platform", again), approve 1 (OpenAI "Software Engineer, Compute Foundations"), refuse 1 (OpenAI "Software Engineer, Host Assurance"); measured review time 5 min 1 s | `REVIEW.md`, `review.json`, `decision.json` in the same folder |
| independent check, open decision | Wed 11:46 PM | 4 passed, 0 failed, 3 informational: not closed, and the queue holds nothing from it | [day3/independent-check-open.txt](day3/independent-check-open.txt) |
| left unused | until Thu 11:41 PM | the yes expires at `expires_at`, 2026-12-11T04:41:00Z | `decision.json` |
| the use, after expiry | Fri 2026-12-11 9:23 PM | **refused: "the yes has expired (rule 4)"**, exit 3; nothing written to the queue (still queue.v1.json), no board fetched, the attempt recorded | [day3/use-after-expiry.txt](day3/use-after-expiry.txt); `attempts/2026-12-12T022355Z-1-refused.json` in the proposal's folder |
| independent check, after the refusal | Fri 9:23 PM | 4 passed, 0 failed, 3 informational: still not closed, the queue holds nothing from it; gate-status counts 1 posting "approved but expired unused" | [day3/independent-check-after-expiry.txt](day3/independent-check-after-expiry.txt); the gate-status output was saved on 2026-12-12, unchanged since: [checks-2026-12-12/gate-status.txt](checks-2026-12-12/gate-status.txt) (updated 2026-12-12) |

## My reasons, as I typed them

- **Defer**, Palantir: "Requires 1+ years of mentoring or technical leadership experience, which Jane's profile does
  not confirm." (On live day 1 I deferred the same posting.)
- **Approve**, OpenAI Compute Foundations: "Strong match for Jane's infrastructure, Kubernetes, APIs and distributed
  systems experience."
- **Refuse**, OpenAI Host Assurance: "The role focuses heavily on infrastructure security and host assurance, which
  is outside Jane's preferred engineering areas."

## My review time

- **Measured:** 5 minutes 1 second, from `review_started_at` (04:35:59Z) to `decided_at` (04:41:00Z).
- **What there was to read:** the three descriptions hold 3,129 words.
- Under rule 5 (1.3), the time is recorded and never taken as proof that I read everything.
