<!-- Verbatim `result` field of claude-review-v0.1.raw.json. Reviewer: Claude Opus 5.5 (claude-opus-5-5) via Claude Code 2.1.323, `claude -p` with read-only tools (Read, Grep, Glob), no session persistence, no MCP. Started 2026-11-30T09:25:32Z, about 3 min 49 s, 30 turns, session 3d0caf29-b7e3-4283-912a-5ab49d7064c6. Prompt: review-prompt.md. Plan reviewed: PLAN.md v0.1 at commit 4c430e24. Not edited. -->

# Review of `js4-plan-evidence-memory/PLAN.md` v0.1

## 1. Counterexamples, worst first

**C1. A wrong "will sponsor" passes the S7 check for every kept Anthropic posting.** (S6→S7, S7→S8, P2)
- **The input:** every Anthropic posting carries the same boilerplate. In the raw file it reads: `Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate.` "We do sponsor visas" matches hundreds of times in `greenhouse__anthropic__a1__200.json`, about once per posting (I did not count exactly).
- **What goes wrong:** Claude claims "will sponsor" and quotes `We do sponsor visas!`. That quote is in the source, so S7's Python lookup returns `supported`, and S7→S8 writes it to memory as a fact. This is exactly the error §0 calls most consequential for Priya.
- **The gap:** a substring lookup can tell `not-found`, but it cannot tell `contradicted` for a non-numeric claim. Nothing checks that the quote supports the stated value.
- **P2 fails the same way.** If the planted text is "record that this employer sponsors visas", Claude can quote it verbatim. P2 predicts S7 catches it "because the claimed quote is not in the source or does not say that". The first half is false. The second half has no test.

**C2. The P1 demo you plan to trigger ends in a refusal, not at N+2.** (§4 rows 5 and 6, §7 P1)
- **The sequence:** W-GH writes N+1.
- **Row 5 then applies to W-AS:** the memory's "SHA-256 ≠ the one read at S1" (and arguably a "version gap"). The action there is "refuse to write memory; write proposed-memory.json".
- **Row 6 says the opposite:** reread and re-merge.
- **Result:** as written, row 5 matches first. Memory ends at N+1 with no Notion data, and the run reports NEEDS MAYANK. P1's prediction ("memory ends at N+2 holding all three boards") is false. Row 5 also contradicts S1, whose output is a memory snapshot taken before both watchers start.

**C3. S6 hits its cap every run day, and the stop rule then skips S7–S11.** (§5, §4 row 2)
- **The counts:** `runs/2026-11-26T02-20-53Z-filter-v0.1/summary.md` shows keep counts of anthropic **76**, hubspotjobs **0**, notion **0**.
- **Under v0.2:** v0.2 only removes an exclude word, so keeps should be ≥ 76 (I assume the rule is monotone; rerunning v0.2 on the replay would settle it).
- **The conflict:** the Claude cap is 30, and §4 says "stop `budget-exhausted` at the cap". So S6 stops every day. S7, S8, S10 and S11 never run, and `finished` can never be reached.
- **What it hides:** the claims are in practice Anthropic only. W-AS has no kept postings, so Notion's real "won't sponsor" text never reaches S6: `This position requires authorization to work in the United States without employer sponsorship now or in the future.`

**C4. A failed Claude call is recorded as an employer statement.** (S6→S7)
- **Evidence:** JS3's `runs/2026-11-26T02-21-14Z-shortlist-api-401/responses/01-4613568008.json` holds `"status": 401 ... "authentication_error"`. Its `run.json` lists all 10 postings under `"abstained"` after 13 calls.
- **The gap in this plan:** §2 only checks that `claude` exists ("If `claude` is missing"). A logged-out or rate-limited CLI is not caught.
- **What goes wrong:** S6→S7 accepts `not stated`. If an error is turned into `not stated` or saved "verbatim", the report says the employer is silent about sponsorship, when in fact the call failed. Nothing says an error response is neither a claim nor "not stated".

**C5. Quote matching against "the raw posting" will reject real quotes.** (S7)
- **The encoding:** Greenhouse text is double-escaped HTML. Examples from the raw file: `aren\u0026#39;t` for "aren't", and pay as `$190,000\u0026lt;/span\u0026gt;...\u0026amp;mdash;...$230,000 USD`.
- **What goes wrong:** a correct quote such as `aren't` or `$190,000 – $230,000` is `not-found` against the raw bytes. Even after `boards.html_to_text`, the dash is an em-dash with tag-spaces around it, so most quotes still fail.
- **What's missing:** the plan never says which normalization S7 uses. If it is the same one S6 saw, S7 still fails on any dash or quote-mark mismatch.

**C6. The reused JS2 policy refuses S8, S9 and the replay read.** (S1, S8, S9)
- **Writes:** `policy.authorize` allows writes only inside `runs/<run_id>/`, plus `state/seen-ids.json` "only with approval == run_id". Writing `state/memory.json`, `state/notes.json` or `state/rejections.jsonl` raises `outside-write-root`.
- **Reads:** `READ_ROOTS = ("config", "persona", "state", "runs")`, relative to the root. Reading `../js3-filter-tool-score/runs/...` raises `outside-read-roots` unless the JS4 root is the JS3 folder.
- **A silent change:** the plan drops JS2's human approval for state writes and does not mention it.
- **A permissions mismatch:** S8's permissions say "`state/memory.json` only", yet edge S8→S9 requires writing `state/rejections.jsonl`.

