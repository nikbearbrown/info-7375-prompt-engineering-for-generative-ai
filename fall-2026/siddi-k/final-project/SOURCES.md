# Sources and AI assistance

Started 2026-12-17 (US Eastern, system clock). New sources are added as the
project uses them. Siddi's own statements are quoted word for word.

## Who helped draft Siddi's decisions

Siddi's decisions are saved in [DECISIONS.md](DECISIONS.md).

| Decision | Help with drafting, in Siddi's words |
|---|---|
| D1: which system to build, and why (18:27 ET) | At 18:32:59 ET: "D1 was initally made my chatgpt for an understanding however I typed it on my own" |
| D2–D6: the contract and the premortem (18:32 ET) | At 19:57:27 ET: "Yes, ChatGPT helped me draft answers 2–6. I reviewed them and agreed with the decisions." |
| D7: contract review, AI help, evaluation set (19:57 ET) | At 20:11:56 ET: "No not entirely no assistant helped me"; then, asked which was meant, at 20:18:42 ET: "An assistant is only helping me summarize our contents so that i stay in track, however every decision is made by me.." |
| D8: readings 8–10, two more scenarios, labelling (20:18 ET) | Same message, at 20:18:42 ET: "An assistant is only helping me summarize our contents so that i stay in track, however every decision is made by me.." |

For D9–D23, Siddi's standing statement of 2026-12-17, 20:18:42 ET applies. Each decision's provenance line in
DECISIONS.md says whether it was typed or pasted.

In [FRICTIONAL.md](FRICTIONAL.md "expects: AI assistance: ChatGPT helped me"), sent on 2026-12-20 at 18:44 ET,
Siddi describes the same help (verbatim):

> AI assistance: ChatGPT helped me initially with D1 where it helped me draft some answers, however those answers were included with my words, I needed AI assitance to draft it in a neat, concise way, so whenever I was checking with claude code I only used chatgpt to help me frame the message I intended to send.

ChatGPT, and the assistant Siddi mentions for D7–D8, were used by Siddi
outside this repository and this Claude Code session. Neither is part of the
agent, and nothing in this folder calls either one.

## Claude (Claude Code)

Claude Opus 5.5 (`claude-opus-5-5`), running in the Claude Code desktop app,
wrote these from Siddi's decisions:

- [CONTRACT.md](CONTRACT.md)
- the contract tests: `tests/test_contract_*.py` and `tests/contract_helpers.py`
- the saved test runs in `evidence/contract-tests/`
- the synthetic evaluation postings

