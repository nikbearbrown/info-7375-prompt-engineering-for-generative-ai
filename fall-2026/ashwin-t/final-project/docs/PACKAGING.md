# Final packaging — the order to do it in

Everything here is **Ashwin's to execute.** Claude has written the steps and verified every
command that can be verified without pushing, submitting or recording. Where a step needs a
decision or an identity, it says 👤 and stops.

Nothing below should be done before the two scoring passes close, because the commit you submit
should be the one with the scores in it.

---

## Stage 0 — close what only you can close

Nothing further is worth doing until these are done. They are in dependency order.

| | Item | Where |
|---|---|---|
| 1 | **Claim support, batch 3** — 3 of 11 claims left | Claude presents; you label |
| 2 | **Diagnosis verdicts** — 5 held-out, with the catalogue now open | `eval/labels/held2-*.json` |
| 3 | Claude writes the **scored reports** beside the frozen ones, finishes the two held-out deliberate-failure cases, updates `DEV-RESULTS.md` | — |
| 4 | **Gap Account sign-off** | `packet/audit-note.md` §4 |
| 5 | **`SIGNOFF.md`** — what you checked, what you did not, what you are not claiming | does not exist yet |
| 6 | **`FRICTIONAL.md`** — the two sections marked *Ashwin, pending* | — |
| 7 | **Ship / narrow / defer / stop** | `packet/transfer-reflection.md` |
| 8 | **The stranger run**, or the fallback stated plainly | `STRANGER-RUN.md` §4 and §5 |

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

Expected, as of 2026-12-19: **1,015 tests OK** · `OK (2 invocations, floor 200)` · **UNCHANGED**,
19 files, `6984cef2b30e…` · **~504 links, 0 broken** · sanitiser fresh · **CLEAN**.

Then the frontend, from `web/`:

```bash
npx tsc -b --noEmit && npx vitest run && npx playwright test
```

Expected: clean · **38 passed** · **68 passed**. Playwright needs the adapter on 8787 and Vite on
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

Build it from git, not from the working directory. `git archive` takes exactly what is tracked, so
no cache, no `node_modules`, no `target/` and no `.DS_Store` can get in by accident:

```bash
git archive --format=zip --prefix=tracecase/ -o ~/Desktop/tracecase-submission.zip HEAD
```

Then check it before it leaves the machine:

```bash
python3 scripts/privacy_check.py --zip ~/Desktop/tracecase-submission.zip
```

Verified on 2026-12-19 against commit `8f7c9e3c`: **1,189 entries, 16 MB, zero junk entries,
CLEAN**. The size is dominated by `docs/screenshots/` and the committed evidence, both of which
belong in the submission.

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
| 5 | The **ZIP** from stage 4 |
| 6 | One line saying where the AI-assistance disclosure lives: [`SOURCES.md`](../SOURCES.md) |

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
