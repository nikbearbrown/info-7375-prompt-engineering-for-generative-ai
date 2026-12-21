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
| ~~1~~ | ~~**Gap Account sign-off**~~ | ✅ done 2026-12-19 — `packet/audit-note.md` §5, six gaps accepted and **G7 added** |
| ~~2~~ | ~~**`SIGNOFF.md`**~~ | ✅ **SIGNED — NARROW**, 2026-12-19 |
| 2b | **[`docs/RECORDING.md`](RECORDING.md)** — six fields: filename, size, SHA-256, duration, link and recorded commit. **Commit it before stage 3**, or the Canvas ZIP will not contain it | ⚠️ **five of six filled 2026-12-20** from the recording itself; **the link is the only value still blank**, and the stage-4 command validates all six |
| ~~3~~ | ~~**`FRICTIONAL.md`** — the two sections marked *Ashwin, pending*~~ | ✅ both written 2026-12-19 |
| ~~4~~ | ~~**Ship / narrow / defer / stop**~~ | ✅ decided 2026-12-19 — **NARROW** — `packet/transfer-reflection.md` §3 |
| 5 | **The stranger run**, or the fallback stated plainly | `STRANGER-RUN.md` §4 and §5 |

---

## Stage 0b — the stranger-run archive, which is not the Canvas ZIP

Two archives exist and they are not interchangeable.

| | stranger-run archive | Canvas ZIP |
|---|---|---|
| name | `TraceCase-stranger-run-<commit>.zip` | `Thankachan_Ashwin_INFO7375_FinalProject.zip` |
| built by | `git archive --format=zip --prefix=tracecase/ HEAD:fall-2026/ashwin-t/final-project` | `python3 scripts/package_canvas.py` |
| when | now, before the push | Stage 4, after the push |
| why it exists | the work is committed and **not pushed**, so there is no URL a stranger can clone | the assignment's submission |
| lives | outside the repository, in `final-film-build/` | outside the repository |
| top-level folder | `tracecase/` | the submission layout |

The stranger archive is built from `HEAD`, not from the working directory, so it carries exactly
what the commit carries: no `node_modules`, no `service/target`, no video, no `.git`. It is
**verified by extracting it into an empty directory with an empty `HOME` and working down
`README.md` in order** — see the appendix of [STRANGER-RUN.md](../STRANGER-RUN.md). That pass is
what found the README sequencing bug fixed in `43c44fa8`.

Rebuild it after any further commit, or the commit in its filename is a lie. Do not put it in the
Canvas ZIP and do not commit it.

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

5. **Fill in [`docs/RECORDING.md`](RECORDING.md) and commit it.** It is a stub with six fields:
   filename, byte size, SHA-256, duration, recorded commit and link. Commit the metadata only. The video is added when building the Canvas ZIP. 👤 The link and where you host it are yours.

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

Expected, as of 2026-12-20: **1,051 tests OK** · `OK (2 invocations, floor 200)` · **UNCHANGED**,
19 files, `6984cef2b30e…` · **643 links, 0 broken** · sanitiser fresh (exit 0) · **CLEAN** ·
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

Run from the project folder after committing the six recording fields and pushing the final
revision. Use plain values in the table, integer bytes, M:SS duration, an HTTPS link and the
full hash of the commit shown in the recording. Check the link in a private window.

```bash
python3 scripts/package_canvas.py ~/Desktop/tracecase-demo.mp4
```

The script needs `ffprobe` (`brew install ffmpeg`). It builds the archive from the **commit**,
not the working directory, so nothing uncommitted and no cache, `node_modules`, `target/` or
`.DS_Store` can get in; it runs `privacy_check.py --zip` on that archive **before** the video is
added; and only then does it put the MP4 into the **Canvas copy only**. The GitHub folder keeps
the link and the checksum; the ZIP carries the video as well. Keep the original outside the
repository.

**Eleven things it refuses to do**, which is why it exists rather than a list of commands here:

| It stops if | Because |
|---|---|
| the project has uncommitted changes | the ZIP is of `HEAD`, so anything uncommitted silently would not be in it |
| `HEAD` ≠ `origin/main` | the hash you give Canvas must be the one you posted |
| `SIGNOFF.md` is missing from the archive | it is a named deliverable |
| `SIGNOFF.md` carries an unsigned pending notice | the draft is not your signature, and the rubric scores the sign-off. **Satisfied 2026-12-19: signed, NARROW** |
| any tracked `.mp4` or `.mov` is in the archive | the assignment says keep MP4s out of GitHub |
| the filename, byte count or SHA-256 in `RECORDING.md` disagrees with the file | a checksum that can disagree with its file is decoration |
| the link is not `https://` | a path or a local file is not a shareable link |
| the recorded commit is not 40 hex characters, or is not an ancestor of `HEAD` | you cannot have recorded a commit that does not exist |
| the video has no audio track | *"Narrate as yourself"* |
| the duration is 0 or **over 300 seconds** | the five-minute ceiling is firm |
| the `M:SS` in the table disagrees with the real duration | same reason as the checksum |

It then re-opens the finished ZIP, re-hashes the embedded video against the same checksum, and
runs `testzip()`. It prints the archive's size in MB and warns above 500 MB.

**If Canvas rejects the upload for size**, do not quietly drop the video and say nothing: the
GitHub folder and `docs/RECORDING.md` already carry the link, the filename and the SHA-256, which
is what the assignment asks for in writing. Confirm delivery with the instructor before changing
the package, and say in Canvas what you did.

---

## Stage 5 — the Canvas submission itself

👤 All of this is yours. The checklist is here so nothing is forgotten at 23:00.

| | Must include |
|---|---|
| 1 | The **repository URL**, and the path within it: `fall-2026/ashwin-t/final-project/` |
| 2 | The **exact commit hash** from stage 3 — full 40 characters, not a branch name. A branch moves; a hash does not |
| 3 | **Run instructions**: clone, then `python3 -m unittest` and `python3 scripts/claimcheck.py` from `final-project/`. Python 3.9+, no API key, no network, no Docker needed for either. The console is separate: **Node 22.12 or newer**, and `npm --prefix web ci` **needs network access** the first time |
| 4 | The **recording link**, its filename, and the SHA-256 — copied from [`docs/RECORDING.md`](RECORDING.md), which is committed, so Canvas and the repository cannot drift apart |
| 5 | The **ZIP** from stage 4, named exactly `Thankachan_Ashwin_INFO7375_FinalProject.zip` |
| 6 | One line saying where the AI-assistance disclosure lives: [`SOURCES.md`](../SOURCES.md), with [`FRICTIONAL.md`](../FRICTIONAL.md) as the dated process log |

**Checked against the assignment text on 2026-12-19** (`assignments/assignment-final-project.md`
§ *What to submit*). Check each item against the final revision. A draft still needs review.
`README.md` ✓ · ten-document packet ✓ · code and tests ✓ · saved evidence and raw outputs ✓ ·
`STRANGER-RUN.md` ✓ · recording + SHA-256 — the carrier file [`docs/RECORDING.md`](RECORDING.md)
exists and `*.mp4` is now gitignored ✓, the six values in it ⏳ yours · `SOURCES.md` ✓ ·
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
