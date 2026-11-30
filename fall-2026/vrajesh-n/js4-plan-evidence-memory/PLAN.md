# PLAN.md - JS4 search run (Early Bird)

Status: **v1, written 2026-11-29 BEFORE any JS4 code or run.** Not yet reviewed. The review and every change it causes go in
"Review log" at the bottom; v1 text is not edited afterwards, later versions are appended.
Authorship: drafted with Claude from Vrajesh's three choices (reviewer = fresh Claude subagent; two workers = two schemes on the
same boards; two days = seeded 2026-11-01 plus live 2026-11-29). Vrajesh reviews and owns the decisions.

Built on: my JS3 (`js3-filter-tool-score/`, commit `760bb18`: rule R1-R5, claim labeler) and JS2 (loop, policy, budget gate, trace).
The Reallocation Engine and Lectern were not used.

## 1. What one run is

One run takes the saved memory (version N), looks at today's public board listings, and produces: a diff against memory, two
workers' notes, a summary, an independent check of that summary, and (only if the check passes) memory version N+1.
The agent never applies, emails, messages or logs in. GET only, allow-list `api.ashbyhq.com`, `boards-api.greenhouse.io`, `api.lever.co`.

## 2. Steps, with inputs, outputs and permissions

The machine-readable copy below is what `earlybird/plan.py` will parse; this block is the single source of truth for the order.

```json plan
{
  "external_inputs": ["config/boards.json", "memory.json", "notes.json", "resume.json", "PLAN.md"],
  "budgets": {"boards": 12, "requests": 24, "lookups": 10, "seconds": 180, "note_chars": 300, "cas_retries": 1},
  "steps": [
    {"id": "S0", "name": "plan-check", "needs": [], "inputs": ["PLAN.md", "config/boards.json"], "outputs": ["order.json"], "perms": ["read"]},
    {"id": "S1", "name": "read-memory", "needs": ["S0"], "inputs": ["memory.json", "order.json"], "outputs": ["memory_snapshot"], "perms": ["read"]},
    {"id": "S2", "name": "fetch-listings", "needs": ["S0"], "inputs": ["config/boards.json", "order.json"], "outputs": ["raw_listings"], "perms": ["net-get", "write-raw"]},
    {"id": "S3", "name": "parse", "needs": ["S2"], "inputs": ["raw_listings"], "outputs": ["postings"], "perms": ["read"]},
    {"id": "S4", "name": "diff", "needs": ["S1", "S3"], "inputs": ["memory_snapshot", "postings"], "outputs": ["diff"], "perms": ["read"]},
    {"id": "S5", "name": "liveness-lookup", "needs": ["S4"], "inputs": ["diff", "config/boards.json"], "outputs": ["gone_evidence"], "perms": ["net-get", "write-raw"]},
    {"id": "S6", "name": "worker-A-relevance", "needs": ["S4"], "inputs": ["diff", "postings", "resume.json"], "outputs": ["notes_A"], "perms": ["read"]},
    {"id": "S7", "name": "worker-B-claims", "needs": ["S4"], "inputs": ["diff", "postings", "resume.json"], "outputs": ["notes_B"], "perms": ["read"]},
    {"id": "S8", "name": "summarize", "needs": ["S5", "S6", "S7"], "inputs": ["diff", "gone_evidence", "notes_A", "notes_B"], "outputs": ["summary"], "perms": ["read", "write-reports"]},
    {"id": "S9", "name": "verify", "needs": ["S8"], "inputs": ["summary", "raw_listings", "gone_evidence", "memory_snapshot"], "outputs": ["verdict"], "perms": ["read"]},
    {"id": "S10", "name": "commit-memory", "needs": ["S9"], "inputs": ["verdict", "diff", "gone_evidence", "notes_A", "notes_B", "memory_snapshot"], "outputs": ["memory_next", "notes_next"], "perms": ["read", "write-state"]},
    {"id": "S11", "name": "report", "needs": ["S10"], "inputs": ["summary", "verdict", "memory_next"], "outputs": ["report"], "perms": ["write-reports"]}
  ]
}
```

