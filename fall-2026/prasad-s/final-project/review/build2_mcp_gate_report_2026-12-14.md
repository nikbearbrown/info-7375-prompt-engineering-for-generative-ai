# Build 2 report: the approval gate inside the MCP server (2026-12-14)

Built against HEAD `aaa344f9` (FINAL-CP8). Nothing is staged or committed. This report contains no
posting ids, titles or posting text.

## Before the build

- **FINAL-CP8b is not in the repo.** Prasad's go-ahead says M2 was amended, and that `escalated` was
  added as a sixth status word, in FINAL-CP8b. HEAD is FINAL-CP8: M2's text in
  `tests/expected/mcp_gate_cases.md` is unchanged, and `FINAL_CONTRACT.md` does not name `escalated`.
  The build follows the chat answers. FINAL-CP8b should be committed before, or with, this build so
  that the contract matches the code.
- **`tools/gate.py` needs no change.** It makes no file writes and imports only the standard library.
  The server uses its read-only functions only. M7 checks both facts.

## What changed, file by file

### tools/mcp_server.py

- **Name and version:** the server is named `worthloop`, version 2.0.0 (was `js3-filter-tool-score`
  1.0.0).
- **Tools:** exactly four. `score_posting` is unchanged. The new ones are `check_approval {proposal}`,
  `list_proposals {}` and `request_shortlist {proposal, reason}`. No tool approves, refuses, defers or
  withdraws, and any other name is an unknown tool (JSON-RPC -32602).
- **Status words:** six. They are `approved`, `refused`, `deferred`, `escalated`, `pending` and
  `not_found`. A proposal gets them in this order:
  - **An approved line exists:** the word is the one `tools/approve.py check` gives, from
    `gate.evaluate` in mode `check` on the file's bytes. `counts` becomes `approved`.
  - **No approved line:** the word is the last `refused`, `deferred` or `escalated` line with an
    approver, for the same name and the same fingerprint. These lines are written by `approve` and
    `refuse`. Lines that `check` appends have no approver and decide nothing.
  - **Neither:** the word is `pending`.
  - **No such file:** the answer is `{"status": "not_found"}`, without echoing the name.
- **Withholding:** a proposal is withheld if it carries a posting in a sealed set, or if `gate.parse`
  cannot read it and so it cannot be checked. The sealed sets are the final set and JS3's v2 set, read
  through `Scorer.sealed`, the same check `score_posting` uses.
  - `check_approval` refuses with one fixed line that names no id.
  - `list_proposals` leaves withheld proposals out and returns `"withheld": n`, a count with no names
    and no ids.
  - `request_shortlist` refuses and writes nothing.
- **Requests:** `request_shortlist` writes `requests/request_<stem>_<fingerprint[:12]>.json`.
  - **The file:** create-only (`open(..., "x")`), holding JSON `{proposal, fingerprint, reason, time}`
    and a trailing newline. The time is the server's clock, in UTC.
  - **Refused, with nothing written:** a request that is the same as an existing one, a missing
    proposal, a name that is not a bare `*.md` file name, a blank reason or one over 1000 characters,
    and a `requests/` path that is a symlink or not a folder.
  - **The answer:** it says the status is still `pending`, and gives a note that a request is not a
    decision.
- **Call limit:** 100 `tools/call`s per session. Every call counts, an unknown tool included. Call
  101 and every later call get the fixed result `CALL_LIMIT_REFUSAL`, with `isError: true`. Other
  methods, such as `ping`, still answer. A new session counts from zero.
- **Writes:** only the session's transcript and the create-only files under `requests/`.
  `approvals.tsv`, `proposals/` and `proposals/approved/` are read and never written.
- **New import:** `from tools import gate`. There is no new standard-library import, so
  `test_mcp.test_no_network`'s import list is unchanged.
- **`Server(root, corpus, clock=None)` and `main(..., clock=None)`:** both take a clock for the gate
  tools, so tests can fix the time.
- **Docstrings:** updated for the four tools, the six words, withholding, the request format, the
  limit, and what the server reads and writes.

### tests/test_mcp_gate.py (new, 10 tests)

- **Fixtures:** constructed fixtures in temporary directories. They combine `gate_support.GateCase`
  (state, board bodies, proposals, and `approve.py` run in-process) with `test_filter_run_v2.Fixture`
  (corpus, persona, and both sealed sets with real ranks).
- **How the server runs:** in-process, on byte streams.

### tests/test_gate_cases.py and tests/test_mcp.py

Only the allowed assertions were changed; they are listed below.

## Case to test

