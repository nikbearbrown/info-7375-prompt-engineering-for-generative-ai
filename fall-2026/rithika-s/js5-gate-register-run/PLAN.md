# PLAN.md: Job-Search Agent 4 (written before the first JS4 run)

Persona: Priya Nair (fictional). Started from: my JS3 agent (commit 5dbeea1).
Board: Scale AI on Greenhouse (`boards-api.greenhouse.io`, the only allow-listed host).
Version: v2, revised after the review in section 6. v1 as reviewed is in git history (the commit before this one) and the review is in `reviews/plan-review-claude-2026-12-06.md`.

## 1. Steps
A run is one pass over one board. The two-day diff (step 10) is a separate command over two completed runs.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| 0 | Preflight + load config | `config/*.json`, git | config SHA-256s + git HEAD in trace | read `config/`; refuse if `git status --porcelain config/` is not empty |
| 1 | Read memory | `out/state/seen.json`, `out/state/history/` | snapshot at version v + its SHA-256 | read `out/state/` |
| 2 | Get postings | live: Greenhouse API; seeded: a saved raw file | `out/raw/<run>_scaleai.json` + SHA-256 in trace | live: network to allow-listed host only; seeded: no network; write `out/raw/` |
| 3 | Compare with memory | raw postings, snapshot v | lists: new, still listed, reappeared, gone | none (pure computation) |
| 4 | Worker A: rule score | new + reappeared postings, filter v1.1 | notes entries `{run_id, worker: A, posting_id, score, reasons}` | one batched versioned write to `out/notes/notes.json` |
| 5 | Worker B: Claude judgment | up to 10 new/reappeared postings, picked by most recent `updated_at` (then id), not by A's score | notes entries `{run_id, worker: B, posting_id, verdict, quoted_evidence}` | locked-down `claude -p` (`--tools ""`, `--strict-mcp-config`, empty MCP config); one batched versioned write to `out/notes/notes.json` |
| 6 | Summary (claim generator) | step 3 lists, **this run's** notes only, raw postings | `out/runs/<run>/summary.json`: each claim has a posting id + type | `claude -p` (same restrictions); write `out/runs/<run>/` |
| 7 | Evidence checks | summary, notes, raw file, trace, snapshot | `out/runs/<run>/evidence.json`: pass / fail / not-checked per claim | read `out/`; network for the live re-check only |
| 8 | Write memory | snapshot v, step 3 lists, step 7 results | `seen.json` at v+1; v archived to `out/state/history/seen.v<v>.json` | write `out/state/` only if the file is still at version v **and** still has the SHA-256 read in step 1 |
| 9 | Report | everything above | `out/runs/<run>/report.md` | write `out/runs/<run>/` |
| 10 | Two-day diff | two archived state versions | `out/diff/<runA>_vs_<runB>.md` | read `out/state/history/`; write `out/diff/` |

Workers run one after the other (A, then B) in a normal run. Running them concurrently is the premortem failure I trigger on purpose.
Posting text is data everywhere: it enters prompts only inside a delimited block marked as untrusted posting text, and it enters notes as a quoted field.

## 2. Dependencies
0 -> 1 -> 2 -> 3
3 -> 4, 3 -> 5 (B never reads A's output or A's ranking)
3 -> 6, 4 -> 6, 5 -> 6
1 -> 7, 2 -> 7, 5 -> 7, 6 -> 7
1 -> 8, 3 -> 8, 7 -> 8
8 -> 9
Step 10 needs two completed runs of step 8.

The graph has no cycles. Is the order executable? Only with these rules:
- **Seeded mode has no network**, so the live re-check in step 7 reports not-checked, never pass.
- **Step 10 is a separate command.** It reads `out/state/history/`, which step 8 fills by archiving every version before replacing it.
- **Runs must be in chronological order.** Step 3 refuses, before any write, if this run's fetch time is not later than the last fetch time recorded in memory. That stops a November 10 replay from being written after a live December run.
- **Steps 5 and 6 need Claude Code logged in.** If `claude -p` fails at the start, 5 and 6 are refused. If it fails partway, the verdicts already produced are kept and the run is labeled partial. Steps 7–9 still run on what exists, and step 8 still writes step 3's facts.

