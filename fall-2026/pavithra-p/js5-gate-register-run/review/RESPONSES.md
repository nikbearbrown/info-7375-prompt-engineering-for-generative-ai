# Responses to the two reviews of PLAN.md v1.0

Reviewed version: review/PLAN-v1.0-as-reviewed.md (sha256 prefix 69f2d4cf2eaf004e). The reviews are in review/review-1-claude.md and review/review-2-chatgpt.md. The changes went into PLAN.md v1.1; the right-hand column names the section.

Claude Code drafted this table. Each response is my decision, given when I approved v1.1.

Before answering, I checked these points against my files (2026-12-12):
- In replay mode, the JS4 watcher makes no lookups (agent4/watcher.py, the lookup method returns None when replaying). For such a posting, C1 answers "supported" because it is in a board list (agent4/checks.py, c1_listed).
- On the saved Nov 25 lists, filter v1.1 ranks greenhouse:pinterest:7838591 second in watcher A's top 4 (score 6).
- Filter v1.1 has max_years 5, so a 2+ against 3+ years pair would not cross the filter's boundary.

## Review 1 (Claude subagent)

| # | Point | Response | v1.1 |
|---|---|---|---|
| 1 | The JS4 replay cannot read the JS3 trace of Nov 25 | Accepted. A new, tested REPLAY adapter writes JS4-format trace files from the Nov 25 raw lists. It sits outside the MANIFEST. | 9 |
| 2 | Which check catches the drill is undefined; the expiry time basis | Accepted. Expiry counts from the source fetch time. The drill runs in two stages: original stamps (the expiry rule must refuse it), then the same bytes stamped with the drill time on purpose (only the independent check can catch it). | 6, 9 |
| 3 | Ashby has no per-posting URL | Accepted. For Ashby, the independent check uses list membership only, labelled as such and listed under Not checked. The v1.0 sentence "confirms that each posting is still open" is narrowed and kept as a removed orphan claim. | 10, 12 |
| 4 | The live check is not independent of C1 | Accepted. It becomes separate code with no imports from agent, agent4 or agent5, enforced by a test. Greenhouse and Lever get a second route (fresh list membership). The independence is stated as being in time and code, not in source. | 10 |
| 5 | Escalate is never shown | Accepted. There is a real escalate rule, a named owner, and the record stays open because Rohan is simulated. | 6 |
| 6 | PREDICTIONS.md is only placeholders | Accepted. I fill it in and commit it alone before APPROVAL.md and before any run. The chapter 13 sentence is added. | 4 (P0) |
| 7 | The evaluation set and the skip rate | Accepted: 4+ against 5+ years; the skip rate uses what the filter kept, not the capped shortlist; small sets are reported by name; each case names the component that must skip it; some cases come from my JS3 hand labels. | 8 |
| 8 | Fingerprint fields, batches, the view, release from the JSON | Accepted. All of these, plus one changed posting run against my real approval. | 5, 7 |
| 9 | "Cannot be given on my behalf" goes too far | Accepted. Approvers are listed, not authenticated. I give the approval in my own Terminal app, and the plan states this as a trust assumption. | 6 |
| 10 | My own tests | Accepted in part. I write the test expectations myself, in plain words, in PREDICTIONS.md section 4 before the gate code. Claude Code turns them into unittest, and the tests say so. | 4 (P0), 15 |
| 11 | The register has no outline | Accepted. The outline includes the claude -p data flow to Anthropic. | 2, 11 |
| 12 | Packet map, JS1 action surfaces, audit predictions, Gap Account | Accepted. A new action-surface map is written for this agent. | 12, 13 |
| 13 | The recovery is unspecified | Accepted. The 8-item casebook. The live memory sha256 is checked to be unchanged after the drill. | 9 |
| 14 | Submission step, Frictional timing, time budget | Accepted. | 4 (P12), 17 |
| 15 | Minor items | Accepted: filter v1.1 cited; the title ends in "(USA)"; 42 of 646; independent-check disagreement is the gate working, not a reason to replan; future tense. | 3, 8, 9, 18 |

## Review 2 (ChatGPT)

| # | Point | Response | v1.1 |
|---|---|---|---|
| 1 | The fingerprint must cover the source content and batches; release uses the verified snapshot | Accepted. | 5 |
| 2 | Isolate human approval from Claude Code | Accepted. I approve in my own Terminal app, outside Claude Code. The remaining trust assumption is stated. | 6 |
| 3 | Persist use and revocation | Accepted: an append-only decision log, one-use markers created atomically, and a restart test. | 6 |
| 4 | Concrete refuse, defer and escalate | Accepted. | 6 |
| 5 | Quantify the attention budget | Accepted. My number goes in PREDICTIONS.md before the run. | 4 (P0), 7 |
| 6 | Run the evaluation set as its own step | Accepted (P3b). | 4 |
| 7 | More adversarial cases | Accepted in part. Added: an explicit sponsorship restriction (PLANTED unless a real one turns up), a remote role restricted to Canada, a senior role matching every keyword, embedded instructions (PLANTED), and a fitting junior role with weak keyword overlap as a must-keep case I expect the agent to fail. "HTTP 200 but closed" is tested only as a PLANTED case for the independent check: in JS4 these boards answered closed postings with 404. "Location changed after approval" is a gate test, not an evaluation case. | 8 |
| 8 | Define the skip-rate denominator | Accepted. | 8 |
| 9 | The register inventory | Accepted. | 11 |
| 10 | Consent, contest route, pause | Accepted. | 11 |
| 11 | The replay may not reach the proposal | Accepted. Both facts were checked (see the top of this file). The success criterion is written, and if it fails, a dated amendment comes before any other injection. | 9 |
| 12 | Independence of the check; network error is not "closed" | Accepted. | 10 |
| 13 | The full recovery sequence | Accepted. | 9 |
| 14 | The drill must not depend on the live release | Accepted. The drill needs only the code, not L1. | 4 |
| 15 | Unsupported and orphan claims | Accepted. The orphan is a real one from v1.0, not an invented one. | 12 |
| 16 | Map the ten documents | Accepted. | 12 |
| 17 | Link check timing; sibling links break in the zip | Accepted. The link check runs last. Links to JS1 to JS4 use GitHub URLs pinned to commit f7b22a6 and are checked offline with git show. | 12 |
| 18 | Audit prediction and Gap Account | Accepted. | 13 |
| 19 | Decision criteria in advance; transfer reflection | Accepted. | 14 |
| 20 | Name my own checks | Accepted. MANUAL-01 to MANUAL-04. | 15 |
| 21 | Frictional from P0 | Accepted. Dated entries start with these reviews. | 4 |
| 22 | The submission step | Accepted (P12). | 4 |
| 23 | Language, toolchain, commands | Accepted (README). | 16 |
| 24 | Label L1 by provenance | Accepted: "LIVE FETCH, SEEDED MEMORY". | 4 |
| 25 | Point historical facts to their records | Accepted. | 3, 9 |

Not adopted: ChatGPT's score estimate of 70 and Claude's of 72 to 80. These were estimates for v1.0 as written, not grades, and they are recorded only in the reviews.

No second review of v1.1: on 2026-12-12 I decided to go ahead with v1.1 (sha256 prefix 410fe9a4526db094) without sending it back to ChatGPT.
