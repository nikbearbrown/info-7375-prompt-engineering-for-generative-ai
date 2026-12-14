<!-- Review of PLAN.md v0 (commit 9184382), saved verbatim. Reviewer: a fresh Claude Code subagent (general-purpose, Opus 5.5) launched from my Claude Code session, given only review/review-prompt.md (the review instructions + PLAN.md v0) and told not to read any other file or run anything. Reply finished at 2026-12-06T21:03:26.780Z (UTC). Why a subagent and not `claude -p`: my CLI login had expired (logs/js4-00-claude-cli-auth.md). My decision on each point is in PLAN.md section 9. -->

# Review of PLAN.md v0 (Job-Search Agent 4)

## 1. Weaknesses, most serious first

### W1. The run cannot be resumed: "new" exists only as the diff from a single S3 write, and the gate does not check that Claude is logged in
> "S0 checks `claude --version` before a run that includes S5 and S6."
> S4 input: "S3 diff (new keys)"

The plan itself says S5 and S6 need a **logged-in** CLI, but `claude --version` only shows that the binary is installed. It succeeds when you are logged out, when your quota is used up, or when the account cannot reach the model. S3 commits memory v2 before any Claude call. So if S5 fails, the day's "new" set lives only in `memory/diffs/v1-to-v2.json`. A rerun produces a v2→v3 diff with zero new keys, and S4, S5 and S6 then process nothing. The plan never says whether a rerun goes back to v1-to-v2 or always takes the latest diff.
**Fix:** the gate should make one real, budgeted `claude -p` call that returns a fixed JSON token. S4 and S5 should take an explicit diff ID (for example `v1-to-v2`), not "the latest diff". Add a rule that a rerun of the same day reuses that diff and does not write memory again.

### W2. The S3 invariant leaves out the `unknown` state, so it contradicts "continue with the other boards"
> "`live_before − gone + new == live_after` per board"
> S1 row: "continues with the other boards … Its postings are not marked gone; they become `unknown since <stamp>`"

If a board is incomplete, its live postings move to `unknown`. Then `live_before − 0 + 0 ≠ live_after = 0`, the S3→S4 check fails, and §4 says "the next step does not run". One board timing out therefore halts the whole day, which is the opposite of what §5 promises. If the implementer counts `unknown` as live to make the equation balance, the report will show postings as live that nobody observed. The invariant also has no terms for unknown→live or unknown→gone on later runs.
**Fix:** write the conservation law over all states: `live_before = live_after + gone + to_unknown − new − from_unknown`, with every transition counted separately.

### W3. "Gone" is overclaimed
> "Any posting that is in day 1 and not in day 2 really disappeared from the board's public listing in that time. It is not planted."

The edge test checks only "absent from today's raw file and board status ok". That matches several situations that are not a disappearance:
- the posting was reposted under a new ID (the same role appears once as gone and once as new);
- an Ashby or Greenhouse job ID or key format changed;
- the live response has a different shape from the one the JS3 parser expects (the parser is 12 days older than the response);
- the listing was partial or paginated but still returned 200 with a non-empty body.

The plan states the conclusion as fact before any check has run.
**Fix:** call it "absent from the day-2 listing". Use C1b where it can run to support "closed", flag gone/new pairs with the same title and location as possible reposts, and make S8 report gone as a listing fact, not as a fact about the job.

### W4. The S1→S2 and S2→S3 edge tests check the process against its own output
> "the sha256 of every raw file equals the `sha256` in its trace event, and the count of `ok` boards equals the report's `boards_counted`"
> "the parsed count equals the trace's `jobs` for that board"

The same run writes the raw file, the trace and the report. If the trace's `jobs` comes from the same parser, the S2 check is the parser agreeing with itself. For the **seeded** day this is the worst case: the replay writes a new trace, so the hash check cannot detect a raw file that changed since 2026-11-24. `CORPUS.sha256` is listed as the source of hashes but no edge test reads it.
**Fix:**
- Seeded run: compare every replayed raw sha256 against the committed `CORPUS.sha256` at `4484358`.
- Live run: compute `jobs` in S1 from the raw JSON array length using a separate, minimal code path, not the S2 parser.

### W5. The budget cannot cover the plan, and nothing checks this before spending
> "The S5 sample is every new posting that worker A kept, plus up to 10 new postings A rejected."
> "Claude calls (S5 + S6 together) | 40"

Nothing caps A's kept count. If A keeps more than 15 new postings and B says yes to most of them, S6 runs out of budget partway through. Which postings get claims then depends on iteration order. "Stops; lists what was not done" is not a refusal path. It is a truncation that nobody chose.
**Fix:** before S5, compute `|A kept| + min(10, |A rejected|) + |A kept|` (the worst case for S6) and compare it with 40. If it is over, refuse, or use a committed, ordered priority rule and say so in the report.

