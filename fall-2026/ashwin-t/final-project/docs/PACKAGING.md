# Final packaging — the order to do it in

Everything here is **Ashwin's to execute.** Claude has written the steps and verified every
command that can be verified without pushing, submitting or recording. Where a step needs a
decision or an identity, it says 👤 and stops.

Nothing below should be done before the two scoring passes close, because the commit you submit
should be the one with the scores in it.

---

## Stage 0 — close what only you can close

Nothing further is worth doing until these are done. They are in dependency order.

**Closed on 2026-12-19, nothing left for Claude:**

| | Item | Result |
|---|---|---|
| ✅ | claim support, all three batches | **35 of 35**, 11 held-out included |
| ✅ | diagnosis verdicts | **30 of 30**, including the 4 baseline ones no tool had reported as outstanding (C-026) |
| ✅ | the scored reports, written beside the frozen originals | `results/*-scored.json` ×4, C-027 |
| ✅ | the two held-out deliberate-failure cases | [`DELIBERATE-FAILURES.md`](DELIBERATE-FAILURES.md) §4, §5 |
| ✅ | the final write-up | [`eval/FINAL-RESULTS.md`](../eval/FINAL-RESULTS.md) |

**Still only you can do these:**

| | Item | Where |
|---|---|---|
| 1 | **Gap Account sign-off** | `packet/audit-note.md` §4 |
| 2 | **`SIGNOFF.md`** — what you checked, what you did not, what you are not claiming | does not exist yet |
| 3 | **`FRICTIONAL.md`** — the two sections marked *Ashwin, pending* | — |
| 4 | **Ship / narrow / defer / stop** | `packet/transfer-reflection.md` |
| 5 | **The stranger run**, or the fallback stated plainly | `STRANGER-RUN.md` §4 and §5 |

---

## Stage 1 — the recording

1. Follow [`DEMO-SCRIPT.md`](DEMO-SCRIPT.md). Every command in it has been run; the output quoted
   there is real.
2. Keep it **at or under five minutes**. The ceiling is firm.
3. Narrate as yourself. Say which commit you recorded against.
4. **Do not commit the MP4.** Record its filename and checksum instead:

```bash
shasum -a 256 tracecase-demo.mp4
```

5. Put the filename and hash in `README.md` or `SIGNOFF.md`, and the shareable link in the Canvas
   submission. 👤 The link and where you host it are yours.

---

## Stage 2 — the last verification pass, on the exact commit you will submit

Run these from `final-project/`. Every one passed today; they are listed so the submitted
revision is the one they passed on, not an earlier one.

```bash
python3 -m unittest
```

```bash
python3 scripts/verify_suite.py
```

```bash
python3 scripts/verify_freeze.py
```

```bash
python3 scripts/claimcheck.py
```

```bash
python3 scripts/sanitize_presentation.py --check
```

```bash
python3 scripts/privacy_check.py
```

```bash
python3 scripts/make_scored_reports.py --check
```

```bash
python3 scripts/scoring_progress.py
```

Expected, as of 2026-12-19: **1,044 tests OK** · `OK (2 invocations, floor 200)` · **UNCHANGED**,
19 files, `6984cef2b30e…` · **~525 links, 0 broken** · sanitiser fresh (exit 0) · **CLEAN** ·
`4 of 4 scored reports up to date` · `35 of 35 claims` and `30 of 30 runs judged`.

The link count moves whenever a document is added, so treat it as "0 broken" rather than a
figure to match. The others are exact.

Then the frontend, from `web/`:

```bash
npx tsc -b --noEmit && npx vitest run && npx playwright test
```

Expected: clean · **38 passed** · **70 passed, 0 skipped**. Playwright needs the adapter on 8787 and Vite on
5173 already running.

> **If any of these fails, stop and fix it before pushing.** A submitted commit that fails its own
> documented checks is worse than a late one, and this project's whole argument is that the checks
> are the point.

---

## Stage 3 — the push

👤 **Yours to authorise. Claude has not pushed and will not without you saying so.**

```bash
git log --oneline origin/main..HEAD | wc -l
```

