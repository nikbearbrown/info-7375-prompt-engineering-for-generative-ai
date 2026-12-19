# JS5 approval gate

## Sub-features

- `gate/fingerprint.py <shortlist.json>`: one SHA-256 per shortlist, per APPROVAL.md `## Fingerprint rule`; posting order and fields outside the rule (claims, notes, verdict) do not change it; editing, adding or removing a posting does.
- `gate/decide.py` `decide()`: approve, refuse (edited shortlist, expired, out of scope), defer (still PENDING) or escalate (cannot read).
- verify's `approval` line: PENDING while `## Cleared by` is PENDING; FAIL when Cleared by is filled but `## Approved fingerprint` differs from `gate/fingerprint.py shortlist/shortlist.json`; PASS when they match.

## How to get to it (user POV)

Compute the shortlist's fingerprint, compare it with `## Pending fingerprint` in APPROVAL.md, then let verify report the approval state.

## Driving it

Preconditions: a clone of the repository; see `docs/skills/verify-job-search-agent/SKILL.md` `## Launch`.

- `python fall-2026/hsuan-t/js5-gate-register-run/gate/fingerprint.py shortlist/shortlist.json` — prints 64 hex digits, the same each time, equal to `## Pending fingerprint` in `fall-2026/hsuan-t/js5-gate-register-run/APPROVAL.md`.
- `python fall-2026/hsuan-t/js5-gate-register-run/verify.py` — prints `approval: PENDING` while Cleared by is PENDING; like every verify run, its last line is `xfail: N` (see [JS5 verify command](./js5-verify.md)).
- `python -m pytest -q fall-2026/hsuan-t/js5-gate-register-run/tests/test_gate.py fall-2026/hsuan-t/js5-gate-register-run/tests/test_verify_approval.py` — all pass, covering refuse, defer, escalate and the approval FAIL case.

## Gotchas

- Only the person fills Cleared by and Approved fingerprint; never edit them to make the check pass.
- The JS4 shortlist stores no posting text, so the text part of the rule hashes an empty string.

## Code

`fall-2026/hsuan-t/js5-gate-register-run/gate/`, `verify_checks.py`.
