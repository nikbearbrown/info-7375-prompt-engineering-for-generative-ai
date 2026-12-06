# Job-Search Agent 4: the Plan, the Evidence, and the Memory

**Student:** Aditya Raj (`aditya-r`) · **Course:** INFO 7375 · **Assignment:** JS4 (Chapters 10–12)
**Folder:** `fall-2026/aditya-r/js4-plan-evidence-memory/` · **Persona:** Priya Nair, **fictional**. No real résumé is used.

The agent watches public job boards with two watchers and one shared, versioned memory.
- **Plan first:** it acts from a plan reviewed before the run ([`PLAN.md`](PLAN.md)).
- **Checked claims:** it emits only claims that an independent verifier re-derives from the raw responses ([`EVIDENCE_MATRIX.md`](EVIDENCE_MATRIX.md)).
- **Evidence-bound memory:** it remembers only dated, sourced observations. It never writes "closed" or "newly posted".
- **Boundaries:** it never applies, emails, messages or logs in. The only network requests are allow-listed GETs to two public board APIs.

_Technical documentation drafted by Claude Code. The plan decisions, the final review and the sign-off are Aditya's ([`review/VERDICT.md`](review/VERDICT.md)). He signed on 2026-12-06._

---

## Start here: one raw record to one consequential verdict (S50)

S50 = `ashby:notion:85947779-6b87-466a-98bc-30a640448c28`, "Software Engineer, Early Career (AI)". It was a JS3 keep, Aditya labeled it `yes`, and it is PLAN §1's running example.