```bash
git push origin main
```

Then capture the identity of the submitted revision:

```bash
git rev-parse HEAD
```

Keep that full 40-character hash. Canvas needs it.

---

## Stage 4 — the Canvas ZIP

> **The filename is specified by the assignment and is not a free choice.**
> `LastName_FirstName_INFO7375_FinalProject.zip`, which for you is
> **`Thankachan_Ashwin_INFO7375_FinalProject.zip`**. This document said
> `tracecase-submission.zip` until 2026-12-19, which would have been wrong; the GitHub-posting
> rubric scores Canvas consistency separately from the code.

Build it from git, not from the working directory. `git archive` takes exactly what is tracked, so
no cache, no `node_modules`, no `target/` and no `.DS_Store` can get in by accident. Run it **from
`final-project/`** — git uses the current directory as an implicit path filter, so this takes the
project and not the whole course repository (verified: 1,216 files, no `chapters/`):

```bash
git archive --format=zip --prefix=tracecase/ -o ~/Desktop/Thankachan_Ashwin_INFO7375_FinalProject.zip HEAD
```

Then check it before it leaves the machine:

```bash
python3 scripts/privacy_check.py --zip ~/Desktop/Thankachan_Ashwin_INFO7375_FinalProject.zip
```

Verified on 2026-12-19: **CLEAN**, zero junk entries, ~16 MB. The size is dominated by
`docs/screenshots/` and the committed evidence, both of which belong in the submission. The entry
count moves with every commit, so read it as "zero junk" rather than matching a number.

> The `--zip` check is not optional. Sanitising the copies under `presentation/` does nothing to
> the originals, and the originals are what the ZIP contains.

---

## Stage 5 — the Canvas submission itself

👤 All of this is yours. The checklist is here so nothing is forgotten at 23:00.

| | Must include |
|---|---|
| 1 | The **repository URL**, and the path within it: `fall-2026/ashwin-t/final-project/` |
| 2 | The **exact commit hash** from stage 3 — full 40 characters, not a branch name. A branch moves; a hash does not |
| 3 | **Run instructions**: clone, then `python3 -m unittest` and `python3 scripts/claimcheck.py` from `final-project/`. No API key, no network, no Docker needed for either |
| 4 | The **recording link**, its filename, and the SHA-256 from stage 1 |
| 5 | The **ZIP** from stage 4, named exactly `Thankachan_Ashwin_INFO7375_FinalProject.zip` |
| 6 | One line saying where the AI-assistance disclosure lives: [`SOURCES.md`](../SOURCES.md), with [`FRICTIONAL.md`](../FRICTIONAL.md) as the dated process log |

**Checked against the assignment text on 2026-12-19** (`assignments/assignment-final-project.md`
§ *What to submit*). Every named deliverable exists except `SIGNOFF.md`, which is yours:
`README.md` ✓ · ten-document packet ✓ · code and tests ✓ · saved evidence and raw outputs ✓ ·
`STRANGER-RUN.md` ✓ · recording + SHA-256, MP4 kept out of git ⏳ yours · `SOURCES.md` ✓ ·
`FRICTIONAL.md` ✓ (two sections yours) · GitHub folder link and final commit hash in Canvas ⏳
yours.

**Deadline: Sunday 2026-12-20, 23:59 ET.**

---

## What a grader reaches for first, and whether it is there

A self-check on the five things most likely to be opened in the first two minutes:

| | Present | Where |
|---|---|---|
| A README that runs | ✅ | [`README.md`](../README.md) § Running it, with exit codes |
| Proof the tests are real, not an empty suite exiting 0 | ✅ | `scripts/verify_suite.py`, which exists because that exact failure happened (audit finding F3) |
| The evaluation, and its limits in the same breath | ✅ | [`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md), `results/`, the console's **Not measured** panel |
| The human gate, demonstrably exercised | ✅ | `evidence/approvals/gate-log.jsonl` — one approval, two refusals |
| An honest account of what is not known | ✅ | [`packet/audit-note.md`](../packet/audit-note.md) §4, and 👤 your sign-off on it |
