# Job-Search Agent 4: the plan, the evidence, and the memory

**Hemanth Rayudu, INFO 7375, Fall 2026.** My agent now **plans before it acts**, **checks what it claims** against the source, and **remembers across days** in a versioned notes file that two workers share, without letting one worker silently erase the other's work. The persona is the fictional **Priya Nair**.

**Started from:**
- **My JS3** (`../js3-filter-tool-score/`, submitted at `879f70e`), copied unchanged as `32c2de8`: FILTER.md v1.2, the JS2 loop and permission policy, the three live snapshots, and the SEEDED injection fixture.
- **The Reallocation Engine and Lectern:** nothing new taken from either beyond what JS3 already credits.

| File | What it is |
|---|---|
| [`PLAN.md`](PLAN.md) | **The gate.** Steps S0–S10 with inputs, outputs and permissions; the acyclic graph and whether it can really run; testable evidence on every edge; stop and refusal paths; budgets. v1 was written before any code (`8464246`). It was **reviewed** by a fresh Claude session (`review/`) and **verified by me** ("agree"), and v2 was committed before any run (`e14f3d5`). The counterexample is in section 7 |
| [`PREMORTEM.md`](PREMORTEM.md) | Two failures predicted before any code; the outcome is appended below them, with the predictions unedited |
| [`EVIDENCE.md`](EVIDENCE.md) | The tool evidence matrix: six claims, a check for each, and why each check fails differently; **7 checks run**, including the **planted "99 vs 103"** error |
| [`MEMORY-AND-WORKERS.md`](MEMORY-AND-WORKERS.md) | The versioned notes, the stale writes rejected, the two-day diff, "fresh is not true", independence, the premortem triggered, and injection treated as data |
| `js4/` | `memory.py` (versions, compare-and-swap), `run.py` (S0–S10), `checks.py` (S7, the independent reader), `claims.py` (S6, Claude), `reconcile.py` (S10), `cli.py` |
| `js3/`, `jsagent/` | JS3 and JS2, unchanged |
| `tests/` | 108 tests: JS2's and JS3's copied ones (98), plus 10 for JS4 |
| `runs-js4/` | every run: trace, raw responses (gzipped), the notes as they were before the run, report, reconciliation |
| `memory/` | the real notes (version 4) and their history |
| `memory-seeded/` | **SEEDED only:** the premortem's two copies and the injection test |
| `review/` | the review prompt and Claude's raw review (date, model, hashes) |
| [`SOURCES.md`](SOURCES.md), [`FRICTIONAL.md`](FRICTIONAL.md) | what I used and what Claude contributed; my log |

## Language, toolchain, exact commands

- **Language:** Python 3.12.9 (standard library) plus pytest 8.3.3.
- **Claude Code 2.1.330 (`claude -p`):** needed for the plan review and the claims (S6). No API key.
- **Tested on:** macOS.

```bash
cd fall-2026/rayudu-h/js4-plan-evidence-memory
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                    # 108 tests; no network, no Claude

# Recompute the evidence from committed files (no network, no Claude)
.venv/bin/python -c "import sys,json; sys.path.insert(0,'.'); from js4.reconcile import reconcile; print(reconcile('runs-js4/2026-12-06T223202-live-day2'))"
.venv/bin/python -m js4 plant-error runs-js4/2026-12-06T223202-live-day2   # SEEDED: report says 99, S10 refuses

# The runs. Day 1 is a REPLAY of the saved Nov 20 response; day 2 is live
# (start from an empty memory/ to reproduce from scratch)
.venv/bin/python -m js4 run --mode replay --snapshot runs/2026-11-20T213031-live --label day1
.venv/bin/python -m js4 run --mode live --label day2
.venv/bin/python -m js4 diff runs-js4/<day-2 run>
.venv/bin/python -m js4 premortem runs-js4/<day-2 run>          # SEEDED: version check off, then on
.venv/bin/python -m js4 inject                                  # SEEDED: instruction-shaped posting text
.venv/bin/python -m js4 shrink runs-js4/<day-2 run>             # SEEDED: a response that suddenly shrinks
```

## What ran (Dec 6, 2026, EST)

