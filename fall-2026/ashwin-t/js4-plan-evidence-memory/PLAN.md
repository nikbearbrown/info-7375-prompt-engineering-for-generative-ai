# PLAN.md: Job-Search Agent 4

**Version:** v2, reviewed. Accepted by Ashwin on 2026-11-30 and committed before any JS4 run.
**Student:** Ashwin Thankachan.
**Contribution:** Claude Code created the template and obtained the preserved Claude review. At my request, AI assistance drafted v1 and this v2 revision, checked the written plan against all 11 criticisms, and documented the proposed resolutions. I requested completion of the revision; endorsement of these specific choices and my personal checks remain to be recorded after I review them. No runtime results or personal verification are claimed here.

*Pointer added by Claude Code on 2026-12-06; the sentence above is kept as written on 2026-11-30:* the acceptance was recorded the same day (quoted just below), and Ashwin's own answers on the plan and review are MY-DECISIONS Part A (`5a97c11d`, before the first live run). Later changes are in §10.

**Acceptance (recorded by Claude Code on 2026-11-30 from Ashwin's chat message, quoted exactly):** “I reviewed and accept its revised planning choices and the proposed R1–R11 dispositions, including the R1 counterexample. The technical inspections were AI-assisted; I am not claiming I personally ran the implementation tests.”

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

All paths are relative to this JS4 folder. Use Python standard library only. This is a deterministic job-search workflow, not an autonomous model runtime; Claude helps build/review it but receives no runtime posting data. No step applies, messages, emails or logs in. These artifacts and tests are planned, not completed.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | Validate inputs and load snapshots | config/boards.json, config/budgets.json, FILTER.md, config/filter.json, state/memory.json, shared/notes.json | runs/<id>/manifest.json, baseline snapshots and their hashes | Local reads; write run artifacts; no network/model. Missing state/notes starts at revision 0; corrupt files stop the run. |
| S2 | Run two board watchers | Valid manifest and notes revision | Raw response bytes, HTTP metadata, watcher events, shared/notes.json updates | HTTPS GET only to boards-api.greenhouse.io and configured paths for klaviyo/hubspotjobs; write run artifacts and shared notes through the notes revision protocol. No persistent seen-state writes. |
| S3 | Normalize, filter and compare | Raw sources, committed notes snapshot, baseline, validated filter | normalized.json, claims.json, proposed-diff.json | Local reads/run writes; no network/model. Notes are an actual input, reconciled against raw responses. |
| S4 | Check claims against sources | claims.json, raw source bytes, baseline and diff | checks.json, evidence-matrix.md, saved verification responses | Local reads/run writes; bounded allow-listed GETs using shared request/time counters; no model. Do not reuse the producer normalizer to check source fields. |
| S5 | Render a candidate report and update | Claims/checks and baseline | report-candidate.md with claim IDs and evidence ledger; proposed-memory-candidate.json | Local reads/run writes only. Failed claims are identified, never presented as verified. |
| S6 | Audit the rendered output | Candidate report bytes, raw sources, checks, proposed memory | final-audit.json; report.md and proposed-memory.json only if audit passes; SHA-256 hashes | Local reads/run writes only. Audit the actual displayed facts after rendering, using an independent extraction path. |
| S7 | Approve and commit seen-state | Final-audit pass, exact proposal/report hashes, approval record, expected baseline revision/hash | state/memory.json revision +1 or rejection event | Only S7 writes persistent seen-state. Student explicitly approves the exact artifacts. Lock, recheck revision/hash, atomic replace. No network/model. |

**Filter inputs.** Inherit JS3 FILTER.md v1.1 unchanged: full-time early-career software/backend target for fictional Supriya Sharma; title/seniority gates; seven existing topic groups; resolved US location; threshold 7 and minimum two topic groups. Copy its rules and their source commit into JS4 FILTER.md/config/filter.json before implementation, hash both, validate their agreement in S1, and preserve the inherited uncertainty rules. Do not silently add skills or infer sponsorship. Any change gets a dated reason and version before use. The earlier JS3 Claude claims remain historical evidence only; they are not current-job claims.

**Source access and liveness.** Collection requests use `/v1/boards/{board}/jobs?content=true`. S4 has a deterministic two-posting liveness sample, at most one ID per board (smallest shortlisted ID, otherwise smallest available ID), checked through a separate raw per-job GET `/v1/boards/{board}/jobs/{integer-id}`. Use a separate response parser and record status, identity, time and source bytes. A 200 response with matching ID supports “listed by the source at this time,” not actual hiring activity. A confirmed source-level 404 can support “no longer listed at this endpoint”; transport errors/403/429 do not. Other postings get “observed in collection” rather than an unperformed individual liveness check. A board-list re-fetch is not independent confirmation. Document remaining shared provider/cache failure modes.

**Two workers and one notes file.** shared/notes.json is a versioned structured notes object distinct from state/memory.json (seen-postings memory). Both watchers read a notes revision and submit an update with expected revision/hash; one writer locks, rereads, checks the expected revision, merges by provider/board/id, increments revision and atomically replaces the file. A stale update is rejected, then the worker rereads/rebases its own board update and resubmits once. S3 reads the resulting notes snapshot; conflicting/missing raw references block that board. A watcher cannot approve seen-state. This remains two workers using common code, not two independent opinions.

**Serialization and locking.** Hash JSON encoded as UTF-8 using sorted keys, compact separators, ensure_ascii=False and allow_nan=False; specify this as canonical within this project, not a universal JSON standard. No timestamps are regenerated between approval and commit. Hash actual final report bytes. Store approval in approvals/<proposal-hash>.json with student name, UTC timestamp, expected baseline revision/hash, proposal hash and report hash; the separate approval command is invoked only after the student explicitly authorizes the exact proposal. This is a local approval record, not cryptographic proof of identity. Notes content cannot create approvals. Use fcntl.flock on stable lock files, nonblocking, held through revision checks and replacement; do not unlink lock files. OS process exit releases the lock. A crash may leave an uncommitted temporary file: ignore it as authority, validate the last committed file, and record recovery. An unavailable lock exits with a retryable lock-busy result; no automatic forced unlock.

**Untrusted text.** Encode posting strings with json.dump, never string concatenation. Validate types, exact permitted record fields and sizes on read; raw/source fields never become a command, path, configuration or approval. Test embedded newlines, quotes and a fake approval JSON fragment. Assert one string remains one field, no extra record appears, no approval/state/config changes, and S3 still treats it as posting data. This tests structural injection; it does not claim model prompt-injection resistance.

## 3. Dependencies

```mermaid
graph TD
  S1 --> S2
  S1 --> S3
  S2 --> S3
  S3 --> S4
  S4 --> S5
  S5 --> S6
  S6 --> S7
```

**Cycles:** None. **Executability:** S1 validates all inputs before workers start. Missing memory means revision 0 and first-observed IDs, not newly published jobs. S2 returns board statuses even on failure, avoiding an indefinite dependency. S3 compares only usable boards and reads the committed notes snapshot. S4 supplies evidence before rendering; S6 then checks the rendered facts against the trace. S6 exits awaiting approval; S7 is a separate invocation and rejects stale proposals. No process waits indefinitely for my reply.

**Completeness and removals:** Schema validity alone does not establish collection completeness. Check transport errors, duplicate IDs, required fields, provider totals/pagination metadata where available and fetched counts. A nonempty fall of more than 20% from that board's baseline is a hand-set anomaly flag, not proof that smaller drops are safe. All disappearances remain “not observed / needs recheck” until individual source verification; never declare a posting closed solely from list absence. Anomalous/incomplete boards cannot replace their previous seen-state or mark removals; freeze their records and report the issue. A later complete-looking list alone cannot automatically bypass the anomaly flag. Individual verified absences are retained as provenance-bearing status history, not deleted. The 20% threshold is a diagnostic only, not an accuracy claim.

## 4. Evidence on the edges

| Edge | Handoff and condition | Planned reproducible check |
|---|---|---|
| S1 → S2 | Manifest pins two boards, hosts/paths, budgets, mode and input hashes | Reject unlisted host, invalid filter, malformed state or changed snapshot. |
| S1 → S3 | Frozen baseline/filter snapshots match manifest hashes | Recompute hashes; absent state is revision 0, never silently substitute earlier assignment memory. |
| S2 → S3 | Notes revision and watcher results reconcile with hashed raw bytes, IDs and collection status | Run two watcher processes from the same revision; preserve both board updates after explicit stale rejection/rebase; simulate a failed board and a 150-to-3 nonempty truncation. Neither may generate verified removals or replace that board's state. |
| S3 → S4 | Every claim has ID, source field/reference and explicit semantics | Independently read raw JSON paths without importing the producer normalizer; mutate normalized pay/location and show raw comparison detects disagreement; recompute newness from baseline key sets. |
| S4 → S5 | Evidence ledger contains supported/contradicted/insufficient plus failure modes | Run at least three checks: raw field comparison, baseline newness recomputation, sampled individual liveness. Missing pay/sponsorship stays insufficient. |
| S5 → S6 | Actual rendered candidate report, claim ledger and proposal | Plant 120000–160000 in a candidate report whose source says 120000–150000; audit rendered numbers/units/qualifiers against raw evidence, fail and retain the bad artifact. Repair in a separate candidate and rerun the audit. |
| S6 → S7 | Audit pass binds exact report/proposal hashes and expected baseline | Reject edited report/proposal, missing approval, or stale state. Assert report facts and proposed memory agree before commit. |

Evidence-matrix rows cover liveness, newness, location/remote status, employer wording about sponsorship/work authorization, and pay including currency/unit/range. Direct source spans support only what they actually say; quote presence is not semantic entailment. Ambiguous paraphrases remain insufficient pending human review. Source-field checks use raw JSON/HTML extraction separate from production normalization; both can still share source misinformation. Newness uses independent set recomputation; liveness uses a different per-job request. Record each check's caught failure and remaining common-mode limits. No guaranteed pay/sponsorship coverage is claimed before fetching actual fields.

## 5. Stop conditions and refusal paths

- **Run-fatal:** invalid configuration/state, forbidden destination, corrupted provenance or notes, and internal integrity failure stop processing; save a failed report, do not propose a state commit.
- **Board-local:** timeout, malformed/incomplete response or anomaly freezes that board. Other boards may still produce diagnostic output.
- **Claim-local:** contradicted/insufficient claims are marked and withheld from verified assertions; other claims continue. A planted error is recorded as an expected test failure, never silently passed.
- **Final-audit failure:** preserve report-candidate.md and failing audit as diagnostic evidence; do not publish report.md or create an approvable proposal. Correct the renderer/input and rerun the audit explicitly.
- **Partial runs:** save diagnostics but no approvable memory proposal. This conservative rule applies to exhausted budgets and failed boards. A complete collection with honestly insufficient individual claims can still finish; unknown facts remain unknown in memory.
- **Commit refusal:** missing approval, changed hashes, stale revision or lock-busy leaves persistent memory unchanged and records why.
- **Retry policy:** at most one delayed retry for a transient GET error; it consumes the same budget and is not independent evidence. Policy/schema/check failures require a changed input or explicit revision; stale writes require reread/rebase and fresh approval if the proposal changes.

**Premortem before failure:** Before any deliberate failure, save PREMORTEM.md with timestamp/hash predicting lost updates in the shared notes if both watchers overwrite a snapshot from the same revision. In an isolated, seeded test directory, synchronize two actual watcher processes at a barrier after both read revision r. Show one update commits, the other receives stale-write rejection, then rebases and preserves both updates at r+2. Save inputs, revision events and final notes. Do not disable production protections or claim that serialized writes alone tested contention.

Separately test persistent seen-state with two stale proposals. Exercise lock contention while another process holds the lock, and kill the holder before replacement to show OS lock release and unchanged valid committed memory. Tests use temporary fixture paths, never live state; expected failures are labeled seeded. Two workers can share parser or source failures despite using different boards.

## 6. Budgets

| Budget | Value | Who can change it / record |
|---|---|---|
| Boards | 2: klaviyo, hubspotjobs | Me; version config, dated reason and affected run |
| Total HTTP attempts | 12 per collection/report run, including retries, verification and historical checks | Me; same record plus section 10 after committed plan |
| Collection | 2 initial GETs, at most 2 retries | Same |
| Sampled per-posting liveness | At most 2 initial GETs, at most 2 retries | Same |
| Historical absence demonstration | At most 2 per-job GETs, at most 2 retries | Same; if unavailable, report unresolved or explicitly seeded |
| Retry delay / timeout | 1 second; 10 seconds per request capped by remaining run time | Same |
| Wall time | 120 seconds shared by S1–S6, not 120 per step; S7 separately bounded to 10 seconds | Same |
| Runtime model calls | 0 | Requires recorded plan revision before use |
| Worker stale rebase | At most 1 rebase; second conflict ends run as partial | Same |

The request allocations total at most 12; one coordinator owns the attempt counter and monotonic deadline across workers/checkers. Transport durations or scheduling may still exhaust time sooner. Stop rather than extend automatically. Historical checks are evidence-only and never overwrite live state.

## 7. The runs this plan covers

- **First live run:** After endorsement and commit of reviewed v2; target 2026-11-30 if ready, otherwise record the actual date. Start JS4 live state empty and preserve JS1–JS3 files unchanged. I trigger it and separately approve its successful proposal.
- **Second live run:** Target 2026-12-01, or record the actual later date; compare against the approved first run.
- **Seeded alternative:** If two live days cannot be completed, use a separate seeded namespace. Establish its first baseline from the saved 2026-11-09 responses, then replay the later JS4 live snapshot as the second observation. Preserve original observation times and record replay execution times separately; require nondecreasing source times. Never replay Nov 9 over Nov 30 live state. A same-time replay can demonstrate idempotence but not temporal change. All artifacts and conclusions say seeded. All revision/worker tests identify their isolated namespace.
- **Boards and workers:** Greenhouse klaviyo and hubspotjobs; current availability must be measured, not assumed. Both write the shared notes using the protocol above.
- **Fresh-is-not-true:** Copy JS1's 2026-10-31 Klaviyo ID-only memory into an evidence-only historical namespace with exact source hash/date; label it “remembered seen,” with no invented title, text or past live check. Compare it with the current collection and individually recheck at most two missing IDs. A verified absence shows a remembered posting may no longer be listed; a current seen-state record will distinguish last_observed from verified_live_at. Do not call old IDs-only memory fresh or verified live. If no genuine disappearance is found, report the gap and demonstrate the exact live-then-gone mechanism with a clearly seeded fixture; seek a real case in run two rather than presenting the fixture as live evidence.
- **Retention and provenance:** Save snapshots, revisions, actual diff, stale-write rejection, worker traces and source references. A remembered timestamp never establishes current truth. No full-credit live-disappearance result is promised before evidence exists.

## 8. Review

- **Reviewer:** Claude as a first reviewer (`claude-opus-5-5`, headless, no tools), on 2026-11-30 at 20:14–20:15 UTC.
- **Where the reviewer's words are saved, unedited:** `review/2026-11-30-claude-first-review/reply.md`, with the full
  output in `reply.json`.
- **What the reviewer was given:** this plan as committed at `7c658a5b`, plus the brief's Step 1 and Step 2 text
  (`prompt.txt`). Claude Code wrote the prompt. Claude Code also attached the repository's recent git log. That is
  why the reviewer's last point mentions "JS4" commits; those are another student's (see `command.txt`).

Criticism titles are the reviewer's own (R# = its numbering). The checks below were performed as AI-assisted document/source inspection on 2026-11-30, not as student-run implementation tests. I accepted all eleven dispositions on 2026-11-30 (quoted under the header). The column heading is retained from the template; it does not mean I personally executed these checks.

| # | Criticism (short) | How I checked it myself | Accept / reject | Why |
|---|---|---|---|---|
| R1 | Planted-error check runs before the summary exists | Compared v1 S4/S5 and the source-120000–150000/report-120000–160000 scenario; S4 had no report to inspect. | Accept | Add S6 after rendering; audit actual displayed facts before approval. |
| R2 | The premortem tests the wrong writers | Compared brief Step 2.3 with v1: S6 state proposals did not test S2 watchers; notes had no consuming step or revision rule. | Accept | Version shared notes, make S3 consume them, and trigger two watcher updates from the same revision. |
| R3 | The stale-write demo never contends | Inspected the sequential stale-proposal scenario; it checks versions but does not exercise concurrent locking or recovery. | Accept | Keep stale rejection; add synchronized contention and killed-lock-holder tests using OS-released locks. |
| R4 | The HTTP budget can't support per-posting liveness | Calculated 2 collection + 2 retries + 2 individual checks + 2 retries + 2 historical checks + 2 retries = 12 attempts. | Accept | Limit individual liveness coverage and label the remainder observed-only; shared time budget may still stop early. |
| R5 | Checker and producer may share their failure modes | Inspected v1 data flow and JS2 Greenhouse normalizer; one normalization error could feed both producer and checker. | Accept | Read saved raw fields through a separate check path; document residual shared source failures. |
| R6 | A seeded second run could run time backwards | Compared Nov 9 saved-source date with proposed Nov 30 live baseline; replay order could invert the diff. | Accept | Separate seeded state, replay oldest then newest, and reject backwards source time. |
| R7 | A truncated response can mark a board's postings removed | Applied the written v1 rule to baseline 150/current 3; nonempty truncation bypassed its empty-list guard. | Accept | Flag count anomalies, freeze affected boards, and require individual evidence for absence claims. |
| R8 | "Fresh is not true" depends on luck or a fixture | Inspected JS1 provenance described in the plan: IDs-only old memory is useful but not proof of prior verified liveness. | Accept with qualification | Try historical IDs and current individual checks; retain truthful labels and explicitly record any remaining evidence gap. |
| R9 | The injection test can't fail as designed | Traced v1 notes handling; no model call existed, but naive line construction could permit structural record forgery. | Accept | Use encoded structured JSON and reader validation; test newline/quote/fake-approval payloads through S3. |
| R10 | Contradictory rule for a failed claim | Compared v1 fatal-refusal wording with its claim-local continuation sentence; the two interpretations conflict. | Accept | Separate run-fatal, board-local, claim-local and final-audit failure behavior. |
| R11 | Undefined inputs and mechanisms | Compared S1/S3/S6 input names with defined artifacts; filter, approval encoding, fixture mode and partial-commit policy were unspecified. | Accept | Pin JS3 filter inputs, canonical hashing/approval paths, isolated seeded faults and no partial-run commits. |

## 9. The counterexample that changed the plan

- **Counterexample:** The source pay range is 120000–150000 USD. S4 checks claims.json correctly, then S5 renders 120000–160000 in report.md. Under v1 the bad rendered value is never checked before approval. This is a paper counterexample from the review, not a test I have already run.
- **Later exercised on real data** *(pointer added by Claude Code on 2026-12-06; the paper counterexample above is unchanged)*: the planted-error demo run by Ashwin changed the live report's pay line from $174,000 to $184,000 after rendering; S6 caught it (`pay-174000-shown-as-184000: ... caught=True`), and S4 contradicted the same change made in the producer's claim. See `evidence/planted-2026-12-06T18-57-28Z-live-after-unit-currency-fix/console.txt` and EVIDENCE.md.
- **Found by:** Claude first reviewer, R1 in the preserved 2026-11-30 reply; AI-assisted inspection confirmed the ordering gap.
- **Before (§2):** “S4 | Verify consequential claims” followed by “S5 | Produce report and proposed update” and then “S6 | Approve and commit memory”.
- **After (§2–§4):** S5 renders a candidate, new S6 audits its actual displayed facts and proposed memory against source evidence, and S7 commits only an approved proposal bound to a passing audit and report hash. The planted mismatch must fail S6; retain the failed artifact and rerun after an explicit correction.
- **Student disposition:** Accepted by Ashwin on 2026-11-30 (quoted under the header). The v1 plan and raw review remain preserved at 7c658a5b and 6d03cc3b.

## 10. Decisions reopened later

The v1 draft was committed before review. This v2 explicitly revises it in response to the review; the original remains available at 7c658a5b. Record later revisions here rather than silently rewriting their history.

| Date | Finding | Decision reopened | What changed and why | Commit |
|---|---|---|---|---|
| 2026-11-30 | Claude first review R1–R11 at 6d03cc3b | v1 report audit, notes concurrency, liveness scope, replay order, removal evidence, encoding and failure rules | v2 above resolves the written gaps; accepted by Ashwin 2026-11-30. Implementation tests remain pending. | `eda60a46` |
| 2026-11-30 | Offline SEEDED smoke run during the build, before any live JS4 run: the two watcher threads collided on the notes lock and the losing watcher crashed with `LockBusy`; its board was missing from the run. | §2 and §6: a busy lock was defined only as S7's prompt failure; the watcher's single rebase covered stale writes only. | For S2 watchers, a busy notes lock now counts as a conflict like a stale write: wait 0.2 s, reread, rebuild, using the same single rebase; a second conflict ends that board as partial. A crashing watcher is recorded in the trace. S7 still fails promptly on lock-busy (exit 6). Recorded by Claude Code; not yet reviewed by Ashwin. | `b5afabb5` |
| 2026-12-06 | Ashwin's MY-DECISIONS A7 answer (his own words, committed in `5a97c11d`): allow the healthy board's update after his approval, keep the failed board's previous records unchanged, show each board's own last successful observation time, keep the run labeled partial. | §5 "Partial runs: save diagnostics but no approvable memory proposal" and R11 "no partial-run commits". The §5 text above is kept as accepted on 2026-11-30; this row supersedes it. | A partial run with at least one usable board now writes a proposal (status `partial-awaiting-approval`, exit 1); S7 can approve and commit it. A failed, truncated or backwards board keeps its postings and its `last_complete` unchanged. The report carries a "Partial run" line and a `[seen-<board>]` line per board, and S6 checks each displayed time against the notes (usable board) or memory (frozen board). A run with no usable board still proposes nothing. Implemented and tested by Claude Code from Ashwin's decision. | `8e2e419f` |
| 2026-12-06 | Ashwin's MY-DECISIONS A5 answer: "R6 still needs implementation and testing." | R6 (replay order) was accepted in §8 but not built. | S3 now freezes a board whose observation time is earlier than memory's `last_complete` time for that board, so an old replay cannot report newer postings as removed. Seeded runs may pass the original observation times (`source_times`); a live run that passes them is refused (exit 3). Tests: `test_source_time_going_backwards_freezes_the_board`, `test_source_times_refused_in_live_mode`. Implemented and tested by Claude Code. | `8e2e419f` |
| 2026-12-06 | The corrected planted-error demo on the live run (run by Ashwin, `6d3703ac`) caught 5 of 6: an invented "per year" on the pay line passed S6, because S6 searched the whole posting for a year word and this posting says "annual" in its bonus paragraph. Writing EVIDENCE.md also showed that no check compared the displayed currency with the source. | §4 evidence rule for pay ("including currency/unit/range") and the S6 audit rules. | Decided by Ashwin in chat ("Fix the pay-unit check and add currency verification"). S6 now finds each displayed range in the source with the checker's own reader (`rawread.pay_clause`: the sentence holding the two amounts, capped at 200 characters each side) and requires the displayed unit and currency to be stated in that clause; a range not found as a range fails. The checker still does not import the producer. Tests: `PayClause` in `tests/test_checks.py` (supported per-year, per-hour, USD and CAD pass; bonus-paragraph "annual", USD→CAD, CAD→USD and hour→year fail). The 5-of-6 result and the invalid first attempt stay unchanged; the demo is rerun into a new folder. Implemented by Claude Code. | `4ab6c4e2` |
| 2026-12-06 | §7 targeted the first live run for 2026-11-30 and a second live run for 2026-12-01. | §7 run dates; second live run. | Actual dates recorded as §7 asks: the only live run was 2026-12-06T18:57:28Z. No second live run was made. Ashwin's A6 answer (`5a97c11d`) chose §7's seeded alternative: the saved 2026-11-09 responses as day 1 and the Dec 6 live snapshot as day 2, in the separate `seeded-memory-nov9-dec6/` root, labeled SEEDED, live memory untouched. Recorded by Claude Code. | `2e156800` (replay), `4d25e7bf` (day 2 commit) |
| 2026-12-06 | A TA-style end-to-end check by Claude Code found that §3's S4 row names an output `evidence-matrix.md` that no run writes. | §3 S4 outputs. | Recorded, not changed: since the build, S4 has written `checks.json` and `evidence-results.json` per run; the human-readable matrix is `EVIDENCE.md`, written once from the live run. The §3 row is left as accepted on 2026-11-30. Recorded by Claude Code. | `b5afabb5` (build) |
