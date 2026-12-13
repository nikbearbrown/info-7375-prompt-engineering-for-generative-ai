> **Job-Search Agent 5 (the gate, the register and the supervised run) is in [`js5-gate-register-run/`](js5-gate-register-run/README.md).** Start with its README, which links all ten documents. This folder holds the whole project because the JS5 source checks read `state/js4/` and `evidence/js4/` beside it. The JS4 README below is unchanged.

# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

INFO7375 · Revan C. · plan in [PLAN.md](PLAN.md) · Chapters 10–12

The agent replays a saved board snapshot as **seeded day 1**, fetches the same three public boards **live on day 2**, and checks source-grounded posting facts against the saved responses. It records postings in versioned shared memory with a compare-and-swap revision rule, and runs two watchers that share one notes file. The stored JS3 filter fate is derived data, not an independently checked fact.

The persona is fictional (`@example.com`, `555` phone). The agent never applies, emails, messages, logs in, or submits a form. JS4 makes no model calls.

**Started from:** my Job-Search Agent 2 and 3 in this repository. JS4 reuses:
- JS2's exact-URL allow-list and `Budget` (`jsloop/`);
- JS2's saved 2026-11-10 response (`evidence/js2/2026-11-10T06-33-08Z_*.body`), as the seeded day 1;
- JS3 filter v1 (`jsfilter/`);
- JS1's text helpers (`jsagent/text.py`).

The plan, claims, checks, memory, watchers and runs are new, in `jsmemory/` and `tools/check_mutants_js4.py`, `tools/js4_*.py`. I did not use the Reallocation Engine or Lectern code.

**Earlier documents:** JS3's README, SOURCES, FRICTIONAL and SIGNOFF are now `JS3_*.md`. Their text is unchanged, so where they mention `SIGNOFF.md` or `SOURCES.md` they mean the JS3 files. JS1 and JS2 documents are `JS1_*` and `JS2_*`.

## Documents

| File | What it holds |
|---|---|
| [PLAN.md](PLAN.md) | v1, written before any JS4 code (`5c89148`); §10a review verdicts and counterexample, §11a effective v2 decisions (`c161b57`) |
| [review_evidence/js4/](review_evidence/js4/) | frozen v1 copy; Claude's dated first review (`15486db`) |
| [EVIDENCE_MATRIX.md](EVIDENCE_MATRIX.md) | every claim, its check, what the check catches, why it fails differently, and the check outputs (including the planted error) |
| [MEMORY_REPORT.md](MEMORY_REPORT.md) | versions and hash chain, stale-write rejections, two-day diff, fresh-is-not-true, source labels, the gap in saved versions |
| [PREMORTEM.md](PREMORTEM.md) | watcher independence, the premortem quoted from v1, the triggered failure and unsafe control, injection as data |
| [SIGNOFF.md](SIGNOFF.md) | sign-off and driver's seat |
| [SOURCES.md](SOURCES.md) | what Claude contributed |
| [FRICTIONAL.md](FRICTIONAL.md) | dated retrospective log of attempts, checks, changes, and unresolved limits |

## Toolchain

- Python **3.12.14** (Homebrew, macOS) in `.venv`. `jsmemory` uses only the standard library, plus this repository's `jsloop`, `jsfilter` and `jsagent`.
- `pytest==9.2.0` for the tests. `requirements.txt` also lists `jsonschema` and `anthropic` for JS1–JS3; JS4 does not import them.
- Network: three HTTPS GETs on day 2, one to each URL in PLAN.md §2. No redirects are followed, and the User-Agent is `js4-plan-evidence-memory/1.0 (INFO7375 course project; read-only)`.

## Setup

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

## Commands

Every test (JS1–JS4):

```bash
.venv/bin/python -m pytest -q
```

Break `jsmemory` 13 ways in a scratch copy and confirm the JS4 tests catch each break (writes `runs/js4/mutants/`):

```bash
.venv/bin/python tools/check_mutants_js4.py
```

Day 1, seeded replay (no network; writes `state/js4/` only with the flag):

```bash
.venv/bin/python -m jsmemory day1-seeded --approve-state-write
```

Planted summary error against a finished trace:

```bash
.venv/bin/python tools/js4_planted_summary.py runs/js4/2026-11-29T04-05-43Z_day1-seeded_trace.json
```

Premortem, unsafe control, and injection, in a temporary copy (never touches `state/js4/`):

```bash
.venv/bin/python tools/js4_premortem.py
```

Day 2, live (3 GETs):

```bash
.venv/bin/python -m jsmemory day2-live --approve-state-write
```

Exit codes: 0 `finished`, 10 `incomplete`, 11 `budget-exhausted`, 12 `error`, 13 `refused`.

Day 1 refuses to run again over an existing baseline, and day 2 refuses unless memory is at the baseline's version. Rerunning from scratch therefore needs a fresh checkout, or moving `state/js4/` and `runs/js4/*_trace.json` aside.

## What ran

| What | When (first six rows UTC, 2026-11-29) | Result | Record |
|---|---|---|---|
| Mutation check | 04:02:00 | 12 of 13 mutants caught; M12 (Lever HTML vs `*Plain` route) survived | `runs/js4/mutants/2026-11-29T04-02-00Z.json` |
| Day 1, **seeded** | 04:05:43 | `finished`. 0 requests; 149 / 61 / 5 postings; pins matched; memory v0 → v2; one unforced stale rejection (W-LV) recovered | `runs/js4/2026-11-29T04-05-43Z_day1-seeded_*` |
| Planted summary | after day 1 | valid summary accepted; Klaviyo 149 → 99 copy refused, naming both numbers | `runs/js4/planted/` |
| Premortem tool | 04:07:12 | forced interleaving rejected W-LV and recovered to v2; unsafe control lost W-GH's 2 keys; constructed injection stayed one note | `runs/js4/premortem/2026-11-29T04-07-12Z/` |
| Day 2, **live** | 04:07:22 | `finished`. 3 requests, all 200; 124 / 54 / 5 postings; 22+6 new, 47+13 gone; 60 fresh-is-not-true; memory v2 → v4; one unforced stale rejection recovered; 0 contradicted claims | `runs/js4/2026-11-29T04-07-22Z_day2-live_*`, `evidence/js4/` |
| Full test suite (original run) | 2026-11-29 | 239 passed (142 JS1–JS3, 96 JS4 written before code in `fdf1a12`, 1 written after code for M11) | `.venv/bin/python -m pytest -q` |
| Summary board-set fix (PLAN.md §11b, after the runs) | 2026-12-06 ET | The new regression first failed on the pre-fix code; after the fix my full-suite rerun passed 240. A read-only recheck accepted both saved valid summaries and refused the planted 99 and omitted-board copies. The saved run traces were produced by the pre-fix code. | `tests/test_js4_claims.py::test_post_run_summary_rejects_omitted_trace_board`, EVIDENCE_MATRIX.md row 8 |

`state/js4/postings.json` (v4) and `state/js4/notes.jsonl` are committed as the final memory state (`cd15973`).

## Limits

- Day 1 is a replay of an 18-day-old response, labeled `seeded` everywhere. It is not an observation made on 11-29.
- Only memory v4's bytes are saved. Versions 1–3 are shown by hash chain and notes (MEMORY_REPORT.md).
- "Present at fetch" holds only at the fetch time. "Gone from listing" does not mean the role is closed.
- The two watchers share code and rules, so they are not two opinions about a posting.
- Work-authorization and pay checks run only on probe postings, and the authorization check uses keyword rules. Lever's remote-state residency limit is not checked.
- The archive, GitHub folder, and Canvas upload are checked separately at sign-off.
