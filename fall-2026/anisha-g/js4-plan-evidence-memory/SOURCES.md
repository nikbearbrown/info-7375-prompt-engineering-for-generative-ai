# Sources

## What I started from (all mine, from earlier assignments)
| From | Used as | Changed? |
|---|---|---|
| JS3 `js3/policy.py` | `js4/policy.py` | yes: 2 per-posting API paths added (PLAN §10.1); write dirs now `data/ out/ state/ logs/` |
| JS3 `js3/fetch.py` | `js4/fetch.py` | yes: a no-redirect mode for liveness checks |
| JS3 `js3/collect.py` | `js4/collect.py` | yes: the raw item count is recorded; JS3's `main()` was not copied |
| JS3 `js3/textio.py`, `js3/filter.py`, `filters/filter_v1.2.json`, `boards.json` | same names | no (header note only) |
| JS1/JS3 `persona/resume.json` (fictional Nadia Okafor) | `persona/resume.json` | no |
| JS3 `data/corpus.jsonl.gz` (collected live 2026-11-25 14:11 ET) | day 1 of memory: v1, **seeded** | no (read in place, not copied) |

I did not use the Reallocation Engine or Lectern.

## External services (public, read-only, behind the allow-list)
- Greenhouse Job Board API: `boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true` and `/jobs/{id}`.
- Lever Postings API: `api.lever.co/v0/postings/{slug}?mode=json` and `/{id}`.
- Only GET. No account, key or login. The agent never applies, emails, messages or logs in.

## Claude: every call, and what Claude contributed
**Claude Code (Opus 5.5), in my own session on 2026-11-27, did the build at my request:**
- it wrote PLAN.md (v1.0, v1.1, v1.2), PREMORTEM.md, all code in `js4/` and `tools/`, all tests, the wrong versions and all the documents;
- it ran every command and verified each review point (`review/VERIFICATION.md`);
- it found its own mistakes recorded in FRICTIONAL.md.

My part: I chose to have Claude do the build and set the rules: ask me before risky steps, leave the sign-off line for me to sign myself, and push only after I review. My decisions are listed in FRICTIONAL.md.

**Headless `claude -p` calls made by the agent and the tools** (raw replies saved with dates):
| When (ET) | What | Model flag | Cost | Saved in |
|---|---|---|---|---|
| before 21:13 (before the plan) | a one-word test that `claude -p` works from this machine (not used as evidence) | sonnet | $0.009 | not saved |
| 21:13:30 | **the plan review**, Claude as first reviewer | opus | $0.241 | `review/claude-review-2026-11-27.{md,json}`, prompt in `review/prompt.txt` |
| 21:23 | **S7 claims** on the top 8 new postings (PLAN v1.2) | sonnet | $0.119 (8 calls) | `out/day2/claims_v12/*.json` |
| 21:26:53 | **S7 on the constructed injected posting** | sonnet | $0.022 | `out/injection/claims_constructed.json` |
| | **Total** | | **about $0.39** | |

The prompt the agent uses for claims is `prompts/claims_prompt.txt`, written for JS4.

## Ideas from the course
- Chapters 10–12: the plan as a gate, acyclic ≠ executable, evidence on edges, checks that fail differently from the generator, versioned memory, "fresh is not true", two workers are not two opinions, and the premortem.
