# VERIFICATION — DayThread final project

One block per important claim. A claim is listed only once a check has actually run. Claims about
the DayThread system will be added as it is built. Field labels follow the Frictional tool's
VERIFICATION fields (`course_evidence.py` @ ad1df6f); the course repo has no VERIFICATION
template. Related: [FRICTIONAL.md](FRICTIONAL.md) · [packet/](packet/brief.md).

---

## V-01 — The October replay records are unchanged since their pre-run hashes (2026-12-16)

**Claim:** The replay inputs and Aditya's recorded review, which this project cites as historical evidence, are the files that existed at the time.

**Candidate revision or content identifier:** content hashes (SHA-256) of the files in `../final-project-film/replay/`, read from the Film 1 submission folder on Aditya's machine and the posted copy at course-repo `5a2d1cb`.

**Input sources / fixtures:** `fixture/day1_transcript.txt`, `fixture/fixture.json`, `PRE-RUN.md`, `runs/20261025T135900/aditya_review.json`.

**Environment and exact commands:** macOS 27.2.1 arm64; `shasum -a 256 fixture/* PRE-RUN.md` in `final-project-film/replay/`.

**Acceptance criteria:** fixture hashes equal the values listed in PRE-RUN.md §6; the PRE-RUN.md hash equals the prefix `dd451892…793b` recorded in RESULTS.md.

**Expected result:** `9e73fda7…a6c3` (transcript), `09be31de…e617` (fixture.json), `dd451892…793b` (PRE-RUN.md).

**Observed result:** `9e73fda76992b78cac705d1ede044958fec259174f8304f2fe1f911af5d2a6c3`, `09be31de5aaa426cd387989216ea32d20442191adaa6189fa897a7e6f56de617`, `dd4518929b3a7d63dc481e9a19fc0ab46c068636fbdee1c5c671849bb137793b`. All match. aditya_review.json: `c1c223e00ba47cbde6f6ebf36f9f6641a1ae8f70312a7d642e477dc29dba4c7f` (no earlier hash recorded to compare).

**Checks that failed and subsequent revision:** none failed.

**Shared assumptions:** PRE-RUN.md was not edited after the run. Its own hash appears only in RESULTS.md, which was written later by the same workflow, so this check cannot rule out both being changed together.

**Remaining limits:** A hash match shows the bytes are unchanged. It says nothing about whether the October review judgments were right.

**What would falsify the claim:** any hash differing from the recorded value.

**Reviewer or automated checker:** automated (`shasum`), run by Claude.

**Handoff owner:** Aditya (owner of the October review).

---

## V-02 — The trusted Frictional checkout runs on its own synthetic example (2026-12-16)

**Claim:** The pinned Frictional tool works in this environment before it is used on DayThread.

**Candidate revision or content identifier:** Frictional `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4`, `--version` 0.2.0, target `examples/word-counter` (the tool's synthetic sample).

**Input sources / fixtures:** the tool's own `examples/word-counter`; no student work.

**Environment and exact commands:** `/usr/local/bin/python3` 3.12.8 (arm64), macOS 27.2.1. From the Frictional root: `./frictional audit examples/word-counter --mode student --deadline "2026-12-20T23:59:00-05:00" --out "$R/static"`, then `./frictional validate "$R/static/report.json"` and `./frictional render "$R/static/report.json" --out "$R/rendered"`.

**Acceptance criteria:** all three commands exit 0 and the report validates against the tool's schema.

**Expected result:** exit 0, 0, 0.

**Observed result:** first attempt: audit exit 2 ("Cannot access input/output or operation timed out."). Second attempt, after creating `$R` first: exit 0, 0, 0; "Valid Frictional report." Output kept privately outside the project.

**Checks that failed and subsequent revision:** the first audit failed because the `--out` parent did not exist (the tool creates only the last folder). Changed procedure: always `mkdir -m 700 "$REVIEW_DIR"` first.

**Shared assumptions:** the sample project's report shape is representative of how the tool reads a real project.

**Remaining limits:** a smoke test shows the tool runs. It does not show the tool reads DayThread's files correctly; that is checked on the real audit.

**What would falsify the claim:** a non-zero exit or a schema validation failure on the sample.

**Reviewer or automated checker:** automated (the tool's own `validate`), run by Claude.

**Handoff owner:** Aditya.

---

## V-03 — The seal script never prints held-out text and detects a changed file (2026-12-16)

**Claim:** `eval/seal_heldout.py` can seal Aditya's held-out file without exposing its sentences, and its `verify` mode detects any byte change.

**Candidate revision or content identifier:** `eval/seal_heldout.py` as first committed (see the scaffold commit in Git history).

**Input sources / fixtures:** two throwaway dummy files in a temporary folder outside the repo (one valid, one invalid containing a marker string). Not the held-out set, which does not exist yet.

**Environment and exact commands:** Python 3.12.8. Loaded the script as a module with its manifest path redirected to the temporary folder, then called `seal` (bad file), `seal` (good file), `verify` (good file), `seal` (a path inside the repo), appended one line, and called `verify` again.

**Acceptance criteria:** the bad file is rejected without printing the marker; the good file is sealed and set read-only; verify gives MATCH, then MISMATCH after the change; the in-repo path is refused.

**Expected result:** exit 1 / 0 / 0 / 2 / 1, with no sentence text in the output.

**Observed result:** exit 1 (7 schema problems listed by line and field, marker not printed), 0 (sealed, mode 0440), 0 (MATCH), 2 (refused), 1 (MISMATCH).

**Checks that failed and subsequent revision:** none failed.

**Shared assumptions:** Aditya runs the script on the real file and commits SEAL.md straight away. A hash is only as good as the time it was committed.

**Remaining limits:** the schema check cannot tell whether labels are right or sentences are fresh. Those are Aditya's responsibility.

**What would falsify the claim:** any sentence text in the output; MATCH after a change.

**Reviewer or automated checker:** automated test run by Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.
