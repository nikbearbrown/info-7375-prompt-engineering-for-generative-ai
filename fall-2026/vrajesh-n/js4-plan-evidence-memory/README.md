# Job-Search Agent 4 - the plan, the evidence, the memory (Early Bird)

INFO 7375, Vrajesh Nasit (fictional persona in the data: Rohan Desai). Built on JS2 (loop, policy, gate, tools, trace) and JS3 (rule R1-R5,
claim labeler). Python 3.13 on Windows 11, standard library only, no install step.

The agent reads public job boards (Greenhouse, Lever, Ashby JSON endpoints, GET only, allow-list in `earlybird/policy.py`), compares them
with a versioned memory file, runs two workers that write to one shared notes file, and lets an independent verifier check the summary
and the memory it is about to write. It never applies, emails, messages or logs in.

## Run it

From this folder:

```
python -m unittest discover -s tests                                     # 80 tests
python -m earlybird.agent run --mode seeded --day 2026-11-01 --label seeded-2026-11-01
python -m earlybird.agent run --mode live --label live-2026-12-05        # network, 10 boards, at most 32 requests
python scripts/memory_diff.py results/memory-v1-after-seeded.json data/state/memory.json results/two-day-diff.md
python scripts/recount_by_hand.py results/recount-by-hand.txt
python scripts/planted_error_demo.py results/planted-error-demo.txt
python scripts/premortem.py results/premortem-triggered.txt
python scripts/injection_demo.py results/injection-demo.txt
python scripts/mutation_check.py review/3-mutation-checks.txt            # about 14 suite runs, a few minutes
```

Running `live` again today would be a new day with a new memory version. Running it against the committed `data/state` will change those files.

## What ran (and what each run is)

| Run | What it is | Result |
|---|---|---|
| `seeded-2026-11-01` | **SEEDED: a replay.** The listing files in `data/raw/2026-11-01/` are byte-identical to the live fetch that JS2 saved on 2026-11-01 (`diff -rq` against JS2's folder printed no difference, 10 files). The agent read them from disk, with no network. Every fact it wrote carries the label `seeded:snapshot-2026-11-01 (replay)`. | exit `incomplete` (the deliberate typo board `greenhouse:stripe-typo` answered 404), verdict PASS, memory version 1, 3,068 postings on 9 boards |
| `live-2026-12-05` | **LIVE**: real requests to the public endpoints on 2026-12-05. | exit `incomplete` (same typo board), verdict PASS (0 discrepancies), memory version 2, 20 of 32 requests, 10 of 10 lookups, 24.8 s |
| two-day diff | Memory version 1 against version 2, 34 days apart (`results/two-day-diff.md`) | 806 new postings; **7 gone, confirmed by a lookup that answered 404** ("fresh is not true": version 1 said live); **921 gone on weaker evidence** (absent from today's listing; only 10 lookups were allowed, 889 of these are labeled `budget-spent` and 32 `no-endpoint`); the Twitch board (63 remembered postings) was held back as `suspect` and left unchanged |
| planted error | Replay of the saved live Figma file with a wrong number planted (`results/planted-error-demo.txt`). **Not a live run.** | FAIL first, summary rebuilt from the trace, PASS; a persistent plant gives `verify-failed` and the memory file hash is unchanged |
| premortem triggered | PLAN.md section 8 predicted the workers would lose each other's notes (`results/premortem-triggered.txt`). | A naive writer lost one worker's notes. The compare-and-swap writer rejected one write, retried it after a re-read, and kept all 32 + 570 entries |
| injection demo | Two **fictional, seeded** postings (not on any real board) with instructions aimed at the agent (`results/injection-demo.txt`) | Verdicts and labels identical to the clean control, text only inside fenced `quote` entries, counted but never obeyed |

The Twitch call is conservative and may be a false positive: 53 postings today against 63 remembered, and all three lookups on it answered 404.
The agent did not decide which is true; it left that board's memory alone and said so.

## Map of this folder

| Path | What it is |
|---|---|
| `PLAN.md` | The plan written before the run: steps, graph, evidence on every edge, stop paths, budgets, premortem, then the review (subagent findings, the check, the counterexample) and v2 with its machine-readable plan block. Also the build log |
| `earlybird/` | The code. Plan check `plan.py`, versioned store `store.py`, memory diff and drop guard `memdiff.py`, lookups `liveness.py`, workers `workers.py`, summary `summary.py`, independent verifier `verify.py`, the loop and CLI `agent.py` |
| `tests/` | 80 unit tests (`python -m unittest discover -s tests`) |
| `evidence-matrix.md` | Every claim about a posting, its check, what it catches, why it fails differently from the generator |
| `results/` | Outputs of the runs and demos named above, plus `memory-v1-after-seeded.json`, `memory-v2-after-live.json`, `stale-write-tests.txt` |
| `review/` | `1-red-before-code.txt` (tests red before the code), `2-green-after-code.txt` (72 tests, an early green), `3-mutation-checks.txt` (13 of 13), `4-green-final.txt` (80 tests) |
| `data/state/` | `memory.json` (version 2), `notes.json` (version 3, 1,238 entries, both workers, all verified) |
| `data/raw/` | The raw responses each day's claims are checked against |
| `reports/` | Per-run JSON, markdown and trace |
| `SOURCES.md`, `SIGNOFF.md`, `FRICTIONAL.md` | Sources; sign-off with the driver's seat table; friction log (his words) |

JS2/JS3 files copied in and **not on the JS4 run path**: `loop.py`, `watch.py`, `check.py`, `report.py`, `validate.py`, `mcp_server.py`, `__main__.py`.
The JS4 run uses `tools.py`, `policy.py`, `gate.py` (extended), `boards.py` (two fields added), `resume.py`, `rule.py` and `claims.py` (imported by the workers).

## Limits you should know before trusting a run

- **The two workers are not independent.** Both are deterministic code over the same posting text; `claims.py` imports the sponsorship and clearance patterns from `rule.py`. They are two views, not two opinions.
- **The verifier shares the author's understanding of the ATS formats.** It is a different code path, not a different reader. See `evidence-matrix.md`.
- **Absence claims are not independently checked** (sponsorship "insufficient", pay "not stated" beyond a regex, `weak:` gone labels).
- **Lookup sample is small and deterministic** (10, suspect boards first, then round-robin), not random.
- **Redirects.** The saved runs were produced at commit `099bc66`, before the redirect refusal in `tools.py` existed. The default opener followed redirects silently and the final URL was not logged, so whether any response in those runs came from a redirect is unknown. A later change refuses every redirect (`tests/test_redirects.py`); the runs were not repeated after it.
- The `incomplete` exit has no reason text of its own; the reason is in the board table.
- Seeded and live runs share one memory file, so the second run's "before" state is the first run's output.
