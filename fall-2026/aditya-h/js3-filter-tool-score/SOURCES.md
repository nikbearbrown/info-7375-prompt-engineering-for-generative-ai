# SOURCES — what I used, what I wrote, what Claude contributed

## Sources and data

| source | used for | when |
|---|---|---|
| Greenhouse (`boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true`), Ashby (`api.ashbyhq.com/posting-api/job-board/<slug>`), Lever (`api.lever.co/v0/postings/<slug>?mode=json`) | the collection: stripe, anthropic, openai, notion, palantir | live, 2026-11-30 19:31 EST |
| my JS2 (`../js2-loop-tools-diff/jobwatch2/`) | the collector, its permission policy and its normalization (copied into `jobwatch2/`, with the posting `text` field added) | — |
| my JS1 | the US markers, phrase matching, and the persona file (`personas/maya-sehgal.resume.json`, fictional, originally from `nikbearbrown/the-reallocation-engine` `search/examples/`) | — |
| Lectern (`fall-2026/nik-bear-brown/lectern/keywords.json`, `audit_rejects.py`) | **reference only:** the filter as a document with a change record, and a uniform reject sample plus near-misses. No code copied. | read 2026-11-30 |
| `modelcontextprotocol/servers` `src/fetch` at `b502fd9fc711de7285977396db3b8a732d1c9f64` | evaluation B, read from source via `gh api`; not run | 2026-11-30 |
| Claude Code CLI (`--version` 2.1.316; MCP `clientInfo` 2.1.333): models `claude-sonnet-5-5`, `claude-haiku-5-5` | the live MCP client session and the 150 experiment calls | 2026-11-30 |
| the JS3 brief (Canvas, and the repo copy `assignments/assignment-js3-…md`) | requirements | 2026-11-30 |

- I did not open any other student's JS3 folder.
- My pasted chat answers (verdicts, decisions) are recorded in the files and commits named below. The full chat transcript stays on my machine, per the course privacy rule, and I can show it on request.

## Who did what

| part | Aditya | Claude Code |
|---|---|---|
| FILTER.md | chose the role words (JS1 five + growth manager, business analyst, AI product), the keep rule (score ≥ 4 + US), the abstention cases (no text, experience unclear) and the tool capability; approved the text | drafted the text, the topic groups, the evidence-rule cue words and C4 cut-offs, and the wrong versions; found the v1.1 transcription error with a test |
| reject audit | **judged all 55 sampled postings**; decided the v1.2 rule changes (3 added, 3 rejected) | drew the seeded sample, measured every candidate word on all 2,736, computed the intervals, found the `payments` false friend |
| held-out labels | **judged all 30** | drew them (seeded) before any change was measured |
| shortlist | spot-checked 8 claim labels by hand | wrote `evidence.py`, built the shortlist, found the relevance-vs-entailment case and the abstention counterexample |
| tool server | — (the trust decision is recorded as mine) | wrote `mcp_server.py` and `probe_client.py`, ran the Claude Code session, read the `fetch` source, drafted both evaluations, fixed the two declared-versus-actual gaps test-first |
| score experiment | — | wrote the prompts, the scorer and validator, and the runner; made the 150 calls; wrote SCORE-REPORT |
| write-ups | reviews them, writes FRICTIONAL Part 2, signs or withholds | drafted them |

## Accepted, changed, rejected

- **Accepted:**
  - the drafted filter and evidence rules;
  - the candidate words `product management`, `product program` and `product engineer`.
- **Rejected:**
  - the candidate words `product designer`, `strategy & operations` and `program manager`;
  - the `payments` false-friend "fix", which lost a held-out Y.
- **Changed:**
  - the filter's keep rule (v1.1), to match the option I had actually chosen;
  - the tool's description (1.0.1), after Claude Code pointed out the undeclared persona.