| Step | Where to look | What it shows |
|---|---|---|
| 1. The raw record | `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz`, `jobs[24]`; sidecar `….meta.json` (LIVE 2026-12-06T20:54:51Z, body sha256 `22ceced960bf…`) | `location` "San Francisco, California", `isRemote` true, `workplaceType` "Hybrid", "#LI-Onsite" in the text, the pay sentence; no count in the response |
| 2. Memory | `memory/versions/seen.v0007.json` → `postings["ashby:notion:85947779-…"]` | observations `present` (Nov 10, SEEDED) and `present` (Dec 6, LIVE), each citing a capture; facts with `src` [capture id, `/jobs/24/…`] |
| 3. The digest's claims | [`out/runs/20261206T205828Z_digest/digest.md`](out/runs/20261206T205828Z_digest/digest.md), facts **F031–F037** | see the table below |
| 4. The independent check | [`…/digest_check.json`](out/runs/20261206T205828Z_digest/digest_check.json) | F031–F037: PASS, each with the raw field or quote the verifier read. The digest overall: **PASS with 3 NEEDS_HUMAN_READ flags**. F124 (`8760167002`: citizenship/clearance language that the generator's scan missed) is kept visible as a documented generator miss |
| 5. A planted error on S50 | [`evidence/planted/PLANTED.md`](evidence/planted/PLANTED.md) | F037 changed to $190,000 → FAIL on F037 only → report **WITHHELD** |

| Fact | Claim | What Priya can conclude |
|---|---|---|
| F031 | **observed present** in the Notion response of 2026-12-06T20:54:51Z (completeness unverifiable) | it was on the board at that moment. A later absence would be only "not observed in this response" |
| F032 | **first observed by the watch** 2026-11-10T23:21:15Z | the watch's own history; not when Notion posted it |
| F033 | employer `publishedAt` **2026-07-06T18:37:42Z**, meaning not established | nothing about freshness |
| F034 | location **San Francisco, California**, no secondary locations | not Boston |
| F035 | workplace **conflicting**: `isRemote=true` (meaning not established), `workplaceType=Hybrid`, “#LI-Onsite” | **she cannot conclude she can do it from Boston.** She would have to ask |
| F036 | work authorization: **no statement found by this scan** | silence, not "no sponsorship". The scan can miss things (see `8760167002` below) |
| F037 | pay **$130,000–$150,000**, only "for roles based in San Francisco and New York" | the range applies only under that condition |

**Verdict for Priya:** S50 is still worth reading, and she should ask about workplace and authorization. **Nothing here establishes that she is eligible.**

**Check it yourself in 10 seconds:** `sh scripts/personal_checks.sh`, check 1. It reads the raw file with plain Python, without any `js4` code.

---

## Language, toolchain, exact commands

- **Python 3.12.8** (standard library only at runtime) and **pytest 8.3.3**.
- macOS arm64, git, zsh/sh.
- **No model call at runtime** (VERDICT: zero Claude digest calls).
- **Claude Code CLI 2.1.310**, model `claude-opus-5-5`, used only to write the code and the documents in the session.

```bash
cd fall-2026/aditya-r/js4-plan-evidence-memory
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python -m pytest -q                      # 58 tests
.venv/bin/python tests/mutation_check.py           # plants M1–M9; each must be CAUGHT
.venv/bin/python -m js4.run offline --check        # full offline replay in a temp dir + re-verifies committed results
sh scripts/clean_extract_check.sh                  # all of the above in a fresh extraction of ONLY this folder

# individual steps (offline unless marked)
.venv/bin/python -m js4.run seeded                 # R1   SEEDED-REPLAY into memory/ (refused if memory already holds these captures)
.venv/bin/python -m js4.run digest                 # R6/R7 digest + independent verifier + publish gate
.venv/bin/python -m js4.run verify --digest out/runs/20261206T205828Z_digest/digest.md
.venv/bin/python -m js4.run planted --digest out/runs/20261206T205828Z_digest/digest.md
.venv/bin/python -m js4.run diff                   # R9   two-date diff + recomputation from raw (E18)
.venv/bin/python -m js4.run reappearance           # PLAN §11 exhaustive 15-of-93 list
.venv/bin/python -m js4.run premortem              # R8   forced two-watcher interleaving + last-writer-wins control
.venv/bin/python -m js4.run injection              # R8   instruction-shaped text through the real ingestion path
.venv/bin/python -m js4.run fresh                  # R9   "fresh is not true"
.venv/bin/python -m js4.run live                   # NETWORK: R2–R5 (budget: ≤ 3 live runs; 2 used)
sh scripts/package.sh                              # Canvas ZIP from one commit; file list compared with the tree
```

A **fresh extraction is self-contained.** Every input is in this folder (`raw/`, `config/`, `inherited/`, `resume/`), and nothing reads `../`. The ZIP was checked this way ([`evidence/clean_extract.txt`](evidence/clean_extract.txt)).

---

## What actually ran (2026-12-06)

| What | Label | Evidence |
|---|---|---|
| Board captures 2026-10-30 (Databricks) and 2026-11-10 (Databricks, Figma, Notion, deliberate 404) | **LIVE when made, by JS1/JS2**; **REPLAYED** by JS4 (SEEDED). Original observation times and JS4 ingest times are kept separately | `raw/CAPTURES.json`; `memory/versions/seen.v0001–v0003` |
| Live run 1 `20261206T205449Z_live`: 2 recon GETs, 4 board GETs, both watchers concurrently | **LIVE** | `raw/live/`, `out/runs/20261206T205449Z_live/` |
| E8 failed (calibration id from 26-day-old memory returned 404), so R5 was skipped. Amendment A1 logged | **LIVE** | PLAN §12 A1; run 1 `report.json` |
| Live run 2 `20261206T205652Z_live` (A1): 1 calibration GET (200), 30 per-job GETs (30 × 404), no board GETs | **LIVE** | `raw/live/per_job/`, `out/runs/20261206T205652Z_live/` |
| Digest, verifier, planted copy, diff, reappearance, fresh | REPLAY over the saved files | `out/`, `evidence/planted/`, `evidence/fresh_is_not_true/` |
| Aditya's final personal verification: `scripts/personal_checks.sh`, the verifier on both digests, the control inspected | **human**, using Claude's scripts | [`review/VERDICT.md`](review/VERDICT.md) *Final review*; [`FRICTIONAL.md`](FRICTIONAL.md) A–F |
| Forced two-watcher interleaving + control | **TRIGGERED ON PURPOSE**, sandbox, REPLAY inputs | `evidence/premortem/` |
| Injection demonstration | **SYNTHETIC** postings, real ingestion path | `evidence/injection/` |
| `scripts/validate_course.py` | full course tree, temporary worktree | [`evidence/validate_course/`](evidence/validate_course/) (see below) |

**Budgets used:**

| Budget | Used | Limit |
|---|---|---|
| Live runs | 2 | 3 |
| Recon GETs | 3 | 4 |
| Per-job GETs in run 2 | 30 | 30 |
| Board GET attempts in run 1 | 4 | 8 |
| Claude calls at runtime | 0 | 0 |

---

## Rubric → strongest evidence

| Component | Evidence |
|---|---|
| **The plan (14)** | [`PLAN.md`](PLAN.md) v2. The v1 → review → verdict → v2 trail is under [`review/`](review/). |
| **Evidence matrix (14)** | [`EVIDENCE_MATRIX.md`](EVIDENCE_MATRIX.md). Every emitted claim is a fact line and every fact line is checked (158/158: PASS, with 3 NEEDS_HUMAN_READ flags kept visible). |
| **Memory (14)** | the 7 versions below; the stale write in `evidence/premortem/forced/`; the two-date diff [`out/diff/DIFF.md`](out/diff/DIFF.md) (Oct 30 → Nov 10 Databricks: 827 in both, 93 first observed, 75 absent from the verified-complete board; = raw recomputation); [`evidence/fresh_is_not_true/FRESH_IS_NOT_TRUE.md`](evidence/fresh_is_not_true/FRESH_IS_NOT_TRUE.md); every fact has `src` [capture id, JSON pointer] |
| **Two workers and premortem (12)** | [`PREMORTEM.md`](PREMORTEM.md): predictions (`341fcba0`, before code) + Aditya's adoption + observations; `evidence/premortem/`, `evidence/injection/`; independence below |
| **Sign-off and driver's seat (6)** | below; **signed by Aditya, 2026-12-06** |
| Frictional · Sources | [`FRICTIONAL.md`](FRICTIONAL.md) · [`SOURCES.md`](SOURCES.md) |

**The plan (14), in detail:**
- 15 steps with inputs, outputs and permissions.
- A Mermaid DAG, plus a walk from an empty output directory.
- E1–E19, each with a testable condition and an action on failure.
- Stop/refusal table, budgets (`config/budgets.json`), and what counts as a changed condition.
- The counterexample §9, and amendment A1 §12, logged when a live result reopened E8.

**Evidence matrix (14), in detail:**
- Checks that fail differently from the producer: a separate reader and renderer, the disk-derived capture list, and a broader authorization scan.
- 6 checks executed, including the planted error (F037 → FAIL → withheld).
- Two real catches:
  - a seeded-only claim was rejected against newer evidence on disk;
  - the citizenship/clearance requirement in `8760167002`, which the generator's scan missed.

### Memory versions (`memory/versions/`, chain verified on every read)

| Version | Writer | Based on | Label | Events | sha256 |
|---|---|---|---|---|---|
| v0001 | W-GH | 0 | SEEDED-REPLAY | first_observed_by_watch 902 | `28546ed5a65a` |
| v0002 | W-GH | 1 | SEEDED-REPLAY | first_observed 237 (93 Databricks + 144 Figma), absent_from_verified_complete_board 75 | `eb4a2fa2f510` |
| v0003 | W-AB | 2 | SEEDED-REPLAY | first_observed 155 (Notion baseline) | `e7679eb0af5b` |
| v0004 | W-GH | 3 | LIVE recon | endpoint_status 2 | `5f57a5b9f76e` |
| v0005 | W-AB | 4 | LIVE | first_observed 40, not_observed_in_response 18 | `58a376595f11` |
| v0006 | W-GH | 5 | LIVE | first_observed 153, absent_from_verified_complete_board 246, **relisted_on_board 6** | `989927322a61` |
| v0007 | W-GH | 6 | LIVE per-job (A1) | endpoint_status 31 | `26a6d785bc0f` |

- **Stale write:** no natural stale write occurred in the real memory (0 rejections; the live watchers did not overlap).
- **The rejection is shown by the forced run.** W-AB's write based on v1 was rejected when v2 existed. v2's bytes are identical before and after (`d21ff8bdd25eb5ad…`). The retry produced v3 holding both watchers' updates. The control lost W-GH's update.
- **Fresh is not true (authentic):** `greenhouse:databricks:6865698002`, "Software Engineer - New Grad (2027 Start)".
  - **Memory v0005 said:** observed present (Nov 10, JS2 LIVE).
  - **At check time:** absent from the verified-complete board of 2026-12-06T20:54:51Z (845 = 845), **and** its own endpoint returned **404** at 20:56:53Z (body saved, sha256 `76fe0d64…`).
  - **Why this is evidence:** it rests on the endpoint's response, not on a board omission.
  - **The same pattern holds for 30 ids.** All are listed in `evidence/fresh_is_not_true/fresh_is_not_true.json`.

### Two watchers: are they independent?

- **Not as checks.** W-GH (Greenhouse: Databricks, Figma, the 404 board) and W-AB (Ashby: Notion) never observe the same posting, so neither can confirm the other.
- **What they share:**
  - one author (Claude Code), the store, the event rules, `observe.py`, `claims.py`, and the inherited JS1/JS2 parser and renderer;
  - so a bug in shared code fails both the same way (e.g. mutants M1, M2, M3 and M8 sit in `memory.py`, which both watchers call);
  - the compare-and-swap that protected them is itself shared code.
- **What they do not share:** their inputs. Different boards, from different ATS providers, with different completeness guarantees (Greenhouse `meta.total`; Ashby none).
- **They are two writers, not two opinions.** Whether any check counts as independent is **Aditya's decision**. He counts **K6 (workplace) and K8 (pay)**, within a stated scope (driver's seat below).

