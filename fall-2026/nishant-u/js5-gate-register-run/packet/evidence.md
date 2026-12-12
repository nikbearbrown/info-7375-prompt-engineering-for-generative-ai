# evidence — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Each item says
what kind of evidence it is. The claim-level map is [CLAIMS.md](../CLAIMS.md#the-graph). JS4's
claim-to-check design is [EVIDENCE-MATRIX.md](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11).

## Kinds of evidence in this project
| Kind | Example here | What it can show |
|---|---|---|
| Code inspection | `agent4/policy.py` `ALLOWED`; `agent5/gate.py` `check` | what the code would do |
| Deterministic fixture output | the unittest suite (constructed 2099 fixtures) | that the code does it on those inputs |
| Model output | **none** in the JS4/JS5 path. The agent calls no model. | — |
| Human observation | Nishant U's terminal output of `apply` d-01, reported in [CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) | what was printed, as reported |
| External product behavior | live board responses in `runs/2026-12-12-r7-live/W-*/raw/` | what the boards returned at 15:31Z on 2026-12-12 |

## Commands and observed results
| Command | Run by, when | Observed |
|---|---|---|
| `python -m unittest discover -s tests -t .` | Claude, 2026-12-12, Python 3.12, Windows 11 | `Ran 464 tests`, `OK (skipped=1)`. The skip is JS2's real-symlink case on Windows. |
| `python -m agent5 evaluate --keys … --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Claude, offline | 7 of 12 skipped ([EVALUATION: "7 skips of 12"](../EVALUATION.md#skip-rate)); results in `runs/2026-12-12-eval/results.json` |
| `python -m agent5 run --live --run-id 2026-12-12-r7-live` | Nishant U, own Git Bash | memory v6 → v8, exit `incomplete`, 57 unchecked (`runs/2026-12-12-r7-live/report.md`) |
| `python -m agent5 apply --decision d-2026-12-12-01` | Nishant U | refused, reasons `["fingerprint"]` ([CONTROLLED-FAILURE: "refused by the gate"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| offline rebuild of the d-01 batch from memory v8 | Claude | same fresh fingerprint `d0279f09…` ([CONTROLLED-FAILURE: "gives the same fresh fingerprint"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| `python -m agent5 propose --run-id 2026-12-12-r7-live` | Claude | proposal `f915046f2508`, 22 entries, 1 excluded |
| `approve` d-2026-12-12-02, then `apply` | Nishant U | `approved/d-2026-12-12-02.md`, 15:40:25Z |
| `python -m agent5.linkcheck packet --root . --out packet/LINK-CHECK.md` | Claude | [LINK-CHECK.md](LINK-CHECK.md) |

The test count includes the 9 apply-log tests and the 21 link-checker tests added on 2026-12-12.

## Byte-level checks
The r7 list bodies in git hash to the sha256 recorded in their meta files (f1f2d702…, b1ca6f61…,
3aff09c5…), thanks to the `-text` rule in `.gitattributes`. The evaluation files match the hashes
recorded in [EVALUATION](../EVALUATION.md#what-ran).

## Where checks agree but share a source
Pay and sponsorship checks read the same text as their producers
([EVIDENCE-MATRIX: "LIMIT:"](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).
Agreement there is weaker than the per-job liveness check, which asks a different endpoint.
