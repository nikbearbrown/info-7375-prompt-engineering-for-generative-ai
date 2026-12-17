# SIGN-OFF

*Claude drafted the structure and the "Checked by Claude" and "Not checked" entries from what it actually ran on 2026-12-13/14. **Signing is Atharva's alone. Status: WITHHELD (not yet reviewed by Atharva).***

## Checked, and how

| What | How | By | Result |
| :--- | :--- | :--- | :--- |
| Unit tests | `python -m unittest discover -s tests -t .` | Claude | 25/25 OK before review; 34/34 after the review fixes (`out/evidence/tests.txt`) |
| Contract and tests existed before the code | `git log --oneline -- CONTRACT.md tests/ sf/` (`ecef57f` before `f8b6d76`) | Claude | yes |
| Catalogue set aside before any suite | `faults/catalogue.json` in `1cb811f`, before `sf/` | Claude | yes |
| Held-out not read before the heuristic fix | `853e38b` (fix) before `747001c` (first `sf.evaluate`) | Claude | yes |
| The evaluation can say no | `sf.evaluate` on the heuristic suite | Claude | 1/8 held-out |
| The gate refuses tampering | FC06–FC08, FC11; `ExportGate` tests | Claude | refused in each |
| The exported SQL runs in dbt | scratch copy, **fixture** approval, `dbt build` | Claude | dev 8/8 PASS; held-out 3 FAIL |
| Data slices are reproducible | `make_data.py` run twice | Claude | identical SHA-256 |
| Review findings 1–6 fixed | 9 regression tests committed failing (`c7a14d2`), then fixed; the reviewer's repro scripts re-run on the fixed code in a scratch copy | Claude | 34/34 OK; injection, template escape, case-variant path and duplicate ids refused; type errors logged as `rejected-invalid` |
| Film-feedback additions | tests committed first (`29efd5a`), then code (`7e84694`); 10-seed evaluation and `sf.explain` run on the v2 suite | Claude | 44/44 OK; 16/16 faults detectable; pitch targets not met |
| Audit round 2 fixes | failing tests `87f3d85`, fixes `259a51a`; 10-seed eval and explain re-run on v2 | Claude | 64/64 OK; numbers unchanged |
| MCP server | tests first (`6bd8c0b`), code (`1b2177d`); scripted MCP client over stdio | Claude | 78/78 OK; 4 tools, dev only, approve refused (`out/evidence/mcp-e2e-20261217.txt`) |
| *TODO-ATHARVA: re-run the tests, the loop and the evaluation yourself and record the outputs here* | | Atharva | |

## Not checked

- **Any real model output.** The claude proposer has never produced a reply (the CLI's sign-in had expired). Its parsing is tested on hand-written strings only.
- **Who is typing at `sf.approve`.** `--approver` is self-asserted, and nothing authenticates the person.
- **A real human approval and export.** `approvals/` is empty. The export path was exercised only with fixture approvals in scratch copies.
- **The reserve slice.** No person has read it. Code did, once: before the fix for finding 7, FC08 re-scored a suite on it in a temp folder, and that output was discarded. A draft profile of Jan 16–31 was seen in aggregate.
- **Type checking of expressions.** The validator checks tokens, not types. A wrongly typed expression is caught only when DuckDB runs it.
- **The reserve ledger as a lock.** It is a file anyone can delete.
- **Another machine, OS or Python version.** Only this Mac (Python 3.12.7, duckdb 1.5.6) was used. A fresh `pip install` of duckdb 1.5.6 was not tested; the existing October venv was used.
- **Whether DuckDB float rounding could change counts across versions**, which would trip E3 on a legitimate export.
- **The `max_seconds` budget under a slow model.** Only the iteration, test, invalid and plateau limits were exercised by tests.
- **Whether the fault catalogue resembles real-world TLC faults.** It was written from general knowledge, not from TLC incident data.
- **The reviewer's findings beyond what is recorded in [AUDIT_NOTE.md](AUDIT_NOTE.md).**

## What I am not claiming

- That any generated suite catches real faults. The only generated suite scores 1/8 on held-out faults.
- That Claude, as a proposer, beats the heuristic. That comparison has not been run.
- That the slices are clean data. They are real records with real quirks.
- That 8 held-out faults give a precise rate. The interval is [0.02, 0.47].

## Decision

*TODO-ATHARVA:*

- [ ] **Signed**: name, date, and what you re-ran.
- [ ] **Withheld**, and why.
