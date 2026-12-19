# SIGN-OFF

*Claude drafted the structure and the "Checked by Claude" and "Not checked" entries from what it actually ran on 2026-12-13/14. **Signing is Atharva's alone. Status: SIGNED by Atharva on 2026-12-19 (see Decision).***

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
| Unit tests | `python -m unittest discover -s tests -t .` in the project folder, `.venv` active, 2026-12-19 | Atharva | `Ran 78 tests in 4.168s`, `OK` (three expected `error:` lines from error-path tests). A first attempt without the venv active failed to import duckdb and mcp; that run does not count |

## Not checked

### Atharva

* I did not check the 16 detectability oracles (`faults/oracles.json`) one by one against their fault definitions; I relied on the automated oracle run and inspected the worked examples in `sf.explain`.
* I did not review `sf/`, `tests/`, or the MCP server code line by line.
* I have not tested the MCP server live from Claude Code (README step 9).
* I did not run the `claude` CLI proposer (no live model-proposed suite was generated; all loop evaluations used the deterministic heuristic proposer).

### Claude

- **Any real model output.** The claude proposer has never produced a reply (the CLI's sign-in had expired). Its parsing is tested on hand-written strings only.
- **Who is typing at `sf.approve`.** `--approver` is self-asserted, and nothing authenticates the person.
- **Who approved, beyond the record.** Two real decisions are in `approvals/approvals.jsonl` (Atharva's reject `7e1fba3`, approve `3d5dc91`), and the approved suite was exported. Nothing proves who typed them (see the line above).
- **The reserve slice before its one read.** It was read once, by Atharva's `--reserve` run (`9059e83`), with no prediction committed first. Before the fix for finding 7, FC08 had also re-scored a suite on it in a temp folder; that output was discarded and no person saw it.
- **Type checking of expressions.** The validator checks tokens, not types. A wrongly typed expression is caught only when DuckDB runs it.
- **The reserve ledger as a lock.** It is a file anyone can delete.
- **Another machine, OS or Python version.** Claude built and tested on this Mac (Python 3.12.7), with fresh-clone installs on Dec 15 and Dec 17 (`out/evidence/dryrun-20261217.txt`). Others ran it from the README: two AI-only checks on Linux (Python 3.12.3 and 3.13.18, Dec 18 and 19) and the Claude Code–assisted stranger run on a friend's Mac (macOS 27.2.1, Python 3.13.7, Dec 19). Not tried: Windows, Python 3.10 or 3.11, or any run where a person typed every command by hand.
- **Whether DuckDB float rounding could change counts across versions**, which would trip E3 on a legitimate export.
- **The `max_seconds` budget under a slow model.** Only the iteration, test, invalid and plateau limits were exercised by tests.
- **Whether the fault catalogue resembles real-world TLC faults.** It was written from general knowledge, not from TLC incident data.
- **The reviewer's findings beyond what is recorded in [AUDIT_NOTE.md](AUDIT_NOTE.md).**
- **The MCP server from a real AI client.** It was checked by 13 tests and a scripted MCP client (`out/evidence/mcp-e2e-20261217.txt`), not from Claude Desktop or Claude Code, and only with `mcp` 2.3.0. The MCP code was not reviewed by an independent reviewer.

## What I am not claiming

- That any generated suite catches real faults. The unrevised generated suite scores 1/8 on held-out faults; after Atharva's revision, 5/8 on the reserve slice with 3/29 noisy tests, measured on a different slice, and the targets are still not met.
- That Claude, as a proposer, beats the heuristic. That comparison has not been run.
- That the slices are clean data. They are real records with real quirks.
- That 8 held-out faults give a precise rate. The interval is [0.02, 0.47].

## Decision

- [x] **Signed**
- [ ] **Withheld**

* Name: Atharva Chonkar
* Date: December 19, 2026 (re-confirmed on December 19, 2026, after the final doc fixes: packet 09, DRIVERS_SEAT and SOURCES status lines)
* Re-ran: `78 tests OK` in `4.168s` (Dec 19, 2026, `.venv` active; three expected `error:` lines from error-path tests)
* Status: Signed
