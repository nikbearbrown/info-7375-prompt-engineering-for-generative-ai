# 02 · Data boundary

Packet document 2 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20. One row per source
or file group. The retention periods are the ones Claude proposed in ISSUES 11.2, applied under
D29 (the AI settles clear choices; Isaac may change any of them).

## Labels, and the policy behind them

| Label | Meaning in this project |
|---|---|
| public | Published by its owner for anyone to read (public job postings), or derived only from such text |
| synthetic | Written for this project; describes no real person or real posting |
| internal | Made by this project (rules, labels, prompts, logs); no personal data; fine to submit |
| personal | About a real, identifiable person |
| unknown | Not classified (none in this folder) |

The policy applied: the course rule that real personal data stays local and a fictional persona is
used (PLAN R53), and [GATE.md](../GATE.md) §8 ("never stores another person's data").

## Sources and files

| Source / file | Label | Where it is stored | Kept how long | Deleted how |
|---|---|---|---|---|
| Live Greenhouse board responses (Stripe 741 jobs, Cloudflare 561) fetched 2026-12-19 | public | `evidence/raw/2026-12-19T225055Z/stripe.json`, `cloudflare.json`: this machine only (gitignored); SHA-256 in `MANIFEST.txt` | until the course grade is final, then deleted | `rm evidence/raw/2026-12-19T225055Z/stripe.json evidence/raw/2026-12-19T225055Z/cloudflare.json`; MANIFEST keeps only hashes |
| Live Ashby board response (OpenAI 906 jobs) fetched 2026-12-19 | public | `evidence/raw/2026-12-19T225055Z/openai.json`: this machine only (gitignored) | same as above | `rm evidence/raw/2026-12-19T225055Z/openai.json` |
| The 60 postings picked for labelling | public | `evidence/raw/2026-12-19T225055Z/picked.json`, `picked_b2.json` (committed) | with the submission | delete the files and commit; git history keeps them, see "Contest" |
| `MANIFEST.txt` (hashes, counts, URLs) | public | `evidence/raw/2026-12-19T225055Z/` (committed) | with the submission | delete and commit |
| Isaac's hand labels | internal | `labels/labels.csv`, `labels/labels_b2.csv`, `labels/split.json` (committed) | with the submission | delete and commit |
| Labelling rule and cards | internal (cards hold public posting text) | `labels/*.md`, `labels/*.py` (committed) | with the submission | delete and commit |
| Persona Aarav Patel (résumé, profile; email `aarav.patel@example.com` is a reserved example domain) | synthetic | `personas/` (committed) | with the submission | delete and commit |
| Lookup tables (role catalog, title short forms, concepts, skill aliases, sponsorship phrases, tech terms) | internal | `data/*.json` (committed) | with the submission | delete and commit |
| Watched-board list | internal | `data/boards.json` | with the submission | edit the list |
| SEEDED boards and failure cases | synthetic | `data/seeded/`, `eval/failure_cases/cases.json`, `failure/` (committed) | with the submission | delete and commit |
| Saved adapter test samples | public (real board samples) | `tests/samples/` (committed) | with the submission | delete and commit |
| Extraction prompt | internal | `prompts/extract_system.md` | with the submission | delete and commit |
| Claude's replies in evaluation runs | public-derived (model output about public postings) | `runs/eval-*/claude_replies.jsonl` (committed) | with the submission | delete and commit |
| SEEDED run records | synthetic + model output | `runs/SEEDED-*` (committed) | with the submission | delete and commit |
| Live run records and memory (`runs/<stamp>/`, `evidence/raw/<stamp>/`, `state/seen.json`, `state/queue.json`, `state/waiting.json`) | public-derived + internal | created only when `python -m agent run` runs live; no live run is in this folder | 30 days after the run, by hand (no code deletes them) | `rm -r runs/<stamp> evidence/raw/<stamp>`; all memory: `rm -r state/` |
| Test and run logs | internal | `evidence/*.txt`, `evidence/*.json` | with the submission | delete and commit |
| Audit reviewer input and output | internal (model output) | `audit/` (committed); the piped input is a temp file, deleted after the run | with the submission | delete and commit |
| Text sent to Anthropic (`claude -p`): system prompt + one posting's text; no résumé | public | Anthropic's servers, under the Claude Code account's terms; `--no-session-persistence` keeps no local session | Anthropic's retention policy (not controlled here) | not deletable from here |
| Isaac's real résumé, transcripts, contacts | personal | never in this folder; at the working repo root `my_resume/` (gitignored) | Isaac's own | Isaac's own |
| `ANTHROPIC_API_KEY` (API line, not used in any submitted run) | personal (credential) | environment variable only; `.env` is gitignored | — | unset the variable |
| Claude Code login used by `claude -p` | personal (credential) | held by the `claude` program, outside this folder | — | log out of Claude Code |

## Other people's data: whose, consent, contest (R54)

- **Whose:** the postings belong to the companies that published them. Some posting texts name a
  team address (for example `hr@cloudflare.com` appears 20 times in saved Cloudflare text) or a
  recruiter. These are in public postings written for job seekers.
- **Consent:** the companies published the postings through public job-board APIs for people to
  read. No private data was collected, and no account or login was used.
- **Use:** posting text is kept only as evidence for the evaluation. Nobody named in a posting is
  contacted ([03-action-surface-map.md](03-action-surface-map.md)).
- **Contest:** a company or person who wants their text removed can ask Isaac; he deletes the
  files and commits. Git history still holds old commits; removing it from history needs a
  history rewrite, which is Isaac's decision.

## The sites' terms (R55)

Read on 2026-12-20:

| Board API | What its documentation says | Source |
|---|---|---|
| Greenhouse Job Board API (Stripe, Cloudflare) | "Only the application submission endpoint (`POST …/jobs/{id}`) requires Basic Auth." The job-list `GET` the agent uses is listed without auth. "Requests may be rate limited for security and traffic reasons." No terms-of-use link was found on the page. | https://docs.greenhouse.io/job-board.html (moved from developers.greenhouse.io) |
| Ashby Public Job Posting API (OpenAI) | "This API allows you to get data for all currently published Job Postings for your organization." "Optionally, you can add `includeCompensation=true` as a query parameter to include compensation data in the response." The page states no rate limit and no terms. | https://developers.ashbyhq.com/docs/public-job-posting-api |

How the agent stays inside them: it uses only the documented read endpoints, never the
application `POST`; at most 10 requests a run and 3 boards ([GATE.md](../GATE.md) §3); one run a
day. Neither page names the companies' own website terms; whether those apply to the API was not
checked (listed in [SIGN-OFF.md](SIGN-OFF.md) "Not checked").

## Pause and delete

- Pause: create `state/PAUSE`. The next run ends with exit `paused` (exit code 4) before it reads
  or fetches anything (`agent/run.py`, `tests/test_pause.py`).
- Delete everything a live run made: `rm -r runs/<stamp> evidence/raw/<stamp> state/`.
