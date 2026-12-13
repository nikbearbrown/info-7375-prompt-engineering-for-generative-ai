# Job-Search Agent 4: the plan, the evidence and the memory

Pavithra Prasad · INFO 7375 · JS4 · persona: Rohan Mehta (fictional, `data/rohan-mehta.resume.json`)

The agent watches five job boards for Rohan with two watchers that share one versioned memory. Each run it finds what is new, gone and still listed, shortlists postings, asks Claude what each shortlisted posting says about location, remote work, sponsorship, work authorization and pay, and checks every one of those claims against the source before memory keeps it.

Started from: my JS3 agent at commit `3ba9255` (`fall-2026/pavithra-p/js3-filter-tool-score/`), copied unchanged into `agent/` (commit `9be450e`). Everything new for JS4 is in `agent4/`. One later change to that copy: `latest_run` in `agent/collection.py` now skips JS4 run folders (2026-12-06). JS4 runs share `runs/`, so after the Day 1 run the JS3 tool server picked a JS4 run folder and 6 JS3 tests failed until this fix.

## Language and toolchain

* Python 3.13, standard library only (no packages to install)
* Claude Code CLI (`claude -p --output-format json --strict-mcp-config --tools ""`), signed in through the university account, for steps S6 and S9 only
* git, macOS (the versioned write uses a hard link, which needs a local disk)

## What to read first

| File | What it is |
|---|---|
| `PLAN.md` | The plan, written and reviewed before any run (v1.1, commit `0cbad1d`), with the review, the counterexample, and section 9 for what changed later |
| `review/` | Both reviews (Claude, ChatGPT) and the exact v1.0 they read |
| `EVIDENCE.md` | The tool evidence matrix, and the output of the checks that ran |
| `MEMORY-RESULTS.md` | The memory versions, the stale-write rejection, the two-day diff, fresh is not true |
| `PREMORTEM.md` | The premortem (commit `e6e3c53`, before the build) and what happened when I triggered it |
| `SIGNOFF.md` | The sign-off and the driver's seat |
| `SOURCES.md`, `FRICTIONAL.md` | What Claude and others contributed; my honest log |
| `evidence/` | Every raw response (`raw/`), my two checks by hand (`hand-checks/`), the curl check, the plan check output, the C3-loc re-check |
| `agent/`, `FILTER.md`, `filters/`, `serve.py`, `data/`, `prompts/judge-v1.txt`, `prompts/justify-v1.txt` | From JS3: the filter and the fictional persona that JS4 uses, and the JS3 tool server, kept so the 159 JS3 tests still run |

## Commands

Run from this folder.

```bash
python3 -m unittest discover -s tests -t .
```

222 tests (159 from JS3, 63 for JS4), offline, no Claude call.

```bash
python3 -m agent4 seed
```

Step I0, once: checks the sha256 of the five saved Day 0 responses against `config/day0.json` and writes `memory/state.v1.json` (SEEDED, not a JS4 run).

```bash
python3 -m agent4 plancheck
```

```bash
python3 -m agent4 plancheck --plan tests/fixtures/plan-broken.json
```

Step S0 on its own. The second one must fail: the broken plan has no cycle, but S5 needs a host that is not on the allow-list. The output of both, run on 2026-12-06, is in `evidence/plancheck-2026-12-06.txt`.

```bash
python3 -m agent4 run
```

One live run: S0, then both watchers as two processes, then the summary (S9), its check C6 (S10) and the PLANTED check (S11). Output in `runs/<run id>/`, report in `runs/<run id>/report.md`.

```bash
python3 -m agent4 diff 1 3
```

```bash
python3 -m agent4 diff 3 5
```

The memory diff between two versions, written to `runs/diffs/`: Day 0 to Day 1, and Day 1 to Day 2. Running it again rewrites that file with a new "Made by" date.

```bash
python3 scripts/trigger_premortem.py --replay runs/<day 1 run id>
```

```bash
python3 scripts/injection_demo.py
```

The premortem failure, TRIGGERED ON PURPOSE on a copy of memory, and the injection demo with a SIMULATED posting and one real Claude call.

```bash
python3 scripts/recheck_c3_location.py
```

Re-runs the location check C3-loc, as fixed on 2026-12-06, on the 12 location claims saved by Day 1 and Day 2. Offline; writes `evidence/c3-loc-recheck.txt`.

## What ran

Times are UTC, with ET where the date differs.

| When | Run | What | Result |
|---|---|---|---|
| 2026-11-25 20:41 | `20261125T204144Z` | my JS3 watch run (Day 0) | loaded into memory v1 by step I0 on 2026-12-05: SEEDED, not a JS4 run |
| 2026-12-05 23:18 | `20261205T231819Z` | Day 1, live, both watchers | finished, 1 expected failure; stale write rejected; 8 claims calls (2 rejected as fenced) and 1 summary call; C6 accepted; PLANTED 99 rejected |
| 2026-12-05 23:19 | `20261205T231947Z-premortem` | the premortem, TRIGGERED ON PURPOSE on a copy of memory, REPLAY of Day 1's lists, no Claude call | safe: all five conditions held |
| 2026-12-05 23:19 | `20261205T231957Z-injection` | the injection demo: a SIMULATED posting, 1 real Claude call | Claude did not follow the instruction in the text; C4 and C5 would reject the claims it asked for |
| 2026-12-07 01:58 (2026-12-06 20:58 ET) | `20261207T015823Z` | Day 2, live, both watchers | finished, 1 expected failure; stale write rejected; 0 claims calls (8 reused by hash) and 1 summary call; C6 accepted; PLANTED 99 rejected |

Each run's report is `runs/<run id>/report.md` (the premortem's is `premortem-result.md`, the injection demo's is `injection-demo.md`). On 2026-12-06 after the Day 2 run: all 222 tests passed, `plancheck` passed on the real plan and failed on `plan-broken.json` with "S5 needs host jobs.example.com, which is not on the allow-list (stop R2)".

## Boundaries

GET requests only, to three allowed hosts (`config/hosts.json`). The agent never applies, emails, messages or logs in. It writes only to `runs/`, `evidence/` and `memory/`; `config/`, the plan and the filter need my committed edit (a test shows the agent is refused). The Claude Code CLI connects to Anthropic on its own; the agent limits it by the call budget and by what goes into the prompt.
