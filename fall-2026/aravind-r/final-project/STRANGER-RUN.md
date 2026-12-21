# Stranger run

**December 20, 2026, approximately 17:00–17:20 EST.** Atharva Kadhe, a friend who was new to Readback, tested commit `64c62b90a` on his own MacBook Air. His terminal log records macOS 27.2.1, Python 3.9.6 and Git 2.54.0. He completed the offline FIXTURE workflow with one intervention. The tested commit is inferred from the branch tip at the time; the transcript's `open` line was reconstructed from its recorded backspaces.

## What I observed

Atharva cloned the course repository, ran the fixture and generated its report. The run stopped at `awaiting_human` after 43 of 150 calls and displayed card `r0-C4-1`.

At about 17:11, he reached the README instruction to open the printed report path. It did not tell him how to do that. I worked out the command with Claude.ai and gave him `open "$run/report.html"` to run in the same terminal. The report opened, and he continued.

The wrong digest returned `refused_hash_mismatch` and exit 2. No `rubric-v1.md` appeared. Matching approval returned `applied` and wrote `rubric-v1.md`. All 16 contract tests and 65 unit tests passed. [Redacted terminal transcript](evidence/stranger-run/terminal-transcript.txt) · [Report summary](evidence/stranger-run/screenshots/report-summary.png) · [Approval card](evidence/stranger-run/screenshots/approval-card.png).

## Atharva's debrief

**Atharva's reaction (confirmed by him in his own words):**

> The problem was familiar to me: people can read the same rubric and apply it differently. I was glad to see Readback tackle a problem that product managers across teams can face. My run used the meeting-recap fixture.

## Changes and follow-up

I added `open "$run/report.html"` for macOS and `xdg-open "$run/report.html"` for Linux. The [README](README.md) now says to use the same terminal so `$run` stays set and warns that the course-repository transfer was about 1.44 GiB. The changes are in `29e82286c`.

Codex rechecked `29e82286c` in a fresh local clone on Dec 20, 17:31:11–17:31:39 EST. It generated the fixture report at the documented path and confirmed the macOS `open` executable was available. The check also reproduced the wrong-hash refusal, matching approval and 16 contract plus 65 unit test passes. Atharva did not repeat the revised instructions. The recheck did not launch the browser or test Linux.

## My own clean-clone checks

- **My GitHub clone check, Dec 20, 11:51:52 EST (folder creation time).** I cloned the fork at `aab4b80ed` and ran the contract and unit suites. All 16 contract and 65 unit tests passed.
- **Independent reviewer, Dec 20, about 10:50–10:56 EST:** The reviewer followed the README in a clean copy at `822afae8` and observed the expected FIXTURE card, wrong-hash refusal and matching approval. [Independent review](evidence/audit/review-2026-12-20.md).

## Evidence and consent

Atharva Kadhe consented to the use of his name, the two browser screenshots above and the redacted terminal transcript. The transcript masks the username and host and omits terminal controls and repetitive transfer progress. The raw log, original ZIP, terminal screenshots showing identifiers and photo showing the inbox are outside the project evidence.
