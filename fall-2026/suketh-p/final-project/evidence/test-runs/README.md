# Test runs

Each log starts with the exact command, run from this folder, followed by its output as printed. RED logs are runs of tests written before the code they test; each was saved and committed before that code existed. Written by Claude Code. Paths under the home folder are shown as `~`. Six RED logs (c1-boards, categories, lowercase-slug, exposure-review, sample-review, strength-spelling) were first committed with the full path, which names the computer's user account; Claude Code replaced it with `~` on 2026-12-13 in a later commit, and the earlier commits are unchanged.

| Log | Step | Result |
|---|---|---|
| [2026-12-13-carried-baseline.txt](2026-12-13-carried-baseline.txt) | The carried JS5 tests, before any new code | 55 tests, OK |
| [2026-12-13-policy-RED.txt](2026-12-13-policy-RED.txt) | Task 3: `tests/test_fp_policy.py`, before `fineprint/boards.py` and `fineprint/policy.py` existed | 1 error (ModuleNotFoundError), as expected |
| [2026-12-13-policy-GREEN.txt](2026-12-13-policy-GREEN.txt) | Task 3: the whole suite, after the boards and the network policy | 66 tests, OK |
| [2026-12-13-collect-RED.txt](2026-12-13-collect-RED.txt) | Task 4: `tests/test_fp_collect.py`, before `fineprint/collect.py` and `fineprint/__main__.py` existed | 1 error (ImportError), as expected |
| [2026-12-13-collect-GREEN.txt](2026-12-13-collect-GREEN.txt) | Task 4: the whole suite, after the capture command | 76 tests, OK |
| [2026-12-13-exposure-RED.txt](2026-12-13-exposure-RED.txt) | Task 5: `tests/test_fp_exposure.py`, before `fineprint/exposure.py` existed | 1 error (ModuleNotFoundError), as expected |
| [2026-12-13-exposure-GREEN.txt](2026-12-13-exposure-GREEN.txt) | Task 5: the whole suite, after the seen-postings list | 82 tests, OK |
| [2026-12-13-sample-RED.txt](2026-12-13-sample-RED.txt) | Task 6: `tests/test_fp_sample.py`, before `fineprint/sample.py` existed | 1 error (ModuleNotFoundError), as expected |
| [2026-12-13-sample-GREEN.txt](2026-12-13-sample-GREEN.txt) | Task 6: the whole suite, after the seeded sample and the split | 92 tests, OK |
| [2026-12-13-transport-RED.txt](2026-12-13-transport-RED.txt) | Task 7: `tests/test_fp_transport.py`, before `fineprint/transport.py` existed | 1 error (ModuleNotFoundError), as expected |
| [2026-12-13-transport-GREEN.txt](2026-12-13-transport-GREEN.txt) | Task 7: the whole suite, after the model transport, saved replies and replay | 100 tests, OK |
| [2026-12-13-labelpage-RED.txt](2026-12-13-labelpage-RED.txt) | Task 8: `tests/test_fp_labelpage.py`, before `fineprint/labelpage.py` and `labels/schema.json` existed | 1 error (ModuleNotFoundError), as expected |
| [2026-12-13-labelpage-GREEN.txt](2026-12-13-labelpage-GREEN.txt) | Task 8: the whole suite, after the blind labelling page and the label template | 106 tests, OK |
| [2026-12-13-c1-boards-RED.txt](2026-12-13-c1-boards-RED.txt) | C1: `tests/test_fp_policy.py` expects the nine C1 addresses, before `fineprint/boards.py` lists them | 1 failure (the lists differ), as expected |
| [2026-12-13-c1-boards-GREEN.txt](2026-12-13-c1-boards-GREEN.txt) | C1: the whole suite, after `fineprint/boards.py` lists the nine boards | 106 tests, OK |
| [2026-12-13-categories-RED.txt](2026-12-13-categories-RED.txt) | The student's rule 1: `tests/test_fp_labelpage.py` expects the nine categories, before `labels/schema.json` has them | 2 failures, as expected |
| [2026-12-13-categories-GREEN.txt](2026-12-13-categories-GREEN.txt) | The student's rule 1: the whole suite, after `labels/schema.json` lists the nine categories | 106 tests, OK |
| [2026-12-13-lowercase-slug-RED.txt](2026-12-13-lowercase-slug-RED.txt) | Review Minor 3: `tests/test_fp_policy.py` refuses uppercase slugs, before `fineprint/boards.py` does | 2 failures, as expected |
| [2026-12-13-lowercase-slug-GREEN.txt](2026-12-13-lowercase-slug-GREEN.txt) | Review Minor 3: the whole suite, after `fineprint/boards.py` allows lowercase slugs only | 106 tests, OK |
| [2026-12-13-exposure-review-RED.txt](2026-12-13-exposure-review-RED.txt) | Review Minors 5 and 6: `tests/test_fp_exposure.py` wants a UUID found anywhere in an Ashby key and the capture's trace SHA-256 in the list, before `fineprint/exposure.py` does either | 1 failure, 1 error, as expected |
| [2026-12-13-exposure-review-GREEN.txt](2026-12-13-exposure-review-GREEN.txt) | Review Minors 5 and 6: the whole suite, after the seen list finds any UUID and records the trace SHA-256 | 108 tests, OK |
| [2026-12-13-sample-review-RED.txt](2026-12-13-sample-review-RED.txt) | Review Important 2 and Minor 5, and the student's C1 approval: `tests/test_fp_sample.py` wants twins drawn once, review postings as fallback only, the report of full-filter and fallback counts, and the seen list checked by hash, before `fineprint/sample.py` does any of it | 7 failures, 5 errors, as expected |
| [2026-12-13-sample-review-GREEN.txt](2026-12-13-sample-review-GREEN.txt) | The same tests after `fineprint/sample.py` draws each twin group once, keeps review postings for the fallback, and reports full-filter and fallback counts, and `fineprint/__main__.py` refuses a seen list whose trace hash differs. The label-page test's fixture had four postings with the same text, which the twins rule now counts once; it now gives each its own text, as the sample test's fixture does | 116 tests OK (also OK on Python 3.10, 3.13 and 3.14) |
| [2026-12-13-strength-spelling-RED.txt](2026-12-13-strength-spelling-RED.txt) | Review Minor 9: `tests/test_fp_labelpage.py` wants the label schema's strength values spelled as INTERFACE.md spells a record's (`either_or`, `not_stated`), before `labels/schema.json` changes | 2 failures, as expected |
| [2026-12-13-strength-spelling-GREEN.txt](2026-12-13-strength-spelling-GREEN.txt) | The whole suite after `labels/schema.json` spells the strength values `either_or` and `not_stated` | 117 tests OK (also OK on Python 3.10, 3.13 and 3.14) |
| [2026-12-13-background-RED.txt](2026-12-13-background-RED.txt) | The student chose a made-up background ("Make them up"): `tests/test_fp_background.py` wants `persona/alex_background.json` in INTERFACE.md's shape, each value with its source, rule 2's 36 months kept, and the carried persona untouched, before the file exists | 5 errors (FileNotFoundError), as expected |
| [2026-12-13-background-GREEN.txt](2026-12-13-background-GREEN.txt) | The whole suite after `persona/alex_background.json` holds the made-up background and INTERFACE.md points to it | 122 tests OK (also OK on Python 3.10, 3.13 and 3.14); `scripts/check_carried.py` 24 of 24 |
