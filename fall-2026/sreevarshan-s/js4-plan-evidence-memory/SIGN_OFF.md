# Sign-off — Job-Search Agent 4

## Checked
- PLAN.md was committed before any code: git log shows cc04f2d (PLAN v0.1) before 0d8deea (first code)
- Six review findings in PLAN.md: verified by me by comparing v0.1 with v0.2 and running grep (PLAN.md 6a)
- 47 passed postings load and join to JS2 URLs, with none excluded: by running js4/load_postings.py and a test on the real files
- Liveness on the real APIs: 35 live, 12 gone, 0 errors (output/liveness_results.json, run 2026-11-30T16:59:42Z)
- The 12 gone postings are absent from each board's current list, and the 35 live ones are present (output/confirmation/confirm_gone_result.json)
- Memory version 1 (run_1) matches liveness_results.json for all 47 postings; version 2 (run_2, seeded) diffs as 47 of 47 unchanged
- A stale write is rejected and memory.json is unchanged, with the same sha256 before and after (output/stale_write_demo.txt)
- The planted error (live_count + 10) is caught by a cross-check that does not reuse the generator's code (output/verification_report.md)
- The premortem failure happens without the lock and not with it (output/premortem_result.txt)
- 165 tests pass on a clean run of pytest

How: I ran pytest myself and got 165 passed; I ran the grep and arithmetic checks on PLAN.md myself; I approved each live network run before it happened; I read liveness_results.json (47 postings, 35 live, 12 gone), stale_write_demo.txt (stale write rejected, hashes match), and verification_report.md (planted error caught) in Terminal myself. Claude Code ran the remaining checks; I read the results.

## Not checked
- Whether a gone posting was reposted under a different id or title
- Whether Greenhouse's or Lever's terms of service allow this polling
- Whether 404 still means "removed" on a later day (confirmed for run_1 only)
- Any real change over two days: run 2 reuses run_1's data
- Redirect blocking in js4/liveness.py: written, but not tested against a real server
- Prompt injection against an AI model: no model reads posting text in this agent

## Not claiming
- This agent does not apply to any job, send any email, or log in anywhere
- "Live" means the ATS API returned the posting on 2026-11-30. It does not mean the role is still being filled
- The top 5 is a tie-break among 9 postings that all score 100, not a ranking
- "entry_level_candidate" means no seniority word in the title, not that the role is entry level
- worker_a and worker_b are not independent opinions
- Run 2 is not a second day of evidence

## Driver's seat

| Task | Claude does | I do | Why judgment stays mine |
|---|---|---|---|
| Plan | Review the plan, find gaps, apply fixes I approve | Write PLAN.md v0.1, verify each review finding | A plan I didn't check isn't my plan |
| Liveness | Build the checker, run it when I say so | Approve live runs and the extra confirmation requests | Network requests to real services need my yes |
| Memory | Version, reject stale writes, diff | Decide when a new run happens and what it is labelled | What counts as a new day is my call |
| Workers | Score and flag postings | Set the scorer weights (JS3) and the seniority word list | The weights and words are my assumptions |
| Verify | Cross-check claims, plant an error | Read the verification report before trusting the summary | A check I didn't read isn't evidence |
| Shortlist | Report live postings and flags | Decide which postings are worth applying to | I decide what is worth my time |

Signed: Sreevarshan Sathiyamurthy, 2026-11-30
