# FRICTIONAL — what I tried and what happened

**About this log:** Claude Code drafted Part 1 on 2026-11-30 from the session. Each row points to a commit or a file. Part 2 is mine.

## Part 1 — Log

| # | what was tried | what happened | checked / changed / learned | trace |
|---|---|---|---|---|
| 1 | Started JS3 on 2026-11-30 | The brief's due date was **2026-11-23**; this work is late | Noted openly here; any late penalty is the course's call | — |
| 2 | Wrote FILTER.md from my chosen options | Tests written from my choice ("a role word **plus** a topic word") failed against the code. The gate text said only "score ≥ 4 AND US", which keeps a no-role posting with 4 topic groups | **Changed:** v1.1 makes a role word required. This was a transcription error in the gate, caught by a test **before any collected posting was filtered**, and logged in FILTER.md's change record, not silently edited | `11f9753a` |
| 3 | Ran v1.1 on 2,736 live postings | Every US role-word posting scored at least 4, so the "needs a topic" rule never rejected anything | **Learned:** the `payments` false friend: 747 of 767 Stripe postings match it, 717 via one boilerplate sentence | `audit/REPORT.md` |
| 4 | I judged 55 audit postings | 3/30 random rejects were misses (95% interval 3.5–25.6%); 2 near-misses missed; 0/10 false keeps | **Changed:** I added 3 role words. **Rejected:** 3 others, after Claude measured them (+29, +18 and +100 postings, mostly ones I'd judged N) | `d1c6bdec`, `4320b895` |
| 5 | Audit near-miss selection | My own sampling code used a substring test, so "Production Infrastructure" came in as a "product" near-miss | The audit code had the false-friend bug the filter is tested against. Noted, not fixed (it only affects which near-misses were shown) | `audit/draw_sample.py` |
| 6 | The wrong-version harness | All 4 wrong versions were caught, but only by **1 test each** | **Added** a second, independent test per wrong version, so they're now caught by 4, 2, 2 and 2 tests | `4320b895` |
| 7 | Wanted to measure v1.2 on held-out labels | v1.1 and v1.2 both got 30/30: none of the new titles was in the held-out set | **Can't claim** v1.2 is better. The "fix" for the `payments` false friend lost a held-out Y ("PM, Enterprise Identity"), so it wasn't adopted | SCORE-REPORT §3 |
| 8 | The Claude CLI | "OAuth session expired" on the first three checks | I logged in again; the Claude parts then ran | — |
| 9 | Real Claude Code session against my server | Claude Code first sent `server/discover` (unsupported), then fell back to `initialize`. Its final answer said: "I don't know where that profile came from" | **Learned and fixed:** my tool description hid the persona. While fixing it, I found it also **said filter-v1.0 while running v1.2**. Fixed in 1.0.1, which now takes the version from code. The new test failed in the session before the fix, but the test and the fix share one commit | `6a2618fa` |
| 10 | 150 Claude calls, one change each | The baseline prompt agreed with me on 21/30 and found 1 of my 10 Y's: it read "Boston, open to US remote" as excluding onsite SF/NYC. Prompt p2 (explicit rules) got 29/30 | **Learned:** the prompt moved the score far more than the model or the context did. Offering the tool **lowered** agreement (16/30) even though Claude never called it in any of 30 sessions | `1703d4cd`, SCORE-REPORT |
| 11 | The abstention rule | It said "I cannot tell" for "Seller Experience", whose text says "8+ years in product management" | **Unresolved:** abstention depends on a cue word ("experience"); a broader pattern would need its own audit | `shortlist/NOTES.md` |
| 12 | Independent TA-style review (a Claude Code subagent, read-only) | It found: my `.gitignore` rule `transcript*.jsonl` had kept the **three main MCP transcripts out of git**; the Claude Code version was 2.1.333 (the clientInfo), not 2.1.316; `server/discover` got `-32002`, not `-32601`; "unprompted" was unverifiable (the prompt asked about payments); the validator's curly-apostrophe false rejection; the `you` cue false friend; held-out labels shaped like the filter | **All fixed or disclosed:** transcripts and the exact prompt committed; versions, codes and wording corrected; validator v2 test-first, with the saved replies re-validated (p2 29→30); the caveat added to SCORE-REPORT §4. **Learned:** my own `.gitignore` nearly hid required evidence | this commit |

### Unresolved
- There is one labeler, so there's no agreement rate.
- Each Claude variant was sampled once.
- Why the offered tool changed answers without being called.
- `server/discover` / newer protocol versions.
- The C4 years pattern.

## Part 2 — My reflections (Aditya)

*Written by Aditya in chat on 2026-11-30. At Aditya's request, as in JS2, Claude Code fixed only the grammar; the original is kept below.*

- **What surprised me:** a lot of the postings were surprisingly not a fit, and the selection criteria had to be tightened early on.
- **What I'd do differently:** relevant product roles are sometimes worded differently, so there's a lot of work left to fine-tune the agent to the specifics.
- **What I accepted from Claude:** most of what Claude did was spot-on, and I accepted most of it.

<details><summary>Original wording (verbatim)</summary>

i think a lot of the posts were surprisingly not a fit, and the criteria for selection had to be tightened initially. However, the product roles that are relevant can sometimes be worded differently, so theres a lot of work to be done to be able to fine-tune the agent to the specifics. Most of what claude did was spot-on, and i think i mostly accepted it.
</details>
