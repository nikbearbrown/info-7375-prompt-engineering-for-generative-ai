# PLAN.md: Job-Search Agent 4

**Version:** v1 draft, 2026-11-30; awaiting my confirmation and review before implementation.
**Student:** Ashwin Thankachan.
**Contribution:** Claude Code created the template on 2026-11-29. AI assistance drafted the planning choices below at my request. My acceptance and personal verification are not yet recorded.

I will complete the review and commit the reviewed plan before any JS4 run. Later findings will be recorded in section 10 rather than rewriting the history of my decisions.

## Facts from earlier work, for reference only (not decisions)

Each fact was checked against the files on 2026-11-29.

- **JS2 boards** (`js2-loop-tools-diff/config/boards.json`): greenhouse/klaviyo, greenhouse/hubspotjobs,
  ashby/notion, ashby/supabase and lever/palantir, plus greenhouse/klaviyo-nonexistent-js2, which is marked
  `deliberate-failure`.
- **JS2 budgets** (start event in `runs/2026-11-09T20-21-52Z-live/trace.jsonl`): max_attempts 12, max_boards 6,
  max_retries_per_board 1, max_seconds 120, request_timeout 10 s, retry_delay 1 s.
- **JS2 live run 2026-11-09 20:21:52 UTC:** raw responses were saved for 5 boards, 805 postings. The run ended
  `incomplete`, so **no state was ever written**. No "seen" baseline exists from JS2.
- **JS1 Klaviyo state** (`js1-contract-and-watch/state/seen_ids.json`): 156 ids, last successful run
  2026-10-31 16:09:43 UTC. Ids only, with no posting text.
- **JS3 Claude claims** (`shortlist/claims-v1-2026-11-25T13-23-12Z/results.json`): 90 claims about 18 postings, made
  on 2026-11-25. None mentions sponsorship, visa or work authorization. Six mention salary.

## 1. What one run is for

I want one run to give me a source-backed report of relevant postings for the fictional persona Supriya Sharma, a comparison with the last successful collection, and a proposed memory update. The agent will never apply, email, message, or log in; deciding which posting deserves my time stays with me.

## 2. The steps

All paths below are relative to this JS4 folder. Implementation will use Python's standard library. These are planned artifacts, not files or results that already exist.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | Validate configuration and load memory | config/boards.json, config/budgets.json, state/memory.json if present | runs/<run-id>/manifest.json with mode, budgets and baseline version/hash | Local reads; write run manifest only; no network or Claude call. I trigger the run. |
| S2 | Collect with two board watchers | Valid manifest and board allow-list | raw source responses and structured watcher proposals in runs/<run-id>/; both watchers submit to notes.jsonl through one serialized writer | HTTPS GET only to boards-api.greenhouse.io for klaviyo and hubspotjobs; write run artifacts only; no state writes or Claude call. |
| S3 | Normalize, filter and compare | Source responses, collection status, loaded baseline, versioned filter rules | normalized.json, claims.json, proposed-diff.json | Read configuration, baseline and run files; write run files only; no network or Claude call. |
| S4 | Verify consequential claims | Claims, diff, saved sources and run provenance | checks.json and evidence-matrix.md | Read local artifacts; bounded HTTPS GET to the same allowed board endpoints for liveness rechecks; write run files only; no Claude call. |
| S5 | Produce report and proposed update | Checked claims, verification failures, baseline version/hash | report.md, proposed-memory.json and proposal hash | Local reads and run-file writes only; no network or Claude call. |
| S6 | Approve and commit memory | Proposal, recorded approval of its hash, current memory version/hash | state/memory.json with incremented revision; commit or rejection event | Only this step writes persistent memory. I approve the exact proposal; acquire a single-writer lock, recheck revision/hash, then atomically replace the state file. No network or Claude call. |

Every remembered fact will carry its source reference, observation time, run ID and live/seeded mode. Posting IDs will include provider and board. Schema version and state revision are separate fields. Raw posting text is data: it cannot change paths, permissions, budgets, commands or approval. Notes use structured records rather than executable instructions.

## 3. Dependencies

```mermaid
graph TD
  S1 --> S2
  S1 --> S3
  S2 --> S3
  S3 --> S4
  S4 --> S5
  S5 --> S6
```

