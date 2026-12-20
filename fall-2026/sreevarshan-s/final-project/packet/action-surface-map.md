# Action surface map

Every action the system can take, what authority it needs, and what stops it. Anything not listed here does not exist in the code: [`tests/test_register.py`](../tests/test_register.py) checks the imports and write calls of every module in `agent/`.

## Read

| What | Where | Authority needed | Control |
|---|---|---|---|
| Bundled postings, labels, scorer, liveness, candidate scope | [`inputs/`](../inputs/) via [`agent/evidence.py`](../agent/evidence.py) | None (local, read-only) | Hashes bound into each proposal; Rule 2 refuses if any file changes |
| The specification | [`APPROVAL.md`](../APPROVAL.md) | None | `spec_sha256` bound into each proposal |
| Approval records | `approvals/<fingerprint>.json` via [`agent/supervised_run.py`](../agent/supervised_run.py) | None to read; a record only *authorizes* if it passes rules 0–16 | [`agent/approval.py`](../agent/approval.py) |
| Trusted public key | [`allowed-signers.txt`](../allowed-signers.txt), read by `ssh-keygen -Y verify` (Rule 16) | None | Read only; never written by agent code (`test_no_agent_code_writes_allowed_signers`) |
| **ATS endpoints** | `https://boards-api.greenhouse.io/v1/boards/{databricks,stripe}/jobs/{id}` and `https://api.lever.co/v0/postings/spotify/{id}` | **The author's explicit yes**, given by running `python3 -m agent.loop --live` | `Policy.check_request`: GET only, https, two hosts, port 443, no credentials, no `Authorization`/`Cookie` headers, no redirects. `Budget`: 100 requests and 120 s per loop, charged *before* each request. Without `--live`: zero requests (`test_offline_loop_finishes_three_runs` asserts 0) |
| Eval events | [`eval/`](../eval/) via [`agent/eval_events.py`](../agent/eval_events.py) | None | Refuses to run if a held-out file differs from `FROZEN.sha256` |

## Write

| What | Where | Who triggers it | Authority needed | Control |
|---|---|---|---|---|
| Loop state, trace, run folders, refreshed liveness file | `output/loop_state.json`, `output/loop_trace.jsonl`, `output/loop/<id>/…` | `python3 -m agent.loop` | None (local, regenerable) | `FileWriter` passes every path through `Policy.check_write`, which refuses anything outside `output/` (`test_loop_never_writes_outside_output`, run offline and with fake live requests) |
| Audit line | `output/audit.jsonl` (append-only, locked) | `agent.supervised_run`, every run | None | One line per run, written even on refusal |
| **Shortlist entry** (the one real action) | `output/approved_shortlist.json` | `agent.supervised_run`, production mode | **A record that passes rules 0–16**, including the author's SSH signature (Rule 16) | An intent line is written before the shortlist, so a replay is refused (Rule 14). Each entry carries `not_an_eligibility_claim: true` |
| **Approval record** | `approvals/<fingerprint>.json` | `python3 -m agent.approve <proposal>` | **The author**: a real terminal (the TTY check), typed name, fingerprint prefix, decision and every flag; then **the private key's passphrase** for `ssh-keygen -Y sign` | Never overwrites an existing record (`O_EXCL`); signs with `SSH_AUTH_SOCK` removed; refuses to sign if the key fingerprint is not `QH5s4y7…PpGA` |
| Eval results | `eval/<set>/results.json`, `results_report.md` | `python3 -m agent.eval_events <set>` | None | Never writes event files |
| Temporary signature file | A `tempfile.TemporaryDirectory` | Rule 16 verification and signing | None | Deleted on exit (`test_only_listed_modules_write_files`) |

## Send

**Nothing leaves the machine except the read-only GET requests above, and those only with `--live`.**

| Action | Status | Enforcement |
|---|---|---|
| Apply to a job, fill in or submit a form | **Does not exist.** Proposals with `apply` or `submit_application` actions are refused | `canonical.ALLOWED_ACTIONS = {"shortlist_for_manual_review"}`; Rule 15; `test_forbidden_actions_are_refused` |
| Send an email, message or DM | **Does not exist.** `send_email` and `send_message` actions are refused; no mail or chat library is imported | `test_network_and_messaging_imports`, `test_forbidden_actions_are_refused` |
| POST, PUT, DELETE, PATCH | **Refused** | `Policy.check_request`; `test_every_http_method_in_agent_code_is_get`; `test_policy_refuses_writing_methods` |
| Log in anywhere | **Refused**: no credential fields; credentials and login headers are rejected | `test_policy_refuses_login_headers`, `test_http_get_sends_a_get_without_credentials` |
| Sign on the author's behalf | **Impossible without the private key and passphrase**; TEST records are never signed | `test_test_mode_never_signs`, `test_ssh_sign_command_and_no_agent` |

## Stop controls

| Control | Effect | Test |
|---|---|---|
| `STOP` file in the repository root | The loop ends `incomplete` before the next iteration | `test_stop_file_stops_before_any_action` |
| `PAUSE` file in the repository root | The supervised run records `defer` and writes no shortlist | `test_pause_file_stops_the_supervised_run` |
| Budget used up | The loop ends `budget_exhausted`; partial liveness never reaches the gate | `test_request_budget_exhaustion`, `test_time_budget_exhaustion` |
| A tool raises | The loop ends `error`; it never continues past a failing tool | `test_tool_error_stops_with_error` |
