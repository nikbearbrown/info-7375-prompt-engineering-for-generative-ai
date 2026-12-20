# Job-Search Agent 5 — the gate, the register, and the supervised run

Arundhati K · INFO 7375 · fictional persona Rohan Desai · **nothing here applies, emails, messages, logs in or opens a URL.**

## Language and toolchain
Python 3 standard library only (run here on Python 3.15.2, macOS). No packages, no API keys, no model calls in the code.
Network: HTTP GET to `boards-api.greenhouse.io` and `api.ashbyhq.com` only (allow-list in `jsagent4/collect.py`).

## Exact commands (run from this folder)
```bash
python3 -m unittest discover -s tests          # 64 offline tests
python3 run.py collect --date YYYY-MM-DD       # LIVE fetch, 3 boards, 3 requests
python3 run.py propose --date YYYY-MM-DD       # add --seeded for saved data; writes out/proposals/<fp8>.json + .md
python3 run.py show out/proposals/<fp8>.json   # review sheet + decisions on record
python3 run.py decide out/proposals/<fp8>.json --decision approve|refuse|defer|escalate --as arundhati-k --note "..."
                                               # a person types the fingerprint prefix at a terminal
python3 run.py act out/proposals/<fp8>.json    # G1-G6, then a LIVE GET per item: live (G5) + text unchanged (G7); exit 2 if blocked
python3 evidence/review/repro_findings.py        # review findings F1, F2, F8b, offline
python3 run.py eval --tag NAME                 # eval/cases.json with LIVE C-LIVE
python3 -m jsagent5.survey_workplace 2026-12-11
python3 -m jsagent5.claim_graph                # regenerates CLAIM-GRAPH.md from the records
python3 -m jsagent5.check_links                # opens every packet link, checks its phrase; runs validate_packet
```

## What ran (2026-12-11; past tense = recorded in the file named)
| when (UTC) | what | label | record |
|---|---|---|---|
| 19:21 | gate tests before the gate existed: ImportError | offline | `evidence/logs/02-gate-tests-before-code.txt` |
| 19:24 | evaluation run 1: 18/20 skipped | cases from SEEDED snapshots, C-LIVE LIVE | `evidence/eval/eval-2026-12-11-run1.*` |
| 19:25 | evaluation run 2: 17/20 skipped, fooled by url-1 | same | `evidence/eval/eval-2026-12-11-run2.*` |
| 19:34:01 | Arundhati approved SEEDED proposal 7e13f1dd at her terminal | human | `approvals/approvals.jsonl` |
| 19:34 | act → BLOCKED: stripe:8421434 404 (controlled failure) | LIVE check | `evidence/runs/02-trigger-act-7e13f1dd.txt` |
| 19:34 | LIVE collect 1,050 postings → proposal 42d3d934 | LIVE | `evidence/runs/03-recovery-collect-propose.txt` |
| 19:34 | act on 42d3d934 with the old yes → BLOCKED | — | `evidence/runs/04-old-yes-does-not-carry-over.txt` |
| 19:43:08 | Arundhati DEFERRED 42d3d934 | human | `approvals/approvals.jsonl` |
| 19:43 | act → BLOCKED (latest decision defer) | — | `evidence/runs/05-after-defer.txt` |
| ~19:36–19:39 | workplace survey v1 then v2 on 1,050 postings | saved LIVE snapshot | `evidence/workplace/` |
| ~20:05 | read-only Claude review, 8 findings | fresh subagent | `evidence/review/01-claude-review-2026-12-11.md` |
| ~21:20 | Arundhati reproduced F1, F2, F8b | offline, SYNTHETIC | `evidence/review/02-my-reproduction.txt` |
| 21:33 | tests for the fix, before the fix: 5 fail | offline | `evidence/logs/08-review-fix-tests-before.txt` |
| 21:34 | fix (G6 URL host, G7 text re-check, case-sensitive acronyms): 64 OK | offline | `evidence/logs/09-tests-after-review-fix.txt` |
| 21:34 | live text hash == snapshot hash, 2 postings | LIVE, 2 GETs | `evidence/runs/07-live-text-hash-matches-snapshot.txt` |
| 21:34 | reproduction after the fix: 3 × not reproduced | offline | `evidence/review/03-reproduction-after-fix.txt` |
| 21:35 | evaluation run 3: 18/20 skipped, fooled by none | cases SEEDED, C-LIVE LIVE | `evidence/eval/eval-2026-12-11-run3-after-review-fix.*` |

Commands marked "run by Claude Code" in the logs were run by Claude Code (claude-opus-5-5); every decision was typed by Arundhati.

## Deliverables
| brief item | file |
|---|---|
| APPROVAL.md + gate code + tests | [APPROVAL.md](APPROVAL.md "Revisions"), `jsagent5/gate.py`, `tests/test_gate.py` |
| evaluation set + skip rate | `eval/cases.json`, [run 2](evidence/eval/eval-2026-12-11-run2.md "skip rate") |
| REGISTER.md | [REGISTER.md](REGISTER.md "Data") |
| controlled-failure record | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md "Casebook") |
| claim-to-evidence graph | [CLAIM-GRAPH.md](CLAIM-GRAPH.md "Orphan removed") |
| ten-document packet | [packet/](packet/brief.md "Packet document 1/10") |
| audit note + Gap Account | [packet/audit-note.md](packet/audit-note.md "Gap Account") |
| decision + transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md "Decision") |
| sign-off | [SIGNOFF.md](SIGNOFF.md "Signed or withheld") |
| SOURCES / FRICTIONAL | [SOURCES.md](SOURCES.md "Other AI tools"), [FRICTIONAL.md](FRICTIONAL.md "FRICTIONAL") |

Left out on purpose: caches, credentials (none exist), my real résumé, browser screenshots (they show personal tabs).