- **Does the graph have a cycle?** No. Every dependency points forward.
- **Can this order actually run?** S1 must validate configuration before collection. On the first run, an absent state file becomes an explicit empty baseline at revision 0; malformed existing state is an error. First-observed postings are not claimed to be newly published. S2 returns a success/failure record for each board, so a failed board does not leave S3 waiting. Failed or incomplete boards keep their previous memory and cannot generate removal claims. An empty successful response must pass schema validation and a second complete collection before it can mark an entire previously populated board absent. Each subsequent step uses saved artifacts from its predecessors. S5 exits with an awaiting-approval status; S6 is a separate command, so unattended runs never wait indefinitely for me. If the baseline has changed before approval, S6 rejects the proposal and comparison must be recomputed.

## 4. Evidence on the edges

| Edge | What is handed over | Testable condition | How a stranger tests it |
|---|---|---|---|
| S1 → S2 | Validated manifest | Exactly two configured boards; allowed HTTPS hosts and paths; positive budgets; explicit live/seeded mode | Validate manifest against configuration; supply an unlisted host and confirm collection is refused. |
| S1 → S3 | Baseline revision/hash and snapshot | Snapshot matches recorded hash; missing baseline is revision 0; malformed state is rejected | Recompute the hash; test absent and malformed state separately. |
| S2 → S3 | Raw responses and per-board status | Every normalized input references a saved response; incomplete collections are marked; IDs are board-qualified | Reparse responses, check hashes/counts and inject one board failure; verify it produces no removals for that board. |
| S3 → S4 | Claims and proposed diff | Every claim references a posting and source; new means absent from this baseline, not newly published | Recompute set differences and compare each claim with its referenced source. |
| S4 → S5 | Check results | Each consequential claim is supported, contradicted or insufficient; failed checks cannot appear as verified claims | Plant a changed pay number in a summary while preserving the trace; confirm the mismatch is caught and excluded from verified output. |
| S5 → S6 | Proposed memory, baseline revision/hash and approval target hash | Approval matches the exact proposal; current baseline still matches; failed-board records are preserved | Change the proposal after approval and reject it; submit two proposals from one baseline and reject the second stale commit; compare failed-board state before/after. |

The evidence matrix will cover still-live, new, location/remote status, sponsorship/work authorization and pay. Missing sponsorship or pay text means insufficient evidence, not a negative answer. A deterministic source comparison can catch a summary mismatch but does not prove the employer's statement is true. Liveness needs a separate source observation, and a saved response cannot establish current liveness. At least three checks will be run and their actual outputs saved, including the planted mismatch.

## 5. Stop conditions and refusal paths

- **The agent stops when:** it has produced the checked report and proposal, a budget is exhausted, or a fatal validation error occurs. Memory commits only through S6 after approval.
- **The agent declines to continue when:** a host/path is not allowed, configuration or state is invalid, provenance is missing, a claim fails verification, approval does not match the proposal, the writer lock is unavailable, or the baseline is stale. A claim failure blocks that claim; it does not silently turn into a passing result.
- **What it reports:** run mode, timestamps, attempted/successful/failed boards, budget use, check outcomes, unresolved claims, and whether memory was unchanged or committed. Statuses distinguish complete, partial, failed, awaiting approval and stale-write rejected. Reports include reasons and source references.
- **After a failed check:** transient GET failures may receive one bounded retry after the delay; the retry is recorded as a transport retry, not a fresh verification. Schema, evidence, stale-version and policy failures are not retried identically. Correct the input or recompute against the new baseline, record the change, and request fresh approval if the proposal changes.

Before deliberately triggering the shared-memory failure, I will save a dated premortem predicting that two writers reading the same revision could lose one update. I will then create two proposals from the same revision and show that only the first commits. I will also test posting text that asks the agent to ignore its rules and confirm it remains inert data in the notes. These are planned demonstrations, not completed tests. The watchers are separate board collectors using the same code, not independent opinions or independent evidence of truth.

## 6. Budgets

These starting limits are inherited from JS2 and explicitly proposed for JS4. The implementation must count verification requests and retries within the same totals.

