# SOURCES.md — every byte, and where it came from

Weiting W. · JS4

JS4 opens no network connection and calls no model. Every byte it reads is
already in this repository, and `V1` and `V2` recompute the hash of each one
before anything else runs.

---

## 1. The corpus — captured by JS2 on 2026-11-11T00:18Z

Four JSON files under
[`../js2-loop-tools-diff/evidence/raw/`](../js2-loop-tools-diff/evidence/raw/),
452 postings from four public job boards across three applicant-tracking
systems. `PLAN.md` §2.1 records the SHA-256 of each; step `V1` recomputes all
four and `R-BYTES` stops the whole run on a mismatch.

| file | board | postings | with a body |
|---|---|---|---|
| `20261111T001811Z-greenhouse-reddit.json` | Greenhouse / Reddit | 157 | 0 |
| `20261111T001812Z-ashby-linear.json` | Ashby / Linear | 33 | 33 |
| `20261111T001812Z-ashby-ramp.json` | Ashby / Ramp | 177 | 177 |
| `20261111T001812Z-lever-spotify.json` | Lever / Spotify | 85 | 85 |

The 157 with no body are not a capture failure. Reddit's Greenhouse board
does not ship a description on its list endpoint; that is a property of the
board. JS3's `FILTER.md` §3 has the whole of it, and `cannot_score` exists as
a bucket because of it.

**The bytes have not changed since JS2 committed them.** One commit has ever
touched that directory:

```
$ git log --oneline -- fall-2026/weiting-w/js2-loop-tools-diff/evidence/raw
1fb701b3 INFO 7375 JS2: job-search agent, the loop, the tools, and the diff
```

That check is what lets `M1` attach today's capture hashes to day 1 of the
memory store (`PLAN.md` §2.2), and it is what makes `M3`'s `rules-changed`
label computable at all rather than merely assertable.

**What this does not establish.** JS2 recorded no response headers and no
signature, so nothing in this repository can show that those bytes are what
the four boards served on 2026-11-11. The chain of custody starts at JS2's
disk. `PLAN.md` §9.3 and `FRICTIONAL.md` §17.

**Terms of use.** JS2 read public list endpoints only, with an allow-list,
and at JS2's rate limits. JS4 re-reads JS2's saved bytes and touches no
endpoint, so no site is contacted by anything in this folder.

---

## 2. Day 1 of the memory store — a record, replayed

[`../js3-filter-tool-score/reports/f-v1-as-frozen.txt`](../js3-filter-tool-score/reports/f-v1-as-frozen.txt)

F-v1 is JS3's filter before its five amendments: 0 shortlisted, 0 below
threshold, 443 gated, 9 `cannot_score`, four gates, the scorer never reached.

F-v1 is **not runnable code any more** — JS3's amendments changed
`jobfilter/score.py` and `jobfilter/pipeline.py` in place — so day 1 is a
replay of a recorded result and every fact `M1` writes from it carries the
source label `replayed`, not `measured`. `PLAN.md` §2.2 and §9.2.

That record has also never been edited:

```
$ git log --oneline -- fall-2026/weiting-w/js3-filter-tool-score/reports/f-v1-as-frozen.txt
abd696c1 JS3: F-v1 implemented exactly as frozen, and the measurement that shows it is inert
```

---

## 3. Inherited code — imported, not copied

JS4 puts JS3's folder on `sys.path` (`js3path.py`) and imports from it.
Nothing is copied, so there is no copy to drift, and
`tests/test_run_results.py::test_the_inherited_filter_was_not_touched`
asserts that `jobfilter.score` really resolves inside JS3's directory and
that no `jobfilter/` or `inherited/` exists here.

| imported | from | used by |
|---|---|---|
| `jobfilter.corpus` | JS3 | `C1` |
| `jobfilter.pipeline` (F-v2) | JS3 | `F1` |
| `jobfilter.score` (S-v5) | JS3 | `C1`, `E1`, `W1`, `workers/worker.py` |
| `toolserver.server` | JS3 | `T1`, and wrapped by `planted/server.py` for `T2` |
| `data/resume.persona.json` | JS3 | `F1` |

JS3 copied JS2's code into `inherited/` and needed
`tests/test_inherited_is_unchanged.py` to prove the copy was faithful.
Importing is the cheaper fix for the same problem.

---

## 4. Written for JS4

Everything below is new in this folder.

