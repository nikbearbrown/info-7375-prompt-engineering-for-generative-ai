# Held-out run request H1 · for the student's approval

Written by Claude Code on 2026-12-14. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## Why now

- **D3 passed every rule 10 line it checked.** D3 (`runs/2026-12-14-dev-4`, prompt fp-3) ran on the development postings (`eval/DEV-3.md`):
  - 17 of 18 scored rows agreed, with 17 needed;
  - there were no unsupported clearances and no false exclusions.
- **The prompt is frozen.** The student answered "Freeze fp-3".
  - `eval/frozen-prompt.json` (commit `7dcebdf4`) names fp-3, SHA-256 `ec8b4de8…`.
  - The held-out run is refused unless the prompt still matches it.
- **Tuning used development results only.** fp-2 and fp-3 each came from a development run's results, as `eval/PROMPT-LOG.md` records.
- **No held-out posting has been read.** Fine Print has read none of them: all 30 postings in `state/fineprint.json` are development postings.
- **What the audit will state:**
  - Claude Code has seen the held-out labels, because the student attached the label file before it was committed (10:07 EST);
  - the 09:36 EST lapse printed 12 lines of posting text from the label page.

## What it does

Fine Print reads the **30 held-out postings** (`eval/sample.json`, the held-out split) under the run ID `2026-12-14-heldout-1`, one at a time, in label order, with the frozen prompt fp-3. Each posting is read the way D1 to D3 read theirs ([REQUEST-D1.md](REQUEST-D1.md), "What it does"):
- Each turn is one call to Claude Opus 5.5 (`claude-opus-5-5`), made through `claude -p` on the student's Claude Code login with tools switched off.
- Claude is never sent Alex's background, the student's labels, or a request to decide the outcome. Code decides each outcome, by the student's rules (`CONTRACT.md`).
- Every reply is saved before it is read.

The held-out postings are read once. Once a held-out posting has been read, its result stands, and no later run reads it again. If this run is cut short:
- a resumed run reads only the postings left, under a new run ID, with the same frozen prompt;
- it needs its own approval.

## Limits

- **At most 120 model calls:** 30 postings, up to 4 calls each. The three development runs that finished took one call per posting.
- **When:** after 7 pm Eastern today and before 1 pm Eastern tomorrow, when the stranger run starts.
  - At 7 pm Eastern the UTC day 2026-12-15 begins, with no calls counted. The day cap is 150, so 30 calls would be left for a resumed run.
  - Until then, the UTC day 2026-12-14 has only 59 calls left, too few for the worst case.
- **No lookups.**
- The other limits are D1's:
  - The labels come first: `labels/labels.tsv` (`8d8d0366`) is checked and its SHA-256 recorded before any posting is read.
  - 60 minutes for the whole run, and 5 minutes per call.
  - A failed call stops the run at once, and two postings in a row ending `model-error` stop it too.
  - Files are written only inside `runs/2026-12-14-heldout-1/` and to `state/fineprint.json`, and a run ID that already exists is refused.

## After the run (offline, no model call)

The order is the Phase 2 plan's ("Runs", steps 6 to 8), with one addition: the deliberate cases are picked before the held-out results are read.

1. **The six deliberate failure cases.**
   - **Pick:** each comes from the development postings, or from a captured posting outside the 60 that the student then labels.
   - **Commit:** the picks go into `eval/deliberate/cases.json`. Until they are committed, Claude Code reads only the run's console totals, not its results.
   - **Run:** each fault is planted, so this run makes no model call:

   ```bash
   python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id 2026-12-14-deliberate-1
   ```

2. **Score it once, by rule 10:**

   ```bash
   python3 -B -m fineprint score --run runs/2026-12-14-heldout-1 --labels labels/labels.tsv --deliberate runs/2026-12-14-deliberate-1 --out eval/REPORT.md
   ```

   The bar, all of it:
   - at least 18 of the 19 scored held-out rows agree;
   - no accepted misquote;
   - no unsupported clearance;
   - at most one false exclusion;
   - every deliberate failure caught.
3. **The replay check**, the stranger's command, with no login and no network. It should print "same decisions: yes":

   ```bash
   python3 -B -m fineprint run --split held-out --run-id 2026-12-15-replay-1 --replay runs/2026-12-14-heldout-1 --labels labels/labels.tsv
   ```

## The command

```bash
python3 -B -m fineprint run --split held-out --run-id 2026-12-14-heldout-1 --approve 2026-12-14-heldout-1:120 --labels labels/labels.tsv
```

## What it does not do

- Apart from the calls to Claude, it sends no network request: no lookup and no download.
- It makes no Claude call on the development postings.
- It does not send the student's labels to Claude.
- It changes no prompt, code or label.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## A note on usage

The run uses the student's Claude Code login, which shares its usage limit with Claude Code's own work in this session. If that limit is reached mid-run, the call fails and the run stops; a resumed run then needs its own approval. While the run goes, Claude Code keeps its other work light.

## The student's approval

Received by 18:04:29 EST on 2026-12-14, word for word. [APPROVALS.md](APPROVALS.md) also has it, with the question it answers:

> I approve H1 under run ID 2026-12-14-heldout-1. Use Claude Opus 5.5 with the frozen fp-3 prompt to read the 30 held-out postings once, with a maximum of 120 calls and zero lookups. Start after 7 p.m. ET on 14 December and finish before 1 p.m. ET on 15 December. Score the run against the committed labels and include the six deliberate case results in eval/REPORT.md.