| Budget | Value | Who can change it | How a change is recorded |
|---|---|---|---|
| Configured boards | 2: klaviyo and hubspotjobs | Me | Versioned configuration and dated reason before the affected run |
| Total HTTP attempts | 12 per run, including verification and retries | Me | Old/new value, reason, date and affected run in manifest/configuration; section 10 after plan commit |
| Retries per request | At most 1 for transient collection/verification errors | Me | Same change record; never increase automatically |
| Overall execution | 120 seconds per invocation | Me | Same change record; approval happens in a separate invocation |
| Request timeout | 10 seconds, capped by remaining execution time | Me | Same change record |
| Retry delay | 1 second, only if execution budget remains | Me | Same change record |
| Runtime model calls | 0 | Me | A model-call proposal requires a recorded plan revision before use |

Exhausting a budget produces a partial or failed report with unverified claims identified. It never authorizes larger limits or unchecked memory updates. S6 will fail promptly if it cannot obtain the writer lock rather than wait indefinitely.

## 7. The runs this plan covers

- **Day 1:** A live run after this plan is reviewed and committed, targeting 2026-11-30 if ready. Actual date and time will be recorded. Start JS4 with an empty baseline; retain earlier assignment state unchanged.
- **Day 2:** A second live run on 2026-12-01 if feasible. If two live days are not feasible, use the assignment's permitted second run against saved earlier responses and label it seeded in the manifest, report, notes and memory provenance. Keep replay memory separate from live state. Never present replay differences as measured real-world changes.
- **Which boards:** Greenhouse klaviyo and hubspotjobs from my earlier configuration. S1/S2 will validate current endpoint availability; this plan does not claim they have been checked today. Both watchers use the same collection logic and one serialized notes writer.
- **Who triggers each run:** I trigger runs and separately approve state proposals. No schedule or autonomous external action is planned.
- **Memory demonstrations:** Save before/after revisions, the two-run diff and an actual stale-write rejection. Demonstrate fresh-is-not-true using a posting remembered as live followed by a source observation showing it absent; if a natural case is unavailable, use an explicitly seeded removal fixture and state its limits. Every remembered fact retains provenance.

## 8. Review

- **Reviewer:** Claude as a first reviewer (`claude-opus-5-5`, headless, no tools), on 2026-11-30 at 20:14–20:15 UTC.
- **Where the reviewer's words are saved, unedited:** `review/2026-11-30-claude-first-review/reply.md`, with the full
  output in `reply.json`.
- **What the reviewer was given:** this plan as committed at `7c658a5b`, plus the brief's Step 1 and Step 2 text
  (`prompt.txt`). Claude Code wrote the prompt. Claude Code also attached the repository's recent git log. That is
  why the reviewer's last point mentions "JS4" commits; those are another student's (see `command.txt`).

Criticism titles are the reviewer's own (R# = its numbering). The other three columns are mine.

| # | Criticism (short) | How I checked it myself | Accept / reject | Why |
|---|---|---|---|---|
| R1 | Planted-error check runs before the summary exists | TODO | TODO | TODO |
| R2 | The premortem tests the wrong writers | TODO | TODO | TODO |
| R3 | The stale-write demo never contends | TODO | TODO | TODO |
| R4 | The HTTP budget can't support per-posting liveness | TODO | TODO | TODO |
| R5 | Checker and producer may share their failure modes | TODO | TODO | TODO |
| R6 | A seeded second run could run time backwards | TODO | TODO | TODO |
| R7 | A truncated response can mark a board's postings removed | TODO | TODO | TODO |
| R8 | "Fresh is not true" depends on luck or a fixture | TODO | TODO | TODO |
| R9 | The injection test can't fail as designed | TODO | TODO | TODO |
| R10 | Contradictory rule for a failed claim | TODO | TODO | TODO |
| R11 | Undefined inputs and mechanisms | TODO | TODO | TODO |

## 9. The counterexample that changed the plan

- **The counterexample:** TODO. A concrete case where the plan as first written would do the wrong thing.
- **Found by:** TODO
- **What it changed:** TODO. Name the section, and give the wording before and after.

## 10. Decisions reopened later

Leave this section empty until the plan is committed. After that, add a row whenever a finding reopens a
decision. Don't rewrite the sections above.

| Date | Finding | Decision reopened | What changed and why | Commit |
|---|---|---|---|---|
