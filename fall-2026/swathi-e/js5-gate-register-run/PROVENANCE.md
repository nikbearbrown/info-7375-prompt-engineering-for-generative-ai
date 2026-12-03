# PROVENANCE — files reused from JS4

**Source:** commit `07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f` (the final JS4 commit, branch `js4-plan-evidence-memory-swathi-e`), read with `git show <commit>:<path>`. The JS4 working tree and the JS4 folder were not changed.

Only the files the JS5 gate needs to re-derive the November 28 filter verdicts offline were copied: `agent/filter_adapter.py`, the JS3 filter copy in `agent/js3/`, and the two package files they need to import. No JS4 check (`agent/checks/`), run, memory or policy module was copied.

| Source path (at `07bf7f9a`, under `fall-2026/swathi-e/js4-plan-evidence-memory/`) | Source sha256 | Destination path (under `fall-2026/swathi-e/js5-gate-register-run/`) | Destination sha256 | Status |
|---|---|---|---|---|
| `agent/__init__.py` | `2eb2c9dd5c447bb8c6fff826ba767d94ef33279812e0429296ddbb6d4f028af0` | `agent/__init__.py` | `2eb2c9dd5c447bb8c6fff826ba767d94ef33279812e0429296ddbb6d4f028af0` | copied unchanged |
| `agent/filter_adapter.py` | `e6bb0a5f6131ce602dbbbf192f39e916be08aa36003b0513442ad116a337a172` | `agent/filter_adapter.py` | `e6bb0a5f6131ce602dbbbf192f39e916be08aa36003b0513442ad116a337a172` | copied unchanged |
| `agent/js3/__init__.py` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` | `agent/js3/__init__.py` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` | copied unchanged |
| `agent/js3/job_filter.py` | `203c17cb6951797cb5d9475034d10d9bd931d8dc2798f4242fed9b20500d7b8f` | `agent/js3/job_filter.py` | `203c17cb6951797cb5d9475034d10d9bd931d8dc2798f4242fed9b20500d7b8f` | copied unchanged |
| `agent/js3/parsers.py` | `bc922b06ac39d0a8182c7a2ccb1562fc9dfe408cff3ac9a47a981223e85471d3` | `agent/js3/parsers.py` | `bc922b06ac39d0a8182c7a2ccb1562fc9dfe408cff3ac9a47a981223e85471d3` | copied unchanged |
| `agent/js3/rule.py` | `0135ad68fa9bade48afb51d80408c89c749c1c29a21675193d37b20ee4ab4ef8` | `agent/js3/rule.py` | `0135ad68fa9bade48afb51d80408c89c749c1c29a21675193d37b20ee4ab4ef8` | copied unchanged |
| `agent/js3/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | `agent/js3/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | copied unchanged |

## Notes on the copied files

- The `agent/js3/` files came into JS4 from JS3 commit `c2e624eed28e441adfd9d7fce69168f7247529b0`; JS4's `PROVENANCE.md` records that history, including JS4's import-only change to `job_filter.py`. No rule, pattern, weight or threshold has been changed since, and R6 is reused unchanged (APPROVAL.md section 5.4).
- The package docstrings in `agent/__init__.py` and `agent/js3/__init__.py` still describe JS4 (for example `agent/checks/` and PLAN.md v2.3). They are kept unchanged so the copies stay byte-identical; JS5 does not contain those modules.
- `rule.judge()` imports a `persona` module lazily. `job_filter.evaluate()` never calls `judge()`, so no persona module was copied.

## Derived record

`evidence/run-records/nov28-run-record.json` was derived offline, with sockets blocked, by running these copied files on the two local November 28 listing responses (JS4 run `c7-live-2026-11-28`). Those raw files stay local and are not copied into JS5 (REGISTER.md section 1). The per-posting K2 and K3 results are the outcomes JS4 already recorded in `state/state.json` at `07bf7f9a`, not new checks.
