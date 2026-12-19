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
| 2b | **[`docs/RECORDING.md`](RECORDING.md)** — five blanks: filename, size, SHA-256, duration, link. **Commit it before stage 3**, or the Canvas ZIP will not contain it | stub exists, values pending |
| 3 | **`FRICTIONAL.md`** — the two sections marked *Ashwin, pending* | — |
| 4 | **Ship / narrow / defer / stop** | `packet/transfer-reflection.md` |
| 5 | **The stranger run**, or the fallback stated plainly | `STRANGER-RUN.md` §4 and §5 |

---

## Stage 1 — the recording

> **Corrected 2026-12-19. The old step 5 put the filename and hash in a file *after* stage 4 had
> already built the ZIP from `git archive HEAD`.** `git archive` reads the commit, not the working
> directory, so a hash written later would have been in the GitHub folder and **absent from the
> Canvas ZIP** — and the assignment's GitHub-posting rubric scores exactly that: *"the recording's
> link, filename, and checksum, and what you submit matches what is posted"* (7 points). The record
> of the recording has to be **committed before stage 3**, which is why it is now step 5 here and
> re-checked in stage 4.

1. Follow [`DEMO-SCRIPT.md`](DEMO-SCRIPT.md). Every command in it has been run; the output quoted
   there is real.
2. Keep it **at or under five minutes**. The ceiling is firm.
3. Narrate as yourself. Say which commit you recorded against.
4. **Do not commit the MP4.** The assignment says so in as many words — *"keep MP4s out of
   GitHub"* — and `.gitignore` already excludes `*.mp4`. Take its checksum instead:

```bash
shasum -a 256 tracecase-demo.mp4
```

5. **Fill in [`docs/RECORDING.md`](RECORDING.md) and commit it.** It is a stub with five blanks:
   filename, byte size, SHA-256, duration, and the host link. That file is the artifact that
   carries the recording into both the GitHub folder and the Canvas ZIP, because it is tracked and
   the MP4 is not. 👤 The link and where you host it are yours.

6. Upload the MP4 wherever you are hosting it and **check the link from a private window** before
   it goes in `RECORDING.md`. A link only you can open scores nothing.

**What the grader has to be able to do:** take the SHA-256 out of the repository, run `shasum -a
256` on the file behind your link, and get the same string. If the two can disagree, the checksum
is decoration.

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

Expected, as of 2026-12-19: **1,047 tests OK** · `OK (2 invocations, floor 200)` · **UNCHANGED**,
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

> ### What `git archive` does not put in the ZIP, and what to do about it
>
> *Added 2026-12-19, after a review pointed out that this stage shipped a ZIP with no recording in
> it and no way to notice.*
>
> `git archive` reads **the commit**, and only files **tracked in it**. Three consequences, two of
> which bite:
>
> | | Consequence | What to do |
> |---|---|---|
> | 1 | **The MP4 is not in the ZIP.** | Correct and intended — the assignment says keep MP4s out of GitHub. The ZIP carries [`docs/RECORDING.md`](RECORDING.md) instead: filename, size, SHA-256, duration, link. |
> | 2 | **Anything uncommitted is not in the ZIP** — including a SHA-256 you typed into a file but did not commit. | Fill in `RECORDING.md` and commit it **before** stage 3. The pre-flight below fails if it still says `pending`. |
> | 3 | **The ZIP is of `HEAD`, so it must be the same `HEAD` whose hash goes into Canvas.** Build the ZIP *after* the push, from the pushed commit. | `git status --porcelain` must be empty and `git rev-parse HEAD` must equal `git rev-parse origin/main`. |
>
> Consequence 2 is the one that costs marks: the GitHub-posting rubric scores *"the recording's
> link, filename, and checksum, **and what you submit matches what is posted**"* (7 points). A ZIP
> missing the checksum that the GitHub folder has is the definition of not matching.
>
> ```bash
> git status --porcelain && test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" && echo "ZIP will match what is pushed"
> ```

Then check it before it leaves the machine:

```bash
python3 scripts/privacy_check.py --zip ~/Desktop/Thankachan_Ashwin_INFO7375_FinalProject.zip
```

Verified on 2026-12-19: **CLEAN**, zero junk entries, ~16 MB. The size is dominated by
`docs/screenshots/` and the committed evidence, both of which belong in the submission. The entry
count moves with every commit, so read it as "zero junk" rather than matching a number.

> The `--zip` check is not optional. Sanitising the copies under `presentation/` does nothing to
> the originals, and the originals are what the ZIP contains.

Three more checks on the ZIP itself, all of which would have passed silently before 2026-12-19
because nobody was looking:

```bash
unzip -l ~/Desktop/Thankachan_Ashwin_INFO7375_FinalProject.zip | grep -E 'RECORDING\.md|SIGNOFF\.md'
```

```bash
grep -c pending docs/RECORDING.md
```

```bash
unzip -l ~/Desktop/Thankachan_Ashwin_INFO7375_FinalProject.zip | grep -icE '\.(mp4|mov)$'
```

Expected: **both files listed** · **`0` pendings left** · **`0` video files**. The third is belt
and braces — `.gitignore` already excludes `*.mp4` and `*.mov` — but a 100 MB MP4 committed by a
stray `git add -A` at 23:00 would land in the ZIP and in the GitHub folder at once, and the
assignment forbids the second.

---

## Stage 5 — the Canvas submission itself

👤 All of this is yours. The checklist is here so nothing is forgotten at 23:00.

| | Must include |
|---|---|
| 1 | The **repository URL**, and the path within it: `fall-2026/ashwin-t/final-project/` |
| 2 | The **exact commit hash** from stage 3 — full 40 characters, not a branch name. A branch moves; a hash does not |
| 3 | **Run instructions**: clone, then `python3 -m unittest` and `python3 scripts/claimcheck.py` from `final-project/`. No API key, no network, no Docker needed for either |
| 4 | The **recording link**, its filename, and the SHA-256 — copied from [`docs/RECORDING.md`](RECORDING.md), which is committed, so Canvas and the repository cannot drift apart |
| 5 | The **ZIP** from stage 4, named exactly `Thankachan_Ashwin_INFO7375_FinalProject.zip` |
| 6 | One line saying where the AI-assistance disclosure lives: [`SOURCES.md`](../SOURCES.md), with [`FRICTIONAL.md`](../FRICTIONAL.md) as the dated process log |

**Checked against the assignment text on 2026-12-19** (`assignments/assignment-final-project.md`
§ *What to submit*). Every named deliverable exists except `SIGNOFF.md`, which is yours:
`README.md` ✓ · ten-document packet ✓ · code and tests ✓ · saved evidence and raw outputs ✓ ·
`STRANGER-RUN.md` ✓ · recording + SHA-256 — the carrier file [`docs/RECORDING.md`](RECORDING.md)
exists and `*.mp4` is now gitignored ✓, the five values in it ⏳ yours · `SOURCES.md` ✓ ·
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
