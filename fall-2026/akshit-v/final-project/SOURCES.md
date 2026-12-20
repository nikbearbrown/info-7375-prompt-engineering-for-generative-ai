# Sources and licenses

> Drafted by Claude Code (2026-12-20) from the provenance files, the license files of the sources, and the code.
> It records where everything came from and under what terms; it makes no decisions.

## Data

| Source | What SponsorScout uses | Where it is in this repository | Terms |
|---|---|---|---|
| **80 Days to Stay**, `mapped_student_employment_targets_v3.csv` (30,369 rows), in Assignment 1's repository `the-reallocation-engine`, `data/80-days-to-stay/80-days-csv/` | company name, website and `top_job_titles_sponsored` for the 123 development companies and the 30 held-out companies (H, CONTRACT §3.1) | not committed; the selected rows are in `out/inputs/` and each run's `companies.json` | MIT License, © 2025 Nik Bear Brown (the `LICENSE` in `data/80-days-to-stay/`) |
| **U.S. Department of Labor, OFLC LCA disclosure data**, FY2026 Q4 and FY2025 Q4, and the record layout | the dated LCA case records behind R (CONTRACT §3.1) | not committed (`data/raw/` is git-ignored); a run keeps only the 11 allowed columns for its own companies, in `lca_rows.json`. URLs, sizes and SHA-256s: [data/PROVENANCE.md](data/PROVENANCE.md) <!-- says: "## DOL LCA disclosure files" --> | public U.S. government data. Downloaded by hand in a browser; the site refuses scripted requests, and SponsorScout never contacts it. The files name real people (employer contacts, attorneys), so those columns are dropped |
| **SEC EDGAR**: full-text search (`efts.sec.gov`) and Form D documents under `www.sec.gov/Archives/edgar/` | the date and amount of a Form D filing, which only orders the NETWORK list (G7) | `out/runs/live-3/raw/sec/` and `formd/`, saved as published | public filings. SponsorScout follows the SEC's fair-access policy: a User-Agent with a name and contact email (kept in the `SEC_USER_AGENT` environment variable only) and at most 10 requests per second |
| **Greenhouse** Job Board API (`boards-api.greenhouse.io`), **Lever** postings API (`api.lever.co`), **Ashby** posting API (`api.ashbyhq.com`) | public job postings on each company's own board | `out/runs/live-3/raw/`, saved byte for byte | public, unauthenticated read endpoints that the providers document for publishing job boards ([Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html), [Lever Postings API](https://github.com/lever/postings-api), [Ashby public job posting API](https://developers.ashbyhq.com/docs/public-job-posting-api)). SponsorScout only sends GET requests, waits at least one second between requests to the same host, never logs in and never submits anything. Each provider's terms of service were not reviewed separately for this project. The saved responses, including any contact details the companies published (27 of 1,477 raw files contain an email-like pattern), are kept unchanged as evidence |
| **The film's board list** (Assignment Final Project Film v2, `board-resolver`, 2026-11-23) | 50 known board slugs, used as starting points in stage 1 | `out/inputs/known_slugs.json` | Akshit Verma's own coursework. None of the film's G1 decisions carry over; every board was decided again at G1 (CONTRACT §5) |
| **Fictional personas**: `persona-jack-spencer.json` and `persona-expired-opt.json` | Jack's target roles, exclusions, dates and `needs_sponsorship` | `fixtures/`, with the original and current SHA-256: [fixtures/PROVENANCE.md](fixtures/PROVENANCE.md) <!-- says: "Copied on 2026-12-19 from Assignment 1" --> | from Assignment 1's repository, MIT License, © 2026 Nik Bear Brown. Both personas are fictional (`@example.com`) |

## Code carried over from earlier work

| What | From | Where it is now |
|---|---|---|
| Board slug candidates (`slug_candidates`) | the film's resolver v0.1 | `sponsorscout/names.py` |
| The "no sponsorship / citizenship required" exclusion rule (G6), extended for a bare "we do not sponsor" | Job-Search Agent 5, `agent5/eligibility.py` | `sponsorscout/rules.py` |
| Fresh, tool-less `claude -p` sessions with session persistence and customizations off | Job-Search Agents 1 and 5 | `sponsorscout/llm.py` |
| The link checker ("a link is a claim") | Job-Search Agent 5, `scripts/check_links.py` | `scripts/check_links.py` |

All of it is Akshit Verma's own coursework for INFO 7375.

## Third-party software

| Software | Version | License | Used for |
|---|---|---|---|
| Python | 3.12.10 | Python Software Foundation License | everything |
| openpyxl | 3.1.5 | MIT | reading the DOL `.xlsx` files |
| et-xmlfile | 2.0.0 | MIT | required by openpyxl |
| Claude Code CLI (`claude -p`) | 2.1.316 | Anthropic's commercial terms | the two LLM jobs (alias suggestions, second opinion), and as the coding assistant |
| git | 2.46.0 | GPL-2.0 | version control; not imported by the code |

SponsorScout itself imports nothing else: the HTTP client, the MCP server (JSON-RPC over stdio) and the tests use
the Python standard library.

## AI assistance

Claude Code (Claude Opus 5.5) wrote the code and the automated tests from Akshit's signed contract and test cases,
ran the commands Akshit asked for, and drafted the documents marked as drafted by Claude Code. The contract, the
test cases, the premortem, the decisions, the held-out labels, the audit checks, every gate decision and the
documents marked as written by Akshit are his own. Every commit in this repository was made by Claude Code in
Akshit's git identity, at his request, and carries a `Co-Authored-By: Claude` line. Each commit message says whose
text the files in it hold.
