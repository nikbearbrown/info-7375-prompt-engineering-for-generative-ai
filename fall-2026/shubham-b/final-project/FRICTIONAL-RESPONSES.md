# Frictional self-audit responses

> **State: drafted by Claude Code on 2026-12-20 from the Frictional reports and the project record, at my request.** The decisions recorded here (keeping the decision Narrow, not adding a licence, not adding CI) are mine. The entries below record my responses and decisions where I supplied them. Where I did not record an expectation or provide a personal response, I have left that distinction explicit rather than reconstructing what I might have thought at the time. The raw Frictional reports are kept on my machine, outside this repository.

## Audit provenance

- **Tool:** Frictional, the course's official repository, <https://github.com/nikbearbrown/frictional>, pinned at commit `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (2026-12-04; skill version 0.2.0). The tool was not modified.
- **What was audited:** a clone of this folder made outside the repository, with the uncommitted documentation changes of 2026-12-20 copied in. This is the tree proposed for submission, without local folders that are not part of the project (`node_modules/`, editor and agent folders, local drafts). Git tree `cd1b35084b08932e578bf671447737442fa4d513`. Frictional read the history of the repository this folder was developed in (11 first-parent commits), not the course repository's history.
- **Initial static audit:** 2026-12-21 00:18 UTC (2026-12-20, 7:18 pm ET), with `--deadline 2026-12-20T23:59:00-05:00` from the assignment. Report: `~/a11yproof-frictional-initial/report.md`, which validates against Frictional's schema. An audit of the raw folder gave the same next steps (`~/a11yproof-frictional-initial-rawfolder/`).
- **Command:** `./frictional audit <snapshot> --out ~/a11yproof-frictional-initial --deadline 2026-12-20T23:59:00-05:00`
- **Container runs (`--run`):** the run spec uses the README's own commands: `npm ci`, then `npm run typecheck`, `npm test` and `npm run test:adapters` (without the browser flag). Image `node:24-bookworm`, digest `sha256:94e2ee3f505eff24c7ce2b866a6df9285f9652c42c9beefd1070ec3effc13e1f`, linux/arm64. The network was on for setup only. No credentials, API keys, host folders or GitHub access were given to the container.
  - **Docker Desktop: blocked.** Two attempts, at 00:19 and 00:27 UTC, on Docker Desktop 27.4.0 and then 29.10.2. Setup passed, then Frictional stopped with `network-not-off` (see F14). Reports: `~/a11yproof-frictional-initial-run/` and `~/a11yproof-frictional-runtime-retry/`. Their spec, `~/a11yproof-frictional-runspec.json`, cites README line numbers from before the Install and Test headings were added.
  - **Colima: passed.** At 00:32 UTC, in Colima 0.10.3 with Lima 2.3.1 (Ubuntu 24.04.4 LTS, kernel 6.8.0-117-generic, Docker 29.5.2), Docker context `colima-frictional`, with the same unmodified Frictional. Result: `network_check: verified-off`. The type check passed. The default suite passed: 31 files, 1188 tests. The adapter suite gave 50 passed and 54 skipped. The snapshot's git tree was `dedb6c0473b8b1f8a346cbccf240d93908d9995d`: this folder before these runtime results were written into its documents (documentation changes only since). Report: `~/a11yproof-frictional-runtime-colima/` (receipt SHA-256 `4a3e6d9a2dcc69e5c12f98447c142f8f9f6d3eee4a7d10a43be1015273becf28`; transcript SHA-256 `4491efca4db7e9e5b4e629d56a04d0ce798621a1e2b0a80c45ac5d88687b2fce`). Spec: `~/a11yproof-frictional-runspec-v2.json`, the same commands with the README line numbers updated.
  - **Not part of the Frictional pass:** the 54 skipped adapter tests are the opt-in browser tests, which need `A11YPROOF_ADAPTER_BROWSER=1` and a downloaded Chromium. They were not run in the container. Separately, on the development Mac, the adapter suite with the browser flag passed 104 of 104 tests on 2026-12-20.