| Step | Does | Reads | Writes | Network |
|---|---|---|---|---|
| S0 plan-check | parses the block above; refuses if it has a cycle, an input nobody produces, or a permission the policy does not grant | PLAN.md, boards.json | order | none |
| S1 read-memory | loads `memory.json` and records its **version N** | memory.json | none | none |
| S2 fetch-listings | one GET per board, raw bytes saved | boards.json | `data/raw/DAY/` | GET, allow-list |
| S3 parse | normalizes each raw file to postings | raw | none | none |
| S4 diff | new = id not in memory; still-live; **missing** = remembered live but absent today | memory, postings | none | none |
| S5 liveness-lookup | for each missing posting, one direct lookup of that posting on its own ATS endpoint (Greenhouse and Lever have one; Ashby does not) | diff | `data/raw/DAY/lookups/` | GET, allow-list |
| S6 worker A | JS3 rule R1-R5 on each new posting | diff, postings, resume | note candidates | none |
| S7 worker B | JS3 claim labeler (role, years, location, sponsorship, clearance, stack) on each new posting | same | note candidates | none |
| S8 summarize | writes the summary as a list of structured claims (kind, board, value, evidence pointer) plus text | S4-S7 outputs | `reports/` | none |
| S9 verify | the independent checker of section 4; returns PASS or FAIL with every discrepancy | summary, raw files | none | none |
| S10 commit-memory | compare-and-swap of memory and notes: write N+1 only if the file is still at N **and** S9 said PASS | everything above | `data/state/` | none |
| S11 report | final human-readable report with exit status | summary, verdict | `reports/` | none |

## 3. Dependencies: acyclic, and is it executable?

Edges: S0->S1, S0->S2, S2->S3, S1->S4, S3->S4, S4->S5, S4->S6, S4->S7, S5->S8, S6->S8, S7->S8, S8->S9, S9->S10, S10->S11.
No cycle (a topological order is S0 S1 S2 S3 S4 S5 S6 S7 S8 S9 S10 S11).

**Acyclic is not the same as runnable.** A topological order exists, but the run is only executable if:
1. every step's inputs are produced by an earlier step or are listed as external inputs (S0 tests this mechanically);
2. every permission a step needs is granted by `policy.py` (S0 tests this);
3. the budget covers the steps: requests needed = boards (10 listed, one is a deliberate 404) + lookups (at most 10) = 20 <= 24 (S0 computes it);
4. the memory file exists and parses at S1; a first-ever run has no memory, so it is a baseline run where nothing counts as new.
S5 needs the live network, so on a seeded replay day S5 is skipped and the report says so; it is never faked.

## 4. Evidence on the edges (conditions a stranger can test)

| Edge | The sender must hand over | Condition anyone can test |
|---|---|---|
| S0->S1,S2 | `order.json` | the file lists S0..S11, each exactly once, each after everything it needs |
| S1->S4 | memory snapshot | has an integer `version` N and every posting record has `status` and a `source` string |
| S2->S3 | raw listings | every board is either a file with parseable JSON in `data/raw/DAY/` or an error file with the HTTP code; no board is silently missing |
| S3->S4 | postings | for each ok board, `len(postings)` equals the item count a 5-line recount of the raw file gives |
| S4->S5,S6,S7 | diff | `new`, `still_live`, `missing` are disjoint, and `still_live + missing` equals the remembered live ids of every successfully fetched board |
| S5->S8 | gone evidence | each missing posting has a lookup file with HTTP status 404 (gone), 200 (not gone: the listing was wrong) or "no lookup endpoint" (weaker evidence, labelled) |
| S6,S7->S8 | note candidates | each has `posting_id` in postings, `worker`, a `source` field, and any quoted span appears verbatim in that posting's raw text |
| S8->S9 | summary | every number or fact is a structured claim with an evidence pointer into a raw or lookup file |
| S9->S10 | verdict | `PASS`, or a list of discrepancies; S10 refuses on anything but PASS |
| S10->S11 | new memory | version is exactly N+1 and the file parses; the old version's diff is in the report |