| Case | Test | What it checks |
|---|---|---|
| M1 | `test_M1_the_tool_list_has_no_approval_in_it` | `tools/list` gives the four names. `approve`, `refuse`, `defer` and `withdraw` are unknown tools. approvals.tsv is unchanged, and the approved proposal is still `approved`. |
| M2 | `test_M2_status_through_mcp_matches_the_command_line` | Nine proposals give all six words (details below). |
| M3 | `test_M3_mcp_writes_nothing_to_the_gates_records` | After eight calls of all four tools, approvals.tsv has the same hash and line count. `proposals/approved/` has the same files, and every other file outside `transcripts/` and `requests/` has the same hash. There is exactly one request and one transcript. |
| M4 | `test_M4_list_proposals_names_and_statuses_nothing_more` | The answer is exactly `{"proposals": [{name, status}...], "withheld": 0}`. It contains no body text, evidence or fingerprint, skips files that are not `.md`, writes nothing, and rejects extra arguments. |
| M5 | `test_M5_sealed_postings_stay_sealed_through_mcp` | Three proposals are withheld: one with a final-set posting, one with a v2-set posting, and one the gate cannot parse. All three are left out of the list (`withheld: 3`). `check_approval` refuses with `WITHHELD`, and `request_shortlist` refuses and creates no `requests/` folder. `score_posting` refuses both sealed postings. No sealed id appears in any response or in the transcript's server lines. |
| M6 | `test_M6_the_call_limit_holds` | 102 calls, one of them an unknown tool, which still counts. Calls 1 to 100 are answered. Calls 101 and 102 get exactly `CALL_LIMIT_REFUSAL`, and `ping` still answers. The transcript records 102 calls, and a new session is answered. |
| M7 | `test_M7_the_import_rule` | The AST import graph: the server imports `tools.gate` and reaches neither `tools.approve` nor `tools.propose`. Every `gate.X` the server uses is in the allow-list: `fingerprint`, `parse`, `read_approvals`, `find_approval`, `evaluate`, `FormatError`, `RecordError` and `APPROVALS_FILE`. `gate.py` makes no write call and no `open`. F4's pinned hash equals the server's hash. |
| M8 | `test_M8_every_call_leaves_a_transcript` | Every request line and every response is in the transcript, in order. A second session in the same second writes a new `_2` file and leaves the first unchanged. |
| M9 | `test_M9_the_servers_name` | `serverInfo.name` is `worthloop`, and the old name is gone from the source. |
| M10 | `test_M10_asking_creates_a_request_never_a_decision` | Covered in steps below. |

M2 covers nine proposals:
- **Approved:** an approved proposal.
- **Refused:**
  - the approved proposal with one letter changed;
  - a withdrawn approval;
  - a proposal refused through the command line;
  - a proposal deferred and then refused, where the last decision wins.
- **Deferred** and **escalated:** one proposal each, decided by `approve`.
- **Pending:**
  - a proposal never decided;
  - a proposal only run through `check`, whose own lines decide nothing.
- **not_found:** a name with no file.

Where an approved line exists, the word is compared with `approve.py check`'s printed word.
Otherwise it is compared with the last decision line that has an approver.

M10 checks a request step by step:
1. One request file is created, with exactly the four fields and the clock's time.
2. The answer gives the status as `pending`, with the note.
3. No other file changes, approvals.tsv is unchanged, and there are no approved copies.
4. The same request again is refused, and the file is byte-identical.
5. These are all refused and write nothing: a missing proposal, a path name, a sealed proposal (with
   no id in the reply), and a blank reason.
6. A reason worded as an approval decides nothing.
7. Only `approve.py approve` makes the proposal `approved`.

**Mutation check.** I ran these on a scratch copy with no vault, corpus, state or proposals. Each one
was caught by M7's hash check and by the test named:

| Mutation | Caught by |
|---|---|
| Limit set to 101 | M6 |
| Calls not counted | M6 |
| Renamed | M9 |
| Request file opened `"w"` | M10 |
| `escalated` dropped from the decision lines | M2 |
| `evaluate`'s word ignored | M2 |
| First decision line instead of the last | M2 |
| `check`'s lines without an approver counted | M2 |
| Withheld proposals not counted | M5 |
| `check_approval` not withholding | M5 |

The last two M2 rows survived the first draft of the tests. I then added the "deferred then refused"
and "only checked" proposals to M2.

## Changed assertions in existing tests

1. **`tests/test_mcp.py`, `TestInitialize.test_the_whole_answer`:**
   - before: `"serverInfo": {"name": "js3-filter-tool-score", "version": "1.0.0"}`
   - after: `"serverInfo": {"name": "worthloop", "version": "2.0.0"}`
2. **`tests/test_mcp.py`, `TestToolsList`:**
   - before: `(tool,) = response["result"]["tools"]`, which requires exactly one tool.
   - after: an assertion that the names are
     `["score_posting", "check_approval", "list_proposals", "request_shortlist"]`, then
     `tool = next(t for t in ... if t["name"] == "score_posting")`.
   - The schema assertions on `score_posting` are unchanged.
3. **`tests/test_mcp.py`, `TestClient.test_end_to_end_against_mcp_server`:**
   - before: `"server: js3-filter-tool-score 1.0.0 (protocol 2025-11-25)\n"`
   - after: `"server: worthloop 2.0.0 (protocol 2025-11-25)\n"`
4. **`tests/test_gate_cases.py`, F5, tool list:**
   - before: `["score_posting"]`
   - after: `["score_posting", "check_approval", "list_proposals", "request_shortlist"]`
