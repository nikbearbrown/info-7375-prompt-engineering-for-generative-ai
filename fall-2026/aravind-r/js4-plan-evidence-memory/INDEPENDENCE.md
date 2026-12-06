# INDEPENDENCE: two watchers, one notes file

Written 2026-12-06, before either watcher has run. Nothing below claims that a watcher has run.

## The setup

- **Watcher A** watches `gh-stripe` (Greenhouse). **Watcher B** watches `lv-spotify` (Lever).
- Each watcher is the same runner (`src/run.mjs`), limited to one board. It runs as its own OS process with its own network session.
- Both watchers read and write the same notes file, `state/memory.json`, only through `src/memory.mjs`: a compare-and-swap on `version`, under a lock file.

## What the two watchers share

| Shared | What it is | What it means |
|---|---|---|
| **Code** | the same runner, normalizer (`src/normalize.mjs`), filter (`src/filter.mjs`, FILTER.md v1.1.0-e), extractor (`src/extract.mjs`), checks (`src/verify/`), policy (`src/policy.mjs`) and memory module | A bug in any of these hits both watchers the same way. If both report a clean run, that is one result run twice, not two confirmations. |
| **Model** | the same `claude -p` binary, the same prompt (`prompts/extract.v1.md`), the same account | Two calls to the same model with the same prompt are not two opinions. The day-2 live run already showed the shared failure: all 6 calls failed with one CLI authentication error (`evidence/runs/20261206T214729Z-day2-live/claude-calls.json`). That was one cause and six failures, and it would have hit both watchers. |
| **Source text** | each claim is checked against the raw response that the claim was made from | The checks in `src/verify/` have their own decoder, but they read the same bytes that the extractor read. If a posting's text is wrong, both the claim and the check inherit the error. |
| **Rules and limits** | `budget.json`, `config/permissions.json`, the persona's preferences, the clock | Both watchers have the same blind spots. For example, both cap liveness at 4 ids per board, so on a board with hundreds of removed postings both leave most of them `unconfirmed`. |
| **The notes file** | one `state/memory.json`, one lock, one version counter | This is the only place the watchers interact. It is the subject of PREMORTEM.md. |

## What is not shared

- **The postings.** A reads only Stripe and B reads only Spotify, so no posting is judged by both.
- **The network requests.** Each watcher sends its own GETs, to different hosts, from its own budget-checked session.

## What this means for agreement

**The two watchers cannot agree or disagree about anything.** They look at disjoint sets of postings, so there is no posting on which their outputs could be compared. Two watchers that both say "memory is consistent" or "the run was clean" have not checked each other. They share the code that would have found the problem.

The checks and the extractor are not fully independent either. Here is what each check adds beyond the claim it checks:

| Check | What makes it more than a second copy | Where it is not independent |
|---|---|---|
| liveness (single-posting GET) | a different request, a different endpoint, a later time; the verdict is an HTTP status | both endpoints are served by the same ATS, so a stale cache could feed both |
| quote-grounding | a string search, not a model reading | the same source text as the model; it checks that a quote exists, not what the quote means (EVIDENCE-MATRIX false friend S3) |
| pay | regex numbers from the source, not the model's numbers | for a `method: rule` claim it is almost the same regex |
| location / remote | the structured ATS field, not prose | for a `method: rule` claim it is the same field, so the check is circular. All 6 claims in the day-2 live run were this kind |
| summary-vs-trace | recomputed from the event log | the runner writes both the trace and the summary |

The day-2 shortlist was 6 Stripe postings and no Spotify posting. In a two-watcher run where B's extractor finds nothing, that silence says nothing about Spotify; it would come only from the filter ranking B's postings lower.

## What would make a second opinion

Not two copies of this pipeline. A real second opinion would be one of these:

- a different source for the same fact, such as the employer's own careers page for liveness (not on the allow-list, so not done);
- a different kind of reader, such as a person reading the posting;
- a different model with a different prompt, whose output is still checked against the source.

None of these is in this project.
