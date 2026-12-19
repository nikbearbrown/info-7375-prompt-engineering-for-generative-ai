# js5/: the records of JS5

Every file and folder in js5/, and what it is. The main [README](../README.md) says which part of the brief each one
answers. Index added on 2026-12-12.

## Documents

| File | What it is |
|---|---|
| [REPORT.md](REPORT.md) | the final report: 17 claims, each traced to its record |
| [CLAIM-GRAPH.md](CLAIM-GRAPH.md), [CLAIM-GRAPH.json](CLAIM-GRAPH.json) | the claim-to-evidence graph: the edges, written by hand, and the table `tools/claim_graph.py` writes from them |
| [LIVE-DAY-1.md](LIVE-DAY-1.md) | live day 1 (2026-12-08): the watchers, a proposal of 5, my decision, the use and the independent check |
| [LIVE-DAY-2.md](LIVE-DAY-2.md) | live day 2 (2026-12-09): the watchers again, the queued postings re-read, and the checks on the real files |
| [LIVE-DAY-3.md](LIVE-DAY-3.md) | live day 3 (2026-12-09 to 2026-12-11): a decision on 3 postings left unused, then refused as expired |
| [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) | the failure triggered on purpose: my prediction, the trigger, what caught it and my recovery |
| [SIGNOFF.md](SIGNOFF.md) | my sign-off, in the brief's template |
| [MUTANTS-2026-12-08.md](MUTANTS-2026-12-08.md) | the planted-mistake run of 2026-12-08, word for word: 179 of 179 caught |
| [TERMS-OF-USE-2026-12-09.md](TERMS-OF-USE-2026-12-09.md) | the three boards' API docs and terms pages, read by a model on 2026-12-09 |

## Folders

| Folder | What it holds |
|---|---|
| [approvals/](approvals/) | the gate's records, one folder per proposal: `proposal.json`, the review page `REVIEW.md`, `review.json` and my `decision.json`; then how it ended: `closed.json`, `queue-written.json` and the independent check for live day 1's use, `attempts/` for live day 3's refused use |
| [queue/](queue/) | Jane's apply queue: `queue.v1.json`, the 4 postings I approved on live day 1 |
| [runs/](runs/) | the gate's fresh fetch of the boards at the moment of use on live day 1, each saved answer with its SHA-256 |
| [eval/2026-12-07T044944Z/](eval/2026-12-07T044944Z/README.md) | the evaluation set: 20 blind cards, my labels frozen first, the sealed kinds, the results and what was learned after the reveal |
| [attack/2026-12-07T044037Z/](attack/2026-12-07T044037Z/README.md) | the red-team attack on the gate: its brief and report, word for word, and its reruns before and after the fixes |
| [checker-helper/](checker-helper/README.md) | the independent checker's two writers: their briefs and every file each opened |
| [review/2026-12-09T075807Z/](review/2026-12-09T075807Z/README.md) | the outside review: its brief and its 14 findings, word for word |
| [day2/](day2/) | live day 2's saved checks on the real files |
| [day3/](day3/) | live day 3's saved checks and the refused use's output |
| [checks-2026-12-12/](checks-2026-12-12/README.md) | records saved before submission: the gate's status, the packet validator's answer and the newest planted mistakes |
