# Check 1 with a planted error: 155 reported as 99 (PLANTED)

**Label: PLANTED.** One number was changed on purpose, in a **copy** of the committed Day 1 run (`f1a9ab2e`). The real `runs/`, `memory/` and `checks/` were only read. Their sha256s were the same before and after (`result.json`, `real_day1_files_unchanged: true`).

**When:** 2026-12-05 22:54:36–22:54:38 ET (2026-12-06 03:54:36–03:54:38 UTC), Python 3.13.5.

**Command** (from the JS4 folder):
```
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 day1_demos.py planted --work <empty scratch folder> --out demo/planted-summary-99
```

| Step | Result | File |
|---|---|---|
| Copy `runs/day1-2026-12-05/` and `memory/` (47 files) to a scratch folder | Every sha256 equals the committed file | `copy-manifest.json` |
| S12 on the **unchanged** copy | **PASSED, 0 problems** | `s12-unchanged-copy/checks.json` |
| Plant: `anthropic/summary.json` `counts.new` **155 → 99**. One line changes. `trace.jsonl` (S5: `"new": 155`), the raw listing and the other 46 files are unchanged | Only that file differs from Day 1 | `inputs/summary.diff`, `inputs/planted-summary.json`, `copy-manifest.json` |
| S12 on the **planted** copy | **FAILED, exactly 1 problem:** `anthropic: summary.counts.new = 99, recomputed 155 from the raw listing and postings.v1.json` | `s12-planted-copy/checks.json` |

S12 imports none of the agent's code. It recomputes `new` from the saved raw listing and memory version 1, not from the trace or the summary, so the planted number could not agree with itself.

**Why the copy itself is not committed:** a full copy is about 37 MB and differs from the committed Day 1 files in one line. `copy-manifest.json` lists every file's sha256 in Day 1 and in the copy. Running the command again rebuilds the copy from the committed files.
