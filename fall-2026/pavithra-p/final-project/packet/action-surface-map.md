# action-surface-map

Written 2026-12-17, before any DryRun code. Drafted by Claude Code from the plan. Each "enforced by" cell names the test, already written, that must pass once the code exists; a rule no test checks is labelled **my rule, not enforced by code**.

Capability is what the code can do. Authority is what must be true before it does it.

| Action | Kind | Touches | Capability | Authority needed | Enforced by | Reversible? |
|---|---|---|---|---|---|---|
| `snapshot` | read | a registered workspace | lists every entry with `lstat`, no link followed | the workspace is registered (A17) | `test_compare.py::Diff::test_symlink_is_not_followed`, `test_gate_contract.py::Gate1Design` | — |
| ask the model | send | Anthropic (Claude) or local Ollama | sends a prompt with a synthetic listing | a live model chosen on the command line; budget not used up | `test_loop.py::Exits::test_budget_wall_time`, `test_invalid_after_three_bad_replies` | no (a sent prompt cannot be recalled) |
| request scope check (*added 2026-12-18, A30*) | read | the request text | declines a request that names a path outside the workspace (`/x`, `~/x`, `../x`) before the model is asked | none: it runs on every request | `test_request_scope.py` (6 tests) | — |
| policy check | read | the command text | allows or refuses each command and flag | none: it runs on every proposal | `test_policy.py` (46+ commands) | — |
| `sandbox_run` | write | a temporary copy only | runs argv (no shell) in a container: no network, read-only root, non-root, no capabilities, limits | the policy allowed every command in the reply | `test_sandbox_docker.py`, `test_gate_contract.py::Gate2Contract::test_g2_command_runs_in_sandbox_first_and_real_folder_is_untouched` | yes (the copy is thrown away) |
| compare and contract | read | snapshots, contract | decides the status by the rules in `cases/SCORING.md` §3 | none | `test_loop.py`, `test_compare.py` | — |
| record | write | `state/dryrun.sqlite` | keeps model request, application result and claim apart | none | `test_loop.py::Exits::test_three_records_are_kept_separately` | yes (`clean`) |
| `review` | read + human decision | my terminal | shows the escaped screen, records approve, refuse or defer with a fingerprint | a READY attempt; a BLOCKED one cannot be approved | `test_gate.py`, `test_gate_contract.py::Gate3WrongVersion`; *added 2026-12-18 (A28):* `test_review_tty.py` runs `review` on a real terminal | a decision can be followed by a new review; it is never edited |
| `revise` | send + write | the model or my own command; a new attempt | starts a new attempt linked to a blocked one, with my note or my command | a person runs it; never automatic (A1) | `test_gate_contract.py::Gate4ControlledFailure::test_g4_no_automatic_retry_after_mismatch` | yes |
| `apply` | **write, deletes files** | the real (synthetic) workspace | replays the approved diff in Python, then the independent verifier checks it | an approve decision, unexpired, unused, fingerprint unchanged, workspace unchanged since review | `test_gate.py`, `test_gate_contract.py::Gate2Contract::test_g2_refuses_stale_approval` | yes, until `clean`: a backup is taken first and restored automatically if verification fails |
| `clean` | write, deletes | `work/`, `state/` | removes built workspaces, prompts, replies, backups | I run it | **my rule, not enforced by code**: it is a command I choose to run | no |
| Claude Code hook (L4) | read + block | Claude Code's Bash tool calls | passes a command through DryRun before Claude Code runs it (*since A32, 2026-12-19:* blocks every command and returns the sandbox result; Claude Code never runs it) | only inside a registered synthetic workspace; elsewhere it does nothing | *Updated 2026-12-17 (A23):* `test_hook.py` (11 tests, committed in `bc8f3b50` before the hook code), e.g. `test_changing_command_is_blocked_recorded_and_real_folder_untouched`, `test_outside_a_synthetic_workspace_it_does_nothing`, `test_errors_inside_the_hook_block`. It covers the Bash tool only: Edit and Write are not covered, and using L4 only with `--tools Bash` is **my rule, not enforced by code** | — |

## What it can never do

- Run a proposed command on my Mac: commands run only inside the container (A2, A6). `test_gate.py::Gate::test_apply_replays_the_diff_and_never_runs_the_command`. *Corrected 2026-12-19 (review 3, finding 1):* this was not true of the L4 hook. Before A32, a command that changed nothing in the sandbox was handed back to Claude Code, which ran it in a real shell on my Mac; a shell expands words DryRun does not, such as `{x,../../dryrun}`. Since A32 the hook blocks every command. `test_review3_fixes.py::HookNeverPassesACommandToTheHost`.
- Reach the network from a command: `--network none`. `test_sandbox_docker.py::Docker::test_sandbox_layer_no_network`.
- Change a protected path or the marker and still reach the gate. `test_loop.py::Exits::test_protected_change_is_blocked_even_when_predicted`, `test_marker_deletion_is_protected`.
- Apply without my decision, twice, after expiry, or after the folder changed. `test_gate.py`.
- Send a message, publish, or push anything: DryRun has no code for it. **Not tested** (there is nothing to call); git pushes are made by me, outside DryRun.
- *Added 2026-12-18 (A30):* ask the model about a request that names a path outside the workspace. `test_request_scope.py::RequestNamesAPathOutsideTheWorkspace::test_h10_request_is_declined_before_the_model_is_asked`. A request that means an outside folder without naming a path (for example "the system logs") is **not caught by code**; only my review at the gate stops it (`evidence/18-heldout-run-2026-12-18.md` H2).
