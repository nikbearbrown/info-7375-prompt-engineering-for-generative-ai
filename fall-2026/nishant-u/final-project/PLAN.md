# PLAN — Job-Search Agent 4 (nishant-u), version 2

Written by Nishant U on 2026-11-29, before any JS4 code or run. v1 drafted with Claude (claude.ai); v2 drafted with Claude Code from my verdicts on the first review; both reviewed and approved by me. Builds on my JS3 (9174c11). Status: **approved by Nishant U, 2026-11-29 (v2)**.

## Goal
One supervised run over three public boards that updates a versioned memory of seen postings, checks every claim it reports, and never applies, emails, messages or logs in.

## Memory record (#7)
memory/memory.json = {version (integer), postings: {key: record}}, key = "system:board:id". Each record has: source (the board URL it was listed on), first_seen, last_seen (the last run in which it was listed), last_checked (the last per-job check, or null), status ∈ {live, absent_from_list, gone, unconfirmed}, filter_verdict and filter_version (#15), and facts (verified claims, plus unverified ones with their reason).

## Steps (inputs → outputs; permissions)
- **P1 load memory:** memory/memory.json → a snapshot {version, postings}, saved as runs/<run_id>/snapshot.json. Permissions: read_file, write_run_file.
- **P2 fetch boards:** the board plan (Greenhouse faire, Greenhouse instacart, Ashby poshmark) → raw bodies plus meta (url, HTTP status, bytes, sha256, fetched_at). Starts only after the P1 → P3 evidence passes (#19). Permissions: fetch (GET, allow-listed hosts and paths), write_run_file.
- **P3 parse and diff:** raw bodies + snapshot → per board: listed IDs; new = listed − memory (any status); reappeared = listed ∩ memory[gone or absent_from_list] (#16); gone_from_list = memory[live] − listed. Saved as runs/<run_id>/diff.json with the sha256 of its inputs (#14). Permission: write_run_file.
- **P4 liveness check:** gone_from_list for Greenhouse boards only (at most 6, least recently checked first: last_checked null first, then oldest) → one per-job GET each (/v1/boards/<board>/jobs/<id>), with the HTTP status and its outcome saved as runs/<run_id>/checks.json. Candidates beyond 6 stay unconfirmed. Permissions: fetch, write_run_file.
- **P5 filter and claims:** new + reappeared postings + raw → FILTER.md v2 verdict for every one, and claims for each accepted posting: new, live, location/remote, sponsorship, pay. Each claim carries evidence of one type (#12): quote (a raw field and an exact substring of its normalised text), trace_ref (snapshot/diff entries, for new and live), or absent (the field searched and the search terms, for "not stated"). Saved as runs/<run_id>/claims.json (#14). Permission: write_run_file.
- **P6 verify:** claims + raw + snapshot + trace → each claim verified / contradicted / unverified under the decision rule for its type (below), with the rule id stored; and the authoritative run numbers, computed from the trace (#2). Saved as runs/<run_id>/verify.json (#14). Permission: write_run_file.
- **P7 propose memory revision:** verified facts + P1's snapshot version + P3's diff + P4's checks → a proposal {expected_version = the snapshot version from P1 (#1), changes, provenance}, saved as runs/<run_id>/proposal.json. P7 never reads the live memory.json. Changes: every listed ID → last_seen, with its filter verdict (#15); reappeared → live (#16); Greenhouse 404/410 → gone; Ashby gone_from_list → absent_from_list (#17). Permission: write_run_file.
- **P8 commit memory:** proposal + P4's checks + the current memory.json → version+1, or a stale-write rejection with the proposal kept. Permission: update_state (merge only). P8 rejects any change to gone that has no P4 record in this run with the same job id and a 404 or 410 status (#4).
- **P9 report:** P2's board statuses + P4's checks + P6's verdicts and numbers + P8's result → report.md / report.json with the exit status, the budget file's hash and values, and per-worker request counts. P9 displays P6's numbers; it computes none (#2). Permission: write_run_file.
- **P10 check report:** report.json + verify.json + trace → every number in the report equals P6's number and the trace; on any mismatch the report is marked withheld (not published) and the run ends incomplete. The P8 commit stands: memory holds only verified facts, and the report is a view of them (#2). Permission: write_run_file.

## Dependencies
P1 → P2; P1 → P3; P2 → P3; P3 → P4; P3 → P5; P2 → P5; P1 → P6; P2 → P6; P5 → P6; P1 → P7; P3 → P7; P4 → P7; P6 → P7; P4 → P8; P7 → P8; P2 → P9; P4 → P9; P6 → P9; P8 → P9; P6 → P10; P9 → P10. Acyclic. Order: P1, P2, P3, then P4 and P5 (independent), P6, P7, P8, P9, P10.
Executable as well as acyclic: every input a step names arrives on an edge (#3), and the request budget covers the worst case (3 board lists + at most 6 per-job checks + 1 retry = 10; a second retry is refused) (#5).

## Evidence on the edges (a stranger can test each)
- P1 → P2, P1 → P3: memory.json parses; "version" is an integer; every posting has source, first_seen, last_seen, last_checked and a status from the list above. Any failure halts the run before P2 (#19).
- P2 → P3: for each board, the HTTP status is recorded and the saved body's sha256 equals its meta; only a 200 with valid JSON and a jobs list counts as parsed. A failed or empty board contributes no IDs (JS2 lesson).
- P3 → P4: gone_from_list contains only IDs from boards that parsed successfully in this run.
- P3 → P5, P2 → P5: every new or reappeared ID is in this run's parsed list, with a title, location and text from the saved raw body.
- P4 → P7, P4 → P8: every check in checks.json has a job id, an HTTP status and one outcome: 200 → absent_from_list (reachable by direct link); 404 or 410 → gone; 3xx → unconfirmed (the redirect is not followed); 403 or 429 → unconfirmed, no retry; 5xx or timeout → one retry if the budget allows, otherwise unconfirmed (#10). A posting is gone only with a 404 or 410 from this run. Ashby postings are only ever "absent from the published list", never "closed".
- P3 → P7: Ashby postings in gone_from_list become absent_from_list, only from a board that parsed successfully in this run (#17).
- P5 → P6, P1 → P6, P2 → P6: every claim has exactly one evidence item. A quote is an exact substring of the named field after normalisation (#13); a trace_ref points to an entry in snapshot.json or diff.json; an absent lists the field and the search terms. A claim with no evidence is refused: dropped from the report and logged in claims.json (#12).
- P6 → P7, P6 → P9, P6 → P10: every verdict names its rule id. Only verified claims enter memory as facts; anything else is stored as "unverified" with its reason.
- P1 → P7, P7 → P8: the proposal's expected_version equals the version in runs/<run_id>/snapshot.json (P1's saved snapshot), not a fresh read of memory.json (#1).
- P8 → P9: the memory version is now P1's version + 1, or a stale-write rejection is recorded and memory is unchanged.
- P2 → P9, P4 → P9: report.json lists every board with its HTTP status and parse outcome, and every P4 candidate with its outcome or "unchecked" (#3).
- P9 → P10: every number in report.json equals the same number in verify.json.

## Claim decision rules (#11)
- **Normalisation (#13):** html.unescape applied until the text stops changing (the saved Greenhouse content is escaped twice), then tags stripped, then whitespace collapsed. One function, used by P5 and P6; its output is saved per posting.
- **new:** verified if the key is absent from snapshot.json and present in this run's diff.json listed IDs.
- **live:** verified if the key is in this run's listed IDs for a board that parsed.
- **location/remote:** verified if the claimed value is an exact substring of the location field (Greenhouse location.name; Ashby location, secondaryLocations, workplaceType or isRemote). For Ashby, isRemote = true means Remote or Hybrid, never Remote alone.
- **sponsorship:** "offered" only if the quote matches an affirmative visa-sponsorship phrase and no negation ("not", "unable", "no", "cannot", "will not") occurs within 8 words before it; "not offered" only if the quote matches a negative visa-sponsorship phrase; otherwise "not stated", with absent evidence. "sponsor" in a benefits or business sense (retirement plan, sponsored products) is never sponsorship.
- **pay:** verified if the numbers parsed from the quote equal the claimed minimum, maximum and currency.
- Anything that matches no rule is unverified, with the reason.

## Stop conditions and refusal paths
- **Completion (#18):** every board parsed with at least one posting, P4 finished within budget, every step ran, P10 passed, and every reported claim is verified or explicitly labeled unverified. Otherwise the exit is incomplete or halted.
- **Halt (#19):** memory.json unreadable or failing the P1 → P3 evidence; any failed edge check on the path to P8; or a version mismatch at P8 (a stale write). The proposal is kept for review and never auto-retried at the new version. On any halt, P9 and P10 still run and write report.json with exit "halted", the failed edge and the step reached.
- **Defer (#6):** the budget runs out. The current step finishes without starting another request; P8 commits nothing new; the exit is incomplete. Unchecked postings stay unconfirmed in the report, never gone.
- **Refusals:** a host or path off the allow-list; a redirect (#23); a write outside the output root; a claim without evidence; a second retry; a request started at or after 60 seconds; a report number that differs from P6 or the trace (the report is withheld and the run ends incomplete).
- **Retries (#20):** only a 5xx or timeout gets one retry, after a fixed 2-second wait, and the wait counts against the time budget. A 429 is not retried: the board fails and the run is incomplete.
- **A failed check is not an identical retry:** a failed verification is reported as unverified, never re-run.

## Budgets (per run) (#5, #8, #22)
Read at start from config/budgets.json, which is outside the output root and read-only to the agent:

```json
{
  "boards": 3,
  "requests": 10,
  "seconds": 60,
  "per_job_checks": 6,
  "retries": 1,
  "retry_wait_seconds": 2,
  "request_timeout_seconds": 20,
  "workers": {
    "W-GH": {"lists": 2, "per_job_checks": 6, "retries": 1},
    "W-ASHBY": {"lists": 1, "per_job_checks": 0, "retries": 0}
  }
}
```

The run refuses to start if these values differ from this section. report.json records the file's sha256 and values, and the requests each worker used. Before each request, the elapsed time is checked: no request starts at or after 60 seconds, and each request's timeout is the smaller of 20 seconds and the time left. No token or cost cap: P5 and P6 are rule code, not a model call (#8, partly rejected). Changed only by me, with a dated amendment here.

## Permissions (#23)
- **Hosts and paths (GET only):** boards-api.greenhouse.io /v1/boards/faire/jobs, /v1/boards/instacart/jobs, /v1/boards/faire/jobs/<id>, /v1/boards/instacart/jobs/<id>; api.ashbyhq.com /posting-api/job-board/poshmark.
- **Redirects:** never followed; a 3xx is recorded as unconfirmed.
- **Output root:** this folder's memory/, notes/ and runs/<run_id>/. config/ is read-only to the agent.
- **Operations:** read_file, write_run_file, fetch, update_state (merge only, for memory.json), append_note (append only, version-checked, for notes/notes.jsonl). No other operation.

## Two workers, one notes file
W-GH (the two Greenhouse boards: P1–P8 including P4) and W-ASHBY (Ashby poshmark: P1–P3 and P5–P8, no P4) propose to memory/memory.json through P8, and write to the same notes/notes.jsonl through append_note. Each worker runs its own P1 right before its own P3 diff, and proposes with that snapshot's version; it never re-reads the version between P3 and P8 (#1, #21). If the other worker committed in between, the stale rejection is kept for review, never auto-retried. P9 and P10 run once over both workers. They read different sources, but they share the same code and the same filter, so their errors are correlated; they are not two independent opinions. The premortem is written in PREMORTEM.md before the two-worker run, not after.

## Review
First review: a fresh Claude instance, 2026-11-29, session 1b08dea5-4c82-4cc2-bd70-b7d5340cc070 (review/). I verified each criticism myself; my verdicts are in review/REVIEW.md.

## Revisions
- v2, 2026-11-29: after the first review (session 1b08dea5); counterexample #1 (P7 could take the live version, so the stale-write check passes on old data) changed the plan; accepted, rejected and partly accepted items in review/REVIEW.md.
- v2 (same day, before approval): while drafting v2, Claude Code found that my verdict wording for #21 ('read the version right before proposing') would re-create counterexample #1; changed to: each worker reads its own snapshot before its own P3 diff and proposes with that snapshot's version.
- Amendment 2026-11-29 (before any code or run): the evidence matrix showed that PLAN v2's rule for 'new' checks against diff.json, which is P3's own output, so it isn't independent. P6 now verifies 'new' by its own recount: a separate JSON parse of the saved raw bodies, compared with snapshot.json. A later finding reopened an earlier decision; v2's text is kept above.
- Amendment 2026-11-29 (after R0–R4): the runs showed (1) unconfirmed postings were never re-checked, (2) R1 exited complete with 31 candidates unchecked, (3) all 6 checks went to faire by tie-break, (4) constructed postings were marked only in notes. Changes: (1) unconfirmed postings must be checked again: gone_from_list = memory[live or unconfirmed] − listed, and a relisted unconfirmed posting becomes live again (reappeared includes unconfirmed); (2) a run with unchecked P4 candidates is NOT complete: its exit is incomplete, with reason "deferred checks: N unchecked"; (3) P4 picks candidates round-robin across Greenhouse boards (then least recently checked, then key), so no board is starved; (4) constructed postings are marked constructed: true in the memory record and in report.json, not only in notes. R0–R4 ran under v2 before this amendment and are kept as they ran.
- Amendment 2026-12-17 (Nishant U; before any held-out fetch): greenhouse:stitchfix and greenhouse:renttherunway are added to the allow-list for the held-out transfer test only. Allowed: GET to boards-api.greenhouse.io /v1/boards/stitchfix/jobs and /v1/boards/renttherunway/jobs (?content=true), and /v1/boards/stitchfix/jobs/<id> and /v1/boards/renttherunway/jobs/<id>. Redirects are still never followed, and the budgets in config/budgets.json are unchanged. Enforced in agent4/policy.py: only a Policy built with purpose="heldout-transfer" allows them. The default Policy, used by every existing run path, still refuses them, and every other board stays refused (tests/test_final_allowlist.py, written and run before the change). The Permissions section above is kept as written.
