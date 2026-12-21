# Fine Print · Phase 1 (foundation) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Everything Fine Print needs before the student's answers, contract and tests exist: the folder, the carried JS5 modules, the interface the student's tests will call, the capture command, the seen-postings list, the seeded sample, the model transport with replay, and the blind labelling page.

**Architecture:** A new folder `fall-2026/suketh-p/final-project/` with two packages. `jobwatch/` holds JS5 modules carried byte for byte (HTML-to-text, payload parsing, HTTPS GET, the student's filter v0.2, the quote check). `fineprint/` holds new code, all test-first. Phase 2 (the agent loop, its action policy, the decision rules and the gate) waits for the student's contract and tests, per the design's "gate device".

**Tech Stack:** Python standard library only; `unittest`; `claude -p` (Claude Code 2.1.291) on the student's login for model calls.

**Spec:** `Assignment 11/DESIGN.md` (with the builder-check revisions of 2026-12-12/13).

## Global Constraints

- Python standard library only. Tests run with `python3 -B -W error -m unittest` from the folder; target interpreters 3.10, 3.12, 3.13, 3.14 (all installed).
- No `.js`, `.ts` or `.tsx` files anywhere (the course validator refuses them). Every `.py` must parse. Relative Markdown links must resolve.
- No network request and no model call in any test. Tests use injected fakes.
- No network request outside an approval that names the run ID and a request limit. A run ID that already has a folder is refused.
- Hosts: `boards-api.greenhouse.io` and `api.ashbyhq.com` only, and only exact configured endpoints.
- Selection "at random with a seed" = the smallest SHA-256 of `"<seed>:<board>:<key>"` (the JS5 method), so anyone can recompute it.
- A posting's identity is the pair (board, key) everywhere, never the key alone.
- Carried files are byte-identical to JS5 commit `41098bdf` (`fall-2026/suketh-p/js5-gate-register-run/`); SOURCES.md will list each with its blob hash.
- Commits: conventional subjects (`feat(final):`, `test(final):`, `docs(final):`, `chore(final):`), each ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Test-first: a RED commit (the failing test, with its saved log) before the GREEN commit, logs in `evidence/test-runs/` with the exact command at the top.
- Branch `final-project` off `upstream/main` `ba995672`, upstream tracking removed. Push only on the student's go-ahead.
- Logs and saved outputs carry no user or computer names (redact `/Users/<name>` to `~`).

## Review Focus

1. A board that answers 404, 403, a redirect, a timeout or non-JSON: recorded as failed with its reason, the other boards still collected, no retry, run exit `incomplete` (Task 4 test `test_failed_board_recorded_and_others_continue`).
2. The same key on two boards (two Greenhouse boards can share numeric ids): treated as two postings (Task 6 test `test_same_key_on_two_boards_is_two_postings`).
3. A seen key that is a substring of a longer number in a document: not counted as seen (Task 5 test `test_key_inside_longer_number_not_seen`).
4. Posting HTML with `<script>`, entities or markup: the labelling page shows it as escaped plain text, never as live HTML (Task 8 test `test_posting_markup_is_escaped`).
5. Rerunning a step: the collector refuses an existing run ID; the sampler gives the same bytes for the same inputs (Task 4 `test_existing_run_id_refused`, Task 6 `test_same_inputs_same_bytes`).

---

### Task 1: Branch, folder and the carried JS5 modules

**Files:**
- Create (copied byte for byte from `41098bdf:fall-2026/suketh-p/js5-gate-register-run/`): `jobwatch/__init__.py`, `jobwatch/errors.py`, `jobwatch/normalize.py`, `jobwatch/board.py`, `jobwatch/ats.py`, `jobwatch/net.py`, `jobwatch/screen.py`, `jobwatch/experience.py`, `jobwatch/location.py`, `jobwatch/variants.py`, `jobwatch/corpus.py`, `jobwatch/evidence.py`, `jobwatch/data/iso3166.tab`, `variants/v0.2-experience-minimum.json`, `persona/alex_morgan.json`, and those JS5 tests that import only carried modules (expected: `test_evidence.py`, `test_net.py`, `test_net_socket.py`, `test_normalize.py`, `test_screen.py`, `test_variants.py`, with `tests/__init__.py` and whatever of `tests/fakes.py` / `tests/helpers.py` they need).
- Create: `.gitignore` (JS5's, without the `replay/**/.*.lock` line), `fineprint/__init__.py`, `evidence/test-runs/README.md` (index of RED/GREEN logs), `scripts/check_carried.py`.

**Interfaces:**
- Produces: `jobwatch.screen.Item(board, key, title, location, description, captured_at)`; `jobwatch.screen.score(item) -> dict` with `fate` in `kept|review|rejected` and `reasons` (subset of `role, level, experience, score, location`); `jobwatch.variants.load(path)`, `jobwatch.variants.rescore(items, spec) -> {(board, key): record}`; `jobwatch.corpus.load(run_dir) -> (items, boards)`; `jobwatch.ats.parse(ats, body) -> [Posting(key, title, location_name, content)]`; `jobwatch.net.https_get(url, deadline, *, clock, connection_factory) -> Response(status, body, content_type, location)`; `jobwatch.evidence.plain(html) -> str`, `jobwatch.evidence.quote_found(text, quote) -> bool`, `jobwatch.evidence.CANNOT_TELL_SPONSORSHIP`; `jobwatch.errors.PolicyDenied(rule, detail)`, `InputError`.

- [ ] **Step 1:** `git fetch upstream && git switch -c final-project ba995672 && git branch --unset-upstream` (ignore the error if no upstream is set). Untracked JS1/JS4 folders stay untracked.
- [ ] **Step 2:** Copy the files with `git show 41098bdf:<path> > <dest>` (binary-safe for `iso3166.tab`). Drop any carried test whose imports reach a module not carried; list the dropped ones in the commit message.
- [ ] **Step 3:** Write `scripts/check_carried.py`: for each carried path, compare `git hash-object <dest>` with the blob id in `git ls-tree 41098bdf <src>`; print `identical`/`DIFFERENT` per file; exit 1 on any difference.
- [ ] **Step 4:** Run `python3 -I scripts/check_carried.py` → every line `identical`, exit 0. Run `python3 -B -W error -m unittest` → OK (count recorded).
- [ ] **Step 5:** Commit `chore(final): carry the parser, filter v0.2, quote check and HTTPS GET from JS5 41098bdf unchanged`.

### Task 2: INTERFACE.md, the surface the student's tests call

**Files:** Create `INTERFACE.md`.

The document fixes names and shapes only; every rule value (which categories, what silence means, how authorization wording is read) comes from the student's contract. It must state:

- `fineprint.records.Record(category, claim, quote, source_field, strength, alternatives, value)`; `strength` in `required|preferred|either_or|not_stated`; `fineprint.records.Abstention(category, reason)`; `fineprint.records.CATEGORIES` (default `experience, education, early_career, work_authorization, sponsorship, location`).
- `fineprint.checks.check_record(record, posting) -> Check(ok: bool, reasons: tuple[str, ...])`: quote found character for character in the named field after whitespace normalization (`jobwatch.evidence.quote_found`), numbers in `value` present in the quote, the keyword flag.
- `fineprint.decide.decide(resolved: dict[str, Record | Abstention], unresolved: tuple[str, ...], background: dict, ended_by: str) -> Decision(outcome, reasons)`; `outcome` in `worth a look|ruled out|needs a person`; Claude never calls it.
- `fineprint.actions.parse(reply_text) -> list[Action]`; `Action(kind, fields)`; `kind` in `record|abstain|lookup|escalate|finish`.
- `fineprint.policy.ActionPolicy(approval, budget).check(action, state) -> None` or raises `jobwatch.errors.PolicyDenied(rule, detail)`.
- `fineprint.loop.read_posting(item, background, send, policy, budget, clock) -> PostingResult(exit, decision, records, abstentions, refusals, turns)`; `exit` in `resolved|escalated|budget-exhausted|model-error|refused`.
- `fineprint.gate.review_page(proposal) -> (markdown_text, sha256)`; `fineprint.gate.decide(proposal, fingerprint, verdicts: dict[str, str], acknowledge: tuple[str, ...], now) -> GateOutcome(accepted, shortlisted, deferred, refused, reasons)`.
- A worked example of one test the student could write against each function, as prose (no code), so the student writes the code.

- [ ] **Step 1:** Write `INTERFACE.md` with the items above, marked "Claude Code's interface, written 2026-12-13 before the student's tests; rule values come from CONTRACT.md".
- [ ] **Step 2:** Commit `docs(final): the interface the student's contract tests will call`.

### Task 3: Capture boards and the network policy

**Files:** Create `fineprint/boards.py`, `fineprint/policy.py`; Test `tests/test_fp_policy.py`.

**Interfaces:**
- Produces: `fineprint.boards.Board(ats, slug)` with `.name` (`"greenhouse/anthropic"`) and `.url` (Greenhouse `https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true`; Ashby `https://api.ashbyhq.com/posting-api/job-board/{slug}`); `fineprint.boards.CAPTURE_BOARDS: tuple[Board, ...]` (starts as the three JS boards; the approved list replaces it in the capture-request commit); `fineprint.policy.NetworkApproval.parse("RUN_ID:MAX") -> NetworkApproval(run_id, max_requests)`; `fineprint.policy.NetworkPolicy(root, run_id, approved_urls, approval)` with `.check_request(method, url)` (raises `PolicyDenied` with rule `approval|run|method|scheme|host|endpoint|limit`), `.count_request()`, `.check_write(path) -> Path` (only inside `runs/<run_id>/`; rules `parent-traversal|outside-project|symlink|not-writable`).

- [ ] **Step 1: Write the failing tests** in `tests/test_fp_policy.py`:
  - `test_no_approval_refuses_every_request`: `PolicyDenied`, `rule == "approval"`.
  - `test_approval_for_another_run_refused`: approval `R2:5`, run `R1` → rule `run`.
  - `test_post_refused` → `method`; `test_http_refused` → `scheme`; `test_unlisted_host_refused` (`https://example.com/x`) → `host`; `test_listed_host_unlisted_path_refused` (`https://boards-api.greenhouse.io/v1/boards/other/jobs?content=true` not in approved) → `endpoint`.
  - `test_request_limit`: approval `R1:2`; two `count_request()` pass; the third raises rule `limit`.
  - `test_write_inside_run_only`: `runs/R1/raw/x.gz` allowed; `runs/R2/x`, `persona/alex_morgan.json`, `runs/R1/../R2/x` refused with `not-writable`, `not-writable`, `parent-traversal`.
  - `test_board_urls`: `Board("greenhouse","anthropic").url == "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true"`; Ashby likewise.
- [ ] **Step 2:** Run `python3 -B -W error -m unittest tests.test_fp_policy` → FAIL (ImportError). Save the log as `evidence/test-runs/2026-12-13-policy-RED.txt`; commit `test(final): the network policy's tests, failing first`.
- [ ] **Step 3:** Implement `fineprint/boards.py` and `fineprint/policy.py` (reuse the JS5 `Policy.check_file` path rules; `ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"})`).
- [ ] **Step 4:** Run → OK. Save `...-policy-GREEN.txt`; commit `feat(final): capture boards and the network policy`.

### Task 4: The capture command

**Files:** Create `fineprint/collect.py`, `fineprint/__main__.py` (dispatches `collect`); Test `tests/test_fp_collect.py`.

**Interfaces:**
- Consumes: Task 3's `Board`, `NetworkApproval`, `NetworkPolicy`; `jobwatch.net.https_get`, `jobwatch.ats.parse`, `jobwatch.corpus.load`.
- Produces: `fineprint.collect.collect(run_id, boards, root, approval, *, get, clock, sleep, wall) -> dict` with `exit` in `finished|incomplete|budget-exhausted|error` and one entry per board (`board, url, status, outcome, count, raw, sha256, reason`); files `runs/<run_id>/raw/<ats>-<slug>.body.gz`, `runs/<run_id>/trace.json` (events readable by `jobwatch.corpus.load`: `{"event": "request", "board", "at", "outcome": "usable"|..., "raw", "sha256", "reason"}`), `runs/<run_id>/results.md`. CLI: `python3 -B -m fineprint collect --run-id ID --approve ID:MAX`.
- Budgets (Claude's call, stated in the capture request): 10 s per request, 1 s between requests, 180 s per run, `max_requests` from the approval.

- [ ] **Step 1: Write the failing tests** (fake `get` returning canned `Response`s built from `tests/fakes.py`-style Greenhouse and Ashby bodies):
  - `test_collect_writes_what_corpus_reads`: two boards, both 200 → exit `finished`; `jobwatch.corpus.load(run_dir)` returns every posting with its board and capture time; each raw file's SHA-256 equals the trace's.
  - `test_failed_board_recorded_and_others_continue`: one board 404, one 200 → exit `incomplete`; the 404 entry has `outcome == "failed"`, `reason == "HTTP 404"`, no raw file; the other board's postings load.
  - `test_redirect_timeout_and_bad_json_are_failures`: 302, `net.Timeout`, and a 200 with `b"not json"` → each `failed` with reasons `HTTP 302`, `timeout`, `unusable payload`.
  - `test_existing_run_id_refused`: `runs/R1/` exists → exit `error`, no request made.
  - `test_no_approval_no_request`: approval `None` → exit `error`, fake `get` never called, reason names rule `approval`.
  - `test_limit_stops_with_budget_exhausted`: three boards, approval `R1:2` → two requests, exit `budget-exhausted`, third board recorded `not requested`.
  - `test_waits_between_requests`: fake `sleep` called with `1.0` between requests.
- [ ] **Step 2:** Run `python3 -B -W error -m unittest tests.test_fp_collect` → FAIL; save RED log; commit.
- [ ] **Step 3:** Implement `collect()` and the CLI. Raw bytes are saved (gzip) and hashed before they are parsed; a parse failure leaves the raw file and marks the board `failed: unusable payload`.
- [ ] **Step 4:** Run the whole suite → OK; save GREEN log; commit `feat(final): the capture command`.

### Task 5: The seen-postings list

**Files:** Create `fineprint/exposure.py`; Test `tests/test_fp_exposure.py`.

**Interfaces:**
- Produces: `fineprint.exposure.seen(folders: dict[str, Path], keys: set[tuple[str, str]]) -> dict[tuple[str, str], list[str]]` mapping each (board, key) found to the documents (`"<label>/<relpath>"`) that name it; only `.md`, `.html`, `.tsv` files count. A Greenhouse key matches only as a whole number (`(?<![0-9])KEY(?![0-9])`); an Ashby key (a URL) matches as the whole URL or its trailing UUID. CLI: `python3 -B -m fineprint exposure --capture runs/ID --folder js3=PATH --folder js4=PATH --folder js5=PATH --out eval/seen-keys.json` (folders are `git archive` extractions of the pinned commits; the commits go in the output).

- [ ] **Step 1: Write the failing tests:** `test_md_html_tsv_count_json_does_not` (key in `a.md`, `b.html`, `c.tsv` → three documents; in `d.json`, `audit.jsonl` → none); `test_key_inside_longer_number_not_seen` (`123456789` vs text `91234567890`); `test_ashby_uuid_match` (a document with only the UUID part counts); `test_same_key_two_boards` (the result keys are (board, key) pairs, and a Greenhouse key named in a document marks every board's posting with that key, listed separately — Claude's call: a bare number cannot say which board it meant, so both count as seen).
- [ ] **Step 2:** RED run, log, commit. **Step 3:** Implement. **Step 4:** GREEN run, log, commit `feat(final): the seen-postings list`.

### Task 6: The seeded sample and the split

**Files:** Create `fineprint/sample.py`; Test `tests/test_fp_sample.py`.

**Interfaces:**
- Consumes: `jobwatch.corpus.load`, `jobwatch.variants.load/rescore` with `variants/v0.2-experience-minimum.json`, Task 5's `eval/seen-keys.json`.
- Produces: `fineprint.sample.draw(records: dict[(board, key), dict], seen: set[(board, key)], seed: str, keeps: int = 30, rejects: int = 30, fallback: str = "role-level") -> dict` with `items` (each `board, key, stratum` in `keep|fill|reject`, `split` in `development|held-out`, `label_id`) and `counts` (pool sizes, shortfall). Strata: keep pool = unseen `kept`/`review`; reject pool = unseen `rejected` whose `reasons` contain neither `role` nor `level`. If the keep pool is short and `fallback == "role-level"`, the shortfall is filled from the reject pool (stratum `fill`) before the 30 rejects are drawn; with `fallback == "none"` the shortfall is reported and not filled. Split: within each stratum, order by SHA-256 of `"<seed>:split:<board>:<key>"`; the first half (rounded up for odd counts, alternating which split gets the extra across strata) is `held-out`. `label_id`: `L01`… in the order of SHA-256 of `"<seed>:label:<board>:<key>"`, so an id says nothing about stratum or split. CLI writes `eval/sample.json` (inputs with SHA-256: capture raw files, variant, seen list; seed; counts; items) and `eval/SAMPLE.md` (counts only).

- [ ] **Step 1: Write the failing tests:** `test_seeded_pick_is_smallest_sha256`; `test_seen_postings_never_drawn`; `test_reject_pool_excludes_role_and_level_rejects`; `test_shortfall_filled_by_role_level` (8 unseen keeps → 8 `keep`, 22 `fill`, 30 `reject`); `test_shortfall_reported_with_fallback_none`; `test_split_is_half_and_half_per_stratum`; `test_label_ids_hide_stratum_and_split` (ids not sorted by stratum on a 60-item draw with a fixed seed); `test_same_key_on_two_boards_is_two_postings`; `test_same_inputs_same_bytes` (the CLI run twice → identical `sample.json` bytes).
- [ ] **Step 2:** RED run, log, commit. **Step 3:** Implement. **Step 4:** GREEN, log, commit `feat(final): the seeded sample and the development / held-out split`.

### Task 7: Model transport and replay

**Files:** Create `fineprint/transport.py`; Test `tests/test_fp_transport.py`.

**Interfaces:**
- Produces: `fineprint.transport.COMMAND` = `["claude", "-p", "--model", MODEL, "--system-prompt", <system>, "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"]` with `MODEL = "claude-opus-5-5"`, run from an empty temporary folder with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` (JS3 `claims.py`); `prompt_sha256(system, user) -> str` (SHA-256 of `system + "\n\0\n" + user`, UTF-8); `ClaudeCode(runner=subprocess.run, timeout=300, wall)` with `.send(system, user) -> Reply(returncode, stdout, stderr, started_at, finished_at)`; `ReplyStore(run_dir)` with `.save(item_id, turn, system, user, reply, cli_version) -> Path` (`runs/<id>/replies/<item_id>-t<turn>.json`, written before any parsing); `Replay(run_dir)` with `.send_for(item_id, turn, system, user) -> Reply`, raising `ReplayMissing` or `ReplayMismatch` (prompt hash differs); `result_text(stdout) -> str` (the `result` field of the JSON envelope, code fences stripped; raises `TransportError` on `is_error`, non-JSON, or a missing `result`).

- [ ] **Step 1: Write the failing tests:** `test_command_has_no_tools_and_no_session` (fake runner captures argv, cwd is an empty temp folder, env has the variable); `test_saved_before_parsed` (a reply whose stdout is not JSON is still saved, then `result_text` raises); `test_replay_returns_saved_reply`; `test_replay_refuses_changed_prompt` (one character changed in `user` → `ReplayMismatch`); `test_replay_missing_turn`; `test_result_text_strips_fences`; `test_error_envelope_raises`.
- [ ] **Step 2:** RED, log, commit. **Step 3:** Implement. **Step 4:** GREEN, log, commit `feat(final): the model transport, saved replies and replay`.

### Task 8: The blind labelling page

**Files:** Create `fineprint/labelpage.py`, `labels/schema.json`; Test `tests/test_fp_labelpage.py`.

**Interfaces:**
- Consumes: Task 6's `eval/sample.json`; `jobwatch.corpus.load`; `jobwatch.evidence.plain`.
- Produces: `fineprint.labelpage.build(sample, items_by_id, schema, out_dir) -> (Path, Path)` writing `labels/LABEL-POSTINGS.html` (no `<script>`, no external resources; for each `label_id` in id order: title, location field, board name, capture time, the posting's plain text; a legend from the schema) and `labels/labels-template.tsv` (header from the schema, one row per `label_id`, value cells empty). `labels/schema.json` (Claude's default, design 5.2): `decision` in `worth a look|ruled out|needs a person` + `reason`; for each category: `<category>_strength` in `required|preferred|either/or|not stated`, `<category>_alex_meets` in `yes|no|can't tell`.

- [ ] **Step 1: Write the failing tests:** `test_page_has_no_stratum_split_score_or_model_output` (none of `keep`, `fill`, `reject`, `held-out`, `development`, `score`, `fate`, `kept` appear outside posting text; built from a sample whose items carry those fields); `test_posting_markup_is_escaped` (`<script>alert(1)</script>` and `&amp;` in a description appear as escaped text; the page contains no `<script`); `test_template_rows_match_ids`; `test_schema_drives_columns` (a schema with one extra category adds two columns).
- [ ] **Step 2:** RED, log, commit. **Step 3:** Implement. **Step 4:** GREEN, log, commit `feat(final): the blind labelling page and the label template`.

### Task 9: The capture request for the student

**Files:** Create `approvals/REQUEST-C1.md`.

- [ ] **Step 1:** Write the request: run ID `2026-12-13-capture-1`; the boards (the three JS boards plus Claude Code's proposed additions, each with its exact endpoint, marked "not checked to exist; a missing board answers 404 and is recorded as failed"); request limit (number of boards); budgets from Task 4; what is saved (raw bodies, trace, results) and what is not done (no model call, no own-address lookup, no state file); the exact command `python3 -B -m fineprint collect --run-id 2026-12-13-capture-1 --approve 2026-12-13-capture-1:<N>`; the sampling that follows (seed, fallback per the student's answer to question 1). Leave a line for the student's approval in their own words.
- [ ] **Step 2:** Commit `docs(final): capture request C1, for the student's approval`.
