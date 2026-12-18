# Capture request C1 · for the student's approval

Written by Claude Code on 2026-12-13. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval below, unchanged.

## What it does

The run makes one read-only download of each board's public job list. That is **9 requests in total**, one per board, under the run ID `2026-12-13-capture-1`.

| # | Company | System | Exact address | Before this run |
|---|---|---|---|---|
| 1 | Anthropic | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | downloaded in JS5 on 2026-12-11 |
| 2 | Databricks | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true` | downloaded in JS5 on 2026-12-11 |
| 3 | Linear | Ashby | `https://api.ashbyhq.com/posting-api/job-board/linear` | downloaded in JS5 on 2026-12-11 |
| 4 | Stripe | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true` | answered HTTP 200 on 2026-11-08 |
| 5 | Figma | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true` | answered HTTP 200 on 2026-11-08 |
| 6 | HubSpot | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/hubspotjobs/jobs?content=true` | answered HTTP 200 on 2026-11-08 |
| 7 | Miro | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/realtimeboardglobal/jobs?content=true` | answered HTTP 200 on 2026-11-08 |
| 8 | OpenAI | Ashby | `https://api.ashbyhq.com/posting-api/job-board/openai` | answered HTTP 200 on 2026-11-08 |
| 9 | Notion | Ashby | `https://api.ashbyhq.com/posting-api/job-board/notion` | answered HTTP 200 on 2026-11-08 |

Boards 4 to 9 come from the November film's appendix. Their HTTP 200 answers come from Claude Code's Nov 8 probe, recorded in JS2's `evidence/probes/2026-11-08-board-probe.txt`. That probe asked the Greenhouse boards without `content=true`, and none of the six has been checked since. A board that no longer exists answers 404; the run records it as failed and goes on to the next board.

## Limits

- **At most 9 requests**, the approval's limit. Each board gets one attempt, with no retries.
- **Time:** 10 seconds per request, 1 second between requests, and 180 seconds for the whole run.
- **Addresses:** HTTPS GET to the 9 addresses above and to nothing else. A redirect is recorded and never followed.
- **A new run ID only:** if `runs/2026-12-13-capture-1/` already exists, the run is refused.

## What is saved

Everything goes inside `runs/2026-12-13-capture-1/` and nowhere else:

- each board's reply exactly as it arrived, compressed, with its SHA-256;
- `trace.json`, which lists every request with its status, size and SHA-256;
- `results.md`, a readable summary.

## What it does not do

- It makes no Claude call.
- It sends no request to any posting's own page.
- It writes no memory or state file.
- It applies to nothing, logs in nowhere and sends no data.

## The command

```bash
python3 -B -m fineprint collect --run-id 2026-12-13-capture-1 --approve 2026-12-13-capture-1:9
```

## What follows, offline, after the run

1. **The seen list.** A posting counts as seen, and is left out of the sample, if its ID appears in a document meant to be read (`.md`, `.html` or `.tsv`). That covers each earlier job-search folder of the student's and the November film, each at its final commit:

   | Folder | Commit |
   |---|---|
   | JS1 | `99a7443` |
   | JS2 | `9c1db18` |
   | November film | `74da159` |
   | JS3 | `ae850602` |
   | JS4 | `75a49e4a` |
   | JS5 | `41098bdf` |

   This is wider than DESIGN.md §5.2, which names JS3 to JS5 only. That is Claude Code's call. Without it, a posting the student saw in JS1, JS2 or the film would count as unseen.
2. **The sample.** Code draws 60 postings with the seed `20261213`. The seed is fixed here, before the download, so it cannot be picked after the postings are known.
   - 30 come from those filter v0.2 keeps or sends to review.
   - 30 are filter rejects whose title passes the role and level rules: "engineer" or "developer" in the title, and no level word such as senior, staff, lead or manager.
   - If fewer than 30 unseen postings are kept, the shortfall is filled from the same pool as the rejects and marked as fill. This is the fallback in section 2 of the student's Sunday tasks, so it applies only if the student approves that section as written.
   - Each group is split in half between development and held-out.
3. **The labelling page.** It shows the student each posting's title, location and text, and nothing else. The labels are committed before Fine Print reads any of the 60.

## The student's approval

(The student's words, with the date and time they were received.)

Added by Claude Code on 2026-12-17: this section was never filled in. The student's approval of C1 is in [APPROVALS.md](APPROVALS.md), "C1: one download of nine public job boards", word for word. It was committed at 13:30:57 EST on 2026-12-13, before the run started at 13:37:45.