### W6. The notes schema does not match the edge test, and CAS protects writes but not reads
> §7: "Each note is `{key, worker, verdict, reason, quote, source}`"
> §4 S4→S5: "each note carries `filter_version: \"1.1\"`"
> §3: "Compare-and-swap on the notes version is what makes this order safe"

`filter_version` is not in the schema. Notes also carry no run ID, memory version or `observed_at`. So "the number of A's notes equals the number of new keys" cannot be scoped to a run, because `notes.json` accumulates across runs. The claim in §7 that "every remembered fact says which run" applies only to `seen.json`.

CAS rejects a write whose base is stale. It does not detect that **B chose its sample** from a stale read of A's notes. The §5 retry rule ("re-read the current version, recompute its diff") would rebase B's verdicts onto a newer version while keeping a sample that was drawn from the old one. "Replace that worker's own note" also lets a rerun silently overwrite an earlier verdict.
**Fix:**
- Add `run`, `memory_version` and `filter_version`/`prompt_version` to each note.
- B records the notes version it sampled from, and the S5→S6 edge checks that this equals A's final notes version for that run.
- Notes are append-only per run.

### W7. The S5→S6 quote check can be passed with no evidence or with irrelevant evidence
> "a non-empty quote is found verbatim in the posting (JS3 `evidence.norm`)"

- **Empty quote:** a `yes` with an empty quote passes, because only non-empty quotes are checked.
- **Normalization:** "verbatim" and "after normalization" contradict each other.
- **Relevance:** a quote that exists in the posting does not show that it supports the verdict. §7 already names the Databricks footer: it is present in every Databricks posting, so a footer quote always passes.

**Fix:**
- Require a non-empty quote for `yes`.
- Reject quotes that match a per-board boilerplate list, computed as text common to all of that board's postings.
- Name the normalization exactly in this plan.

### W8. The S7 checks are referenced but never defined
> "S7 | **Checks** (§4): lookups against the source, not re-readings"
> "S7's direct liveness lookup (C1b)"

§4 is the edge table and has no check catalog. C1, C1b and any checks for sponsorship or pay are never defined.
- **Absence claims:** a claim like "no sponsorship wording" has no quote to look up.
- **Pay claims:** these need a stated numeric comparison rule (for example, "$180K" against "180,000").
- **Liveness responses:** the S7 per-posting GET responses have no write location. S7 may write only `out/`, and nothing says the responses are saved, so a stranger cannot re-verify a liveness verdict.
- **Disagreement:** nothing says what happens when the listing shows a posting but the per-posting endpoint returns 404.
- **Overwriting:** "withdraws the claim from the summary" implies S7 rewrites S6's `out/summary.md`, which destroys the generator's original output.

**Fix:**
- Add a check table: ID, claim field, source looked up, comparison rule, and the verdict for absence claims.
- Save each liveness response with its hash.
- Write a separate `out/summary-checked.md`.

### W9. Stop semantics are inconsistent
> §4: "If a condition fails, the next step does not run (§5)."
> §5: "records `INVALID`; **no retry with the same prompt**" (the run continues)

§4 says a failure stops the next step. §5 treats S5 and S6 failures per item and keeps going. §5 has no row for failures of the S3 invariant, S4→S5, S6→S7 or S7→S8. A stranger cannot tell whether one INVALID verdict stops S6 or only drops that posting.
**Fix:** for each edge, say whether a failure is per item (drop and report) or per edge (halt), and add the missing rows.

### W10. The gate covers too little, and "only me" cannot be enforced
> "`git status --porcelain PLAN.md` prints nothing"
> "Who may change a budget: only me, by a dated edit to this table with a reason."

The gate requires only PLAN.md to be clean. `agent/policy.py`, `score-v2.md`, FILTER.md and the budget JSON can carry uncommitted edits and the run still proceeds. The trace does not record HEAD either. The budget test checks only that the table and the JSON are equal, so any editor, including the Claude Code session that drafted this plan, can change both and pass. "Dated, with a reason" is not tested. The row "Claude calls per posting … code" has no config value to compare.
**Fix:** require a clean tree for `agent/`, `config/` and the prompts; record HEAD and the dirty state in `trace.jsonl`; have a test parse a reason/date column.

### W11. "Tools off" and prompt-injection handling are asserted, not specified
> "run `claude -p` with tools off, from an empty temp folder outside the repo"
> "Posting text that looks like an instruction | stored as a quoted string field; never placed in an instruction position"

The exact CLI flags are not given. Nothing says user-level settings, MCP servers, hooks or memory are excluded. No test asserts the command line. Posting text **is** sent into the prompt, so "never placed in an instruction position" needs a delimiting rule. "Looks like an instruction" has no detection criterion, and the report column is "—".
**Fix:** commit the exact command and a test that asserts its flags. Add a labeled fixture posting containing a planted instruction, and check that the verdict is unaffected and that the policy log shows no action.