### `scripts/validate_course.py` (the course validator, not a JS4 test)

- **How it was run:** on 2026-12-06 in a temporary **full** checkout of this branch at `39a19c97` (sparse checkout disabled, 3.4 GB, every student folder present).
- **Exit status: 1, a failure.** 15/15 lessons were checked and the 13-test integration suite is OK.
- **All 184 failure lines are outside this folder:**
  - course `glossary/GLOSSARY.md` links (30) and `fall-2026-exam` (1);
  - other students' folders: Non-Python files and broken links.
- **This folder:** **0** lines mention `fall-2026/aditya-r`.
- **Output:** [`evidence/validate_course/`](evidence/validate_course/).
- **An earlier run was partial.** At `0ab81956`, a non-cone sparse checkout left student folders partly materialized. It reported 84 lines and was **not** the full tree, though this README first said it was. Corrected here.
- **Separate from the JS4 results:** the validator's exit 1 is not a JS4 test result. JS4's own checks are pytest (58 passed), the mutation check (M1–M9 CAUGHT) and `offline --check` (ALL_OK).

---

## Not checked / limitations (for Aditya to evaluate)

1. **The narrow authorization scan misses real statements.** `8760167002` requires U.S. citizenship and clearance; the generator said "no statement found by this scan", and only the verifier's broader scan flagged it (NEEDS_HUMAN_READ). Left unfixed, because a fix now would be a new rule needing new evidence.
2. **181 of the 211 Databricks absence candidates were not checked** at the endpoint (budget: 30 per run). Figma's 35 absences were not candidates at all: R5 considered only the latest Databricks capture.
3. **Consistent truncation is not detected.** A server that truncates a board and its `meta.total` together passes the completeness check. Ashby completeness is never verifiable.
4. **Exact-id matching:** a repost under a new id counts as one absence plus one first observation (e.g. 8569522002 / 8569533002).
5. **One machine:** the compare-and-swap relies on `os.link` failing atomically on an existing name. Only macOS APFS, one machine, was exercised; a network filesystem was not tested.
6. **Same author:** the verifier and the generator were written by the same author in one session.
7. **Notes carry no checks of their own:** `NOTES.jsonl` carries no hash chain; only versions do. A note could be edited without detection, but notes never feed a decision.

