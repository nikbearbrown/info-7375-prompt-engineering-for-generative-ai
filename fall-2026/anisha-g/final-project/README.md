# Final Project — A Job-Search Agent That Shows Its Reasons
**Anisha Gaikar · INFO 7375 · Fall 2026 · `fall-2026/anisha-g/final-project/`**

**GitHub folder:** https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/anisha-g/final-project · **The final commit** is the one named in Canvas.

**Dates and times:** every time in this folder (git commits, logs, approvals, the README and the packet) is **India Standard Time (IST, UTC+05:30)**, because I worked from India. All the work ran on **2026-12-21 from 06:13 IST until the final commit named in Canvas** (06:13 IST = **2026-12-20 19:43 ET**) (the course's time zone, UTC−05:00). Timestamps inside the JSON files carry their offset (`+05:30`).

## What it is
An agent that watches 5 public job boards for a **fictional** persona (Nadia Okafor), remembers what it has seen, re-checks whether postings are still live, filters them, and **proposes** a shortlist. A **human gate** decides whether a proposal may stand: my yes binds to a fingerprint of exactly what I was shown, expires after 24 hours, needs live checks under 2 hours old, refuses anything on my must-skip list, and is **revoked for good after a failure**. It never applies, emails, messages anyone or logs in.

**What changed since my October pitch:** see my brief, [packet/01-brief.md](packet/01-brief.md) (last section). This is the job-search agent I built across JS1–JS5, grown into one system with a held-out evaluation, five deliberate failure cases, a controlled failure, and two review findings fixed tests-first.

## Review in 5 minutes
1. **What it does and where each agentic part lives:** the two tables below, then [packet/08-artifact.md](packet/08-artifact.md).
2. **The human gate, decision by decision:** [packet/05-gates.md](packet/05-gates.md) (6 rows, each tied to what I was shown).
3. **Evaluation that can say no:** [out/eval/heldout/result.md](out/eval/heldout/result.md) (10/12; the agent's only held-out keep was a job I must skip) and [packet/07-evidence.md](packet/07-evidence.md).
4. **The controlled failure:** my prediction [FAILURE_PREDICTION.md](FAILURE_PREDICTION.md) → caught [out/failure/claims/graph.md](out/failure/claims/graph.md) → revoked approval refused [out/failure/recovered_gate.json](out/failure/recovered_gate.json) → my review in §6.
5. **The audit and my decision:** [packet/09-audit-note.md](packet/09-audit-note.md), [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) (**NARROW**).

**The three devices.**
- **The gate:** my contract before the code: [APPROVAL.md](APPROVAL.md) and my JS5 expected gate answers (commit `2fcbd65`, before the gate code), and for this project my decision on review findings #1/#2 (`fcbaa11`) → tests failing 7/7 ([logs/review_fixes_before.txt](logs/review_fixes_before.txt)) → the fix.
- **The sign-off:** [SIGNOFF.md](SIGNOFF.md) (checked, how, not checked, not claiming, signed).
- **The driver's seat:** [SIGNOFF.md](SIGNOFF.md), last section.

## Who did what
- **I wrote, in these files, before the part each one controls was built or run** (git shows the order):
  - premortem (`packet/06-premortem.md`), 5 deliberate failure cases with expected answers (`eval/failure_cases.md`), controlled-failure prediction §1–5 (`FAILURE_PREDICTION.md`): commit `3ae1d65`, before any new final-project code (the JS5 code was copied at 06:13);
  - brief (`packet/01-brief.md`);
  - 12 held-out blind labels (`eval/heldout/candidates.md`), frozen by sha256 before any held-out evaluation;
  - my review prediction, then my judgment of each of the 10 findings and my decision to fix #1 and #2 tests-first (`packet/09-audit-note.md`);
  - my review of the recovery (§6), plan, data-boundary labels and retention, transfer reflection and decision, sign-off and driver's seat (`SIGNOFF.md`), stranger run, `FRICTIONAL.md`.
- **I ran the key commands myself:** the held-out evaluation; every approval (5 of them) and each gate decision; the controlled-failure trigger and recovery, twice (before and after the fixes).
- **Claude Code (Opus 5.5) did the rest:** the code and tests (built from my answers), the live collection, the held-out selection script, the review run, the factual packet documents (03, 05, 07, 08) and link checker, this README and SOURCES.md. Details: [SOURCES.md](SOURCES.md).

## Language and toolchain
- **Python 3 standard library only** (run with Python 3.14.7 on macOS; uses `fcntl`, so macOS or Linux). Nothing to install.
- `git`, `shasum`. The `claude` CLI (Claude Code 2.1.353) only for the review.

## Exact commands (inside this folder)
**Get a clean copy (about 6 seconds; only this folder):**
```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git fp-clone
cd fp-clone && git sparse-checkout set fall-2026/anisha-g/final-project && cd fall-2026/anisha-g/final-project
```
**Offline (no network).** Several of these rewrite files in `out/`, so run them in a clone, not in the graded copy:
```bash
python3 -m unittest discover -s tests -t .                  # 30 tests: gate 14, claim check 4, my 5 failure cases, review fixes 7
python3 tools/run_wrong_versions.py                          # 10 deliberate bugs planted in the gate; each must fail a test
python3 -m js5.evaluate --run dec13 --set dev                # development set: my 20 JS5 blind labels
python3 -m js5.evaluate --run dec21 --set heldout            # held-out set: my 12 blind labels, frozen before evaluation
python3 tools/recount_files.py dec21                         # every number of the dec21 run re-derived from saved files
python3 tools/final_recover.py                               # the recovery, judged against the approval the trigger revoked -> REFUSE
python3 tools/check_links.py                                 # every packet link opened and its phrase confirmed
```
**Live (network; changes `state/` and `out/`; already run, see "What ran"):**
```bash
python3 -m js4.run --run <name> --no-claude                  # the loop: collect 5 boards, diff vs memory, live checks, filter, write memory
python3 -m js5.approve --run dec21 --approver Anisha --only greenhouse:stripe:8194291   # shows the proposal, live-checks it, then asks:
                                                             #   type "APPROVE <first 8 of fingerprint>", REFUSE or DEFER
python3 tools/final_trigger.py                               # my controlled failure (constructed, on copies); revokes the approval in force
```
- `js5.approve` refuses on any machine where the login is not mine ("APPROVAL REFUSED"); that is intended.
- **Time-dependent:** `final_recover.py` re-checks the live claim against my 2-hour rule. Run today (more than 2 hours after the 06:42:50 IST live check), it prints claim check **CONTRADICTED** and gate **REFUSE**; the saved run at 06:43:59 IST showed 1 supported. Both runs refuse the revoked approval (review finding #9).

## Where each agentic part lives
| Part | Where |
|---|---|
| Loop with designed exits (S1–S11; STOP if no board ok, if a diff edge breaks, on a second stale memory write) | [js4/run.py](js4/run.py) |
| Budget (requests, live checks, Claude calls, dollars) | [budgets.json](budgets.json) |
| Tools, with the permission policy enforced in code (GET only, 2 hosts; writes allowed only in data/ out/ state/ logs/, with known bypasses listed in packet 03, review finding #8) | [js4/policy.py](js4/policy.py), [packet/03-action-surface-map.md](packet/03-action-surface-map.md) |
| Memory (versioned, stale writes refused) | [js4/memory.py](js4/memory.py), `state/` |
| Stop condition not decided by a model | fixed steps and exits in [js4/run.py](js4/run.py); no model call in any final-project run |
| Human gate bound to what I saw | [js5/gate.py](js5/gate.py), [js5/approve.py](js5/approve.py), [packet/05-gates.md](packet/05-gates.md) |

## What ran (2026-12-21 IST = 2026-12-20 evening ET, from `git log`)
| When | What |
|---|---|
| 06:13 | folder started from JS5 (code copied unchanged); **EMPTY** files for my writing |
| 06:20 | **my premortem, 5 failure cases, failure prediction** |
| 06:20–06:22 | live run `dec21`: crashed twice on fresh-copy bugs (`logs/` missing; memory versions missing), fixed; 5/5 boards, 120 new, 35 gone, memory v4 → v5; recount 0 mismatches |
| 06:22–06:23 | **my brief**; held-out set built by a fixed rule; **my 12 blind labels, frozen** |
| 06:24 | tests from my 5 failure cases: 5/5 pass on the JS5 code |
| 06:26 | **my held-out evaluation: 10/12 agree**; agent kept 1 I must skip (Finance & Strategy Analyst), skipped 1 I would keep (Customer Success Operations Analyst, Boston, rule R4) |
| 06:26–06:27 | **my approval of 4 jobs → REFUSE** (3 on my must-skip list); **my narrowed approval → APPROVE** |
| 06:28–06:31 | **my trigger** (1 contradiction caught, gate REFUSE), **recovery** (0 mismatches), fresh approval |
| 06:35–06:37 | **my review prediction**, then the review (`claude -p`, opus, $0.49, raw in `review/`) |
| 06:40 | **my 10 judgments; my decision to fix #1 and #2** |
| 06:40–06:41 | tests for #1/#2: 7/7 fail; the fix: 7/7 pass, 30/30 total, 10/10 wrong versions |
| 06:43–06:44 | **my re-runs:** approval by typed fingerprint; trigger caught 1 and **revoked** it; recovery: gate **REFUSE** (revoked); **my fresh approval → APPROVE** |
| 06:46–06:47 | Claude Code's clean-checkout test found that re-running the recovery read the later fresh approval; fixed (`out/failure/approval_used.json`); README, SOURCES |
| 06:56–07:08 | **my documents:** failed cases and Gap Account, plan (labelled retrospective), data-boundary labels and retention, transfer reflection (NARROW), sign-off and driver's seat, §6, FRICTIONAL, stranger run |
| 07:03–07:04 | **my clean-clone run from GitHub:** 30 tests OK, 10/10 wrong versions, held-out 10/12, recovery REFUSE ([logs/clean_clone_0703_IST.txt](logs/clean_clone_0703_IST.txt)) |
| 07:09–07:30 | a strict pre-submission audit by a separate Claude Code agent (read-only); Claude Code's factual fixes from it (evidence links in every packet document, write-policy bypasses stated, full test log, commit map); **my FRICTIONAL commit references** |
| 08:02–08:04 | **demo take 1** (not used): I typed REFUSE at the gate; the trigger revoked my 06:44:47 approval; recovery REFUSE |
| 08:08–08:13 | **demo take 2, the recording:** APPROVE 08:10:15 → revoked → REFUSE → fresh APPROVE 08:11:35; narration attached |

## What did not run, or is not claimed
- No Claude call was made in any agent run (`--no-claude`): the claims step was not exercised.
- The real report path in `js4/run.py` was not run through the claim checker; the controlled failure used a constructed stale writer (review finding #4).
- `js5/report.py` and the `eval_count` / `my_labels_skip` checks in `js5/claimcheck.py` still read JS5 paths (`eval/candidates.md`, `out/eval/result.json`) that do not exist in this folder; they were not used in any final-project run (review finding #9).
- Review findings #3–#10 are recorded as limitations, not fixed (my judgments in [packet/09-audit-note.md](packet/09-audit-note.md)).

## Requirement → file
| Requirement | File |
|---|---|
| The ten-document packet (links checked) | [packet/](packet/), [out/packet_links.md](out/packet_links.md) |
| Held-out set, dev set, 5 deliberate failure cases | [eval/](eval/), [out/eval/](out/eval/), [tests/test_failure_cases.py](tests/test_failure_cases.py) |
| Controlled failure: predicted, triggered, caught, recovered with review | [FAILURE_PREDICTION.md](FAILURE_PREDICTION.md), [tools/final_trigger.py](tools/final_trigger.py), [tools/final_recover.py](tools/final_recover.py), [out/failure/](out/failure/) |
| The gate device (contract and tests before implementation) | [APPROVAL.md](APPROVAL.md) and JS5 commit `2fcbd65` (my gate answers before the gate code); findings #1/#2: my decision `fcbaa11` → [logs/review_fixes_before.txt](logs/review_fixes_before.txt) (7/7 fail) → fix; my 5 failure cases [eval/failure_cases.md](eval/failure_cases.md) (the JS5 code already handled them) |
| The sign-off and the driver's seat | [SIGNOFF.md](SIGNOFF.md) |
| Stranger run | [STRANGER-RUN.md](STRANGER-RUN.md) |
| Sources, honest log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |
| Demo recording | filename, link and SHA-256 below |

## Demo recording
- **File:** `Gaikar_Anisha_INFO7375_FinalProject_Demo.mp4` (4:50, 1686×1400, H.264/AAC), in the Canvas zip, not in GitHub.
- **Link:** https://youtu.be/IrPAa-CcFCk (YouTube; YouTube re-encodes uploads, so the SHA-256 below is of the original MP4 in the Canvas zip)
- **SHA-256:** `e6ebdf54b9679b4910b8861f6b5f59f606fb9b217a99f62f32b8aec8ee7b03bd`
- **What it shows:** the loop's STOP exits and budget, the permission policy, then **live** (2026-12-21, 08:10–08:12 IST): my approval by typed fingerprint (08:10:15) → the controlled failure caught and my approval revoked → the gate refusing the revoked approval → my fresh approval (08:11:35) → APPROVE; then the held-out result and my decision. Details: [demo/DEMO.md](demo/DEMO.md).
- **Narration:** my own words ([demo/NARRATION.md](demo/NARRATION.md)), read by the synthetic macOS voice "Samantha" because I had a cough on recording day; this is stated on screen for the first 10 seconds. The screen was recorded silently and the narration added afterwards with `ffmpeg`.

## Honesty notes
- **Constructed, labelled:** the controlled failure (a copy of my approved shortlist with one closed job added, and a stale report writer). Nothing was planted in a real report.
- **Same failure as JS5:** my failure prediction names the same failure as my JS5 prediction (JS5 commit `e49f6f5`); in this project the refusal after recovery comes from the gate (finding #2), not from a printed line.
- **Times are IST**; JSON timestamps carry `+05:30`. Commit messages written before a rebase name old hashes: [COMMIT_MAP.md](COMMIT_MAP.md).
- **Who ran what** is stated in every commit message ("MY run" = I ran it) and in [packet/07-evidence.md](packet/07-evidence.md). The terminal output of my interactive approvals was not saved separately; the saved records are `state/approvals.jsonl` and `out/`.

## Privacy and boundaries
- Persona fictional (Nadia Okafor, example.com). No real résumé, contacts, tracker or transcripts are in this folder.
- Network: public endpoints only, GET only, behind the allow-list. Raw board responses are not committed (`.gitignore`).
