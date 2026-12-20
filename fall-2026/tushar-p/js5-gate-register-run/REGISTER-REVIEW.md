> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# REGISTER-REVIEW.md: gaps in REGISTER.md

Claude Code reviewed [REGISTER.md](REGISTER.md) (commit `b3da3ac6` as reviewed; REGISTER.md was later changed in `5259c166` and `bf8ea78d`) on 2026-12-09 against two things: the assignment's Step 2 list (Data, Owners, Never, People, Deferral) and the facts found in the repository on 2026-12-09. **Applied 2026-12-09.** Tushar states he approved all eight items (2026-12-09, in chat; no record), and they were added to REGISTER.md with three changes: G1 states the labels are Tushar's own classification; G3 leaves the 28 tracked files unedited because JS2–JS4 are already submitted; G8 reports a post-freeze gate run ([evidence/register-deferral/](evidence/register-deferral/RESULT.md)). The text below is the review as drafted, before those decisions. Each gap below has proposed text you can add, change or reject. Commands used: `git grep -l "$HOME"`, `grep`, `shasum -a 256`.

## Summary

| # | Assignment item | Gap | Severity |
|---|---|---|---|
| G1 | Data: "by the real policy" | No named policy defines public / synthetic / personal | Must fix or state honestly |
| G2 | Data: storage | The new live records now have a copy outside the ignored `out/` | Must decide |
| G3 | Data: personal (home paths) | 14 tracked JS3/JS4 files with the home path are not listed; "10" has no record | Must fix |
| G4 | Data: retention, deletion | No date, no owner of the cleanup, and the tooling only sees `out/` | Should fix |
| G5 | Owners and pause | The pause text describes the JS4 supervisor, not the JS5 gate's `revoke` / `NO` / no answer | Should fix |
| G6 | Never | Correct; the code enforcement is not stated | Optional |
| G7 | People | No reviewer row for the audit note (Claude or a person); the "Me" row predates the live records | Should fix |
| G8 | Deferral | 7981587 was never run through the gate; the promised isolated case does not exist | Must fix or state honestly |

## G1. No named policy defines the three labels

**Finding.** REGISTER.md bases the labels on the course [AI policy](../../../prerequisites/ai-policy.md) and the NIST Privacy Framework. Claude Code searched `prerequisites/ai-policy.md` for "public", "synthetic", "personal", "classif", "retention" and "delet". Only one match was relevant: line 37 says "public YouTube upload", which is not a data class. The NIST Privacy Framework is a framework, not a classification scheme, and it was not reopened (no network). The assignment asks for labels "by the real policy".

**Decision for you.** Either cite a classification policy you have opened yourself, such as a Northeastern data-classification policy if one applies (Claude Code did not verify that one exists), or state that the labels are your own. Do not cite a policy you have not read.

**Proposed text** (add after the first paragraph of "Data"):

> Neither the course AI policy nor the NIST Privacy Framework defines the labels public, synthetic and personal. I apply them as the assignment defines the three classes, and I am the one who assigns them. [If I cite a university data-classification policy, I name it here with its URL and the date I read it.] When I am unsure, I use the more restrictive label.

## G2. Live approval records now have a copy outside the ignored folder

**Finding.** REGISTER.md says live approval records, displayed packets and transcripts stay in "a private, ignored run directory under `out/`", with "only a redacted excerpt in shared evidence". On 2026-12-09, at your request, the full decision record, the packet and the session were copied to `evidence/live-run/`. That folder is not git-ignored (`.gitignore` ignores `/out/` only). The copies contain no home path and no approver name. They do contain the text you entered, the decision times and the session.

**Decision for you.** Commit them as shared evidence, or keep `evidence/live-run/` out of the commit and submit a redacted excerpt. If you commit them, the register must say so.

**Proposed text** (replace the "Where I keep it" cell of the "New live approval records…" row):

