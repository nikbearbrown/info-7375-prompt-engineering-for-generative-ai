# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

Riya Kapadnis · INFO 7375 · Fall 2026 · Assignment JS5 · 2026-12-13

**Started from:** my JS4 agent (`../js4-plan-evidence-memory/`, its allow-list policy and board adapters) and my JS3
filter v1.1 (`../js3-filter-tool-score/`). Both are **imported, not copied** (`js5/paths.py`). Fictional persona:
**Arya Sahni**. No Madison or Reallocation Engine code; no real résumé. Who did what: [SOURCES.md](SOURCES.md).

## Where each deliverable is

| The brief asks for | Here |
|---|---|
| APPROVAL.md before the gate: proposal, predicate, fingerprint, refuse/defer/escalate, eval set, attention budget | [APPROVAL.md](APPROVAL.md) (committed `0dd8c67` before any gate code); later findings in [FINDINGS.md](FINDINGS.md), never edited in |
| Gate code and tests | [`js5/gate.py`](js5/gate.py), [`tests/test_gate.py`](tests/test_gate.py) (29 tests), [`tools/check_wrong_versions.py`](tools/check_wrong_versions.py) (5 wrong versions, all caught) |
| A fingerprint demo: change one posting | the controlled failure, [packet/07-evidence.md §3](packet/07-evidence.md) |
| Evaluation set that can embarrass the proposal; skip rate; trying to fool my agent | [evalset/RESULTS.md](evalset/RESULTS.md) (21 cases, my blind labels frozen `06bbfad` before the eval; 11/21 match, 7 fooled); live skip rate **97.15%** (2,522 of 2,596), [`runs/20261213T215356Z-live/summary.json`](runs/20261213T215356Z-live/summary.json) |
| REGISTER.md | [REGISTER.md](REGISTER.md) |
| Controlled failure: predicted, triggered, independent check, reviewed recovery | prediction [APPROVAL.md §8](APPROVAL.md) / [packet/06](packet/06-premortem.md); record [packet/07 §3](packet/07-evidence.md); files `runs/20261213T215356Z-live/controlled-failure/` |
| Claim-to-evidence graph, orphan removed | [CLAIMS.md](CLAIMS.md) |
| The ten-document packet | [packet/](packet/) `01-brief` … `10-transfer-reflection` |
| Audit note with the Gap Account | [packet/09-audit-note.md](packet/09-audit-note.md); review prompt, predictions and raw response in [review/](review/) |
| Decision and transfer reflection | [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md): **NARROW** |
| Sign-off | [SIGNOFF.md](SIGNOFF.md) |
| SOURCES.md, FRICTIONAL.md | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Language and toolchain

- **Python 3.13.7**, standard library only (json, gzip, hashlib, os, re, threading, urllib, unittest, difflib).
- macOS live HTTPS needs `SSL_CERT_FILE=$(python3 -m certifi)` (found in JS1).
- **Claude Code 2.1.345**: the session that wrote the code with me and ran the offline steps, and one headless
  read-only `claude -p` review of the packet. **The agent itself makes 0 model calls.**
- Network: GET over https only, to `boards-api.greenhouse.io` and `api.ashbyhq.com` (JS4 `policy.py`). The agent
  never applies, emails, messages, or logs in; there is no code path for any of these.

## Exact commands

Run from this folder (`fall-2026/riya-k/js5-gate-register-run/`). The JS3 and JS4 folders must sit beside it.