## Findings and responses

| Finding | Assessment | Action | Verification | Remaining limitation |
|---|---|---|---|---|
| **F1** No LICENSE file (P2, documentation-licensing) | Intentional no-licence position, stated in [README.md](README.md#licence). Third-party licences are listed in [SOURCES.md](SOURCES.md) | None. No licence file added | The README section states it | Others have no stated reuse terms for this project's own code and documents |
| **F2** 2026-12-20 log entry had no "Tried / expected" row (P2, log-rubric-rows, FRICTIONAL.md:93) | Genuine log gap | Added a factual "Tried" row from the record. My expectation for this run was not recorded. I have therefore left it as 'Not recorded' rather than trying to reconstruct an expectation after the run. | Final rerun: log-rubric-rows | Addressed: no expectation was recorded before the run. The final status is 'Not recorded'; I will not reconstruct an expectation retrospectively. |
| **F3** Same entry had no "What happened" row (P2) | Genuine log gap | Added a factual record of the stranger run, R3, A-1 to A-4, the post-fix run `run_da85439dbfcc`, this audit and the container limitation, each linked to its evidence | Final rerun: log-rubric-rows | None beyond what the linked evidence states |
| **F4** "Human and AI contributions" missing in three entries (P2; FRICTIONAL.md:42, :86, :93) | Genuine log gap | Added "What Claude contributed" rows to the 2026-12-17 premortem, 2026-12-18 submission and 2026-12-20 entries, labelled "drafted 2026-12-20". The FRICTIONAL.md header says so | Final rerun: log-rubric-rows | The rows were written after the events, from the record, not at the time |
| **F5** No recognised Install heading in the README (P2, readme-completeness) | A heuristic miss (`npm ci` was already there), but a real navigation gap | Added `### Install`, `### Test` and `### See what a run would do` under [Run it from a fresh clone](README.md#run-it-from-a-fresh-clone). Every command is unchanged | Final rerun: readme-completeness; links checked | None |
| **F6** No commit references in FRICTIONAL.md (process-log: 0 commit cues) | By design: the log names files and tests, never a personal repository's commit. The course repository's commit is the submission reference | None yet. Course commit references wait until the course repository holds the final tree | After synchronization | The log cannot be traced to commits by hash until then |
| **F7** No PREDICTIONS.md, VERIFICATION.md or CONTRIBUTIONS.md | Not required by the final-project assignment. Equivalent records exist: the prediction in [docs/PREMORTEM.md](docs/PREMORTEM.md) and [docs/06-premortem.md](docs/06-premortem.md); verification in [docs/07-evidence.md](docs/07-evidence.md) and [docs/09-audit-note.md](docs/09-audit-note.md); contributions in [SOURCES.md](SOURCES.md) and the [README's driver's seat](README.md#the-drivers-seat) | None. No artificial records created | Links checked | Frictional does not read the equivalent files, so its components stay "no evidence" |
| **F8** No numeric calibration (Y4) | The one prediction (PF-04, 2026-12-17) has no numeric confidence | None. A confidence written now would be backfilled | n/a | Y4 stays without evidence |
| **F9** Y1, Y3, Y6, Y7 need course data | Not in a project folder | None | n/a | Course data only |
| **F10** One Python filename breaks naming conventions (`docs/evidence/final-verification-2026-12-20/link-check.py`) | Saved evidence, listed in the evidence manifest | None. Renaming it would break the manifest | Manifest checksums verified | None |
| **F11** Two credential-like filenames skipped, contents not read | A filename heuristic. The skipped files were not named; most likely `src/gate/keys.ts` and `src/adapters/key-files.ts`, which hold key-handling code, not keys | None | Not assessed by Frictional; a person can read the files | Frictional did not inspect these files |
| **F12** No CI configuration | The tests run locally; results are in saved evidence | None. CI would be new functionality outside this project's scope | n/a | Each test result rests on a saved or reported local run, or on the Frictional container receipt (F14) |
| **F13** Correctness, architecture, safety and security, outside-in workflow and data evaluation: "Not assessed" | A static intake cannot judge these | None from this audit. The reviews in [docs/09-audit-note.md](docs/09-audit-note.md) and [STRANGER-RUN.md](STRANGER-RUN.md) are separate records | n/a | Not machine-assessed by Frictional |
| **F14** Container run did not reach the tests on Docker Desktop | On Docker Desktop, setup (`npm ci`) passed both times, then Frictional stopped with `network-not-off`. Its check (`container_run.py`, lines 842–856) requires `lo` to be the only network interface once the container is disconnected. Docker Desktop's kernel puts tunnel placeholder devices (`tunl0`, `gre0`, `sit0` and others) in every network namespace. They are all down, with no routes, and a connection test from such a container failed with `ENETUNREACH`, but the check counts interfaces, not connectivity | Installed Colima 0.10.3 (Lima 2.3.1) and reran the same, unmodified check there. Frictional was not modified or bypassed | Colima receipt: `network_check: verified-off`; setup and tests passed (type check; default suite 1188 tests; adapter suite 50 passed, 54 skipped) | **Frictional-native runtime check passed in Colima** for the README's default commands. The 54 opt-in browser tests were not run in the container (they passed separately on the Mac, 104 of 104). The Docker Desktop attempts stay recorded as blocked |
| **F15** Optional: the README's latest test counts say "not yet saved" | Not flagged by Frictional; a reader cannot check those counts against saved output | None. No redundant evidence bundle created for the audit | The Frictional container receipt (F14) reproduces the default suite (1188) and the adapter suite without the browser (50 passed, 54 skipped) | The browser-flag count (104) rests on the README's statement of a local run; the receipt is kept outside this repository |

## What changed because of the audit

- [FRICTIONAL.md](FRICTIONAL.md): the 2026-12-20 entry now records what was tried, what happened, what I changed or decided, what Claude contributed and what I learned. Two earlier entries now say what Claude contributed, and the header says which rows were drafted with Claude Code's help.
- [README.md](README.md): Install, Test and "See what a run would do" subheadings, with the commands unchanged, and a note that the Frictional container run reproduced the default results.
- Outside the project: Colima was installed on my machine so that Frictional's runtime check could run with its network check intact.
- This file.

## Remaining limitations

- No held-out evaluation was completed.
- No general fix rate or acceptance rate has been established.
- Nothing here shows that the system is ready for production use.
- There is no guarantee that every security issue has been found.
- A clean axe re-scan is not proof of semantic accessibility correctness.

## Final decision

The decision remains **Narrow** ([docs/10-transfer-reflection.md](docs/10-transfer-reflection.md#4-ship-narrow-defer-or-stop)): a research prototype limited to synthetic local pages and controlled test repositories, behind the human gate. It can be reconsidered only when three conditions are addressed: unresolved harm, evidence strength and consent. This audit does not change that scope.

## Final rerun

Run on 2026-12-21 at 00:37–00:38 UTC (2026-12-20, 7:37 pm ET), with the same pinned Frictional commit, on a fresh clone of this folder with all documentation changes copied in. That was git tree `171d6c94368f7c12f5848dd4bec5d6dd44328d4e`. When this section was written, after the rerun, that tree differed from the documents only in this section. Documentation edits were made after it (see the note below and [Later audits (final3 and final4)](#later-audits-final3-and-final4)), so it no longer matches the submitted documents.

> **Note added 2026-12-20, after this rerun:** documentation-only edits were then made to README.md, FRICTIONAL.md and docs/01, 02, 09 and 10, filling or proposing wording for personal placeholders. This rerun did not cover them. No code, test or evidence file changed. A later static audit that covers them is recorded under [Static audit at 7:49 pm ET](#static-audit-at-749-pm-et) below.

- **Static audit:** `./frictional audit <snapshot> --out ~/a11yproof-frictional-final --deadline 2026-12-20T23:59:00-05:00`. Report `~/a11yproof-frictional-final/report.md` (SHA-256 `52a54418709be1711e597939c18aa2748eff35c7d884c5701b2b49e779dbd9a0`), which validates against Frictional's schema.
- **Runtime check, separate report:** the same command with `--run --run-spec ~/a11yproof-frictional-runspec-v2.json`, in Colima (Docker context `colima-frictional`). Report `~/a11yproof-frictional-final-run/` (receipt SHA-256 `f5da33d95f1605b99540b22b1ac4fbda9c24f1f662ba1982ccaa81297bcf5b19`). Result: `network_check: verified-off`; `npm ci` exit 0; type check exit 0; `npm test` 31 files, 1188 tests passed; `npm run test:adapters` 50 passed, 54 skipped. The opt-in browser tests were not run in the container.

| Finding | Initial audit | Final rerun | Status |
|---|---|---|---|
| F1 No LICENSE | P2 next step | P2 next step | Open by decision (intentional) |
| F2 "Tried / expected" (Attempts row) | 10/11 entries | 11/11 | Partly resolved: the row is filled; the expectation is still **[MY INPUT]** |
| F3 "What happened" (Friction and response row) | 10/11 | 11/11 | Resolved |
| F4 Human and AI contributions | 8/11 | 11/11 | Resolved |
| F5 README Install heading | install and test cues not recognised | install, usage and test recognised, each with a command | Resolved |
| F6 Commit references in FRICTIONAL.md | 0 | 0 | Open until the course repository holds the final tree |
| F7 PREDICTIONS, VERIFICATION, CONTRIBUTIONS | no evidence | no evidence | Not applicable: equivalent records exist |
| F8 Numeric calibration (Y4) | no evidence | no evidence | Cannot be backfilled |
| F9 Course-data components | needs course data | needs course data | Not applicable |
| F10 Evidence filename | 1 Python name | 1 Python name | Kept: manifest |
| F11 Credential-like names | 2 skipped | 2 skipped | Tool limitation: not read by Frictional |
| F12 No CI | 0 CI files | 0 CI files | Open by decision |
| F13 Not-assessed checks | not assessed | not assessed | Not verifiable by this tool |
| F14 Runtime check | blocked on Docker Desktop | passed in Colima | Resolved for the README's default commands; browser tests outside the container |
| F15 Unsaved README counts | n/a | reproduced by the container receipt, except the browser count | Partly resolved |

Historical note for F2: This entry reflects the status recorded during the 7:37 PM rerun. The later review established that no expectation had been recorded, and FRICTIONAL.md:98 now reflects that final status as 'Not recorded.' I have retained the earlier entry as part of the historical record.

Every dimension status in the report is unchanged between the two audits. A shorter report does not mean the project is verified: this was a static intake plus one container run of the README's default commands.

## Static audit at 7:49 pm ET

Run on 2026-12-21 at 00:49 UTC (2026-12-20, 7:49 pm ET), after the documentation-only edits in the note above. The [Final rerun](#final-rerun) of 7:37 pm ET is kept unchanged as the earlier record. This was not the last audit: two later runs are recorded under [Later audits (final3 and final4)](#later-audits-final3-and-final4).

- **What was audited:** branch `wip/r2-remediation-and-packet` at personal-repository commit `1557d36`, with all uncommitted changes: 19 modified files and the untracked `FRICTIONAL-RESPONSES.md`. The audit ran on a copy, `~/a11yproof-frictional-snapshot-final2`, git tree `0410bec324628ccd37b9f780467b91fd690ff749`. When this section was written, that tree differed from the documents only in this section and in the one-sentence pointer to it in the note above. Many documentation edits were made after it (see [Later audits (final3 and final4)](#later-audits-final3-and-final4)), so it no longer matches the submitted documents.
- **Tool:** the same pinned Frictional commit, `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4`, not modified.
- **Static audit only:** `./frictional audit <snapshot> --out ~/a11yproof-frictional-final2 --deadline 2026-12-20T23:59:00-05:00`. Report `~/a11yproof-frictional-final2/report.md` (SHA-256 `eb506ca7e7bd9580dab1fe010d13a4fc6c599b5ce2b0e019336dd68e7df903bf`) and `~/a11yproof-frictional-final2/report.json` (SHA-256 `307603ba82ddcf9102493216e010c6685cddc2ab85bbf8df3901d36a86f7a6bf`). The report passed `frictional validate`. Provenance: `~/a11yproof-frictional-final2/PROVENANCE.txt`.
- **Container check not rerun.** Between the tree of the last container run (`171d6c94`) and this one, only seven Markdown files differ (README.md, FRICTIONAL.md, FRICTIONAL-RESPONSES.md and docs/01, 02, 09 and 10). Code, tests, evidence and configuration are byte-identical. No new runtime result is claimed: the runtime results above remain those of the 7:37 pm ET run.
- **Compared with the Final rerun:** no new findings and no resolved findings. Every finding and every dimension status is identical. In `report.json`, only the creation time and the audit copy's folder name differ. The missing LICENSE is still the only P2 and the only next step, and it is still absent by decision.
- **No change during the audit:** a fingerprint of the working tree (HEAD, file status, all uncommitted changes and the untracked file's hash) was the same before and after the audit, so no project file changed. The Frictional folder had no changes before or after.

## Later audits (final3 and final4)

Two more runs of the same pinned, unmodified Frictional commit were made later on 2026-12-20 (Eastern time), each on a copy of personal-repository commit `1557d36` with all uncommitted changes (20 modified files and this file). Their reports, receipts and provenance notes are kept outside this repository (`~/a11yproof-frictional-final3*`, `~/a11yproof-frictional-final4*` and the provenance files `~/a11yproof-frictional-final3-provenance.txt` and `~/a11yproof-frictional-final4-provenance.txt`). The working tree was the same before and after each run.

- **final3**, 2026-12-21 01:37–01:38 UTC (2026-12-20, 8:37 pm ET), snapshot git tree `a7a5b59dd57349aff87f81a97ebace14e868137d`. Static report identical to the 7:49 pm ET report apart from its creation line (report.md SHA-256 `0803e29fac84e82574cb354cdc1c706cb75e8685bdc834091d5702a14202df0f`). Container check in Colima (`node:24-bookworm`): network verified off during the run; `npm ci`, the type check, `npm test` (31 files, 1188 passed) and `npm run test:adapters` (50 passed, 54 skipped) all exited 0 (receipt SHA-256 `d7a4a1a30fde9f77165d9a04aff994fc067ecd721cf52030aab8c5953ae3fbb3`). Only next step: the missing LICENSE (P2).
- **final4**, 2026-12-21 01:51 UTC (2026-12-20, 8:51 pm ET), snapshot git tree `4954c9dd75bf19063186fa8a25551e7aded1418c`. Static report identical to final3 apart from its header (report.md SHA-256 `6fcac734725de35ac9293bdf2d91ae6f237d3c833564de353afe2608c53dc095`). Container check with the same results: network verified off; 1188 passed; 50 passed, 54 skipped (receipt SHA-256 `c2e7ab63528b92e35cab9dfc74af1d790302f3d4b73e1f66c646e0a16f8a978d`). Only next step: the missing LICENSE (P2).
- **Not covered by any Frictional audit:** every documentation edit made after 2026-12-21 01:51 UTC (2026-12-20, 8:51 pm ET), including later edits to README.md, SOURCES.md, docs/04-plan.md, docs/09-audit-note.md, docs/PREMORTEM.md and this file, and the corrections made after the final submission-readiness review. The browser tests of the adapter suite were not run in any container check. Frictional was not run again after final4.