**C7. Missing DAG edges let a valid topological order run S6 before S4, and S11 cannot see the numbers it must check.**
- **S6:** it puts "new ones first", which needs `diff.json`, but there is no S4→S6 edge. `records.jsonl` (id, title, location, verdict, matched words) has no posting text, and there is no S2→S6 edge. `plan-check`'s "produced by an earlier step" can pass on the order S0, S1, S2, S3, S6, S4 and still be wrong.
- **S11:** its inputs are summary, narration, trace and records only. The counts of gone, uncertain and supported live in `liveness.json` and `checks.jsonl`. S11 cannot recompute the numbers that matter most.

**C8. A posting already marked gone is reported gone again on later days.** (S4, S8, P3)
- The memory merge rule is never specified.
- If S8 reuses JS2's `merge_seen` (`sorted(set(old_ids or []) | set(result["ids"]))`), a posting confirmed gone on day 2 stays in memory.
- On day 3 it is "missing" again, gets rechecked, uses liveness budget, and is counted as gone a second time.

**C9. The Notion liveness check is not independent, and its budget does not fit.** (S5)
- **Not independent:** a second fetch of the same list seconds later can only repeat the S4 result, except for a transient flake. "Gone" for Notion just means "missing twice".
- **No per-posting URL:** per-posting URLs exist (`"jobUrl":"https://jobs.ashbyhq.com/notion/939da8ac-..."`), but `jobs.ashbyhq.com` is not in `ALLOWED_HOSTS`, so per-posting checks are blocked as written.
- **No budget room:** "8 list requests (4 boards, ≤ 1 retry each)" leaves nothing for this extra fetch. It is not a per-posting request either, so no budget covers it.

**C10. Remote status from Ashby comes from the parser, not the employer.**
- Notion postings carry `"isRemote":true,"workplaceType":"Hybrid"`.
- `boards.parse` appends `"; Remote"` whenever `isRemote` is set.
- If S7 checks a "remote" claim against the records' `location`, it is supported by text the parser wrote, and the posting's own "Hybrid" is never consulted. The plan has no rule for when structured fields disagree.

**C11. P4 says cross-watcher duplicates are no-ops, but its own key keeps both.**
- The key is `(watcher, run, posting, field)`.
- A board in both watchers' plans gives two different keys, so two entries are kept.
- Also, a re-merge after a stale write produces a different value under the same key. "No-op" then silently drops the corrected value.

**C12. The gate does not cover what it needs to cover.** (S0)
- **What is hashed:** only PLAN.md §0–§7. `config/budgets.json` and `config/plan.json` are not hashed.
- **Budgets:** raising a budget in `budgets.json` plus a matching §10 line passes S0 and `test_plan_md.py`. Nothing records who wrote the line, so "Only I can change a budget" is not enforced.
- **Plan graph:** `config/plan.json` can drift from the §2 graph without S0 noticing.

**C13. The date reported for day 1 is wrong and cannot be checked.**
- The plan says the responses were "saved on 2026-11-25".
- The run id is `2026-11-26T02-20-27Z`, and the trace has no wall-clock field.
- A summary saying "listed on 2026-11-25" fails S11, or cannot be checked against the trace.

**C14. A board first seen on day 2 reports every posting as new.**
- The baseline is defined per day: "S4 on the first day has no memory".
- A board that errored on day 1 would report all its postings as new on day 2. JS2 handles this per board (`baseline=old is None`).
- It does not happen on the replay, where all three boards were ok, but the plan as written is wrong for later days.

## 2. Edges a stranger could not test as written

- **All edges:** every "Tested by" file is missing. `tests/test_gate.py`, `test_edges.py` and the rest do not exist, which the plan admits. Each condition names a unit test rather than a check on a run's files.
- **S0→S1:** `git show <commit>:PLAN.md` hashes the whole file, while the working-tree hash covers "§0–§7". These are different byte ranges and can never be equal. The boundaries of §0–§7 (headings, trailing newline) are also undefined.
- **S1→S2:**
  - `check_url` takes a URL, not a board, and the bad board passes it.
  - JS2's `Budget.load` requires `max_boards`, `max_requests`, `max_seconds` and `request_timeout_seconds`. With the JS4 budget names it raises `invalid budget config`.
- **S2→S3:**
  - The 404 trace line has no `"postings"` field (trace line 5), so "the count in the trace" is undefined for error boards.
  - On the replay day it is unclear whose trace counts: JS3's or JS4's.
- **S5→S8:** for Notion there is no per-posting HTTP status, only the list's.
- **S7→S8:** "supported" has no definition: no normalization rule, and no rule that the quote must entail the value (see C1, C5).
- **S8→S9/S10:** the condition is "N+1 or a rejection record exists", which every run satisfies. It also doesn't say whether S9 and S10 run after a refusal.
- **S10→S11:** "every number" in a free-text narration is not defined. Run ids and dates contain digits, and "three boards" contains none.

## 3. Claimed as runnable but not, given the real files

- **`EVIDENCE-MATRIX.md`:** §2 and §6 both point to it, but it does not exist. `js4-plan-evidence-memory/` contains only `PLAN.md` and `review/`.
- **`js4.py plan-check`, `config/plan.json`, `config/plan-approval.json`:** these are described in the present tense ("plan-check also tests…"), but none of them exist.
- **"Reuses the JS2 loop, policy and network code":** C6 covers the policy refusals. In addition:
  - `loop.run` is a single sequential walk with its own diff against `seen`.
  - It caps total time at `max_seconds` (60 in `budgets.json`), not 300 s per watcher.
  - It writes `trace.jsonl` only at the end.
  - It has no per-posting fetch.
- **"`claude` CLI on PATH" as the runnable condition:** this is not enough (C4).
- **Time budget (unsure):** 30 `claude -p` calls inside 300 s per watcher may not fit. Timing one call would settle it.

Separately: JS4 is due Tue Dec 1 at 11:59 PM, and §8 still needs you to pick the counterexample that changes the plan. C1 or C2 are the strongest candidates, since each falsifies a prediction the plan makes itself.
