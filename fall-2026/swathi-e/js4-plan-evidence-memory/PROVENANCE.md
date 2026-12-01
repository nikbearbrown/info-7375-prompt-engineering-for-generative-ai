# PROVENANCE — files reused from JS3

**Date:** 2026-11-28  
**Copied by:** Claude Code (Opus 5.5), in step C4 part 1, at my request.  
**Source:** commit `c2e624eed28e441adfd9d7fce69168f7247529b0`, read with `git show <commit>:<path>`. The JS3 working tree and the JS3 folder were not read from or changed.

Only the files that `agent/filter_adapter.py` needs were copied: `job_filter.py` (the JS3 filter v1.1) and the modules it really uses. `parsers.py` maps a raw provider posting to the filter's input exactly as JS3 did (for example, Greenhouse `content` is unescaped once). `loop.py` was **not** copied: `job_filter.py` imported it only for one constant (`JS3_URLS`) that `evaluate()` never uses, and copying it would have brought in network, policy and persona code. `agent/checks/` imports none of these files (`tests/test_static.py`).

| Source path (at `c2e624e`) | Source sha256 | Destination path | Destination sha256 | Status |
|---|---|---|---|---|
| `fall-2026/swathi-e/js3-filter-tool-score/job_filter.py` | `df91822fcb1e73854764f6507515d8f315bc8a5538e825e62b5eb64811f7e4b2` | `agent/js3/job_filter.py` | `203c17cb6951797cb5d9475034d10d9bd931d8dc2798f4242fed9b20500d7b8f` | copied and modified |
| `fall-2026/swathi-e/js3-filter-tool-score/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | `agent/js3/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | copied unchanged |
| `fall-2026/swathi-e/js3-filter-tool-score/rule.py` | `0135ad68fa9bade48afb51d80408c89c749c1c29a21675193d37b20ee4ab4ef8` | `agent/js3/rule.py` | `0135ad68fa9bade48afb51d80408c89c749c1c29a21675193d37b20ee4ab4ef8` | copied unchanged |
| `fall-2026/swathi-e/js3-filter-tool-score/parsers.py` | `bc922b06ac39d0a8182c7a2ccb1562fc9dfe408cff3ac9a47a981223e85471d3` | `agent/js3/parsers.py` | `bc922b06ac39d0a8182c7a2ccb1562fc9dfe408cff3ac9a47a981223e85471d3` | copied unchanged |
| — | — | `agent/js3/__init__.py` | — | newly written (package docstring only) |
| — | — | `agent/run.py` | — | newly written in step C5 (2026-11-28): run script for S0-S7; extended in step C7a (2026-11-28) with Greenhouse live mode and `--dry-run`; extended in step C8 (2026-11-28) with the two-worker-demo mode; copies no JS3 code and imports the copied files only through `agent/filter_adapter.py` |

## Modification to `job_filter.py`

The imports were made relative to the `agent.js3` package, and the unused `loop` import and the `JS3_URLS` constant that depended on it were removed. No rule, pattern, weight or threshold was changed.

```diff
--- c2e624e:fall-2026/swathi-e/js3-filter-tool-score/job_filter.py
+++ agent/js3/job_filter.py
@@ -10,13 +10,11 @@
 """
 import re
 
-import descriptions
-import loop
-import rule
+from . import descriptions
+from . import rule
 
 VERSION = "v1.1"  # FILTER.md change log 2026-11-19
 SOURCE = f"filter {VERSION} (record)"
-JS3_URLS = {"greenhouse": loop.URLS["greenhouse"] + "?content=true", "ashby": loop.URLS["ashby"]}
 
 # R1 role (title), R2 "Analyst", R3 seniority (title)
 ROLE_TERMS = ("AI", "ML", "Machine Learning", "GenAI", "Data Engineer", "Data Engineering", "Data Scientist",
```

## Notes on the copied files

- `rule.py` keeps an unused function, `judge()`, that imports `persona` when called. `persona.py` was not copied; JS4 never calls `judge()`.
- Privacy check: the copied files contain no email address, phone number, credential or path. `descriptions.py` names the author by first name in a docstring ("Swathi's counts list"), and `rule.py` names the fictional persona Priya.
