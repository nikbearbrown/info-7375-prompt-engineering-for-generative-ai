# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

Saloni M · INFO 7375 · Fall 2026 · Chapters 13–15 · built and run 2026-12-13 (times UTC).

**Started from:** my Job-Search Agent 4 (`../js4-plan-evidence-memory/`): collection, the JS3 filter
(FILTER.md v1.0), JS4 liveness and the policy are copied into `js5/` (SOURCES.md lists each file).
Fictional persona Priya Nair (JS1). The agent never applies, emails, messages or logs in.

> **Status (2026-12-13, 20:04 ET):** the gate decisions, the controlled failure and its recovery are done,
> and a 3-posting tracker was exported after A9 (C15, C16 supported). Still open: the choices in
> APPROVAL §8, the audit predictions and judgments, the Gap Account, the decision, FRICTIONAL.md and the sign-off.
> `python3 -m js5.packet_check` lists every part still waiting for me.

| Read this | For |
|---|---|
| [APPROVAL.md](APPROVAL.md) | Step 1: the gate. Proposal, fingerprint, predicate A1–A9, refuse/defer/escalate, evaluation set, attention budget; §10 changes; §11 skip rate and the attempt to fool the agent |
| [REGISTER.md](REGISTER.md) | Step 2: data, owners, never-list, people and consent, the deferral case |
| [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) | Step 3: the controlled failure, predicted, triggered, caught, recovered |
| [CLAIMS.md](CLAIMS.md) | Step 3: the claim-to-evidence graph and the orphan claim removed |
| [packet/](packet/brief.md) | Step 3: the ten documents ([brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface-map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md)) |
| [SIGNOFF.md](SIGNOFF.md) | Step 4 |
| [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) | what came from where · my log |

## Language and toolchain

- **Python 3.13.5**, standard library only. No `pip install`, no API key.
- **Claude Code CLI 2.0.20** (`claude -p`, model `claude-sonnet-5-5`, override with `CLAUDE_MODEL`):
  used only by `scripts/draft_report.py` and `scripts/review_packet.py`. The gate, the checks and the
  evaluation never call a model.
- macOS (Darwin 25.5), zsh. Built with Claude Code (desktop app, Claude Opus 5.5).

## Exact commands

```sh
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/saloni-m/js5-gate-register-run

# offline
python3 -m unittest discover -s tests -t . -v        # 42 tests, < 1 s
python3 scripts/wrong_versions.py                    # 6 deliberately wrong gates: are they caught?
python3 -m js5.evaluate --offline                    # evaluation set, dead cases from JS4's record
python3 -m js5.claims_check                          # the claim graph, recomputed from the records
python3 -m js5.packet_check --links                  # ten files, links resolve, link claims hold
python3 scripts/fingerprint_demo.py out/proposals/P-20261213T151540Z-live2-1.json

# live (public GETs, three hosts)
python3 scripts/build_eval_set.py                    # rebuild eval/eval_set.json (no network)
python3 -m js5.evaluate                              # 10 fresh GETs for the dead postings
python3 -m js5.propose [--exclude <uid> ...] [--label <name>]

# the gate (a person)
python3 -m js5.gate show   out/proposals/<id>.json
python3 -m js5.gate decide out/proposals/<id>.json --decision approve|refuse|defer|escalate \
                           --by "Saloni M" --reviewed <first 12 chars of the fingerprint> --reason "<why>"
python3 -m js5.gate verify out/approvals/<record>.json
python3 -m js5.gate revoke out/approvals/<record>.json --by "Saloni M" --reason "<why>"
python3 -m js5.act export  out/approvals/<record>.json     # A9 first; tracker only if it passes

# the supervised run
python3 scripts/controlled_failure.py out/approvals/<record>.json   # needs the committed prediction
python3 scripts/draft_report.py <run dir> <eval results> <proposal> # 1 Claude call
python3 scripts/review_packet.py                                    # needs committed predictions; 1 Claude call
python3 -m js5.retention [--delete] [--purge-all]                   # dry run unless --delete
touch config/PAUSED                                                  # pause: nothing proposes, nothing counts
```

## What ran (2026-12-13 UTC)

| when | what | result | evidence |
|---|---|---|---|
| before code | APPROVAL.md committed alone | — | `7e87c7f1` |
| 15:14:09 | evaluation (rules 1.0/1.0) | 111 cases, 75.68% skipped, 13 leaks, 10/10 dead confirmed 404 | `out/eval/results-20261213T151409Z.json` |
| 15:14:16 | live proposal | 1,769 evaluated, 97.40% skipped; review sheet showed 2 defects | `out/runs/20261213T151416Z-live/` |
| after it | eligibility v1.1, round-robin ties, A8 rules check | v1.0 proposal now refused | APPROVAL §10 |
| 15:15:40 | evaluation (1.0/1.1) and live proposal | 76.58% / 97.46% skipped; gate outcome **escalate** (1 "case-by-case" item) | `out/eval/results-20261213T151540Z.json`, `out/runs/20261213T151540Z-live2/` |
| 15:18:00 | fingerprint demo | a changed title, text or removed item stops the old yes; a score change does not | `out/demo/` |
| 15:18:21 | Claude draft report, traced | 1 orphan claim removed | `out/claims/`, CLAIMS §3 |
| 15:19:37 | wrong versions | 6 of 6 caught | `out/demo/wrong-versions-*.json` |
| pending | my decisions, controlled failure, export, review | — | packet/plan.md P5–P10 |

## Contents

`js5/` code · `tests/` tests · `config/` rules, owners, budgets (only I edit them) · `eval/` evaluation
set · `scripts/` demo, failure, review, report · `prompts/` the two Claude prompts · `claims/` claims ·
`packet/` the ten documents · `out/` every run's records · `review/` the packet review.
Left out on purpose: caches, credentials, my real résumé.
