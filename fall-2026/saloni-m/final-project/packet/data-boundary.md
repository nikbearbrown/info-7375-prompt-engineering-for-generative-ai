# 2. Data boundary

prev: [brief](brief.md) · next: [action-surface map](action-surface-map.md)

Labels follow the course policy: **public**, **synthetic**, **internal** (mine, not personal), **personal**, **unknown**.

| source / file | label | what is in it | where it lives | retention and deletion |
|---|---|---|---|---|
| Greenhouse job-board API responses | public | posting status, title, location, dates; the full text is read in memory only | not stored | the full text is never written to disk |
| `eval/evidence-snapshot-2026-12-20.json` | public (derived) | per posting: HTTP status, title, dates, extracted facts, SHA-256 of text | repo | kept as the evaluation record |
| `eval/evidence-snapshot-2026-12-20-v2.json` | public (derived) | the same plus at most 8 short "key sentences" per posting (sponsorship, citizenship, years) | repo | kept, so the extractor can be re-run offline; short quotes only, no full postings |
| `out/state/evidence.json` (live runs) | public (derived) | memory: the same fields, per posting | local, `out/` | reused only while ≤ 2 days old; `rm -rf out/` deletes everything |
| `data/sponsors-ma.csv` | public | Massachusetts rows of the 80 Days to Stay H-1B file (MIT licence): company, city, state, approvals, denials, rate, top titles | repo | I removed the executive names, board names and phone numbers in the source (personal data), plus funding columns the rules don't use |
| `config/persona.json` | synthetic | Ananya Rao, fictional; OPT dates and experience are invented | repo | — |
| `config/employers.json` hiring-lag days | internal | **my guesses** by company size; not measured | repo | labelled `your-input` in every report |
| `eval/labels.csv` | internal | my labels of 40 postings: AI-assisted draft (ChatGPT), reviewed and corrected by me ([SOURCES](../SOURCES.md#what-i-did-saloni)) | repo | — |
| `eval/failure_cases.json` | synthetic | 15 invented postings and calls | repo | — |
| `out/runs`, `out/proposals`, `out/approvals`, `out/decisions.jsonl` | internal | agent records and my gate decisions | local; copies of the ones cited are under `evidence/` | `rm -rf out/` |
| `review/claude-review-*.json` | internal (model output) | one Claude critique of the packet, unedited, dated | repo | — |
| demo recording | personal (my voice and screen) | the demo | my machine and the video host, **not GitHub** | filename and SHA-256 in README |
| my real résumé, contacts, OPT dates | personal | — | **never in this repo or on screen** | — |

## People and consent

- **Ananya Rao** is not a real person. No real student's data was used.
- **Employers** are named from public records only: H-1B filings and their own public postings. An employer
  could contest an answer by pointing to its posting. The report quotes the exact refusal phrase and the API date,
  so a person can re-check any answer.
- **Terms of use:** the Greenhouse job-board API is the public, unauthenticated endpoint that boards
  publish for embedding. I read it at most once per posting per run. Since v1.2 the agent also makes one GET to each open posting's own public page, the page a job seeker would open, to look for a "filled" banner (budget 100 requests a run). It does not log in, submit forms, or crawl beyond that one page.

## What crosses the boundary

Only GETs leave this machine: to `boards-api.greenhouse.io`, and (v1.2) to each posting's own public page on the 8 hosts listed in `config/policy.json`, with every redirect hop checked against the same list (enforced: [action-surface map](action-surface-map.md)). The page check stores the final URL, the HTTP status and any "filled" phrase, never the page text.
The audit reviewer, `scripts/review_packet.py`, sends the packet's Markdown text to Claude through the Claude
Code CLI. It sends no posting text and no personal data.
