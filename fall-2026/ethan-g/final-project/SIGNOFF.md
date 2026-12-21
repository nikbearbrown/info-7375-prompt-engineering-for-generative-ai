# Sign-off

Ethan Gomes · INFO 7375 final project · DataSentry

## What I checked, and how

### Checked by me

- **Every live run's results and every gate decision.** I made each decision from the saved gate view, and every view is linked in [packet/05-gates.md](packet/05-gates.md).
- **The after-approval months.** I scored each one myself, once: February 2025 for version 1 ([record](approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json)) and June 2026 for version 2 ([record](approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json)).
- **Every document Claude Code drafted.** I read each one against its records before keeping it:
  - the data boundary, including its new rows;
  - the action-surface map;
  - the evidence and artifact documents;
  - section 2 of the audit note;
  - "What Claude did" in [DRIVERS-SEAT.md](DRIVERS-SEAT.md);
  - [STRANGER-RUN.md](STRANGER-RUN.md).
- **The review's 12 findings.** I ruled on each one and named the record behind each ruling ([audit note](packet/09-audit-note.md)).
- **That the decisions and predictions committed under my name are mine.** The choices in them are mine. Claude helped with the wording, as [SOURCES.md](SOURCES.md) and [DRIVERS-SEAT.md](DRIVERS-SEAT.md) say.

### Run by Claude Code, and how I checked it

- **The tests: 353 pass.** I read the output. Anyone can rerun `./run_tests.sh`, and the stranger got the same result on his own machine.
- **Fresh clones:** three on my Mac and one from GitHub. The first found that a fresh clone couldn't confirm my approval, fixed in `efb5dc29`; after that, each matched 15 of 15 data hashes and passed the tests and the demo. I read the output, and the stranger's clone from GitHub reproduced all three steps independently ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **The finding 1 fix.** I read the tests committed first (`b8afd4a3`) and the results recorded with the fix (`818b6e86`): six replays giving the same checks as before, and `gate --verify` still counting the approval. I can rerun one of them, yellow-v2-2, with `./run_demo.sh`.
- **The links.** Claude Code checked that every link target exists. At the time, the only ones missing were documents I hadn't written yet.

### Checked by others

- **The independent review:** a fresh Claude Code session, given a copy of the repository without my audit predictions. It reported 12 findings ([audit note](packet/09-audit-note.md)).
- **The stranger run:** Akshit, a classmate who didn't help build DataSentry, on Windows 11 with WSL 2. He ran setup, matched 15 of 15 hashes, passed all 353 tests and ran the demo. He also did his own live run, which met the pass line, and made his own decision at the gate ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **The demo:** `Gomes_Ethan_INFO7375_FinalProject_demo.mp4`, 4 min 17 s, recorded by me in a throwaway clone: a live run that met the pass line, my approval at the gate, and the scorer refusing a second score of June ([link](https://drive.google.com/file/d/1El2x7qA42elGTCq-sdoT3tI-hoXejBCg/view?usp=sharing); SHA-256 `3bc6aaca18866305822b34d3116cbd0402d19bd277fde647a95e20a2ed75fbe4`).

## What I did not check

- The finding 1 fix was tested, but nobody has independently reviewed it.
- Linux without WSL was never run, and native Windows isn't supported.
- DataSentry was never run on a Mac other than mine. The stranger used Windows.
- I haven't read most of the code line by line.
- I don't know whether a full gate screen would have changed my yellow-v2-2 decision ([finding 2](packet/09-audit-note.md)).
- No unseen month other than June and February was scored, and green October never was.
- Claude Code's own enforcement of `--tools ""` and `dontAsk` was checked only by the smoke test.
- I didn't check whether the planted defects resemble real data problems.
- I didn't check whether the stranger's live run would have failed with the Windows `claude` that WSL could see. He avoided it rather than testing it.

## What I am not claiming

- That a pass proves the data is safe, or that the checks catch every real problem ([CONTRACT.md §16](CONTRACT.md#16-how-success-is-judged-and-what-it-is-not-for)).
- That DataSentry works on tables other than NYC taxi.
- That one approved run on one month shows reliability (findings 5 and 2).
- That I wrote the unit tests. Claude Code wrote them from my contract, before the code. Before the code was written, I wrote:
  - the contract;
  - my retrieval questions;
  - my version 2 decisions;
  - my gate criteria.
- That an approval in the log proves a person read the screen (finding 12).
- That the stranger followed the README unaided. His Claude Code read it and ran most of the first part.
- That Claude agents reviewing Claude agents catches the blind spots they share.

## Decision: signed or withheld

**Signed, for the narrow use only.** That means testing AI-written data checks on NYC taxi tables, with a person reading the full gate view before anything is approved, as set out in my [transfer reflection](packet/10-transfer-reflection.md). I'm not signing for any wider use. The limits above, and the known limits in the [README](README.md#known-limits), are part of what I'm signing.

Signature and date: Ethan Gomes, 2026-12-20
