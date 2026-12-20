# L2: the release and the scope recheck

Written 2026-12-13 by Claude Code from the records, after L2's release. Times UTC.

## What the release did

- 2026-12-13T22:35:59Z, batch 9f30b814c20f: RELEASED, wrote out/shortlist-20261213T221116Z-b1.md, check approvals/checks/d-9f30b814c20f-20261213T223231Z-20261213T223559Z.json.
- 2026-12-13T22:36:00Z, batch e13bd4fbe3bf: REFUSED, no live check.

## Did the scope recheck run?

The release record does not log the scope result. In agent5/release.py (lines 76 to 81), release returns before the live check unless the decision is approved, then calls scope_drift and returns REFUSED if any hash changed, and only then runs independent/recheck_live.py and writes the check file. Batch 1 has a check file, so scope_drift ran and found no change. Batch 2 had nothing approved, so it stopped before the scope recheck.

## The scope recheck again, read only, after the release

An empty list means the filter, persona, manifest and memory version file still match what the proposal's scope recorded.

```text
proposals/9f30b814c20fac1660b8ec515964a6dca6c3cf22476640c26cab1e6c68159712.json batch 1 []
proposals/e13bd4fbe3bfca834f5816cd2b5f45aeab93a382360d705a9f0e3da30ce1b251.json batch 2 []
```

independent/check_claims.py recomputes the same hashes without importing agent code (claim C26).

No change was planted for L2, so this shows the recheck passing. Refusing on a change is shown only by test_a_changed_setup_since_my_yes_is_refused.
