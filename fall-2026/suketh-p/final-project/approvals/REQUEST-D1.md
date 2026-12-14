# Development run request D1 · for the student's approval

Written by Claude Code on 2026-12-14. Nothing in this request has run. It runs only after two things happen:
1. The student's labels are committed as `labels/labels.tsv`.
2. The student approves this request in the chat, in their own words.

Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## What it does

Fine Print reads the **30 development postings** of the sample (`eval/sample.json`, the development split) under the run ID `2026-12-14-dev-1`. It reads them one at a time, in label order.

- **What Claude is sent.** Each turn is one call to Claude Opus 5.5 (`claude-opus-5-5`), made through `claude -p` on the student's Claude Code login with tools switched off, using prompt version `fp-1` (`fineprint/prompt.py`). The call sends:
  - the menu of actions and the shape of a reply;
  - the nine categories with their meanings, and the allowed values;
  - the posting's title, location and text, marked as data;
  - the categories still unresolved, what code did with the last reply (what it refused and why), and the budget left (calls, actions per reply, lookups).
- **What Claude is never sent:** Alex's background, the student's labels, or a request to decide the outcome. Code decides each outcome, by the student's rules (`CONTRACT.md`).
- **Every reply is saved before it is read,** so the run can be replayed later with no login and no network.
- **Timing.** The run happens after the controlled failure and its recovery, which is to add "nice to have" to rule 3 (the student's answer 1). The recovery changes which records carry rule 3's flag, and code reads that flag when it decides, so this run, its score and any tuning use the final rule 3.

## Limits

- **At most 120 model calls**, the approval's limit: 30 postings at most 4 calls each. How many each posting takes is not known until the run.
- **The labels come first.** Before any posting is read, the run checks that `labels/labels.tsv` has a complete, valid row for every development posting, and records the file's SHA-256. If any row is missing or invalid, it refuses and writes nothing.
- **The day cap:** at most 150 model calls per UTC day, counted before each call. The UTC day turns over at 7 pm Eastern. The development run and the held-out run together could need more than 150 calls in one UTC day. If the cap stops a run, it resumes later under a new run ID, which needs a new approval.
- **Time:** 60 minutes for the whole run, and 5 minutes per call.
- **No lookups.** If Claude asks to look up a posting's own address, the request is refused and recorded.
- **A failed call stops the run at once,** for example when the student's usage limit is reached. The posting it was reading is read again when the run resumes. A resume needs a new run ID and a new approval. Postings already read keep their results.
- **Two postings in a row ending `model-error` stop the run.** A posting ends that way after two replies in a row that could not be read.
- **Files** are written only inside `runs/2026-12-14-dev-1/` and to `state/fineprint.json`.
- **A new run ID only:** if `runs/2026-12-14-dev-1/` already exists, the run is refused.

## What is saved

- `replies/`: each raw reply, with its time, the model, the `claude` version, the exact prompts it answered and their SHA-256.
- `results/`: one file per posting, written as soon as its loop ends.
- `trace.jsonl`: every turn, action, check and refusal.
- `results.json`: each posting's decision and how its loop ended, and the labels file's SHA-256. `RESULTS.md` gives the counts only.
- `state/fineprint.json`: the postings read, and the calls made today.

## After the run (offline)

1. **Score it** against the student's labels: `python3 -B -m fineprint score --run runs/2026-12-14-dev-1 --labels labels/labels.tsv --out eval/DEV-1.md`.
2. **Tuning happens on the development postings only.**
   - Each change to the prompt gets a new version and a line in `eval/PROMPT-LOG.md`, with the development result before and after.
   - Each rerun of the development set is a new run ID that needs its own approval.
3. **Freeze the prompt,** then make the held-out request (H1) for the 30 held-out postings, which are read once.

## What it does not do

- Apart from the calls to Claude, it sends no network request: no lookup and no download.
- It makes no Claude call on the held-out postings.
- It does not send the student's labels to Claude.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## The command

```bash
python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-1 --approve 2026-12-14-dev-1:120 --labels labels/labels.tsv
```

## A note on usage

The run uses the student's Claude Code login, which shares its usage limit with Claude Code's own work in this session. On 2026-12-13, the 5-hour limit was reached at about 21:57 EST. While the run goes, Claude Code keeps its other work light.

## The student's approval

Received by 10:48 EST on 2026-12-14, word for word (also in [APPROVALS.md](APPROVALS.md)):

> I approve D1 (`2026-12-14-dev-1`). Run Claude Opus 5.5 on the 30 development postings, with a maximum of 120 calls in total and zero lookups. Use the committed labels to score the results.