## Driver's seat

| Decision | What Claude Code should do | What Aditya should do | Why it stays his |
|---|---|---|---|
| The plan and its changes | draft, review (a fresh subagent), propose Δ1/Δ2, log amendment A1 | accept / modify / reject each change; review A1 | the plan decides what evidence counts; he answers for it |
| Budgets and the network boundary | read them, enforce them, refuse beyond them | set them and change them (PLAN §12) | they are permissions |
| Which check counts as independent | build checks with separate code paths and say what they share | **decide** which ones he trusts as independent of the generator. **Decided 2026-12-06:** K6 and K8, "as independent checks on the digest's reading of the source… Both checks still depend on the employer's posting, and Claude wrote both code paths. Neither establishes whether Priya can work from Boston." | the same author built both sides. Independence is a judgment about failure modes, not a property code can certify |
| What Priya concludes from S50 | report facts with sources and what they do not establish | judge whether to read, ask or apply | eligibility and fit are human judgments |
| The sign-off | prepare the checks and the record | run his own checks; sign or withhold | it attests to his own verification |

## Sign-off — Job-Search Agent 4

_Assembled by Claude Code from Aditya's final-review message (2026-12-06, [`review/VERDICT.md`](review/VERDICT.md)). Every statement is his; nothing is added._

- **Checked:**
  - S50's workplace (F035) and pay (F037) against the raw capture, via `scripts/personal_checks.sh` check 1;
  - the verifier on the clean digest (158 facts, 0 failures, 3 human-review flags) and on the planted copy (failed on F037 alone);
  - the forced two-watcher run: `('W-AB', 1, 2)`, v2 hash prefix `d21ff8bdd25eb5ad` unchanged, v3 holding both watchers' observations (S50 present, 75 Greenhouse absences);
  - the last-writer-wins control (`final_contains_gh_update: false`);
  - during plan review, three Databricks ids and both counts in the Oct 30 / Nov 10 captures.
- **How:** "Claude wrote the scripts; I ran them and compared the results myself." Comparison by hand against the raw output.
- **Not checked:**
  - the other 181 of 211 Databricks absence candidates, which are unresolved at their endpoints;
  - the broader 15-id reappearance analysis (Claude's; I checked three ids);
  - the employer's actual authorization requirements for `8760167002` (I verified only that the verifier raised the flag);
  - a natural collision between the live watchers, which did not occur; the overlap was forced in a sandbox.
- **Not claiming:**
  - that Priya can work from Boston, or is eligible for any posting;
  - that two board snapshots show an employer closing or reopening a role;
  - that "no statement found by this scan" says anything about an employer's requirements;
  - independence beyond K6 and K8 in the stated scope.
- **Signed or withheld:** **Signed, Aditya Raj, December 6, 2026.**

## Privacy

- **The persona is fictional.** Aditya's real résumé, contacts, tracker and the Claude Code conversation stay local.
- **The review-subagent report** is reproduced verbatim (`review/`). It is a review artifact, not a private chat.
- **Checked before every commit:** a scan for home paths, usernames and the email address.
- **Not submitted:** caches and `.venv/` (`.gitignore`).