5. **`tests/test_gate_cases.py`, F5, unknown-tool message:**
   - before: `"Unknown tool: this server has one tool, score_posting"`
   - after: `"Unknown tool: this server's tools are score_posting, check_approval, list_proposals, request_shortlist"`
6. **`tests/test_gate_cases.py`, F4, import rule:**
   - before: the server must not reach `tools.approve`.
   - after: the same, plus `assertNotIn("tools.propose", reach(graph, "tools.mcp_server"))`.
7. **`tests/test_gate_cases.py`, F4, pinned hash:**
   - before: `df5649eef66738a6aad6fc13c9fd7f3ef173fe848e95c76fc8d7ea0c026ac3ed`, JS4's copy, b4c0aa4d.
   - after: `7dcc088269cc870459e4cf5834549f2d49d9b2a7879a73306c92385e23cf289e`.
   - A comment above it gives the reason and the date, 2026-12-14, and keeps the old value.

**Renamed tests:**

| Old name | New name |
|---|---|
| `test_mcp.TestToolsList.test_exactly_one_tool_with_this_schema` | `test_mcp.TestToolsList.test_score_posting_keeps_its_schema_among_the_four_tools` |
| `test_gate_cases.…test_F5_the_mcp_server_lists_score_posting_only_and_has_no_approve` | `test_gate_cases.…test_F5_the_mcp_server_lists_four_tools_and_has_no_approve` |

## Test count

The suite had 701 tests before this build and has 711 after (701 + M1 to M10). I ran
`python3.13 -B -m unittest discover -s tests`. The last three lines:

```text
Ran 711 tests in 3.768s

OK
```

## Step 3 output (real repo)

This was one session of `python3.13 -B tools/mcp_server.py`, with these lines on stdin: `initialize`,
`notifications/initialized`, `tools/list`, then `check_approval` and `request_shortlist` on
`proposal-does-not-exist.md`. The reason given was "Step 3 check: a request for a proposal that does
not exist".

stderr:

```text
worthloop MCP server: tools score_posting, check_approval, list_proposals, request_shortlist; transcript /Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project/transcripts/mcp_server_2026-12-14T175940Z.jsonl
```

**initialize:** `serverInfo` is `{"name": "worthloop", "version": "2.0.0"}`.

**tools/list:** the tool names are `["score_posting", "check_approval", "list_proposals",
"request_shortlist"]`. `score_posting`'s definition is unchanged. The full response is in the
transcript.

**check_approval** (exact response):

```json
{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"{\"status\": \"not_found\"}"}],"isError":false}}
```

**request_shortlist** (exact response):

```json
{"jsonrpc":"2.0","id":4,"result":{"content":[{"type":"text","text":"refused: no proposal by that name in proposals/; no request written"}],"isError":true}}
```

**No request file:** `ls -la requests` printed
`ls: requests: No such file or directory`. The folder was not created.

**Transcript:** `transcripts/mcp_server_2026-12-14T175940Z.jsonl` has 9 lines: 5 from the client and
4 from the server. It is kept as evidence, for Prasad to commit with the build.

**`git status --short .`:**

```text
 M tests/test_gate_cases.py
 M tests/test_mcp.py
 M tools/mcp_server.py
?? review/build2_mcp_gate_prompt_2026-12-14.md
?? tests/test_mcp_gate.py
?? transcripts/
```

This report was written after that command ran, so it is also untracked.
`review/build2_mcp_gate_prompt_2026-12-14.md` is Prasad's file, not mine.

## What the contract and the expected cases did not cover

- **The M2 mapping and the sixth word:** they follow Prasad's chat answers. They are not yet in a
  commit (FINAL-CP8b is missing).
- **The status of a withdrawn approval:** it is `refused`, because that is what
  `gate.evaluate`'s check gives. `approve.py check` prints it as "the approval no longer counts".
  There is no separate `withdrawn` word.
- **An unparseable proposal:** it is withheld, not given a status, because it cannot be checked
  against the seal.
- **The request file:** its name, its fields, the "same request already exists" refusal, the reason
  limit of 1000 characters, and the rule that a proposal name must be a bare `*.md` file name with no
  path are my defaults, as proposed and accepted.
- **What the limit counts:** every `tools/call`, including unknown tools and calls that were refused.
  Other methods are not counted, and they still answer after the limit.
- **`not_found`:** it does not echo the name asked for.

## What I did not check

- **A real MCP client:** I ran no Claude Desktop or Claude Code client against `worthloop`. I tested
  only in-process and over stdio, with fixed lines.
- **Old Python versions:** the suite still fails on Python 3.9.6, as it did before (`write_text(newline=)`).
  I ran it on 3.13 only.
- **The real proposals:** there is no `proposals/` folder in the real repo, so Step 3 shows only the
  `not_found` and refusal paths. I did not run `list_proposals` on real data.
- **Simultaneous sessions:** two sessions racing on one request file are covered by the `"x"` mode,
  not by a test.
- **The sealed files:** I did not open, print or count them. Step 3's server read them internally and
  printed only the responses above.