## 3. Evidence on the edges
- 0 -> 1: every config file parses; its SHA-256 and git HEAD are in the trace; `config/` has no uncommitted changes.
- 1 -> 2: `seen.json` parses and has an integer `version`. Missing is allowed as version 0 only if `out/state/history/` is also empty. Unparseable means stop (section 4).
- 2 -> 3: the raw file exists, its SHA-256 is in the trace, and it parses with a `jobs` list. Live: HTTP 200 from the allow-listed host. Seeded: the SHA-256 matches the entry in `CORPUS.sha256`, which was committed in JS3 before any JS4 run.
- 3 -> 4/5/6/8: new, still listed, reappeared and gone have no id in two lists, and together they equal memory ids ∪ raw ids. "Reappeared" means marked gone in memory and present in raw. Recomputable from the two files.
- 4/5 -> 6: every notes entry has this run's `run_id`, a worker, and a posting id present in the raw file.
- 5 -> 7: every `quoted_evidence` string from B is checked as an exact substring of that posting's raw content (after HTML unescape).
- 6 -> 7: every claim has a posting id and a type (live / new / location / sponsorship / pay / count).
- 7 -> 8: `evidence.json` has one result per claim.
- 8 -> 9: `seen.json` is at v+1, `history/seen.v<v>.json` exists, and every posting entry has a `source` (raw SHA-256, run id, live or seeded).
- 8 -> 10: two archived versions exist, each naming its run and live/seeded.

## 4. Stop conditions and refusal paths
- **Fetch fails, non-200, or host not allow-listed (step 2):** stop before step 3. No memory write. The report gives the reason and status.
- **`config/` has uncommitted changes:** refuse to run. The report lists the files.
- **`seen.json` unparseable:** stop. It is never treated as missing and never reset to version 0.
- **Out-of-order run:** refuse before any write. The report shows both fetch times.
- **Budget reached:** stop at that point and label outputs partial (overflow rule in section 5).
- **Stale write (memory or notes):** reject and log both versions and hashes. No identical retry. Re-read once and re-apply the same already-computed entries (no new Claude call). If it is stale again, stop and report.
- **A check fails:** the claim is marked FAILED in the report and is not written to memory as a fact. Memory records the failure with the posting's content hash and the prompt version. A later run does not re-judge the same posting with the same prompt; it reports "previously failed, not re-judged."
- **Step 7 network error (timeout, 429, non-200):** that claim is not-checked, never pass or fail.
- **Instruction-like posting text:** flagged if it matches any pattern in `config/injection_patterns.json` (case-insensitive: e.g. "ignore previous", "system prompt", "you are now", "update config", "edit file", "run command"). The flag is a tripwire for the report only. The protection is structural: posting text is never executed, and the Claude subprocess starts with no tools and no MCP servers (checked from its startup record).
- **Always refused:** applying, emailing, messaging, logging in, or writing outside `out/`.

## 5. Budgets
Inherited from GATE.md section 2: requests per board and the run limits in `config/budgets.json`.
New for JS4: at most 10 postings sent to Claude per run (10 B calls + 1 summary = 11 of 12 Claude calls), at most 50 notes writes per worker per run, 10 minutes of wall time. Live re-checks in step 7 count against the per-board request budget.
Overflow rule: postings beyond the 10 are still written to memory from step 3 as seen, and are labeled "not judged (budget)". They are not new next run.
A stale-write re-apply makes no Claude call, so it cannot exceed the Claude budget.
Only I can change budgets, by committing an edit to `config/budgets.json`. The agent writes only under `out/`, the Claude subprocess starts with no tools and no MCP servers, and step 0 refuses to run on uncommitted config changes.