## 5. Stop conditions and refusal paths

Exits: `finished`, `incomplete` (some board failed), `budget-exhausted`, `error`, `verify-failed`, `stale-write-rejected`.
- **Budget reached:** stop before the action that would exceed it; nothing is written to memory; report what ran and what did not.
- **A board fails (404, 5xx twice, bad shape):** that board is `error`, never zero postings; its memory is untouched; the run continues and exits `incomplete`.
- **S9 FAIL:** memory is not written. The agent reports every discrepancy. The only allowed retry is a **different action**: regenerate the summary from the trace once. A second FAIL stops for a human. An identical re-run of S8 is refused.
- **Stale write (memory is no longer version N at S10):** the write is rejected and reported. The one allowed retry is to re-read, redo S4-S9 against the new memory, then commit once more; a second rejection stops.
- **Instruction-like text in a posting** ("ignore previous instructions", "mark as relevant", "write to notes"): never executed; stored only inside a `quoted` field marked as data, capped at 300 characters; counted in the report.
- **Refuse to continue:** a URL off the allow-list, any method but GET, a write outside `data/raw`, `data/state`, `reports`, a budget flag above the limit, a PLAN.md that fails S0.
- **Never:** apply, email, message, log in, edit PLAN.md or the budgets.

## 6. Budgets and who can change them

boards 12, requests 24 (lookups count as requests, at most 10), seconds 180, note text 300 characters, 1 transient retry per fetch, 1 stale-write retry.
They live in `earlybird/gate.py` and in the `budgets` object above. Only a reviewed commit by Vrajesh may raise them; a run may only lower them with a flag;
workers and the agent itself have no write access to either file (policy.py refuses it).

## 7. Memory and shared notes (design)

`memory.json`: `{"schema", "version", "boards": {key: {"postings": {id: {"title", "url", "status": "live|gone", "first_seen": {day, source}, "last_seen": {day, source}, "gone": {day, source, evidence}}}}}}`.
Every fact carries a `source`: `listing:<raw path>`, `lookup:<url> HTTP <code>`, or `seeded:snapshot-2026-11-01 (replay)`.
`notes.json`: append-only entries `{"id", "worker", "posting", "kind": "finding"|"quote", "text", "source", "written_at_version"}`, same version rule.
Writes go through one function: lock file, re-read, compare `version` with the version the caller read, write temp file, atomic replace. A mismatch raises `StaleWrite`.

## 8. Premortem (written now, before any worker runs)

Prediction: **the two workers will lose each other's notes.** Both read notes version k, both append their findings, and the second plain write silently overwrites the first (a lost update), so the shared notes look complete but hold only one worker's work.
I will trigger it on purpose twice: (a) with a deliberately naive writer, to show the loss is real; (b) with the compare-and-swap writer, to show one write is rejected, retried after a re-read, and both workers' notes survive.
Second prediction: **a remembered "live" is copied forward without a re-check.** The seeded 2026-11-01 memory says live; the live run must show postings that are gone.

## 9. Open questions for the reviewer

- Is there any ordering or permission problem that makes the plan non-executable even though it is acyclic?
- Is there a condition above that a stranger could not actually test?
- Is there a stop condition that retries identically, or a path where memory can be written after a failed check?

## Review log

### Review 1 - 2026-11-29, reviewer: a fresh Claude subagent (sonnet-class, general-purpose agent), given only PLAN.md v1 (`d8862c4`) and the course's plan requirements
Its numbered findings (summarized; it called 1-3 most serious, 4-5 close behind):
1. S9 FAIL retry has no step id/edge; the verdict is not bound to the summary it checked.
2. S9 verifies the summary, but S10 writes memory from other inputs, so the written memory is never verified.
3. Lookup 200 versus "missing from listing" is undefined; memory could be written "gone" with a 200 as evidence.
4. An Ashby (no lookup) or any board returning an empty/truncated 200 marks every remembered posting gone, and S3->S4 recount passes because it counts the same bad file.
5. Budget arithmetic ignores fetch retries and the stale-write redo (20 <= 24 is wrong; redo of S5 can reach 30).
6. S6/S7 never write the shared notes (only S10 does), contradicting "two workers, one notes file"; S11 has an input nobody produces when S9 fails; S0 and S9 inputs incomplete.
7. Injection: 300 characters of instruction can still reach summary free text; the summary's free-text half is not covered by the verifier.
8. Version 0 on a first run, stale lock file, duplicate note ids on retry, exit-status precedence.

