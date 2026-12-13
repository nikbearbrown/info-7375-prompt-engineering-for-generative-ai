# Job-Search Agent 5 - the gate, the register, and the supervised run (Early Bird)

INFO 7375, Vrajesh Nasit (the persona in the data is fictional: Rohan Desai). Builds on JS1 to JS4 (JS4 commit `9fe7291`).
Python 3.13.3 on Windows 11, standard library only, no install step. The folder runs on its own except for the packet links into JS1 to JS4 (see the end).

**What is new in JS5:** a human approval gate (`gate/`), written after `APPROVAL.md` and test-first; an evaluation set that tries to embarrass the shortlist; a register of data and people; one controlled failure, predicted and then triggered; a claim-to-evidence graph; a ten-document packet with checked links; an audit by an independent reviewer.

## Run it (from this folder)

```
python -m unittest discover -s . -p "test_gate.py"                  # 48 tests, no network
python -m gate propose --day 2026-12-05 --out proposals/proposal-2026-12-05.json   # builds the shortlist and its fingerprint
python eval/build_skip_set.py                                         # builds eval/skip-set.json (needs data/raw/2026-12-05 and the JS4 folder next to this one)
python eval/run_eval.py results/eval-results.md                       # NETWORK: GET lookups for the dead postings
python controlled-failure/trigger.py controlled-failure/failure-record.txt   # NETWORK: GET lookups; stand-in approvals
python scripts/claim_graph.py claim-graph.md                          # recomputes every claim in REPORT.md
python scripts/check_links.py packet/link-check.md                    # opens every packet link target
python scripts/mutation_check.py review/5-mutation-checks.txt         # 24 breakages in a temp copy; a few minutes
python -m gate approve --proposal <file> --approver "<name>"          # refuses unless run by a person at a console
python -m gate decide --proposal <file> --approval <file>             # NETWORK: live recheck, then APPROVED / REFUSED / DEFERRED / ESCALATED
python -m gate pause                                                  # writes PAUSE: every approval stops counting
```

## What ran, and what each run is

| Run | What it is | Label |
|---|---|---|
| Proposal from `data/raw/2026-12-05` | The real shortlist from the live listings saved by JS4: 2,936 evaluated, 76 kept, 10 in the proposal | saved real listings |
| Evaluation set (44 traps, 6 controls) | Real postings chosen by fixed rules or by Claude (group E), plus 7 fictional postings | group A recheck **live**; group F **fictional, seeded** |
| Controlled failure | A proposal from the saved **2026-11-01** snapshot stamped as fresh, then a live recheck | **seeded input, stand-in approvals, live lookups** |
| Live recheck of the real shortlist | 10 lookups on 2026-12-13 | live |
| 48 tests, 24 mutations | unit tests with a fake network; mutations in a temp copy | no network |

**No person approved a real shortlist in this submission.** Every approval record that exists was written by a script as a stand-in. The real proposal expired 24 hours after it was made.

## Map

| Path | What it is |
|---|---|
| `APPROVAL.md` | What a yes means. Written (and committed alone, `e97c862c`) before any gate code |
| `REGISTER.md` | Data, owners, the never-list, people and consent, a stop-and-ask case |
| `gate/` | `proposal.py` (build, canonical form, fingerprint), `recheck.py` (the independent live check), `approval.py` (predicate and answers), `__main__.py` (CLI) |
| `tests/test_gate.py` | 48 tests; red first (`review/1-red-before-code.txt`), green (`review/8-green-after-audit.txt`); 5 of them added after the review (`review/7-red-after-audit.txt` is their red run) |
| `eval/` | Predictions (`predictions.md`, written first), builder, runner, the set |
| `controlled-failure/` | `PREDICTION.md` (written first), `trigger.py`, the record, the stand-in approval files |
| `REPORT.md`, `claim-graph.md`, `claims/removed-orphan.md` | The final report, every claim traced to a record, and the one claim removed |
| `packet/` | The ten documents of the capstone packet and `link-check.md` |
| `audit/` | The author's predictions of what a reviewer would find, and the reviewer's findings with the author's judgment |
| `SIGNOFF.md`, `SOURCES.md`, `FRICTIONAL.md` | Sign-off with who cleared which gate; sources and what Claude did; the friction log |
| `earlybird/` | The JS4 code, copied. **Used by the gate:** `boards.py`, `claims.py`, `rule.py`, `resume.py`, `verify.py`, `liveness.py`, `tools.py`, `policy.py`, `gate.py` (budgets). **Copied but not used by JS5:** `agent.py`, `memdiff.py`, `plan.py`, `store.py`, `summary.py`, `workers.py`, `check.py`, `loop.py`, `watch.py`, `report.py`, `validate.py`, `mcp_server.py`, `__main__.py` |
| `data/raw/` | Saved public listings (`2026-11-01`, `2026-12-05`) and the gate's lookup answers (`2026-12-13`) |

## Limits to know before trusting anything here

- The approval record is a JSON file. Its self-hash detects edits; it does not prove who wrote it. Anyone with write access to the folder can write a record. The terminal requirement stops the CLI path only.
- The gate re-judges each item with the same rule and claim code that built it. That catches tampering, not a shared mistake.
- The live recheck covers Greenhouse and Lever. Ashby has no single-posting endpoint; those items cannot be rechecked.
- The packet's links into JS1 to JS4 (`../../js4-plan-evidence-memory/...`) resolve in the course repository layout, not inside this folder's standalone zip.
- `gate.__main__.at_a_terminal()` uses the Windows console API; the non-Windows branch is untested.
