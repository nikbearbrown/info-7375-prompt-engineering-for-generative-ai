# Two-date diff, greenhouse:databricks (SEEDED-REPLAY of two LIVE captures)

| | capture | originally observed (UTC) | by | ingested by JS4 (UTC) |
|---|---|---|---|---|
| from | `raw/js1_20261030T213823Z_greenhouse_databricks.json.gz` | 2026-10-30T21:38:24Z | JS1 agent.watch, LIVE run 20261030T213823Z_live | 2026-12-06T20:54:42Z |
| to | `raw/js2_20261110T232115022Z_01_greenhouse_databricks_a1.json.gz` | 2026-11-10T23:21:15Z | JS2 agent.loop, LIVE run 20261110T232115022Z_live | 2026-12-06T20:54:42Z |

Memory v0001 → v0002 (`v0002.parent_sha256` = sha256 of v0001's bytes: True).

| event | from memory | recomputed from the raw captures (js4/verify.py) | same ids |
|---|---|---|---|
| `present_in_both` | 827 | 827 | yes |
| `first_observed_by_watch` | 93 | 93 | yes |
| `absent_from_verified_complete_board` | 75 | 75 | yes |
| `relisted_on_board` | 0 | 0 | yes |

**E18: PASS.**

**Employer metadata (Claude's analysis; exhaustive by construction).** 15 of the 93 ids first observed on Nov 10 carry an employer `first_published` earlier than the Oct 30 capture. That establishes **nothing** about earlier observation by the watch, or about closing and reopening. Full list: `python -m js4.run reappearance`.