```bash
# offline, no network
python3 -m unittest discover -s tests -v          # 29 tests (1 expected failure = known gap F2)
python3 tools/check_wrong_versions.py              # each wrong version must fail a test
python3 -m js5.cli eval                            # eval set vs my frozen labels (refuses if labels.sha256 differs)

# the supervised run (live steps need the SSL line)
SSL_CERT_FILE=$(python3 -m certifi) python3 -m js5.cli fetch --label live          # 4 GETs -> runs/<run_id>/
python3 -m js5.cli propose --run <run_id>          # evaluate, freeze proposal + fingerprint, write review-sheet.html
# open runs/<run_id>/review-sheet.html, decide, download the record into state/decisions/
SSL_CERT_FILE=$(python3 -m certifi) python3 -m js5.cli recheck --run <run_id> --live
python3 -m js5.cli apply --run <run_id> --decision state/decisions/<file> --recheck runs/<run_id>/recheck-<ts>.json
python3 -m js5.cli revoke --decision-id <id> --by "Riya Kapadnis" --why "..."

# the controlled failure, offline from saved bodies (writes only to /tmp)
python3 tools/stage_failure.py --src runs/20261213T215356Z-live/recheck-20261213T221456Z-raw --dst /tmp/js5-cf \
    --board ashby:openai --id 5dce6671-9aa8-4c49-b263-b175a2a927f8
python3 tools/rehash.py --proposal runs/20261213T215356Z-live/proposal.json \
    --before runs/20261213T215356Z-live/raw --after /tmp/js5-cf       # exit 1, 1 of 10 CHANGED
```

`apply` exit codes: 0 approve (wrote), 2 refuse or defer (wrote nothing). `apply` writes into `state/`; to try it
without touching the record, copy this folder first.

## What ran

| When (UTC) | Who | Kind | Result |
|---|---|---|---|
| 2026-12-13 ~20:30 → 21:06 (first download), 21:52 (second) | me | human, blind | eval labels; re-check of my 5 escalates; frozen right after 21:52 |
| 21:52 | Claude Code, in my session | offline | eval: 11/21 match |
| **21:53:56** | **me, in my terminal** | **live** | fetch: 2,596 postings, 4 × HTTP 200 |
| 21:54:17 | Claude Code | deterministic | proposal frozen, fingerprint `1543b5df…`, expires 2026-12-14 21:54:17 |
| 22:11:09 → 22:14:23 | me | human | review (on the sheet rebuilt after F6): approve, 1 keep |
| 22:14:56 | Claude Code | **live** | re-check: 10/10 listed, unchanged |
| 22:15:08 | Claude Code | **SEEDED** | controlled failure: gate refused, rehash CHANGED, nothing written |
| 22:17:21 → 22:18:26 | me | human | recovery review (SEEDED proposal `0eba2e8c…`): changed item → drop |
| 22:18:46 / 22:18:47 | Claude Code | deterministic | recovery list (SEEDED, 0 keep); **real list written, 1 keep**; replay refused |
| 22:29:27 → 22:31:46 | headless `claude -p` | live Claude, read-only | packet review, 6 findings |

Also disclosed in SOURCES.md: one offline smoke test on 2026-12-11 in a scratch folder outside the repo, using a copy
of JS4's 2026-12-01 bodies. Nothing else ran.

## Folder map

| Path | What |
|---|---|
| `js5/` | `gate.py` (proposal, fingerprint, budget, predicate, the only write), `agent.py` (keep/skip/defer/escalate per posting), `recheck.py`, `boards.py`, `sheet.py` (review page), `evalset.py`, `cli.py`, `paths.py` |
| `tests/` | `test_gate.py` |
| `tools/` | `make_evalset.py`, `stage_failure.py` (SEEDED), `rehash.py` (independent check), `check_wrong_versions.py` |
| `evalset/` | `cases.json`, `label-sheet.html`, `labels.json` + `labels.sha256` (frozen), `labels-first-download.json`, `RESULTS.md` |
| `runs/20261213T215356Z-live/` | `raw/`, `fetch.json`, `evaluated.jsonl.gz`, `proposal.json`, `summary.json`, review sheets, re-check, `controlled-failure/`, apply outputs |
| `runs/20261213T215356Z-live-SEEDED-recovery/` | the recovery proposal (SEEDED) |
| `state/` | `decisions/` (my records), `used/` (consumed decision ids), `approved/` (the lists), `gate-log.jsonl` |
| `review/` | the Claude review: prompt, my predictions, raw JSON, times |
| `packet/` | the ten documents |

No credentials, no caches, no real résumé. Posting data comes from public APIs. The persona is fictional.