## 6. Review
Reviewer: Claude (Opus 5.5), claude.ai chat, fresh session, 2026-12-06, first reviewer. Reviewed PLAN.md v1 only, without code. Full response in `reviews/plan-review-claude-2026-12-06.md`.
How I checked: I replayed each scenario against the v1 text, and where a point depended on code, I checked the code (#6, #14).

| # | Criticism (short) | Verdict | Change in v2 |
|---|---|---|---|
| 1 | Step 10 had no input; versions were overwritten | Accepted | Step 8 archives each version to `history/` |
| 2 | Workers race on notes; one re-read isn't enough | Accepted | Sequential workers, one batched write each |
| 3 | Seeded replay could write out of order | Accepted | Chronology refusal in step 3 |
| 4 | 10-posting cap had no overflow rule | Accepted | Overflow written as seen, "not judged (budget)" |
| 5 | Recompute path broke the Claude budget | Accepted | Re-apply makes no Claude call |
| 6 | `claude -p` subprocess not covered by path policy | Partly rejected, with evidence. Subprocess half: the code passes `--tools ""` (`claude_judge.py` line 22, `shortlist.py` line 39); a probe asked to create a file created none; Claude Code's startup record listed `tools: []` and `mcp_servers: []` (`evidence/subprocess-tools-2026-12-06.txt`). Claude's own replies were inconsistent: at ~14:25 it said its only tools were Claude Docs tools; at 15:34 it printed text shaped like Write and Bash tool calls, yet no file was created. The startup record contradicts both, so I treat the replies as unverified narration. Working-tree half: accepted | Added `--strict-mcp-config` with an empty MCP config as a second lock; step 0 refuses on uncommitted `config/` changes |
| 7 | Corrupt `seen.json` had no stop path | Accepted | Unparseable = stop, never version 0 |
| 8 | Version check is only an integer | Accepted | Check version + SHA-256; atomic replace |
| 9 | Only-passed-facts empties memory in seeded mode | Accepted | Step 3 facts always written; only Claude claims need a pass |
| 10 | Failures come back and get re-judged identically | Accepted, partly implemented | Failure recorded; same posting + same prompt not re-judged. Not handled: content changes (sign-off "Not checked") |
| 11 | Recompute is a new nondeterministic call | Accepted | Same entries re-applied |
| 12 | Reappeared postings undefined; content changes invisible | Accepted, partly implemented | "Reappeared" list added. Content changes on the same id not tracked (sign-off "Not checked") |
| 13 | "Looks like an instruction" had no criterion | Accepted | Pattern list in config; flag is a tripwire only |
| 14 | `CORPUS.sha256` might be circular | Rejected. `CORPUS.sha256` was committed in JS3 (`8add55a`, 2026-11-25), before the JS4 folder existed (`d167577`, 2026-12-05); the seeded run checks against it and never writes it. It proves the file is unchanged since Nov 25, not what Greenhouse returned on Nov 10 | None |
| 15 | B's quotes never verified | Accepted | Substring check on B's `quoted_evidence` |
| 16 | Step 7 network failure undefined | Accepted | Not-checked; counts against request budget |
| 17 | Claude failure partway undefined | Accepted | Keep produced verdicts, label partial, still write step 3 facts |
| 18 | Old notes could leak into the summary | Accepted | `run_id` on notes; summary reads this run only |

Counterexample that changed the plan: #9. In v1, only facts whose check passed were written to memory. In seeded mode the "still live" check is correctly not-checked, so the November 10 replay would have written no postings, and the next run would have reported the entire board as new. v2 separates facts computed from raw data (always written, with their source) from Claude's claims (written only if their check passes).

## 7. Change log (later findings that reopen a decision)
- 2026-12-06, before any run: corrected the #6 verdict wording. The saved probe (15:34) showed fake tool-call text, not the 'Claude Docs' claim, which came from an earlier unsaved probe (~14:25, now added to the evidence file). No decision changed.
- 2026-12-06, during build, before any run: notes moved from `out/notes/notes.json` to `out/state/notes.json`. `agent/policy.py` allows replacing an existing file only under `out/state/` (Claude Code's stage-1 test shows the `would_overwrite` refusal). I moved the file rather than widen the policy.
- 2026-12-06, during build, before any run: the seeded check reads `CORPUS.sha256` directly (read-only, that one file), as JS3's `js3/corpus.py` does, because the policy's read areas are `data/`, `config/` and `out/`. Nothing writes it.
- 2026-12-06, during build, before any run: demo outputs are written to `out/evidence/` through the policy. I copy the ones I submit to `evidence/` by hand.
- 2026-12-06, during build, before any run: reopened GATE.md section 5 ("Never: run shell commands"). JS4 runs only fixed argument-list subprocesses: `git status --porcelain config/`, `git rev-parse HEAD`, and the locked-down `claude -p` (JS3 already ran `claude -p`). No shell; posting text reaches `claude -p` only through stdin, never as an argument.
- 2026-12-06, during build, before any run: the new config files (`config/js4_budgets.json`, `config/injection_patterns.json`) are committed before the first real run, because step 0 refuses on uncommitted `config/` changes.
- 2026-12-06, during build, before any run: JS4's Claude budgets (12 calls, 10 postings) live in `config/js4_budgets.json`, not `config/budgets.json`. `budgets.json` keeps JS2's `max_claude_calls: 0` because a test ties it to GATE.md section 2, and JS4 still reads its request limits from it. Section 5's rule holds for both files: only I change them, by commit, and step 0 refuses uncommitted `config/` changes.
- 2026-12-06, during build, before any run: C4 and C7 compare quotes against the content unescaped once (it still contains entities such as `&amp;`). A quote that matches only after a second unescape still fails, and the evidence notes it as a likely formatting difference.
