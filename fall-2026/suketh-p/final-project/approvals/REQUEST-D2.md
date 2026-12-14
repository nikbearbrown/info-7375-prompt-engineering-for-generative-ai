# Development run request D2 · for the student's approval

Written by Claude Code on 2026-12-14. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## Why a second development run

D1's rerun (`runs/2026-12-14-dev-2`, prompt fp-1) failed rule 10 (`eval/DEV-1.md`). 13 of 18 scored rows agreed, with 17 needed, and three postings the labels rule out came out worth a look: L29, L36 and L42. The student chose two fixes ("Yes, make both"), now committed:
- **Prompt fp-2** (SHA-256 `01eada6c…`): one line saying that a heading that describes the applicant the team hopes for is not a preference (`eval/PROMPT-LOG.md`).
- **A code check** (`428c76e9`): a line marked preferred without rule 3's words can no longer clear Alex.

D2 measures both on the same 30 development postings. The offline recheck (`evidence/live/2026-12-14-dev-2-recheck.txt`) already shows the code check on fp-1's saved readings. Only a live run shows what fp-2 changes in Claude's readings.

## What it does

Fine Print reads the **30 development postings** (`eval/sample.json`, the development split) under the run ID `2026-12-14-dev-3`, one at a time, in label order. It works as D1 did ([REQUEST-D1.md](REQUEST-D1.md), "What it does"), except that the prompt version is now `fp-2`.
- Each turn is one call to Claude Opus 5.5 (`claude-opus-5-5`), made through `claude -p` on the student's Claude Code login with tools switched off.
- Claude is never sent Alex's background, the student's labels, or a request to decide the outcome. Code decides each outcome, by the student's rules (`CONTRACT.md`).
- Every reply is saved before it is read.

## Limits

- **At most 119 model calls.** The count for the UTC day 2026-12-14 stands at 31: D1's failed call and dev-2's 30. The day cap is 150, so 119 calls are left today. dev-2 took one call per posting; D2 may take more, up to 4 per posting.
- **When:** today, before 7 pm Eastern, when the UTC day turns over. The held-out run then has the next UTC day's 150 calls to itself.
- **No lookups.**
- The other limits are D1's:
  - The labels come first: `labels/labels.tsv` (`8d8d0366`) is checked and its SHA-256 recorded before any posting is read.
  - 60 minutes for the whole run, and 5 minutes per call.
  - A failed call stops the run at once, and two postings in a row ending `model-error` stop it too.
  - Files are written only inside `runs/2026-12-14-dev-3/` and to `state/fineprint.json`, and a run ID that already exists is refused.

## After the run (offline)

1. **Score it:** `python3 -B -m fineprint score --run runs/2026-12-14-dev-3 --labels labels/labels.tsv --out eval/DEV-2.md`.
2. **Log it:** put the result in `eval/PROMPT-LOG.md`, beside fp-1's.
3. **Then:**
   - Any further prompt change is a new version, and any further development run needs its own approval.
   - When the student is satisfied, the prompt is frozen and the held-out request (H1) follows.

## The command

```bash
python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-3 --approve 2026-12-14-dev-3:119 --labels labels/labels.tsv
```

## What it does not do

- Apart from the calls to Claude, it sends no network request: no lookup and no download.
- It makes no Claude call on the held-out postings.
- It does not send the student's labels to Claude.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## A note on usage

The run uses the student's Claude Code login, which shares its usage limit with Claude Code's own work in this session. While the run goes, Claude Code keeps its other work light.

## The student's approval

Received by 15:59 EST on 2026-12-14, word for word. [APPROVALS.md](APPROVALS.md) also has it, with the question it answers:

> yes proceed with the run
