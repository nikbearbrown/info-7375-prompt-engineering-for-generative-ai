# Claim-to-evidence check

Written by `python3 -m agent5 claimcheck` from `claims/claims.json`. Each supported claim was checked against the record named here; unsupported claims have no record and stay marked.

| ID | Claim | Result | Record | Check |
|---|---|---|---|---|
| C1 | The earlier real collection (JS4, 2026-12-06T18:57:28Z) saw klaviyo 131 and hubspotjobs 63 postings. | **supported** | `runs/2026-12-13T18-56-41Z-live/baseline-memory.json` | all found |
| C2 | The first JS5 live run (2026-12-13T18:56:41Z) saw klaviyo 126 and hubspotjobs 51. | **supported** | `runs/2026-12-13T18-56-41Z-live/report.md` | all found |
| C3 | Since Dec 6, 35 remembered postings were not observed (klaviyo 12, hubspotjobs 23) and 18 were new (7, 11). | **supported** | `runs/2026-12-13T18-56-41Z-live/report.md` | all found |
| C4 | Two of the unobserved hubspotjobs postings returned HTTP 404 when rechecked one by one. | **supported** | `runs/2026-12-13T18-56-41Z-live/report.md` | all found |
| C5 | The inherited filter kept 1 of 177 postings in the first JS5 run. | **supported** | `runs/2026-12-13T18-56-41Z-live/decisions.json` | 1 KEEP of 177 |
| C6 | On the 14-item evaluation set the agent skipped 11 (78.6%); Ashwin's blind labels expected 12. | **supported** | `eval/RESULT.json` | all found |
| C7 | The agent disagreed with Ashwin's labels on P1, P2 (kept, labeled SKIP) and E6 (skipped, labeled KEEP). | **supported** | `eval/RESULT.md` | all found |
| C8 | An approval of the first proposal, fingerprint 3236ffbc..., was recorded under the name Ashwin Thankachan at 19:13:11Z, with his statement. The record holds the name given to the command, not an authenticated identity (F12); Claude Code ran the command at Ashwin's instruction. | **supported** | `approvals/gate-log.jsonl` | 1 matching event(s) |
| C9 | The SIMULATED 404 at the pre-release check was caught: the fingerprint still matched, release exited 2, nothing was released. | **supported** | `failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json` | all found |
| C10 | The trigger left the real gate log unchanged (same sha256) and the real run folder with the same number of files. The original trigger did not compare each file's content hash; that comparison was added later (F9, 74949cfe) and the saved trigger was not rerun with it. | **supported** | `failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json` | all found |
| C19 | After gate approve became interactive-only, Ashwin approved proposal d43c88be... at 23:05:41Z from a terminal, 125.8 seconds after the prompt. The record shows a terminal, not a person. | **supported** | `approvals/gate-log.jsonl` | 1 matching event(s) |
| C11 | Recovery needed a new proposal (fingerprint fc3984e4...) and a new approval (19:20:56Z). | **supported** | `approvals/gate-log.jsonl` | 1 matching event(s) |
| C12 | Every released posting was rechecked live at release (HTTP 200) and matched the approved proposal. | **supported** | `runs/2026-12-13T19-14-09Z-live/release-2026-12-13T19-21-31Z/release-result.json` | all found |
| C13 | Changing one posting's pay text (PLANTED, in a copy) refused the old yes at approve and at release. | **supported** | `evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json` | all found |
| C14 | The released posting's sponsorship is unknown: the posting has no sponsorship or work-authorization wording. | **supported** | `runs/2026-12-13T19-14-09Z-live/released-shortlist.md` | all found |
| C15 | No model was called at runtime in either JS5 live run. | **supported** | `runs/2026-12-13T19-14-09Z-live/manifest.json`, `runs/2026-12-13T18-56-41Z-live/manifest.json` | all found |
| C16 | Every network request in the JS5 runs and the release went to boards-api.greenhouse.io. | **supported** | `runs/2026-12-13T18-56-41Z-live/trace.jsonl`, `runs/2026-12-13T19-14-09Z-live/trace.jsonl`, `runs/2026-12-13T19-14-09Z-live/release-2026-12-13T19-21-31Z/trace.jsonl` | 13 requests, 0 elsewhere |
| C17 | The released posting is still accepting applications. | **unsupported** | — | HTTP 200 means the board still lists it, not that anyone is hiring; no record can show this. |
| C18 | The Claude Code transcripts will be deleted after grading (REGISTER.md R1). | **unsupported** | — | A future intention; no record exists yet. |

## Removed orphan claim

- **O1** REGISTER.md and CONTROLLED-FAILURE.md: Ashwin's text was "typed ... shortly before 14:10 ET". No record supported 14:10. The record is the commit time, 14:06:30 ET (15cf41ca). Removed and replaced by "14:07" in 87bf42c0 and 11ab4839.

## Graph

```mermaid
graph LR
  C1["C1 supported"] --> R1["runs/2026-12-13T18-56-41Z-live/baseline-memory.json"]
  C2["C2 supported"] --> R2["runs/2026-12-13T18-56-41Z-live/report.md"]
  C3["C3 supported"] --> R2["runs/2026-12-13T18-56-41Z-live/report.md"]
  C4["C4 supported"] --> R2["runs/2026-12-13T18-56-41Z-live/report.md"]
  C5["C5 supported"] --> R3["runs/2026-12-13T18-56-41Z-live/decisions.json"]
  C6["C6 supported"] --> R4["eval/RESULT.json"]
  C7["C7 supported"] --> R5["eval/RESULT.md"]
  C8["C8 supported"] --> R6["approvals/gate-log.jsonl"]
  C9["C9 supported"] --> R7["failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json"]
  C10["C10 supported"] --> R7["failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json"]
  C19["C19 supported"] --> R6["approvals/gate-log.jsonl"]
  C11["C11 supported"] --> R6["approvals/gate-log.jsonl"]
  C12["C12 supported"] --> R8["runs/2026-12-13T19-14-09Z-live/release-2026-12-13T19-21-31Z/release-result.json"]
  C13["C13 supported"] --> R9["evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json"]
  C14["C14 supported"] --> R10["runs/2026-12-13T19-14-09Z-live/released-shortlist.md"]
  C15["C15 supported"] --> R11["runs/2026-12-13T19-14-09Z-live/manifest.json"]
  C15["C15 supported"] --> R12["runs/2026-12-13T18-56-41Z-live/manifest.json"]
  C16["C16 supported"] --> R13["runs/2026-12-13T18-56-41Z-live/trace.jsonl"]
  C16["C16 supported"] --> R14["runs/2026-12-13T19-14-09Z-live/trace.jsonl"]
  C16["C16 supported"] --> R15["runs/2026-12-13T19-14-09Z-live/release-2026-12-13T19-21-31Z/trace.jsonl"]
  C17["C17 unsupported"] --> NONE[no record]
  C18["C18 unsupported"] --> NONE[no record]
```

## Links: 125 relative links in all Markdown files of the folder, 0 broken

- packet/ alone: 89 links, 0 broken