> The working copies are in the ignored `out/`. On 2026-12-09 I copied the first live review (`review-2026-12-09`: packet, decision record and session) unchanged into `evidence/live-run/`, with a sha256 manifest. Those copies have no home path and no contact details. They contain my decision, its time and the text I typed. I chose to share them as course evidence on [date].

## G3. Tracked files with a home path that the register does not list

**Finding.** `git grep -l "$HOME"` was run on 2026-12-09 from `fall-2026/tushar-p/`.

- **JS2:** 14 tracked files, all under `js2-loop-tools-diff/evidence/`. This matches the register's "broader literal search … found 14".
- **JS3, tracked, not mentioned:** 6 files: `evidence/runs/live-text-1/summary.json` and 5 under `evidence/test-runs/`. The register mentions only "the JS3 local run summary" under `out/runs/`, which is untracked. The tracked `evidence/runs/live-text-1/summary.json` is a separate copy.
- **JS4, tracked, not mentioned:** 8 files: `evidence/import/import-run.txt`, `evidence/import/source-js3-live-text-1/summary.json`, `evidence/import/supervisor-record.json`, `evidence/review/claude-code-check-v0.2-2026-11-30.md`, `evidence/runs/live-day2/supervisor/run-20261204T175113Z-77684b.json`, and 3 under `evidence/test-runs/`. The JS5 live packet links into this JS4 evidence tree.
- **JS5, tracked:** 0.
- **"The recon flagged 10 tracked JS2 evidence files…":** no recon record exists in the repository (`grep -ri recon` in JS5 finds only REGISTER.md). The 10 cannot be traced. See the orphan claim in [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md).

**Proposed text** (replace the paragraph that starts "The recon flagged…"):

> On 2026-12-09 a literal search of the tracked files (`git grep -l "$HOME"` from `fall-2026/tushar-p/`) found the home-folder prefix in 28 tracked files: 14 in JS2 `evidence/`, 6 in JS3 `evidence/` (including `evidence/runs/live-text-1/summary.json`) and 8 in JS4 `evidence/` (including the day-2 supervisor record). JS5 has none. The untracked JS3 `out/` summaries also contain it. Before I share again, I will replace the prefix with `[LOCAL_PATH]` in the current copies and update any hashes that cite them. Earlier commits still hold the original text; see the history procedure below.

Note: redacting a file changes its sha256. Claude Code checked the JS5 bindings on 2026-12-09. None of the 6 JS3 or 8 JS4 files appears in the live packet, `evaluation/manifest.json` or `config/gate.json`. The packet binds the JS4 raw listings, `memory.json` and the persona. So redacting those files would not change the live fingerprint. JS4's own `MANIFEST.json` or JS3/JS4 documents may still cite their hashes. That was not checked.

## G4. Retention has no date, no owner and no tool coverage outside `out/`

**Finding.** Every deletion row says "30 days after final grading and any appeal". No date is recorded. `python -m agent.gate retention-report --final-grading YYYY-MM-DD` lists only files under `out/` and deletes nothing. `delete-local` refuses any path outside `out/` (`agent/gate/register.py`, `delete_local`). So `evidence/live-run/`, the other tracked evidence and the sibling JS folders are outside the tooling. The deletion log goes to `out/deletion-log.jsonl`, which is itself ignored and local.

**Proposed text** (add at the end of "Data"):

> I own the cleanup. When the final grade is posted I will record the date here and run `python -m agent.gate retention-report --final-grading <date> [--appeal-closed <date>]`. That command covers `out/` only. For `evidence/live-run/`, the sibling JS folders and any exports, I will list the files by hand. I will delete each one under my control and add a line to `out/deletion-log.jsonl` with the date, the path and the size, never the content. Tracked files follow the history procedure above.

## G5. The pause rules describe JS4, not the JS5 gate

