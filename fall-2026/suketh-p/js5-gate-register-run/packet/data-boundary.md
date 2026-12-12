# Data boundary · Job-Search Agent 5

*Claude Code drafted this page on 2026-12-11, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything. The rules are the student's, in [REGISTER.md](../REGISTER.md#data-and-retention); this page shows where they apply in this folder and what the records show.*

## What comes in, and its class

| Data | Class in REGISTER.md | How it came in | Record |
|---|---|---|---|
| The three boards' public listings | Public | R3: one HTTPS GET per board, 1,547 postings | [R3's log](../evidence/live/2026-12-11-R3-live-1.txt) |
| Single Greenhouse postings, each at its own address | Public | R4 (32 requests), R5 (8) and R6 (8) | [R4's log](../evidence/live/2026-12-11-R4-lookups-1.txt), [R5's log](../evidence/live/2026-12-11-R5-shortlist-1.txt), [R6's log](../evidence/live/2026-12-11-R6-recheck-1.txt) |
| The Nov 8 and Nov 24 captures, the memory file `state/state.json`, and JS4's replay memory `replay/state/state.json`, whose two runs are labelled SEEDED | Public | copied from JS4 (commit `75a49e4a`) when JS5 started, in `runs/`, `state/` and `replay/` | commit `54df5207` |
| Alex Morgan's profile | Synthetic | from the earlier assignments, marked fictional | [persona/alex_morgan.json](../persona/alex_morgan.json) |
| Other records inherited from JS3: the student's labels (`labels/`), the v0.1 shortlist with the model output JS3 saved (`shortlist/v0.1/`, including `claude/`), and the audit of the Nov 24 capture (`audit/v0.1/`) | Public | copied from JS4 when JS5 started | commit `54df5207` |
| Constructed test cases and scripted interactions (`fixtures/`, `transcripts/scripts/`) | Synthetic | copied from JS4 when JS5 started | commit `54df5207` |
| The student's labels, approvals, decisions and prediction | Public (labels, proposals and approval receipts) | the labels, approvals and prediction typed by the student in the chat; the decisions typed in the student's terminal and pasted into the chat; each saved here as pasted | [eval/labels.json](../eval/labels.json), [approvals/APPROVALS.md](../approvals/APPROVALS.md), [the decisions](../evidence/live/2026-12-11-decisions-as-pasted.txt), [failure/PREDICTION.md](../failure/PREDICTION.md) |

## What stays out

REGISTER.md keeps the real résumé, the application tracker, credentials, immigration documents and another person's data out of the project ("**0 days** in the project"), and keeps full approval conversations, private notes and any consent record in a local private folder.

- [.gitignore](../.gitignore) keeps caches, `.env`, `*.key` and a `private/` folder out of the repository.
- The chat with Claude Code is not saved in this folder. What is saved from it: the student's documents and labels as pasted, the approval requests and replies quoted in `approvals/APPROVALS.md`, and the student's terminal pastes of the gate decisions (the files whose names end in `-as-pasted.txt`).

## Access, retention and deletion

- Access: the files are on the student's machine and, once pushed, in the student's public GitHub fork. The agent itself reads the persona, the memory, saved run evidence and the files each offline step names. A live run writes only inside its own folder, `runs/ID/`; the offline steps also write the audit, the eval results, the queue and proposals, the decisions, the recheck receipts and, on APPROVED only, the list in `approved/` ([action-surface-map.md](action-surface-map.md)).
- Retention and deletion, by REGISTER.md's table: public run evidence for 180 days from capture, other public project evidence for 180 days from submission, synthetic fixtures and the code for 365 days from submission, full approval conversations for 30 days after final grading in a local private folder, and the real résumé and the like for 0 days ([REGISTER.md](../REGISTER.md)).

## What goes out

- Requests: HTTPS GET to the allow-listed addresses only. Each carries two headers, `Accept: application/json` and a `User-Agent` that names the course project ([jobwatch/net.py](../jobwatch/net.py)), and nothing about the persona or the student.
- Nothing is sent to an employer or a person. The approved list is a local file, and it says "The agent applies to nothing." ([approved/P-2026-12-11-2.md](../approved/P-2026-12-11-2.md)).
- Pushing this folder to GitHub publishes it. By REGISTER.md's classes, everything in it is public or synthetic. The logs also carried details of the student's machine, which REGISTER.md does not class: the macOS user name, in 24 files. It was in home-folder paths in 19 test-run logs and in the review's brief, and in the shell prompt, with the computer's name, in the two decision logs saved as pasted; the review's report quotes that prompt, and so does `packet/audit-note.md`. At the student's request (their ruling on the review's finding 13), Claude Code redacted them on 2026-12-11 before the push: the paths now begin with `~`, and the prompt reads `<user>@<host>`. Earlier commits of this branch still hold them, as JS4's logs, already pushed, do. The student gave the go-ahead to push on 2026-12-11.

## What the records show at the boundary

- Every lookup in R4, R5 and R6 went to its planned address, and every saved answer matches the SHA-256 in its trace ([lookup check, R4 and R5](../evidence/live/2026-12-11-lookup-check-R4-R5.txt); [R6](../evidence/live/2026-12-11-lookup-check-R6.txt)).
- R3 made 3 requests and did not write the memory file, so the run ended "incomplete" ([R3's log](../evidence/live/2026-12-11-R3-live-1.txt)). `git log -- state/state.json replay/state/state.json` shows one commit, `54df5207`: neither memory file has changed since JS5 started.
- REGISTER.md says a posting that contains someone's personal details is kept out of the submission. A scan of all 51 answers JS5 saved (R3 to R6) for email addresses and phone numbers found one address, `security@linear.app`, a company address, and no phone number ([the scan](../evidence/boundary/2026-12-11-contact-details-scan.txt)). The scan looks for those two patterns only: a person named in a posting without an address or a number would not be found.
