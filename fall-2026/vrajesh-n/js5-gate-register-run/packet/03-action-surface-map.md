# 03 Action-surface map

| Action | Allowed | Enforced by | Test or record |
|---|---|---|---|
| GET a board listing on an allow-listed host | yes | `earlybird/policy.py` | JS4 tests |
| GET a single posting to recheck it | yes, at most 10 per review | `gate/recheck.py`, `earlybird/gate.py` budgets | `Recheck` tests |
| Follow a redirect | no | `earlybird/tools.py` `open_no_redirect` | `tests/test_redirects.py` in JS4 |
| Write under `data/raw`, `data/state`, `reports` | yes | `policy.py` | JS4 tests |
| Write a proposal or a decision | yes (gate code only) | `gate/` | `test_gate.py` |
| **Write an approval** | **a listed name, typed at a real console (not a signature: a script with file access can still write a record, and `controlled-failure/trigger.py` does)** | `gate/__main__.py` `at_a_terminal` | `test_the_approve_command_needs_a_person_at_a_terminal`, `test_approve_refuses_when_stdin_is_the_null_device` |
| Apply, email, message, log in | **never** | no code path exists; register says never | REGISTER section 3 |

- [The approval gate](../APPROVAL.md) | expect: "What the gate will never do"
- [Redirect refusal, tested in JS4](../../js4-plan-evidence-memory/tests/test_redirects.py) | expect: "refuses_a_redirect"
- [Terminal-only approval, tested here](../tests/test_gate.py) | expect: "null_device"
