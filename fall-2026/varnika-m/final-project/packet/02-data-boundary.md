# 02 — Data boundary

*Drafted by Claude Code on 2026-12-20. Labels follow the course's five: public, synthetic, internal, personal, unknown.
"Internal" here means coursework records that are not anyone's personal data. Varnika has not reviewed this table.*

## Every source and file

| Source or file | Label | Where it lives | Kept how long | Deleted how |
|---|---|---|---|---|
| Job-board responses (Greenhouse `anthropic`, Lever `palantir`, Ashby `linear`): today's fetch and JS5's three | **public** (published postings; Lever's README: "all job postings in the `published` state are publicly viewable") | `jobs/raw/*.body.gz`, `jobs/runs/` | until the folder is deleted; **in git history for good** once pushed | deleting the files removes them from the folder, not from git history |
| Boards' permission to store and republish whole responses in a public repository | **unknown** | — | — | the terms read today do not address it (below) |
| The candidate, Aarav Patel | **synthetic** (fictional; the file says "FICTIONAL EXAMPLE PERSONA - safe to commit"; example.com email, 555 phone) | `persona/aarav-patel.resume.example.json` | as above | as above |
| Varnika's JS3 reject-audit labels (62) | **internal** (her coursework labels; no personal data) | `data/js3-audit/` | as above | as above |
| JS5's proposal and Varnika's two real decisions of 2026-12-13 | **internal** | `data/js5-run/` | as above | as above |
| Today's proposal, queue, review sheet | **internal** (derived from public postings) | `runs/2026-12-20T200432Z/` | as above | as above |
| Gate log, decision files, used-markers | **internal** | `state/` (created only when the gate runs) | as above | `final.gate revoke` stops an approval counting; it deletes nothing |
| Held-out items and the Claude judge's labels (17 replies, with cost and model) | **internal**; the replies are **model output** | `eval/heldout/` | as above | as above |
| What was sent to Claude for each label | **public** posting text + **synthetic** persona **without** name, email, phone, LinkedIn or GitHub (`js3/claude_judge.py resume_for_prompt`) | Anthropic's service; prompt hashes in each label file | Anthropic's retention, not controlled here | not controllable from here |
| The read-only Claude review of the packet | **internal** packet text sent to Claude; reply is **model output** | `review/` | as above | as above |
| Varnika's real résumé, contacts, email | **personal** | **never** read, sent or written by this project | — | — |
| Her macOS user name, inside an absolute path | **personal** | in one record of today ([../runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json](../runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json)), two copied JS5 records in `data/js5-run/`, and the review's quotation of it; the gate no longer writes it (FINDINGS F8). Already public in JS5's folder | kept as evidence; once pushed, git history keeps it | hers: she may remove it before pushing (review finding 9) |
| Claude Code session transcripts | **personal** (Varnika's conversations) | her machine only; never copied into this folder | her choice | hers |
| The recording (MP4) | the film uses a computer voice, not her voice; it shows her name and her decisions | **not in git** (`.gitignore` has `*.mp4`); link, filename and SHA-256 in [../DEMO.md](../DEMO.md) | her choice | hers |

**Excluded:** posting pages (the agent never opens a URL from a posting), any host outside the allow-list, any other
company's board, any real person's data. The one approval file with a real name, Varnika's own, is her coursework record.

## Terms of use (read 2026-12-20 by Claude Code, through a web-fetch subagent; Varnika has not read them)

| Page | Read? | What it says about this use (short quotes) |
|---|---|---|
| docs.greenhouse.io/job-board.html (redirected from developers.greenhouse.io) | yes | only the application POST "requires Basic Auth"; "Requests may be rate limited for security and traffic reasons." Nothing on storing or republishing. |
| github.com/lever/postings-api (README) | yes | "all job postings in the `published` state are publicly viewable"; "These jobs may be scraped by third parties." Rate limit only for application POSTs. |
| developers.ashbyhq.com/docs/public-job-posting-api | yes | "get data for all currently published Job Postings"; no key, no rate limit, nothing on use or storage found. |
| greenhouse.com/legal/terms-of-service | **no: HTTP 404** | not read |
| lever.co/terms-of-service (2023-08-25) | yes | customer terms; do not name the public postings API |
| ashbyhq.com/terms (2025-09-29) | yes | customer terms; do not name the public posting API |

**What this does and does not settle.** Nothing read forbids a few GET requests to the public lists, and Lever's README
expects third parties to read them. Nothing read permits storing whole responses in a public repository either. That
stays **unknown**, and it is an owner's decision (Varnika's, or the course's), not this table's.

## People and consent

No real person's data is processed. If this were used for a real candidate, that person would have to consent to their
résumé being read and sent to Claude (minus contact details), see every skip reason (`runs/<RUN>/queue.json`,
`review-sheet.md`, the filter's rules), and be the one who decides every escalated posting. None of that consent
exists, so the project stays on the fictional persona ([01-brief.md](01-brief.md), "inappropriate").