### W12. The scope of the seeded day and its `observed_at` are ambiguous
The plan does not say which steps the day-1 replay executes (only S0–S3?). It also does not say whether replay `observed_at` is 2026-11-24 22:04:32Z or the replay's wall-clock time. If it is the replay time, the "older than last_observed_at" guard cannot block a replay of 11-24 data after day 2 has run. The gate refuses a live run without memory, but it does not refuse a seeded replay when memory already exists.
**Fix:** set `observed_at` to the original collection time. The gate should refuse a seeded replay when `seen.json` exists.

### W13. Unsourced product claims
> "Ashby has no public per-posting endpoint"

The per-posting URL patterns in §6 also have no dated primary source. The plan builds a liveness gap on this claim.
**Fix:** cite the vendor documentation with a check date, or label the claim "not found as of <date>".

## 2. Counterexamples

**CE1 (logged-out CLI, the work is lost).**
1. `claude --version` prints a version, so S0 passes. The CLI is logged out.
2. S1–S3 write memory v2 with, say, 14 new keys. S4 writes 14 A notes.
3. Every S5 call returns an auth error. Each becomes `INVALID` with no retry, and each still counts against the 40-call budget.
4. S6's input (A kept ∧ B yes) is empty.
5. S7→S8 "every claim appears exactly once" passes vacuously (0 = 0). S8 reports nothing checked and nothing withdrawn.
6. The user logs in and reruns. S3 writes v3, and the v2→v3 diff has 0 new keys. S4→S5 "notes = new keys" passes as 0 = 0.

The 14 postings are never judged, and every edge check passed.

**CE2 (one board timeout halts the whole day).**
1. On day 2, the Lever board times out twice and becomes `incomplete`. Its 22 postings become `unknown`.
2. For that board, `22 − 0 + 0 = 22 ≠ live_after = 0`, so the S3→S4 check fails.
3. By §4, S4 does not run for any board, although §5 promises to continue.
4. An implementer who "fixes" this by counting `unknown` as live produces a report that lists 22 unobserved postings as live.

**CE3 (a gone check that passes while the claim is false).**
1. A Greenhouse company edits a requisition, which closes job `4012345` and reposts the same role as `4098765`.
2. On day 2 the board is `ok` and `4012345` is absent from the raw file, so the gone check passes. The plan reports that it "really disappeared".
3. `4098765` is counted as new and spends an A note, a B call and an S6 call.

The role never closed.

**CE4 (a B verdict passes S5→S6 with irrelevant evidence).**
1. B answers `yes` for a Databricks posting with `"quote": "agents and Unity Catalog"`.
2. That string is in the shared footer of every Databricks posting, so the verbatim check passes.
3. The posting reaches S6 as a shortlisted job on boilerplate alone.

A `yes` with `"quote": ""` also passes, because only non-empty quotes are checked.

**CE5 (budget truncation decided by iteration order).**
1. A keeps 26 new postings, so S5 makes 26 + 10 = 36 calls.
2. B says yes to 18, but only 4 calls remain for S6.
3. The 4 postings that get claims are whichever come first in dict or file order, and the report presents the shortlist as if it were the result of the plan.

## 3. Edge conditions a stranger could NOT test as written

| Edge | Condition | Why a stranger cannot test it |
|---|---|---|
| S0→S1 | "budgets equal this plan's §8 table" | The "per posting … code" row has no file value. The edit/reason/"only me" rule cannot be checked from files. |
| S1→S2 | "each with an outcome" | The outcome vocabulary is not defined. |
| S1→S2 | "HTTP 200 raw file" | A seeded replay has no HTTP status, and the plan does not say where the status is stored. |
| S1→S2 | the sha256 test | A stranger can run it, but it compares the run with itself. It says nothing about whether the corpus matches `CORPUS.sha256`. |
| S2→S3 | "the trace's `jobs`" | Its source is not stated. If the S2 parser computes it, the test compares the parser with itself. The posting key format is not defined. |
| S3→S4/S5/S7 | "every `new` key is in today's raw file" | The plan does not say whether this is a substring search (which an ID appearing inside another URL could satisfy) or a parsed lookup (which uses the parser under test). |
| S3→S4/S5/S7 | the per-board invariant | Undefined for `unknown`. |
| S4→S5 | "`filter_version: \"1.1\"`" | The field is not in the note schema. |
| S4→S5 | "number of A's notes" | Notes have no run field, so they cannot be scoped to one run. |
| S5→S6 | "parses as JSON" | The contract schema is not given. |
| S5→S6 | "JS3 `evidence.norm`" | Not defined in this plan, and it conflicts with "verbatim". |
| S6→S7 | "names its … field" | The field vocabulary is not listed. Nothing checks the claim's quote. |
| S7 | C1b and every other check | Never defined. Liveness responses are not saved anywhere a stranger can read. |
| S7→S8 | `unchecked (why)` | The reason vocabulary is not defined. "Exactly once" checks coverage, not correctness. |
| §5 | "Posting text that looks like an instruction" | No criterion and no reported output. |
| §5 | "never marked 'checked'" | The marker string or field is not specified. |
