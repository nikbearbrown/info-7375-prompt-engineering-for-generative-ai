# DECISIONS — SponsorScout final project

My decisions, in my own words, quoted from my messages to Claude Code on 2026-12-16. Each was given in answer to a question from Claude Code; the question is shown beside it. A decision changes only through a new dated entry at the end of this file.

| # | Question (Claude Code) | My answer (verbatim) | What it means for the build |
|---|---|---|---|
| D1 | Sponsorship evidence: the 80 Days CSV's sponsor-level counts (a), or the Department of Labor's public LCA disclosure data with dated case-level filings (b)? | "1. b" | Use DOL LCA disclosure data: dated case records with the employer's name. Raw files are fetched, never committed; a small extract with each source file's URL and SHA-256 is. |
| D2 | SEC Form D: fetch fresh filings from EDGAR (the SEC asks for a contact email in the User-Agent), or use the existing samples? | "EDGAR: Use my email" | Fetch from EDGAR with my contact email in the User-Agent, as the SEC's fair-access policy asks. **The email is kept only in a local environment variable (`SEC_USER_AGENT`) and is never written to code, logs, commits or the zip.** The code refuses to call EDGAR without it. |
| D3 | How many held-out sponsors can I hand-label honestly? | "25-30 should be fine." | A held-out set of 25–30 sponsors, drawn and committed before any tuning, labeled by me. Apply precision is judged on every Apply verdict the held-out pool produces; if fewer than 10, the 9-in-10 pass line cannot be judged and the report says so. |
| D4 | Should SponsorScout use an LLM? | "I would like to use LLM" | Bounded Claude jobs, each with an independent check. Recommended by Claude Code and accepted when I said "Start": (a) brand-alias suggestions, probed by the resolver and approved by me at G1; (b) posting classification (entry-level, data role) with verbatim quotes checked by code. |
| D5 | Can MCP be part of it? | "I would like to use MCP server, but I also want to make sure i am not ignoring the requirements of the final project, or changing the meaning of the requirements" | A read-only MCP server over SponsorScout's evidence, built **after** the core system is evaluated. It never offers an approve, refuse or defer tool: the human gate stays terminal-only. If time runs short, MCP is what is cut, and the README says so. |
| D6 | Who runs it as the stranger? | "A classmate probably (Ethan)" | Ethan runs it on his own machine from the README; his actual terminal output or run log and the date are kept. If that is not possible, I run it from a clean clone myself and say so. |
| D7 | How will I record the demo? | "I'll decide that later, not sure" | Open. It must be my own voice, at most 5 minutes, by 2026-12-19. |
| D8 | The plan (phases 1–5, priority order) | "Start" | Accepted as proposed by Claude Code on 2026-12-16: core loop, gates and tests first; evaluation; controlled failure and audit; packet, stranger run and demo; MCP last. |

## Already decided before the final project (carried over)

- **The Apply pass line:** "at least 9 in 10 apply verdicts right" on a held-out set, approved by me on 2026-11-23 (film APPENDIX §4.2).
- **The persona:** Jack Spencer, fictional (`@example.com`), from Assignment 1 and JS1–JS5.

## Dated entries

_(none yet)_
