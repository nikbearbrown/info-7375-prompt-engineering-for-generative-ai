# REDACTION.md

**Date:** 2026-12-17 (America/New_York)
**Applies to:** `fall-2026/nishant-u/final-project/` on branch `nishant-u-final`, copied by `git archive` from JS5 commit `58329bed` (`fall-2026/nishant-u/js5-gate-register-run/`).

## Why

The TA ruled that a Faire employee's work email in the saved raw Greenhouse response bodies counts as another person's personal data. It was in the text of one Faire posting ("Please contact us directly at … so we can support your needs"). I removed it from this folder before its first commit, so this branch never holds the address.

## What changed

- The literal address was replaced byte-for-byte with `[email removed]` (one occurrence per file, 10 files). No other bytes changed. Every edited file still parses as JSON.
- I searched the whole folder afterwards for the address and for the surname alone (case-insensitive, binary files included). Both searches returned **0 matches**. There are no compressed archives in the folder that a text search could miss.

| File | sha256 before | sha256 after |
|---|---|---|
| `out/demo-postpatch/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/demo/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/demo/runs/2026-11-10-2/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/full/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/full/runs/2026-11-10-2/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `runs/2026-10-29-1/raw.json` | `3c10b536e3805bb5a4fca46800ac5caf4c521fa84c9beec30a8ab0beb995c2b7` | `e0a197ad69bdeeef1175723095eae03bf1fa7e112aa95bfa978e3bedb5deb7e9` |
| `runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |
| `runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `seeded/rev1/runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |
| `seeded/runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |

## Recorded hashes that no longer match

Hashes recorded before the redaction still name the **before** values. They no longer match the files above. I did not rewrite these records: they describe what was fetched and run at the time, and rewriting them would misstate that provenance. Files that record one of the three old hashes:

- `experiment/SPLIT.md`
- `experiment/__pycache__/hand_labels.cpython-312.pyc`
- `experiment/hand_labels.py`
- `experiment/make_split.py`
- `out/demo-postpatch/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/demo-postpatch/runs/2026-11-10-1/report.json`
- `out/demo-postpatch/runs/2026-11-10-1/trace.jsonl`
- `out/demo/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/demo/runs/2026-11-10-1/report.json`
- `out/demo/runs/2026-11-10-1/trace.jsonl`
- `out/demo/runs/2026-11-10-2/raw/01-greenhouse-faire.meta.json`
- `out/demo/runs/2026-11-10-2/report.json`
- `out/demo/runs/2026-11-10-2/trace.jsonl`
- `out/full/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/full/runs/2026-11-10-1/report.json`
- `out/full/runs/2026-11-10-1/trace.jsonl`
- `out/full/runs/2026-11-10-2/raw/01-greenhouse-faire.meta.json`
- `out/full/runs/2026-11-10-2/report.json`
- `out/full/runs/2026-11-10-2/trace.jsonl`
- `out3/filter-run-v2/results.json`
- `out3/filter-run/results.json`
- `runs/2026-10-29-1/meta.json`
- `runs/2026-10-29-1/report.json`
- `runs/2026-10-29-1/report.md`
- `runs/2026-10-30-1/meta.json`
- `runs/2026-10-30-1/report.json`
- `runs/2026-10-30-1/report.md`
- `runs/2026-11-29-r0-replay/W-GH/diff.json`
- `runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.meta.json`
- `runs/2026-11-29-r0-replay/replay/manifest.json`
- `runs/2026-11-29-r0-replay/report.json`
- `seeded/rev1/runs/2026-10-30-1/meta.json`
- `seeded/rev1/runs/2026-10-30-1/report.json`
- `seeded/rev1/runs/2026-10-30-1/report.md`
- `seeded/runs/2026-10-30-1/meta.json`
- `seeded/runs/2026-10-30-1/report.json`
- `seeded/runs/2026-10-30-1/report.md`

Known effects, observed on 2026-12-17 after the redaction:

- `experiment/hand_labels.py` and `experiment/make_split.py` pin `RAW_SHA256` to the old `runs/2026-10-29-1/raw.json` hash. Loading postings through them now stops with `refused: raw.json does not match the baseline sha256`. Scripts that import `hand_labels` (`experiment/rule_vs_hand.py`, `experiment/claude_dev.py`, `experiment/action-surface/check_surface_replies.py`) inherit the refusal.
- Test suite (`python -m unittest discover -s tests -t .`): before the redaction, 479 tests ran, OK (1 skipped). After, 479 ran with 1 failure: `tests.test_js5_notes_redaction.Redaction.test_the_real_faire_posting_with_a_contact_address`. It expects exactly one Faire posting with an address in the r0 body, and that address is now gone.
- Replay or diff checks that compare a body against its `meta.json`, `manifest.json` or `report.json` sha256 will report a mismatch for these files.

These were left unchanged in this commit (setup only, no code changes). Fixing them is a separate, later decision.

### Fallout fixed — 2026-12-17 (Nishant U's decision of the same day)

- **Test.** `test_the_real_faire_posting_with_a_contact_address` was replaced by `test_the_real_faire_posting_is_redacted_and_notes_still_replace_addresses` in `tests/test_js5_notes_redaction.py`. It checks that no posting text in the r0 replay Faire body contains an address, and that exactly one posting carries `[email removed]`. It then copies that posting, puts a made-up address (`fictional.contact@example.com`) where the redaction was, and checks that `agent4.notes.record_posting` still stores `[email removed]` and no address.
- **Hash checks.** `experiment/hand_labels.py` and `experiment/make_split.py` keep the recorded baseline `RAW_SHA256` (`3c10b536…c2b7`) and add an explicit mapping, `REDACTED_SHA256 = {3c10b536…c2b7: e0a197ad…e7e9}`, with a comment citing this file. They accept the baseline hash or its mapped redacted hash. Any other content is still refused. The check is not skipped.
- **New test.** `tests/test_final_redaction_mapping.py` (5 tests) checks four things. Both scripts carry the same mapping. The mapping equals the `runs/2026-10-29-1/raw.json` row in the table above. The committed redacted file loads (68 postings). A one-byte change, or any other body, is still refused, and `make_split.py` refuses before it writes anything.
- **Observed.** `python -m unittest discover -s tests -t .` ran 484 tests: OK (1 skipped, the Windows symlink case). `experiment/rule_vs_hand.py` now runs. The `rule_vs_hand.md` it regenerated had the same content as the committed one.
- **Not changed.** The 37 records that hold the old hashes (listed above) still describe what was fetched at the time. Replay or diff checks that compare those bodies with their recorded hashes will still report a mismatch. No such check is part of the test suite.

## Where the address still exists

The address is still in the **history** of the earlier branches. Commits on `nishant-u-js1` through `nishant-u-js5` add or carry it, starting with `f0bddac7` (JS1 baseline run, 2026-10-29). Those branches are also pushed to the `fork` remote (`fork/nishant-u-js1` … `fork/nishant-u-js5`). This redaction does not touch them. Removing it there would mean rewriting published history, which needs a separate decision and authorization.