**Finding.** "Owners and pause rules" describes the JS4 supervisor's 115/120-second stop and lock. The JS5 gate makes no network run and is not launched under that supervisor. The JS5 ways to pause are these: do not answer, which records later; type `NO`; run `python -m agent.gate revoke --packet <path>` on an unused approval, which then defers; or do nothing, since the approval expires 30 minutes after a yes. The 2026-12-09 session showed one of them, a non-matching entry recorded as `later`.

**Proposed text** (add after the first paragraph of "Owners and pause rules"):

> For the JS5 gate itself, I pause by not answering the prompt or typing anything other than the exact `APPROVE` line (recorded as later), by typing `NO`, or by running `python -m agent.gate revoke --packet <path>` before an approval is used. An unused approval also expires 30 minutes after my yes. A reviewer who asks me to pause gets one of these, and I record which. The JS4 supervisor limits below apply only to the JS4 watcher runs that produced the saved evidence.

## G6. Never-list: correct, enforcement not stated (optional)

**Finding.** The list matches the assignment: apply, email or message, log in, scrape beyond the allow-list, store another person's data. It adds publishing and changing the persona. The code enforces part of it (`agent/gate/register.py`, BUILD-NOTES item 18): one action (`create_file_once`), three boards, two URL hosts, refusal of email- or phone-like output, sockets blocked in-process, and a pinned persona hash.

**Proposed text** (append to "What the agent may never do"):

> In JS5 the gate makes no network connections. Every command blocks sockets in-process. It can do one thing: create one local file once, after my typed yes. It refuses any other named action, any board outside the three, any URL outside `stripe.com` and `jobs.ashbyhq.com`, and any output containing an email- or phone-like string. These checks run in code. They do not stop someone with control of my machine from doing these things by hand.

## G7. People: no audit reviewer row, and the "Me" row predates the live records

**Finding.** Step 3.4 needs a reviewer: a classmate, a TA or Claude. The "A later reviewer" row covers a person only and says "I do not have that consent yet". If the reviewer is Claude, no consent row is needed, but the data sent to it should be stated. If it is a person, consent is still pending. The "Me" row does not yet mention that live records of your decisions now exist (2026-12-09).

**Proposed text:**

> | The audit-note reviewer | [Claude Code / a named classmate or TA, chosen by me on (date)]. If Claude: it reads the tracked JS5 files and the sibling JS folders on my machine. I do not send it my real résumé or contacts, and its findings are model output, not consent from anyone. If a person: I record their agreement and what they saw before I use their findings, and I keep contact details out of the project. |

and add to the "Me, Tushar Patel" row:

> On 2026-12-09 I made the first live review. The record (`evidence/live-run/`) holds my decision, its time and the text I typed. It does not prove that I typed it.

## G8. The deferral case was never run through the gate

**Finding.** The deferral case is Stripe `7981587` ("Applicants are personally responsible for obtaining and maintaining the right to work in Mexico."). The independent check reads it as `ambiguous` at offset 3526, in both the first attempt (`evidence/controlled-failure/check-results.jsonl`) and the recovery (`evidence/recovery/sponsorship/check-results.jsonl`). It matches the frozen label `ambiguous` in `labels/sponsorship-labels.csv`. But `7981587` appears 0 times in `evaluation/manifest.json` and `evaluation/results.json`. No packet was built for it, and the "isolated case" the register promises does not exist. The `synthetic/control/synthetic-ambiguous` control tests the check's wording rule, not this sentence through the gate.

**Decision for you.** Either run one labeled isolated packet (a new evaluation case outside the frozen manifest), or say in the register that the escalation is shown at check level only.

**Proposed text** (append to "When I want the agent to stop and ask"):

> What ran: the independent check reads this sentence as `ambiguous` (offset 3526) in both the first attempt and the recovery, matching my frozen label, and an `ambiguous` result escalates in the gate. What did not run: no gate packet for `7981587` and no isolated case. The posting's location already fails, so the end-to-end "stop and ask" for this exact sentence is untested.
