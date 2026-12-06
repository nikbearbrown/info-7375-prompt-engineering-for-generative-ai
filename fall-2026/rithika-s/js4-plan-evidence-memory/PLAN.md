# PLAN.md: Job-Search Agent 4 (written before the first JS4 run)

Persona: Priya Nair (fictional). Started from: my JS3 agent (commit 5dbeea1).
Board: Scale AI on Greenhouse (`boards-api.greenhouse.io`, the only allow-listed host).

## 1. Steps
A run is one pass over one board. The two-day comparison (step 10) runs across two completed runs, not inside one.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| 0 | Load config | `config/budgets.json`, `config/boards.json`, `config/filter-v1.1.json` | in-memory config + config SHA-256s in trace | read `config/` only |
| 1 | Read memory | `out/state/seen.json` | state snapshot + its `version` number v | read `out/state/` |
| 2 | Get postings | live: Greenhouse API; seeded: a saved raw file | `out/raw/<run>_scaleai.json` + SHA-256 in trace | network to allow-listed host only (live); none (seeded); write `out/raw/` |
| 3 | Compare with memory | raw postings, state snapshot v | lists: new, still listed, gone (in memory, missing now) | none (pure computation) |
| 4 | Worker A: rule score | new postings, filter v1.1 | notes entries `{worker: A, posting_id, score, reasons}` | write `out/notes/notes.json` (versioned) |
| 5 | Worker B: Claude judgment | the same new postings (not A's output) | notes entries `{worker: B, posting_id, verdict, quoted_evidence}` | Claude via `claude -p`; write `out/notes/notes.json` (versioned) |
| 6 | Summary (claim generator) | step 3 lists, notes, raw postings | `out/runs/<run>/summary.json`: claims, each tied to a posting id | Claude via `claude -p`; write `out/runs/<run>/` |
| 7 | Evidence checks | summary, raw file, trace, state snapshot | `out/runs/<run>/evidence.json`: pass / fail / not-checked per claim | read `out/`; network for the live re-check only |
| 8 | Write memory | state snapshot v, step 3 lists, step 7 results | `seen.json` at version v+1, each fact with its source | write `out/state/` only if the file is still at version v |
| 9 | Report | everything above | `out/runs/<run>/report.md` | write `out/runs/<run>/` |
| 10 | Two-day diff | two state versions | `out/diff/<runA>_vs_<runB>.md` | read `out/state/` history; write `out/diff/` |

Posting text is data everywhere. It goes into notes and prompts as a quoted field, never as an instruction.

## 2. Dependencies
0 -> 1 -> 2 -> 3
3 -> 4, 3 -> 5 (A and B both take step 3's output; B never reads A's output, so they stay separate)
4 -> 6, 5 -> 6, 3 -> 6
6 -> 7, 2 -> 7, 1 -> 7
7 -> 8, 1 -> 8
8 -> 9
Step 10 depends on two completed runs (two runs of step 8).

The graph has no cycles. Is the order executable? Not automatically. Three things break it:
- **Seeded mode has no network**, so the step 7 "still live" check cannot run on the November 10 replay. It must report not-checked, never pass.
- **Step 10 cannot run inside a single run**, because its second input only exists after the second run. It is a separate command, run afterwards.
- **Steps 5 and 6 need Claude Code to be logged in.** If `claude -p` fails, steps 5 and 6 are refused, steps 7–9 run on what exists, and the report says what was skipped.

## 3. Evidence on the edges
- 0 -> 1: every config file parses as JSON, and its SHA-256 is written in the trace.
- 1 -> 2: `seen.json` parses and has an integer `version`. A missing file is allowed only as version 0 (first run) and is recorded as such.
- 2 -> 3: the raw file exists, its SHA-256 is in the trace, and it parses with a `jobs` list. Live: HTTP 200 from the allow-listed host. Seeded: the SHA-256 matches `CORPUS.sha256`.
- 3 -> 4/5: new + still listed + gone = (memory ids ∪ raw ids), with no id in two lists. Recomputable from the two files.
- 4 -> 6 and 5 -> 6: each notes entry names a worker, a posting id present in the raw file, and the notes version it was written at.
- 6 -> 7: every claim in `summary.json` has a posting id and a claim type (live / new / location / sponsorship / pay / count).
- 7 -> 8: `evidence.json` has one result per claim. Only facts whose check passed are written to memory as facts.
- 8 -> 9: `seen.json` version = v+1, and every posting entry has a `source` (raw file SHA-256 + run id).
- 8 -> 10: two state versions exist, and each names its run and whether that run was live or seeded.

## 4. Stop conditions and refusal paths
- **Fetch fails, non-200, or a host not on the allow-list:** stop before step 3. No memory write. The report gives the reason and status code.
- **Budget reached:** stop at that point. The report names the budget, and partial outputs are labeled partial.
- **Stale write (memory or notes moved past the version I read):** reject the write and log both versions. No identical retry. Re-read once and recompute from the new version. If it is stale again, stop and report.
- **A check fails:** the claim is marked FAILED in the report and kept out of memory. I do not re-run the summary with the same prompt to make it pass.
- **Posting text that looks like an instruction:** stored as data and flagged in the report. It is never followed.
- **Always refused:** applying, emailing, messaging, logging in, or writing outside `out/`.

## 5. Budgets
Inherited from GATE.md section 2: requests per board and the run limits in `config/budgets.json`.
New for JS4: at most 10 postings sent to Claude per run, at most 12 Claude calls per run, at most 50 notes writes per worker per run, 10 minutes of wall time.
Only I can change budgets, by committing an edit to `config/budgets.json`. The agent reads config and never writes it (path policy: writes only under `out/`). To verify: the JS3 policy test covers config writes.

## 6. Review
Reviewer: TODO-RITHIKA (e.g., "Claude, fresh chat session, <date>, as first reviewer")
Criticisms, and my verdict on each (accepted / rejected, and how I checked):
TODO-RITHIKA
Counterexample that changed the plan:
TODO-RITHIKA

## 7. Change log (later findings that reopen a decision)
- (empty until something changes; log what changed and why, and don't rewrite earlier sections to hide it)
