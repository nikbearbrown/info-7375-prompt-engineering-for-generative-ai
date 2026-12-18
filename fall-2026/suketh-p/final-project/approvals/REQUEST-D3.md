# Development run request D3 · for the student's approval

Written by Claude Code on 2026-12-14. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## Why a third development run

D2 (`runs/2026-12-14-dev-3`, prompt fp-2) failed rule 10 on agreement alone (`eval/DEV-2.md`). 16 of 18 scored rows agreed, with 17 needed, and there were no unsupported clearances and no false exclusions. The misses were L06 and L60, and both went to a person. The student chose "Try another fix", then "Build it" for the kind-versus-amount fix, now committed:
- **Prompt fp-3** (SHA-256 `ec8b4de8…`): a kind of experience asked for without a number is recorded without years, and an amount without a number ("deep", "significant", "strong", "extensive", "proven") is abstained on (`eval/PROMPT-LOG.md`).
- **Code** (`948c7d9b`): an experience record may give a field instead of years and is compared on that field, by answer 2c when Alex's background does not name it. An amount word on such a record sends the posting to a person whatever Claude records. "or" in an experience field means any one part (Claude Code's reading).

D3 measures fp-3 on the same 30 development postings. The offline recheck (`evidence/live/2026-12-14-dev-3-recheck.txt`) shows the code alone changes nothing on D2's saved readings, so only a live run shows what fp-3 changes. It is expected to fix L06 at best: L60 ("Dublin", no country) stays with a person.

## What it does

Fine Print reads the **30 development postings** (`eval/sample.json`, the development split) under the run ID `2026-12-14-dev-4`, one at a time, in label order. It works as D1 did ([REQUEST-D1.md](REQUEST-D1.md), "What it does"), except that the prompt version is now `fp-3`.
- Each turn is one call to Claude Opus 5.5 (`claude-opus-5-5`), made through `claude -p` on the student's Claude Code login with tools switched off.
- Claude is never sent Alex's background, the student's labels, or a request to decide the outcome. Code decides each outcome, by the student's rules (`CONTRACT.md`).
- Every reply is saved before it is read.

## Limits

- **At most 89 model calls.** The count for the UTC day 2026-12-14 stands at 61: D1's failed call, dev-2's 30 and D2's 30. The day cap is 150, so 89 calls are left today. D2 took one call per posting; D3 may take more, up to 4 per posting, and stops at 89.
- **When:** today, before 7 pm Eastern, when the UTC day turns over. The held-out run then has the next UTC day's 150 calls to itself.
- **No lookups.**
- The other limits are D1's:
  - The labels come first: `labels/labels.tsv` (`8d8d0366`) is checked and its SHA-256 recorded before any posting is read.
  - 60 minutes for the whole run, and 5 minutes per call.
  - A failed call stops the run at once, and two postings in a row ending `model-error` stop it too.
  - Files are written only inside `runs/2026-12-14-dev-4/` and to `state/fineprint.json`, and a run ID that already exists is refused.

## After the run (offline)

1. **Score it:** `python3 -B -m fineprint score --run runs/2026-12-14-dev-4 --labels labels/labels.tsv --out eval/DEV-3.md`.
2. **Log it:** put the result in `eval/PROMPT-LOG.md`, beside fp-1's and fp-2's.
3. **Then:**
   - Any further prompt change is a new version, and any further development run needs its own approval.
   - When the student is satisfied, the prompt is frozen and the held-out request (H1) follows.

## The command

```bash
python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-4 --approve 2026-12-14-dev-4:89 --labels labels/labels.tsv
```

## What it does not do

- Apart from the calls to Claude, it sends no network request: no lookup and no download.
- It makes no Claude call on the held-out postings.
- It does not send the student's labels to Claude.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## A note on usage

The run uses the student's Claude Code login, which shares its usage limit with Claude Code's own work in this session. While the run goes, Claude Code keeps its other work light.

## The student's approval

Received at 17:34:20 EST on 2026-12-14, word for word. [APPROVALS.md](APPROVALS.md) also has it, with the question it answers:

> Yes I approve