The same Claude session (updated 2026-12-20) also wrote the implementation against those tests, every fix after
the independent review with its regression tests, `README.md`, `data/js3-day1/PROVENANCE.md`,
`CONTROLLED-FAILURE.md` (apart from Siddi's quoted prediction and assessment), `evidence/implementation/ISSUES.md`,
`packet/audit-note.md` (apart from Siddi's quoted predictions and judgments) and the saved runs in
`evidence/`. Every commit Claude made ends with a `Co-Authored-By: Claude Opus 5.5` line.

Inside the agent, the only model is Claude, called through the `claude` command
line in `js4/claude_cli.py` with its tools turned off (inherited from JS4/JS5).

## Code inherited from earlier assignments

The JS5 agent (`js4/`, `js5/`, `check/`, `tools/`, `tests/`, `config/`,
`prompts/`, `state/`, `notes/`, `data/`) was copied unchanged from
`fall-2026/siddi-k/js5-gate-register-run` at commit `b227f46b`. The copy is
commit `ad56ef0f`.

## Data

- **Persona:** `data/persona_resume.json`, the fictional Jordan Lee (inherited
  from JS4/JS5). No real person's résumé is used.
- **Job postings:** public postings from the public job-board APIs of three companies (Greenhouse for Stripe, Ashby
  for Notion, SmartRecruiters for Canva):
  - `data/js3-day1/2026-11-26T02-59-56Z`: JS3's collection of 2026-11-26, the agent's first memory. Copied into this
    folder on 2026-12-20 from JS3's commit `40f9ea3e`, byte for byte (`data/js3-day1/PROVENANCE.md`).
  - `data/collections/2026-12-13T11-26-29Z` and `2026-12-13T11-29-30Z`: JS5's two runs, inherited from JS5 (the first
    crashed and is kept).
  - `data/collections/2026-12-20T02-52-00Z` and `2026-12-20T04-34-57Z`: this project's supervised runs A and B.
- **Evaluation set:** real public postings taken from that collection, plus
  synthetic postings that Claude wrote on 2026-12-17. Every synthetic posting
  starts with "SYNTHETIC POSTING" and names no real company. The count and
  origin of each posting are in `eval/`.

## Tools

- **OpenSSH `ssh-keygen`** (OpenSSH 9.8p1, as installed with Git for Windows)
  signs and verifies approvals. Claude checked its behaviour by running it on
  2026-12-17:
  - `-Y sign` and `-Y verify` work.
  - A tampered message fails verification.
  - Running `-y -P ""` on a key reveals whether it has a passphrase.

  No external documentation is cited yet.
- **Python 3.13.2,** standard library only.

## The independent review

A separate Claude Code process (Claude Code 2.1.353, model `claude-opus-5-5`), started by Claude at Siddi's request
(D20), ran from 2026-12-20 00:44:45 to 00:51:44 EST. It had read-only tools (Glob, Grep, Read) and reviewed an
export of commit `c62ff99a`, without Siddi's predictions or the audit note. Its brief, its findings (verbatim) and its
tool log are in `evidence/audit/`.

## Claude output inside the agent, and where it is saved

The agent's Claude judgments (model `claude-sonnet-5-5`, tools off) are saved unmodified, with the run they belong
to:
- `runs/<run>/worker_b_claude.jsonl` and `runs/<run>/js5/claude/`: the supervised runs (2026-12-13, 2026-12-20).
- `evidence/evalset/`: the development runs (live 2026-12-19 19:18 and 21:22 ET) and the held-out run (21:40 ET).
- `evidence/controlled-failure/R3-claude-judge-stripe-8144196.json`: the live judgment of the changed posting
  (2026-12-19).

## The demo recording

- **File:** `Final_Project_Agent.mp4`, recorded and narrated by Siddi on 2026-12-20; kept on Siddi's machine, not in
  this folder or on GitHub.
- **SHA-256:** `F3885AE3D304BE1D4275A9DB22ABB1796FF39CC1B6209A27F9A442709DA781E3` (458,365,388 bytes; 6:34.8).
  Computed by Claude with `Get-FileHash -Algorithm SHA256` at 2026-12-20 15:59:16 ET; length read with `ffprobe`.
- **Link:** <https://drive.google.com/file/d/1UzVwzRHAQR-6U1AUymCCQckCVOnsMIZl/view?usp=sharing> (given by Siddi
  at 15:58 ET; Claude has not opened it). Siddi verified that it works ([D32](DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET"), 20:40 ET).
- **Claude output in it:** Claude has not watched the recording, so this file does not say what it shows. Every
  command in the demo plan Claude gave Siddi runs offline and makes no Claude call; Claude output those commands
  print is saved output already listed above.
- **Length:** the brief asks for five minutes or less. Siddi's words on keeping this one are D27 in
  [DECISIONS.md](DECISIONS.md "expects: D27").

## Outside documentation

None is cited. The behaviour of `ssh-keygen` that the code relies on was established by running it (above, and the
tests in `tests/`).

## The job boards' terms of use and API documentation (checked 2026-12-20)

*Asked for by Siddi in D30 item 4. Three read-only research subagents, one per board, found and read the official
pages on 2026-12-20; they were started after Siddi's 20:06 ET message and before Claude's 20:09 ET commit. The quotes
below were then checked word for word: by a second subagent for
Greenhouse and Ashby, and by Claude from the downloaded pages for SmartRecruiters (the developer portal and the SAP
API Policy PDF, 20:13 ET). This is a reading of the published documents, not legal advice. A document that says
nothing about a use is not read as permitting it.*

**What the agent does, on all three boards:**
- It sends unauthenticated HTTPS GET requests for the public posting list. For Greenhouse and SmartRecruiters it also
  sends a per-posting GET to check liveness.
- No API key. The User-Agent is `js3-job-search-agent (INFO 7375 course project)`.
- At most 80 requests and 40 lookups per run (`config/budgets.json`). Every run was started by hand: the collections
  of 2026-11-26, 2026-12-13 (two) and 2026-12-20 (two).
- The raw responses are kept in `data/collections/` and `data/js3-day1/` and published with this folder.
- Posting text is sent to Claude for a relevance verdict. Python makes every request, and Claude's tools are off.
  Claude's verdict is one of the two inputs that decide which new postings get a per-posting lookup
  (`js4/run.py`, `selected_new`).

### Greenhouse (Stripe's board)

- **Sources:**
  - the Job Board API documentation (`developers.greenhouse.io/job-board.html`, which redirects to
    `docs.greenhouse.io/job-board.html`);
  - the support article "Greenhouse API overview" (last updated November 02, 2026);
  - the legal index (`greenhouse.com/legal`);
  - the Master Subscription Agreement (last updated February 1, 2026).
- **Quotes, checked:**
  - "With our Job Board API, you will have easy access to a simple JSON representation of your company's offices,
    departments, and published jobs."
  - "Requests may be rate limited for security and traffic reasons."
  - "Only the application submission endpoint (POST https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{id})
    requires Basic Auth."
  - "Job Board API is designed to export information about your public job boards and job posts so your web
    developers can build custom career and application sites."
  - The MSA binds Greenhouse's customers. Its "Customer Data" includes "job descriptions", that is, the employer's
    content.
  - The legal index links no website terms of use, API or developer terms, or acceptable-use policy.
- **Against our use:**
  - The request method matches the documentation (only the application POST needs a key).
  - The stated purpose is the employer's own sites. No terms for other callers were found.
  - Greenhouse reserves the right to rate-limit but publishes no figure.
  - Keeping and publishing the responses, and sending text to Claude, are not addressed.
  - The posting text is Stripe's. Stripe's terms were not reviewed.

### Ashby (Notion's board)

- **Sources:**
  - "Ashby Job Postings API" (updated 2026-10-23);
  - "Dedicated Partner Job Feeds" (updated 2026-12-11);
  - the legal hub (`ashbyhq.com/resources/terms-and-policies`);
  - the Customer Terms of Service (last updated September 29, 2025).
- **Quotes, checked:**
  - "This API allows you to get data for all currently published Job Postings for your organization. If you host your
    own careers page, you can use this data to populate it."
  - The documented request, `https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}`, carries no key.
  - "Ashby can provision a dedicated job posting feed for a partner interested in ingesting job postings."
  - The Customer Terms are between Ashby, Inc. and a "Customer". The legal hub lists no website terms of use, API or
    developer terms, or acceptable-use policy.
- **Against our use:**
  - The request method matches the documentation.
  - The stated purpose is the employer's careers page. Partners that ingest postings get a separate, opt-in feed.
  - No terms for other callers were found, and no rate limit is published.
  - Keeping and publishing the responses, and sending text to Claude, are not addressed. Who owns the posting text is
    not stated.
  - Notion's terms were not reviewed.
  - The research subagent sent one extra GET to read the response headers (HTTP 200, `cache-control: public,
    max-age=60`). That request was outside the project's budget.

### SmartRecruiters (Canva's postings)

- **Sources:**
  - the developer portal's "API Policy" (page updated 2026-06-23);
  - SAP API Policy v.4.2026a (PDF);
  - "Posting API" (updated 2026-08-24);
  - the Customer APIs overview (updated 2025-11-19);
  - `api.smartrecruiters.com/robots.txt`.
- **Quotes, checked:**
  - Portal: "Please note that any use of SmartRecruiters APIs is governed by the SAP API Policy posted here, subject to
    the specific SmartRecruiters clarifications identified below." The clarifications cover only terminology ("SAP"
    means SmartRecruiters) and the hosting platforms.
  - SAP §1.1: Published APIs "are made available for the purposes described in that Documentation" ("Documented
    Use").
  - SAP §2.2.1: "SAP prohibits any API use for purposes of: (a) competitive analysis, (b) enabling functions or
    scenarios that are not part of the Documented Use unless otherwise authorized by SAP, or (c) in a manner that
    creates a risk to system performance, stability, or security."
  - SAP §2.2.2: "Except through and within the limits of SAP-endorsed architectures, data services, or
    service-specific pathways expressly identified and intended for such purposes, SAP prohibits API use for: (a)
    interaction or integration with (semi-) autonomous or generative AI systems that plan, select, or execute sequences
    of API calls, and (b) scraping, harvesting, or systematic and/or large-scale data extraction or replication."
  - Posting API: "SmartRecruiters Posting API allows our customers to build fully customizable career sites."
  - Overview: "Without Authentication – Available only to specific endpoints which contain publicly available data:
    Posting API, Common Elements."
  - robots.txt, in full, with its line breaks shown as " / ": "User-agent: LinkedInBot / Allow: /v1/companies/ /
    User-agent: * / Disallow: /".
- **Against our use: compliance cannot be established, and in four places the published text may restrict it.**
  - **Purpose:** the documented use is customers' career sites, and the project is neither a customer nor a partner,
    so it may be outside "Documented Use" (§2.2.1(b)). No authorization from SmartRecruiters exists.
  - **AI:** Claude makes no API call, but its verdict helps decide which postings get a per-posting lookup. That may
    count as "integration with … generative AI systems that … select … sequences of API calls" (§2.2.2(a)).
  - **Keeping copies:** fetching the full list on each run and publishing it here may count as "systematic … data
    extraction or replication" (§2.2.2(b)).
  - **robots.txt** disallows every user agent except LinkedInBot on the API host. It is a crawler convention, not a
    contract, and whether it covers a hand-started script is not stated.
  - The request method (unauthenticated GET) matches the documentation. The volume is small, but no limit is published
    for callers without a credential.
  - The research subagent also reported lines from the throttling page, the Candidate Terms of Use and the Customer
    Terms; those were not re-checked and are not relied on here.
- **Siddi's decision** ([DECISIONS.md D31](DECISIONS.md "expects: ## D31 · 2026-12-20, 20:36 ET"), 20:36 ET): "Keep it, documented". The Canva postings
  stay in this folder, with this limitation stated here and in the data boundary.

### What could not be established, for all three

- Whether any of these documents bind a non-customer who reads public postings. Greenhouse and Ashby publish no terms
  for such callers.
- Any unpublished rate limits.
- The employers' own terms (Stripe, Notion, Canva) and the copyright in the posting text. These were not reviewed.
- The wording in force on each collection date, for pages changed since. The Ashby partner page was updated on
  2026-12-11.
- The legal effect of any of the above.

## Licenses

- No third-party code or packages are included: the agent uses Python's standard library only.
- Python (PSF License) and OpenSSH's `ssh-keygen` (BSD-style licence) are used as installed tools and are not
  redistributed here.
- The job postings are public listings served by the companies' public board APIs. They are kept in this repository
  as evidence for this coursework. Their terms of use and API documentation were checked on 2026-12-20 (section above):
  for SmartRecruiters (Canva) compliance could not be established; Greenhouse's and Ashby's published terms do not
  address this use.
- The course repository's own `LICENSE` (MIT) and `ATTRIBUTION.md` are at the repository root and are unchanged.
