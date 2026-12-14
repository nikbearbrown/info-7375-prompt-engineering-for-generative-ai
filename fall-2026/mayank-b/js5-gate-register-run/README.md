# Job-Search Agent 5: the gate, the register, and the supervised run

**Mayank Bhadrasen (mayank-b)** · INFO 7375 · Fall 2026 · Chapters 13–15 · 2026-12-10

## Executive summary

**What this is.** The job-search agent from JS1–JS4, with a human approval gate in front of the one thing it writes: a shortlist file.

1. **The gate** ([APPROVAL.md](APPROVAL.md), written before the code).
   - A yes is bound to the SHA-256 fingerprint of the exact proposal. It expires after 24 h, counts once, and the approver field must read exactly "Mayank Bhadrasen". The code checks the name, not the person: Mayank typed both approve commands himself ([notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt)), and nothing in the code can confirm who typed them.
   - At the moment of writing, separate code re-fetches every listed posting and recomputes the fingerprint.
   - Tests catch all three of Ch13's wrong versions.
2. **The register** ([REGISTER.md](REGISTER.md)): data labels, owners, the never-list, people and consent, a deferral case.
3. **The controlled failure** ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)). Predicted at CP1, triggered on 2026-12-10 when Mayank knowingly approved a list built from saved 2026-11-30 data.
   - The gate **refused**: 9 of the 63 listed postings were dead today.
   - Surprise: the 10 approved ones had changed only a bulk timestamp. That led to **the decision revised after testing** (APPROVAL §12 change 2).
   - Recovery: a fresh LIVE proposal, Mayank's review and approval, one write, and a refused second use.
4. **The claim-to-evidence graph** ([CLAIMS.md](CLAIMS.md)): 12 claims, each recomputed from the records by a script that imports no agent code. One orphan claim was removed and three were narrowed.
5. **The ten-document packet** ([packet/](packet/)), linked to JS1–JS4.
   - Audit note and Gap Account: [packet/audit-note.md](packet/audit-note.md).
   - The decision, **Defer** (Mayank, 2026-12-13): [packet/transfer-reflection.md](packet/transfer-reflection.md).
   - Reviewer (read-only, on frozen commit `d043da90`): 14 findings, each judged by Mayank: 5 revised, 8 acknowledged, 1 defended ([review/claude-review.md](review/claude-review.md)).
   - Sign-off: [SIGNOFF.md](SIGNOFF.md).

**Results (2026-12-10, LIVE).**
- 909 postings evaluated, 837 skipped (92.1%), 1 escalated (export control), 71 kept: 10 approved, 61 queued and not reviewed.
- JS5's own rules took 18 of the 89 postings JS4's filter kept off the list: 17 skipped, 1 escalated (corrected after review finding 13).
- Locked evaluation set: 9/10 as expected (K2 failed, as predicted before running); gate cases 11/11.

**Started from:**
- JS4 ([js4-plan-evidence-memory](../js4-plan-evidence-memory/)): the boards, the allow-list and the sponsorship rules.
- JS3 ([js3-filter-tool-score](../js3-filter-tool-score/)): the filter.
- JS2 ([js2-loop-tools-diff](../js2-loop-tools-diff/)): the human-approve pattern.
- JS1 ([js1-contract-and-watch](../js1-contract-and-watch/)): the never-list.
- The persona Priya Nair (fictional) from the Reallocation Engine.

## After submission (2026-12-14)
The graded commit is `5256575f`. After it, the review findings were worked through, with tests written first:
- SIMULATED approvals refused, cheap checks before any network request, the same-day crash and the future-date expiry fixed, a parser-free `raw_sha256` check, and no pre-filled confirm code ([APPROVAL §12 change 5](APPROVAL.md)).
- Budget 50 (change 3, Mayank's decision) and the "Recruiting" title rule (change 4, not yet confirmed by Mayank).
- A second evaluation set: 11/12, against 4/12 for an agent that skips everything.
- F1 re-run under the final gate ([CONTROLLED-FAILURE §10](CONTROLLED-FAILURE.md)).
- Status of each finding: [packet/audit-note.md](packet/audit-note.md).

## Language, toolchain, commands

- **Language and toolchain:** Python 3.9+ standard library only (it ran on `/usr/bin/python3` 3.9.6, macOS). No packages, no API key, no Claude call inside the agent.
- **What ran:** every command below ran on 2026-12-10 except `revoke`, which ran only in tests (review finding 8). The outputs are in `runs/`, `claims/` and `notes/`.

```bash
cd fall-2026/mayank-b/js5-gate-register-run
python3 -I -m unittest discover -s tests -t .         # 57 offline tests (40 at submission)
python3 -I scripts/wrong_versions.py                  # plants Ch13's 3 wrong versions; each must be caught
python3 -I scripts/recompute_claims.py                # recomputes every number in claims/REPORT.md
python3 -I scripts/check_links.py                     # every relative link in the packet resolves

python3 -I js5.py eval    --label <label>             # the locked evaluation set (about 10 live GETs)
python3 -I js5.py eval    --label <label> --set eval/EVAL_SET_v2.json   # second set, saved 2026-12-10 text, offline
python3 -I js5.py check   --proposal <P-id> --label <label>   # fresh check only: no decision, no write
python3 -I js5.py propose --mode live   --label <label>   # fetch 3 boards (+ the deliberate 404) and build a proposal
python3 -I js5.py propose --mode replay --label <label>   # the same from the saved 2026-11-30 data (REPLAYED)
python3 -I js5.py decide  --proposal <P-id> --outcome approve --approver "Mayank Bhadrasen" \
        --confirm <first 12 of fingerprint> --how "<words>" --recorded-by "<who typed it>"
python3 -I js5.py execute --decision <D-id> --label <label>   # the effect boundary: fresh check, predicate, one write
python3 -I js5.py revoke  --decision <D-id> --by "<name>" --reason "<why>"
```

## Where each part of the brief is

| Brief | File |
|---|---|
| APPROVAL.md + gate code + tests | [APPROVAL.md](APPROVAL.md), [src/js5/gate.py](src/js5/gate.py), [src/js5/execute.py](src/js5/execute.py), [src/js5/fresh.py](src/js5/fresh.py), [tests/](tests/) |
| Evaluation set that can embarrass the proposal; skip rate | [eval/EVAL_SET.json](eval/EVAL_SET.json) (locked at CP1), [runs/…eval-locked/eval-report.md](runs/2026-12-10T09-20-40Z-eval-locked/eval-report.md), [CLAIMS.md rows 4–7](CLAIMS.md) |
| Attention budget | [APPROVAL.md §6](APPROVAL.md) |
| REGISTER.md | [REGISTER.md](REGISTER.md) |
| Controlled failure | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md), [notes/F1-PREDICTION.md](notes/F1-PREDICTION.md) |
| Claim-to-evidence graph, orphan removed | [CLAIMS.md](CLAIMS.md), [claims/](claims/) |
| Ten-document packet | [packet/](packet/) |
| Audit note + Gap Account | [packet/audit-note.md](packet/audit-note.md) |
| Decision + transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md) |
| Sign-off | [SIGNOFF.md](SIGNOFF.md) |
| SOURCES, FRICTIONAL | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Privacy and boundaries
- Fictional persona only. No real résumé, contacts or tracker are in this folder.
- Public board APIs only, with an allow-list of two hosts, GET only.
- The agent never applies, emails, messages or logs in. It writes one local file, only through the gate.
- Claude Code session transcripts stay local; only excerpts Mayank approved are in `notes/`.