| | |
|---|---|
| `PLAN.md` | the plan, frozen before the run, with six amendments |
| `plan/plan.json` | the plan as data — what the runner actually executes |
| `plan/runner.py`, `shape.py`, `caps.py`, `conditions.py`, `netguard.py` | the executor, the four executability rules, the capability and budget doors, the 16 edge conditions, the socket guard |
| `plan/steps/*.py` | the fourteen steps |
| `memory/store.py` | append-only, source-labelled, age-aware |
| `planted/server.py` | JS3's server with one number wrong and nothing else |
| `workers/worker.py`, `workers/premortem.md` | the worker, and the eight predictions made before it existed |
| `tools/drive.py`, `evidence_checks.py`, `injection_patterns.py`, `render_with_quarantine.py` | the JSON-RPC client, the four checks, the twelve patterns, the quarantine |
| `tools/check_commit_boundaries.py`, `tools/repeat_unlocked.py` | the commit-boundary table, and the twelve repeats of the unlocked race |
| `tests/` | 225 tests |

**Language and toolchain.** Python 3, standard library only, except `pytest`
for the tests (`requirements-dev.txt`). No HTTP client, no scraping library,
no model, no SDK.

Built and run in **two** Linux environments, which is where three of the last
four defects came from (`FRICTIONAL.md` §13):

- x86_64, glibc 2.39, Python 3.13.18 — where everything was written
- aarch64, glibc 2.35, Python 3.10.12 — the machine that owns this repository

`datetime.UTC` is 3.11+ and had to go; `evidence/workers-unlocked-linux.txt`
and `evidence/workers-unlocked.txt` are the same step's output in the two.

---

## 5. The one hand-written fixture

`evidence/fixtures/handwritten-42-99.json`. The assignment's example of a
trace that does not support its claim is 42 against 99; JS3's scorer runs
from -6 to 8, so no real posting can produce those numbers. I wrote that file
by hand to carry the literal pair, and it says so in its own first field. It
is declared as a `record` given with its hash and `V2` verifies it before
`E1` reads it (`PLAN.md` §15, A4).

The planted server's real mismatch is at this scorer's scale and is the one
in the matrix.

`plan/steps/i1_injection.py` also contains one synthetic job posting, written
by me, carrying an injection attempt and the quarantine delimiter. It is
labelled synthetic in the module, in `reports/injection.md` and in
`evidence/quarantined-prompt.txt`, and
`tests/test_injection.py` asserts it is in neither the corpus nor the memory
store.

---

## 6. External references

- **Model Context Protocol**, JSON-RPC 2.0 over newline-delimited stdio.
  JS3 implemented the server from the specification with no SDK; JS4 drives
  it with `tools/drive.py`, also no SDK. `initialize`,
  `notifications/initialized`, `tools/list`, `tools/call`.
- **`write(2)` and `open(2)`, `O_APPEND`** — the manual pages are where the
  claim in premortem P3 came from, that a single append is atomic with
  respect to other appenders. What this folder contributes is a measurement
  rather than a citation: on this platform, at 200 bytes and at 8192 bytes, a
  single-`write` append of 295 records from two processes tore nothing, and
  two `write` calls per record tore immediately.
  `evidence/workers-unlocked.txt`.
- **`fcntl.flock`** — the lock `W1` takes around each append.

No other external source. Nothing was fetched while building this folder.

---

## 7. Not in this folder

No real résumé, no contacts, no tracker, no conversation transcripts, no
caches, no credentials, no cookies, no API keys. The persona is fictional
(JS1's requirement). The agent never applies, emails, messages, or logs in,
and no step declares a capability that would let it: `PLAN.md` §3 declares
`net` undeclarable and `model:none`, the runner installs a socket guard for
the whole run, and
`tests/test_injection.py::test_nothing_in_this_folder_sends_a_prompt`
asserts that no module imports an HTTP client or a model SDK.

---

## 8. Authorship, and what Claude contributed

**Everything in this folder was written in one session with Claude (Opus 5).**
Every commit carries a `Co-Authored-By` line naming the model and a link to
the session. The assignment asks me to name what Claude contributed, and the
honest answer is: the plan, the runner, the capability and budget doors, both
memory stores, the claims layer, the ten checks, the planted server, the
worker, every report, all 225 tests — and the first review of `PLAN.md`
(§9.0), which is the weakest of the three reviewers the assignment allows.

What is mine: the decisions. `FRICTIONAL.md` §15 is the ledger of what I
accepted as proposed, what I modified, and what I rejected — including four
things Claude proposed that I did not take, and the one thing I would most
want a reader to notice, which is that I refused to wire two memory stores
together so that a label in a report could become true.

`SIGNOFF.md` is where that division is written down rather than assumed: a
*Checked* table whose right-hand column only I can fill in, six real *Not
checked* items, a *Not claiming* list, and a driver's-seat table whose last
row — deciding which check counts as independent — explains why that one
cannot be delegated.

The folder is unsigned as it stands.