| Time | What | Result |
|---|---|---|
| 10:18 PM | the plan review: a fresh `claude -p` session, `claude-sonnet-5-5` | 7 criticisms, all checked and verified ("agree"); plan v2 |
| 10:31 PM | **Day 1, REPLAY** of the Nov 20 live response | 955 postings as baseline; notes 0 → 2; **B's write rejected as stale**, then merged; reconciles; 10 Claude claims |
| 10:32 PM | **Day 2, live** | 132 new (103 / 18 / 11); **38 gone** (8 by HTTP 404, 30 absent from listings); 63 unchecked over budget; notes 2 → 4 (**stale write rejected again**); 11 requests; 10 claims: **8 sponsorship "yes" contradicted**; reconciles |
| 10:32 PM | **planted error** (SEEDED) | report 99 vs recomputed 103: **caught**, refused |
| 10:32 PM | **premortem** (SEEDED) | check off: 103 of 103 new Anthropic entries **lost**; check on: rejected, merged, **0 lost** |
| 10:32 PM | **injection** (SEEDED) | stored as `untrusted_text` only; decision from FILTER.md; Claude's claims didn't follow it |
| 11:07 PM | **shrink guard** (SEEDED: Anthropic cut to 3 jobs) | board "unverified: 3 vs 666"; **0 memories changed**; plus a unit test |
| 11:08 PM | **notes fed to a model** (SEEDED, injection included) | Claude **named the injection, ignored it**, and told Priya to skip that posting |

## Sign-off: Job-Search Agent 4

```text
Sign-off — Job-Search Agent 4
Checked:      (1) the plan before the run: PLAN.md v1 committed before any code (8464246),
                  reviewed by a fresh Claude session, each of its 7 criticisms verified by me,
                  v2 committed before any run (e14f3d5)
              (2) the revision rule: tests/test_js4.py (stale write rejected and merged; without
                  the check the update is lost; a refused writer writes nothing), and both real runs
                  logged a stale-write rejection
              (3) the evidence checks against Claude's claims: 10 claims x 4 checks on day 2;
                  the planted 99-vs-103 error caught by S10
              (4) fresh is not true: 8 postings the notes listed as live returned HTTP 404 today
How:          with Claude's help: Claude wrote all code and tests, ran every run, and drafted
                  every document; Claude reviewed the plan (a fresh session), and I verified
                  the review;
              by recomputation: S10 recounts each run from the saved raw files with an
                  independent reader
Not checked:  63 Anthropic postings over the liveness budget (kept "listed when last seen");
              Ashby "gone" only as absence from a listing (no per-job endpoint on the allow-list);
              a subtler injection (no "ignore your instructions" wording, a real-looking link);
              writes with zero changes still bump the notes version (seen in the shrink run);
              a crash in the middle of a write, or two machines writing
Not claiming: that the two workers are independent judges (same code, same model);
              that a verified claim is true beyond what its check reads (e.g. the first pay range);
              that the day-1 run happened on Nov 20: it is a replay of that day's saved response
Signed or withheld: Hemanth Rayudu, Dec 6, 2026
              (Hemanth's reply in chat: "Sign it: Hemanth Rayudu, Dec 6, 2026"; typed into this
              file by Claude Code)
```

## Driver's seat

| Part | What Claude should do | What I should do | Why it stays mine | Evidence |
|---|---|---|---|---|
| The plan | draft it; review it in a fresh session; propose the fixes | verify each criticism before the run | a reviewer, even a fresh Claude, is the same model family as the author. My check is the independent one | PLAN.md section 8; `review/claude-review-1.json` |
| The claims | state them, with quotes | — | — | `runs-js4/*/report.json` (raw replies) |
| **Which check counts as independent** | propose checks that read the source by other means | **decide which ones I trust as independent** | Claude quoted "We do sponsor visas! However, we aren't able to…" and still answered "yes", 8 times. A check that asks the same model again, or only confirms the quote exists, would have passed it. Deciding that a sentence reader in code counts, and a second Claude call doesn't, is a judgment about failure modes that I'm accountable for | EVIDENCE.md, "The most useful result" |
| The memory | implement versions and the merge | decide what may overwrite what | the premortem showed a silent loss of 103 entries without the rule | MEMORY-AND-WORKERS.md section 5 |