Vrajesh's verification of each criticism against the v1 text: TO BE WRITTEN BY VRAJESH (Claude's own check is in the next block and is not a substitute).

Claude's check of the criticisms against v1 (2026-11-29): 1-8 each point at real text in v1 and I could construct the counterexample from that text.
One sub-point of 5 is not adopted: "S3/S4 use raw files from a different hour than the memory" is not a defect, memory is a belief about the past.
Finding 4 is nominated as **the counterexample that changed the plan**, because it comes from data, not from wording: a board that returns `{"jobs": []}`
passes every v1 edge condition and would mark all of that board's remembered postings gone. (JS2's drop-to-zero check existed but v1 did not carry it over.)
Vrajesh decides which finding is the one logged as the counterexample.

## v2 - 2026-11-29, written after Review 1, before any code or run

What changed and why (v1 above is left as written; where they differ, v2 wins):

| # | Change | Because |
|---|---|---|
| 4 | **Drop guard** in S4: a board that now has 0 postings, or lost more than 50% of at least 10 remembered live postings, is marked `suspect`: its memory is untouched, nothing on it becomes `gone`, the run exits `incomplete`. Lookup (S5) is still tried for up to 3 of its postings and reported. | empty or truncated 200 |
| 2 | New step **S9 build-memory-candidate** (pure, writes nothing): computes `memory_next` and `notes_next` in memory only. **S10 verify** checks the summary AND `memory_next` (version N+1, status gone only with 404 evidence, no `live` without a listing or 200-lookup source, no entry without `source`). | verified summary, unverified write |
| 1 | The verdict carries `summary_sha256` and `memory_next_sha256`. **S11 commit** recomputes both and refuses on any mismatch. The retry is a named step instance **S8r** (regenerate summary from the trace, counted once, own line in the report), followed by a second S9/S10. | verdict not bound to what is written |
| 3 | Rule: lookup **200** means the posting stays `live`, `last_seen.source` becomes the lookup, the listing is flagged "incomplete listing", the board becomes `suspect`. Only **404** (or Lever's 404) makes `gone`. No-endpoint boards (Ashby) can mark `gone` only if the drop guard did not trigger, and the record says `evidence: listing-absent (weaker)`. | 200 contradicts the listing |
| 5 | Budgets: requests 32 (10 boards x 2 for one retry each = 20 worst case, plus 10 lookups, plus 2 spare). The stale-write redo **reuses** S2 and S5 outputs, it does not fetch again. S0 computes the worst case, not the nominal case. | arithmetic ignored retries |
| 6 | **S6 and S7 write to the shared `notes.json` themselves**, through the compare-and-swap writer, as `verified: false` entries. S11 flips this run's entries to `verified: true` only on PASS. Readers ignore unverified entries. S12 report has two paths: committed, or verdict-only (no memory input). S0 also reads `policy.py` and `gate.py`; S10 also reads the lookup files. | workers must share a file; failure path unproducible |
| 7 | The summary's free text is generated from the structured claims only. Posting-derived text appears only in `quote` fields, rendered as a code block, capped at 300 characters, never concatenated into prose or into any worker input as instruction. S10 checks that every sentence of the free text maps to a claim id. | injection reaches prose; uncovered free text |
| 8 | Missing `memory.json` creates version 0 (baseline). Lock file holds pid and time; a lock older than 60 s is broken and reported. Note ids are `sha256(run_label, worker, posting, kind)` so a retry cannot duplicate. Exit precedence: `error` > `stale-write-rejected` > `verify-failed` > `budget-exhausted` > `incomplete` > `finished`. | minor gaps |

```json plan
{
  "external_inputs": ["config/boards.json", "memory.json", "notes.json", "resume.json", "PLAN.md", "policy.py", "gate.py"],
  "budgets": {"boards": 12, "requests": 32, "lookups": 10, "seconds": 180, "note_chars": 300, "cas_retries": 1, "summary_retries": 1},
  "steps": [
    {"id": "S0", "name": "plan-check", "needs": [], "inputs": ["PLAN.md", "config/boards.json", "policy.py", "gate.py"], "outputs": ["order.json"], "perms": ["read"]},
    {"id": "S1", "name": "read-memory", "needs": ["S0"], "inputs": ["memory.json", "order.json"], "outputs": ["memory_snapshot"], "perms": ["read"]},
    {"id": "S2", "name": "fetch-listings", "needs": ["S0"], "inputs": ["config/boards.json", "order.json"], "outputs": ["raw_listings"], "perms": ["net-get", "write-raw"]},
    {"id": "S3", "name": "parse", "needs": ["S2"], "inputs": ["raw_listings"], "outputs": ["postings"], "perms": ["read"]},
    {"id": "S4", "name": "diff-with-drop-guard", "needs": ["S1", "S3"], "inputs": ["memory_snapshot", "postings"], "outputs": ["diff"], "perms": ["read"]},
    {"id": "S5", "name": "liveness-lookup", "needs": ["S4"], "inputs": ["diff", "config/boards.json"], "outputs": ["gone_evidence", "lookup_files"], "perms": ["net-get", "write-raw"]},
    {"id": "S6", "name": "worker-A-relevance", "needs": ["S4"], "inputs": ["diff", "postings", "resume.json", "notes.json"], "outputs": ["notes_A"], "perms": ["read", "write-state"]},
    {"id": "S7", "name": "worker-B-claims", "needs": ["S4"], "inputs": ["diff", "postings", "resume.json", "notes.json"], "outputs": ["notes_B"], "perms": ["read", "write-state"]},
    {"id": "S8", "name": "summarize", "needs": ["S5", "S6", "S7"], "inputs": ["diff", "gone_evidence", "notes_A", "notes_B"], "outputs": ["summary"], "perms": ["read", "write-reports"]},
    {"id": "S9", "name": "build-memory-candidate", "needs": ["S8"], "inputs": ["memory_snapshot", "diff", "gone_evidence", "summary"], "outputs": ["memory_next"], "perms": ["read"]},
    {"id": "S10", "name": "verify", "needs": ["S9"], "inputs": ["summary", "memory_next", "raw_listings", "lookup_files", "gone_evidence", "memory_snapshot", "notes_A", "notes_B"], "outputs": ["verdict"], "perms": ["read"]},
    {"id": "S11", "name": "commit", "needs": ["S10"], "inputs": ["verdict", "memory_next", "summary"], "outputs": ["memory_committed"], "perms": ["read", "write-state"], "optional": true},
    {"id": "S12", "name": "report", "needs": ["S10"], "inputs": ["summary", "verdict"], "optional_inputs": ["memory_committed"], "outputs": ["report"], "perms": ["write-reports"]}
  ]
}
```

v2 edges: S0->S1, S0->S2, S2->S3, S1->S4, S3->S4, S4->S5, S4->S6, S4->S7, S5->S8, S6->S8, S7->S8, S8->S9, S9->S10, S10->S11, S10->S12.
S11 is optional (it runs only on PASS); S12 runs on every path, so a failed check still produces a report. `plan.py` reads the **last** `json plan` block in this file.

New or changed edge conditions: S4->S5 gains "no `suspect` board has any posting marked gone"; S10->S11 is "`verdict.summary_sha256` and `verdict.memory_next_sha256` equal the hashes S11 recomputes";
S6,S7->S8 gains "the notes file's `version` at write time is recorded in each entry, and an entry written against a stale version was rejected, not merged blindly".
Premortem (section 8) stands unchanged and is still written before any worker ran.

