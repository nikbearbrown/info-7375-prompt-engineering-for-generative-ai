# Submission — Job-Search Agent 5

*Prepared by Claude Code on 2026-12-13 at 19:05 ET, **before** the final commit and push. When this file was written, nothing in this folder had been pushed or submitted. The pushed commit hash goes in Canvas, because a commit cannot contain its own hash.*

| | |
|---|---|
| Course | INFO 7375, Prompt Engineering for Generative AI, Fall 2026 |
| Assignment | Job-Search Agent 5 — The Gate, the Register, and the Supervised Run (due 2026-12-13, 11:59 pm ET) |
| Student | Yash Saraf (GitHub: `iyashsaraf`) |
| Repository | <https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai>, branch `main` |
| Folder | [`fall-2026/yash-s/js5-gate-register-run/`](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/yash-s/js5-gate-register-run) |
| Final commit | The latest commit touching this folder on `main` after my push. Its full hash is recorded in Canvas (`git log -1 --format=%H -- fall-2026/yash-s/js5-gate-register-run`) |
| Canvas file | `Saraf_Yash_INFO7375_JS5.zip`, built from the pushed commit with `git archive`, so it holds only committed files |
| Language | Python 3, standard library only; run on Python 3.9.6 and 3.13.5 (macOS) |
| Decision and sign-off | **NARROW**; signed by Yash Saraf on 2026-12-13 ([SIGNOFF.md](SIGNOFF.md), [transfer-reflection](packet/transfer-reflection.md)) |

## Where each part of the brief is

| Brief | Where |
|---|---|
| `README.md`: language, toolchain, exact commands, what ran | [README.md](README.md) |
| `APPROVAL.md`, written before the gate, plus the gate code and tests | [APPROVAL.md](APPROVAL.md) (committed before the code, [C01](claims/CLAIM-GRAPH.md)); `gate.py`, `approve.py`, `fingerprint.py`, `proposal.py`, `pause.py`; [`tests/`](tests/), [`wrong_versions.py`](wrong_versions.py) |
| Fingerprint; refusal, deferral and escalation; evaluation set and skip rate; attention budget | [APPROVAL.md](APPROVAL.md) §1–§7; [evaluation/](evaluation/) ([results](evaluation/results.json)); [evidence.md](packet/evidence.md) §3–§5 |
| `REGISTER.md` | [REGISTER.md](REGISTER.md) (with dated corrections of 2026-12-13) |
| The controlled-failure record | [pre-mortem.md](packet/pre-mortem.md) (prediction, Results, dated correction); [`demo/controlled-failure/`](demo/controlled-failure/); [`checks/pm1-trigger-2026-12-13/`](checks/pm1-trigger-2026-12-13/), [`checks/pm1-recovery-2026-12-13/`](checks/pm1-recovery-2026-12-13/) |
| The claim-to-evidence graph, with the orphan claim removed | [claims/CLAIM-GRAPH.md](claims/CLAIM-GRAPH.md), [claims/orphan-removed.md](claims/orphan-removed.md) |
| The ten-document packet | [brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md) |
| The audit note with the Gap Account | [packet/audit-note.md](packet/audit-note.md); the review: [verbatim response](review/independent-review-2026-12-13.response.md), [metadata](review/independent-review-2026-12-13.meta.json), [factual check](review/REVIEW-CHECK.md) |
| The decision and transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md) |
| The sign-off | [SIGNOFF.md](SIGNOFF.md) |
| `SOURCES.md` | [SOURCES.md](SOURCES.md) |
| `FRICTIONAL.md` | [FRICTIONAL.md](FRICTIONAL.md) |

## Evidence of what ran

Each run's checks are in a dated folder under [`checks/`](checks/). The final pre-submission audit is in [`checks/submission-audit-2026-12-13/`](checks/submission-audit-2026-12-13/): the offline tests and planted wrong versions on both Pythons, the claim graph and link checks, the privacy scan, and the comparison of every protected record with the commit that first recorded it.

## How to run it

These commands are offline; no request is made:

```bash
cd fall-2026/yash-s/js5-gate-register-run
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python3 wrong_versions.py
PYTHONDONTWRITEBYTECODE=1 python3 claim_graph_check.py --report packet/evidence.md packet/artifact.md README.md packet/transfer-reflection.md SIGNOFF.md
PYTHONDONTWRITEBYTECODE=1 python3 link_check.py
```

The live and record-writing commands (the live run, `approve.py`, `gate.py apply --live`, the PM1 demonstration and the review runner) are listed in the [README](README.md). Each was run once, under supervision.

## Known limits, disclosed and not fixed

- **The shortlist is not maintained** after an item is added (review F4).
- **The authorization patterns miss four tested phrasings** (F2).
- **P7 keeps no raw evidence** (F8).
- **A hand-deleted pause resumes without a record** (F10).
- **The contest route is incomplete** (F13).

Details are in [the README's known limits](README.md#known-limits-unresolved) and [APPROVAL.md §8](APPROVAL.md).

## Not included

- **No real résumé:** the persona, Priya Nair, is fictional.
- **No credentials, contacts or conversation transcripts.**
- **No raw review session log:** `review/local-only/` is git-ignored, so it is not in the repository or the zip.
