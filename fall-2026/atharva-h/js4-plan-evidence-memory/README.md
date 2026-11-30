# Job-Search Agent 4: The Plan, the Evidence, and the Memory

Atharva Hambir · INFO 7375 · Fall 2026 · built with Claude Code (see `SOURCES.md`)

The agent plans before it acts, checks what it claims, and remembers across days without fooling itself. It watches 14 public job boards for one fictional job seeker, Riley Navarro (an entry-level Data/BI/Business Analyst who needs H-1B sponsorship). It builds on my JS3 code at commit `6c2dde8`, whose filter v1.2 is used unchanged.

## What ran
- **The plan:** `PLAN.md` was written and reviewed before any run.
  - **v1.0:** from my interview answers.
  - **v1.1:** a fresh Claude reviewer's 10 findings and my decisions. The counterexample that changed the plan is #10: an empty-but-successful response would have marked every remembered posting absent.
  - **v1.2:** the preflight itself refused v1.1 before any run, because S1 lacked `write:runs`.
  - **v1.3:** after the first live run, three decisions were reopened: pay and sponsorship false friends, a memory bug that only a second run could trigger, and keeping every memory revision.
- **One live run, 2026-11-30** (`runs/2026-11-30T144719Z_day2/`), exit **`finished`**.
  - **Collection:** 14 boards, 23 requests, 15 s.
  - **Against the frozen baseline:** 244 new postings, and 265 absent from today's response.
  - **Claims:** 1 live `claude -p` call; 8 claims reused on an exact prompt match.
  - **Checks:** C1–C4 all pass, and so does the write audit.
  - **The two workers:** both stale writes were rejected, then merged.
- **A labeled re-check of day 2's saved data under v1.3** (`runs/2026-11-30T154809Z_recheck_v1.3/`): the "$0", "$100", and "social events" claims are gone, and every real salary is kept.
- **A second live run, day 3** (`runs/2026-11-30T154818Z_day3/`, under v1.3), exit **`finished`**.
  - **Since day 2:** C5 found 5 newly absent and 6 newly present, 14/14 boards.
  - **The memory bug fixed:** one of the absent postings was first seen on day 2, a case v1.2 would have kept "present" forever.
  - **History:** memory revisions 4–5 are kept in `state/history/`.
- **One labeled demonstrations run** (`runs/2026-11-30T144913Z_demos/`):
  - the planted 42-vs-99 error, rejected by C4
  - a constructed empty response, marked suspect
  - the injection test
  - an injection search of the real corpus: 0 instruction-like hits

## Files

| File | What it is |
|---|---|
| [`PLAN.md`](PLAN.md) | The plan: steps, inputs, outputs, and permissions; the graph and why it runs; evidence on every edge; stops and refusals; budgets; the review; reopened decisions; version history |
| [`review/`](review/) | The reviewer's report, verbatim, with the re-checks; `tests.md` gives what each review test showed |
| [`EVIDENCE.md`](EVIDENCE.md) | The tool evidence matrix, the check output, and the checks that passed on wrong claims |
| [`MEMORY.md`](MEMORY.md) | Memory versions, the stale-write rejection, the two-day diff, "fresh is not true", the two workers, the premortem, and the injection test |
| [`SIGNOFF.md`](SIGNOFF.md) | Checked, not checked, not claiming; the signature; the driver's seat |
| [`SOURCES.md`](SOURCES.md) | What this builds on, and who did what |
| [`FRICTIONAL.md`](FRICTIONAL.md) | The dated log |
| `config/` | The 14 boards; the frozen 23-file baseline manifest |
| `baseline/` | JS3's saved raw responses (2026-11-20, 2026-11-25) and claims, byte-identical to commit `6c2dde8` |
| `state/` | `memory.json` (revision 5), `notes.json` (revision 4), `store_log.jsonl`, `history/` (every revision since v1.3) |
| `runs/` | The live run and the demonstrations |

| Code | What it does |
|---|---|
| `agent.py` | Steps S0–S10 with a named check on every edge; the report; S10's runtime write audit |
| `preflight.py` | S0: cycles, producers, permission tokens, budgets, `plan.json` vs PLAN.md, and the policy root |
| `snapshot.py`, `collect.py`, `diff.py` | Baseline and fresh snapshots, the independent schema count and identity audit, collection, and the diff with the suspect rule |
| `claims_step.py` | S6: optional claims, exact-prompt reuse, caps, and the schema check |
| `checks.py` | C1–C4, E5, and the pay, location, and sponsorship claims |
| `store.py`, `memory.py`, `tracing.py` | The versioned store (lock, version check, atomic replace); provenance; the two workers; the trace |
| `demos.py` | The constructed demonstrations, saved as labeled output |
| `recheck.py` | Re-checks a saved run's kept postings under the current pay and sponsorship rules |
| `adapters.py`, `text.py`, `tools.py`, `policy.py`, `loop.py`, `filter.py` | Copied from JS3 commit `6c2dde8`; only the User-Agent string changed |

## Language and toolchain
- **Python 3.14** (macOS), standard library only. Memory and notes use `fcntl` file locks and `os.replace`.
- **Claude Code 2.1.331 (`claude -p`):** only for the optional claims step, with tools disabled. The recorded model is `claude-opus-5-5`.

## Exact commands
All commands run from this folder.

Run the tests (34; each end-to-end test runs in a temporary copy of the folder):

```bash
python3 -m unittest discover -s tests
```

Check the plan without running it:

```bash
python3 preflight.py
```

Run the agent. This makes 23 GETs to three public board APIs, and at most 15 `claude -p` calls:

```bash
python3 agent.py run --label day2
```

Run the agent without any Claude calls (a planned skip):

```bash
python3 agent.py run --label nolive --no-live-claims
```

Re-check a saved run's pay and sponsorship claims under the current rules (no network):

```bash
python3 recheck.py runs/2026-11-30T144719Z_day2
```

Write the constructed demonstrations:

```bash
python3 demos.py
```

**Exit codes:** `finished` 0, `incomplete` 1, `budget-exhausted` 2, `error` 3.

**Another live run is a new data point, not a re-run of these.** It diffs against the same frozen baseline and against memory's latest snapshot (C5), and it adds memory revisions from 6 on.

## What the agent never does
- It never applies, emails, messages, or logs in.
- **Network:** HTTPS GETs to `boards-api.greenhouse.io`, `api.ashbyhq.com`, and `api.lever.co` only, with no cookies. The one other network use is `claude -p`'s own connection.
- **Writes:** only inside this folder's `runs/` and `state/`.
- **Persona:** fictional. No real résumé, contacts, or transcripts are here.
