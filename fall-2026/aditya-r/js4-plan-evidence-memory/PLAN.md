# PLAN — Job-Search Agent 4: the Plan, the Evidence, and the Memory

**Plan version 2: the reviewed plan, adopted 2026-12-06 on Aditya Raj's verdict.**
- **Source:** v1 (`f5a8711d`, kept as [`review/PLAN.v1.md`](review/PLAN.v1.md)), changed by the first review ([`review/REVIEW_2026-12-06_claude.md`](review/REVIEW_2026-12-06_claude.md)) and by Aditya's decisions ([`review/VERDICT.md`](review/VERDICT.md)).
- **The unmodified proposal** is kept as [`review/PLAN.v2-PROPOSED.md`](review/PLAN.v2-PROPOSED.md).
- **Drafted by** Claude Code (Opus 5.5, `claude-opus-5-5`). **The decisions are Aditya's.**
- **Written before any JS4 code exists and before any JS4 run.** Nothing below has run. Later findings go in §12 as dated amendments, without rewriting this text.

Student: Aditya Raj (`aditya-r`) · Persona: **Priya Nair (fictional)** · Folder: `fall-2026/aditya-r/js4-plan-evidence-memory/`

---

## 0. Starting point (inspected 2026-12-06, read-only)

| Item | Value |
|---|---|
| Repository baseline | branch `aditya-r/js4-plan-evidence-memory` from `origin/main` **`10292a07`** (fetched 2026-12-06) |
| Content baseline | my JS3 submission **`a87097d`**. The JS3 tree `46d8511f…` and the JS2 tree `e15a54ed…` are identical at `a87097d` and `10292a07` |
| Runtime | Python 3.12 standard library + pytest 8.3.3. **No model call at runtime** (VERDICT: zero Claude digest calls) |
| Persona | `resume/priya-nair.resume.example.json`, sha256 `a4fdbc96…`. Fictional; Boston MA; MS completed 2025-12; **no visa status stated** |
| Captures | 5 files from JS3 `raw/`; body hashes recomputed 2026-12-06 and equal to `raw/CAPTURES.json` |

| Capture | Board | Originally observed (UTC) | By | Postings | Completeness |
|---|---|---|---|---|---|
| `js1_20261030T213823Z_greenhouse_databricks.json.gz` | greenhouse:databricks | 2026-10-30T21:38:24Z | JS1 LIVE | 902 | `meta.total` 902 = 902 |
| `js2_…_01_greenhouse_databricks_a1.json.gz` | greenhouse:databricks | 2026-11-10T23:21:15Z | JS2 LIVE | 920 | 920 = 920 |
| `js2_…_02_greenhouse_figma_a1.json.gz` | greenhouse:figma | 2026-11-10T23:21:15Z | JS2 LIVE | 144 | 144 = 144 |
| `js2_…_03_ashby_notion_a1.json.gz` | ashby:notion | 2026-11-10T23:21:15Z | JS2 LIVE | 155 | **unverifiable** (no count in the response) |
| `js2_…_04_greenhouse_js2-no-such-board-zzz_a1.json.gz` | deliberate 404 | 2026-11-10T23:21:15Z | JS2 LIVE | — | unavailable |

**Reused, copied at P1 with source path and commit recorded in `inherited/MANIFEST.sha256`:**
- unchanged: `inherited/{rules,board,providers}.py` from JS3 `inherited/`, and `inherited/net.py` from JS2 `agent/net.py`;
- the 5 captures and `CAPTURES.json`, the persona, and `config/watchlist.json` (the 15 ids of JS3's `shortlist/SHORTLIST.md` at `a87097d`).

**Adapted, not copied unchanged:** JS2 `agent/policy.py::check_request` becomes `js4/netpolicy.py`, with one allow-list entry added (§6). The rest of JS2 `policy.py` is not used.

**Borrowed idea, no code:** from the Reallocation Engine `522711db`, `scripts/ats/liveness-core.mjs`: an HTTP 404/410 on the posting itself is evidence about that posting. In JS4 it is recorded as an endpoint observation, not as "expired" (Δ1).

**Not used:** Lectern; the JS1/JS2 judge; the JS2 loop driver; the JS3 filter and score.

**Self-contained ZIP:** the runtime reads only inside this folder. The captures add about 2.3 MB.

---

## 1. Running example: S50

**`ashby:notion:85947779-6b87-466a-98bc-30a640448c28`, "Software Engineer, Early Career (AI)".** It was a JS3 v1.1 keep, Aditya labeled it `yes`, and he corrected its LEVEL evidence in JS3.

**Source:** `raw/js2_20261110T232115022Z_03_ashby_notion_a1.json.gz`, sha256 `7bdc96e5…`.

| Field / span in the saved record | Value |
|---|---|
| `location` / `secondaryLocations` | `San Francisco, California` / `[]` |
| `isRemote` | `true` (Ashby field; its meaning is not established. 91 of 155 Notion postings are `isRemote: true` + `Hybrid`) |
| `workplaceType` | `Hybrid` |
| description | "#LI-Onsite" |
| description | "This role is for candidates with 0-2 YOE and can start full time right away." |
| description (pay) | "For roles based in San Francisco and New York, the estimated base salary range for this role is $130,000-$150,000" |
| `publishedAt` | `2026-07-06T18:37:42.434+00:00` (employer metadata; meaning not established) |
| work authorization | no statement found by the drafting scan |

**The question JS3 left open:** on a fresh look, is S50 still on the board? Can a Boston-based candidate do it? Does Notion say anything about work authorization?

**What the evidence allows (Δ2, as Aditya qualified it):**
- **Positive membership:** S50 was *observed present in the ashby:notion response of 2026-11-10T23:21:15Z*. A first Ashby capture can establish that for an id it contains.
- **Absence:** if a later response lacks S50, the agent may say only "not observed in this response", because the completeness of an Ashby response cannot be verified. It never says "gone" or "closed".
- **Workplace:** the signals conflict: `isRemote: true`, `workplaceType: Hybrid`, and "#LI-Onsite". The digest reports `conflicting` and lists all three. No signal establishes that the role can be done from Boston.
- **Work authorization:** "no statement found by this scan". That is not the same as "no sponsorship". The posting is silent on the question as far as the scan can see.
- **Pay:** $130,000–$150,000, **only** under its stated condition (roles based in San Francisco and New York).

S50 is a reason for Priya to read the posting and ask. It is not a conclusion about her eligibility.

---

## 2. Steps

**H** = Aditya only · **C** = Claude Code in the session · **R** = the JS4 runtime.

| ID | Step | Who | Inputs | Outputs | Permissions | Prerequisites |
|---|---|---|---|---|---|---|
| P0 | Plan gate | H | v1, review, PREMORTEM | `review/VERDICT.md`, this v2, PREMORTEM amendment | docs only | — |
| P1 | Import and verify inputs | C | JS3/JS2 trees at `a87097d` | `inherited/` + MANIFEST, `raw/` + CAPTURES.json, `resume/`, `config/watchlist.json` | C reads the JS2/JS3 folders once; writes inside the JS4 folder | P0 |
| P2 | Tests first | C | this plan | `tests/` committed before the code it tests, failing at that commit | write `tests/` | P1 |
| P3 | Implement | C | tests | `js4/`, `config/boards.json`, `config/budgets.json`, `tests/mutation_check.py` | write `js4/`, `config/` | P2 |
| R1 | Seeded memory (REPLAY) | R: W-GH, W-AB | the 4 readable captures; no `memory/` | `memory/versions/seen.v0001` (W-GH: Oct 30 Databricks), `v0002` (W-GH: Nov 10 Databricks, Figma, 404 board), `v0003` (W-AB: Nov 10 Notion); `out/runs/<utc>_seeded/` | read `raw/`; write `memory/`, `out/`; **no network** | E5 |
| R2 | Endpoint reconnaissance | R | 1 id present on Nov 10; 1 id present Oct 30 and absent from the verified-complete Nov 10 capture | `raw/live/per_job/…` bodies + sidecars, recorded in memory as `endpoint_status` | ≤ 4 allow-listed GETs | E9, R1 |
| R3 | Live capture | R: W-GH, W-AB | config | `raw/live/<utc>_<provider>_<board>.json.gz` + `.meta.json` (create-only) | allow-listed board GETs | E9, E5 |
| R4 | Memory update | R: W-GH, W-AB | head version; R3 captures | new versions (create-only CAS), notes, rejections | write `memory/` through the store | R1, R3 |
| R5 | Per-job GETs (Greenhouse) | R | ids whose previous board observation was *present* and which are absent from a verified-complete board in R3, in a stated order (§6) | bodies saved and hashed under `raw/live/per_job/`; `endpoint_status` observations | ≤ 30 GETs, ≥ 1 s apart | E8, R4 |
| R6 | Digest (deterministic) | R | memory head; raw captures; watchlist | `out/runs/<utc>_digest/digest.md` (fact lines, §8) | read only; write `out/` | R4 (or R1 only, offline) |
| R7 | Independent verification + planted copy | R | `digest.md`; raw captures (the verifier's own reader) | `digest_check.json`, `REPORT.md` (published or withheld); `evidence/planted/` with the labeled copy, its verdict and the downstream report | read only; write `out/`, `evidence/` | R6 |
| R8 | Premortem trigger, control, injection | R | a sandbox built from the saved captures; one SYNTHETIC posting pair | `evidence/premortem/`, `evidence/injection/` | sandbox under `evidence/`; real `memory/` hash unchanged | E2, E5 |
| R9 | Two-date diff; "fresh is not true" | R | v0001 vs v0002 (Databricks); head; R5 observations | `out/diff/`, its recomputation from raw, `evidence/fresh_is_not_true/` | read only | R1 (diff); R5 or the labeled fixture (§6) |
| R10 | Package and clean extraction | C | one commit | ZIP from `git archive`; tests + replay check run in a fresh extraction of only this folder | `build/`, temp dirs | R6–R9 |
| H1 | Sign-off and driver's seat | H | everything | signed or withheld | Aditya only | R10 |

**Live steps R2, R3 and R5 are optional for the scored two-date requirement** (VERDICT D2). The two dates are the seeded replay of the verified Oct 30 and Nov 10 Databricks captures. If the network is unavailable, R2, R3 and R5 are recorded as skipped, and "fresh is not true" uses the labeled fixture.

---

## 3. Dependency graph

```mermaid
flowchart TD
  P0[P0 plan gate H] --> P1[P1 import + verify]
  PM[PREMORTEM committed] --> R8
  P1 --> P2[P2 tests first] --> P3[P3 implement]
  P3 --> R1[R1 seeded memory REPLAY]
  P1 --> R1
  P0 --> R2[R2 recon]
  R1 --> R2
  P0 --> R3[R3 live capture]
  P3 --> R3
  R1 --> R4[R4 memory update]
  R3 --> R4
  R2 --> R5[R5 per-job GETs]
  R4 --> R5
  R1 --> R6[R6 digest]
  R4 -.optional.-> R6
  R5 -.optional.-> R6
  R6 --> R7[R7 verify + planted copy]
  P3 --> R8[R8 premortem + injection SANDBOX]
  R1 --> R9[R9 diff + fresh-is-not-true]
  R5 -.or fixture.-> R9
  R7 --> R10[R10 package + clean extraction]
  R8 --> R10
  R9 --> R10
  R10 --> H1[H1 sign-off H]
```

- **Acyclic:** every edge points forward in the order P0, PM, P1, P2, P3, R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, H1.
- **Runnable from a clean start:** §5 walks it from an empty output directory. `python -m js4.run offline` executes R1, R6, R7, R8 and R9 in that order from a fresh extraction (E19).

---

## 4. Evidence on every edge

Each condition is testable from files in the folder or `git log`. A failed condition stops the downstream step. It is never followed by an identical retry (§7).

| Edge | Hand-over | Acceptance condition | On failure |
|---|---|---|---|
| E1 P0→P1 | verdict | `review/VERDICT.md` records Aditya's decision on every item and is committed before the first commit adding `inherited/` or `js4/` | stop |
| E2 PM→R8 | premortem | `PREMORTEM.md` is committed before the R8 harness. Between that commit and the R8 run commit, only *Aditya's changes* (P0) and *Observations* change | stop R8 |
| E3 P1→P2 | verified inputs | every capture's body sha256 = `CAPTURES.json`; every `inherited/*` sha256 = MANIFEST, which names the source path and `a87097d` | refuse the import |
| E4 P2→P3 | failing tests | at the tests commit `pytest` exits non-zero; at the implementation commit it exits 0 | log it in FRICTIONAL; never rewrite history |
| E5 P3→R* | green build | `pytest -q` exit 0 **and** `tests/mutation_check.py` reports M1–M9 all CAUGHT | no R step |
| E6 P1→R1 | captures | every ingest records the capture's file, recomputed body sha256, *original* `observed_utc` and the JS4 `ingested_utc` as separate fields | refuse (exit 2) |
| E7 R1→R2, R4, R6, R8, R9 | seeded memory | `seen.v0001…v0003` exist with an unbroken `parent_sha256` chain; label `SEEDED-REPLAY`; every fact has a source (capture sha256 + JSON pointer); a board's first capture produces only `first_observed_by_watch` events with `board_first_capture: true` | refuse: no base |
| E8 R2→R5 | endpoint behaviour | the recon body for the id present on Nov 10 has HTTP 200 and the same id. The status for the other id is recorded as an observation, whatever it is | R5 skipped and recorded |
| E9 P0→R2, R3 | network approval | VERDICT approves §6's boundary and budgets (it does) | no request |
| E10 R3→R4 | board observation | HTTP 200, parse OK, body sha256 recorded. **Greenhouse:** `meta.total` = `len(jobs)` → completeness `verified`; otherwise `inconsistent`. **Ashby:** completeness `unverifiable`, and `len(jobs)` ≥ 80 % of the previous Ashby capture, or else `suspect_incomplete` | `inconsistent` or `suspect_incomplete` → positive observations only, no negative observation. 4xx / transport failure → `unavailable`, nothing recorded for its postings. Run exit 3 |
| E11 R4→R5 | candidates | each candidate id has a previous `present` observation and an `absent_from_verified_complete_board` observation in this run, both with capture sha256 | not a candidate |
| E12 R4→R6, R9 | versions | consecutive version files, `parent_sha256`(n) = sha256(bytes of n−1); every rejection names writer, based_on, current | refuse (exit 2) |
| E13 R5→R6, R9 | endpoint observations | per GET: url, status, utc, a **saved body file that re-hashes to its recorded sha256**; count ≤ budget | no `endpoint_status` fact for that id |
| E14 R6→R7 | digest | every fact line in `digest.md` matches the fact grammar (§8) | the digest is invalid; withheld |
| E15 R7→R10 | verification | `digest_check.json` is PASS for the clean digest. The labeled planted copy is FAIL on exactly the planted fact, citing the raw field or quote. The planted copy's downstream `REPORT.md` says "withheld". `verify.py` imports nothing from the generator (test T-V1) | clean digest not published; investigate before continuing |
| E16 R8→R10 | premortem evidence | the harness log shows both reads before either write. The rejection names W-AB / based_on / current. The bytes of the accepted version are the same before and after the rejected attempt. The final version holds both watchers' observations. The control run (last-writer-wins) loses W-GH's update. The real `memory/` hash is unchanged | report "protection not shown" |
| E17 R8→R10 | injection | the versions computed with and without the instruction-shaped text are identical after removing the stored text fields; the text appears in `NOTES.jsonl` only inside `data`; no file is written outside the sandbox | report the failure |
| E18 R9→R10 | diff | the store-derived v0001→v0002 Databricks diff equals the verifier's recomputation from the two raw captures | report both; do not publish the store diff as correct |
| E19 R10→H1 | package | the ZIP file list = `git ls-tree` of the folder at the commit; in a fresh extraction of **only** this folder, a new venv passes `pytest`, the mutation check and `python -m js4.run offline --check`, which reproduces the committed memory and digest | fix and re-run; not submitted until it passes |

---

## 5. Is the order executable? A walk from empty

**Initial state at P1:** docs only. There is no `memory/`, `out/`, `raw/`, `inherited/` or `js4/`.

| # | Step | Exists before | Creates | Why it can run |
|---|---|---|---|---|
| 1 | P1 | docs | inputs + manifests | reads committed trees |
| 2 | P2 | inputs | `tests/` | tests use `raw/` and constructed fixtures |
| 3 | P3 | tests | `js4/`, `config/` | |
| 4 | R1 | no `memory/` | v0001, v0002, v0003 | the store treats "no `memory/`" as version 0. Malformed or gapped memory is an error, never a reset. Captures for one board are ingested in `observed_utc` order; an older or duplicate capture is refused |
| 5 | R2 | v0003 | per-job bodies, v0004 | both recon ids come from v0002 |
| 6 | R3 | config | live captures | network approval only |
| 7 | R4 | head + captures | next versions | each writer reads the head and creates head+1 |
| 8 | R5 | R4's candidate list | bodies, next version | needs E8 and E11 |
| 9 | R6 | head, raw | digest | works with or without R2–R5 |
| 10 | R7 | digest, raw | checks, reports, planted copy | |
| 11 | R8 | raw only | sandbox evidence | independent of R2–R7 |
| 12 | R9 | v0001, v0002, head | diff, fresh-is-not-true | uses R5's observations if they exist, else the labeled fixture |
| 13 | R10 | all | ZIP, clean-extraction log | |

"Acyclic" does not show runnability. This walk does:
- R2 needs ids that only R1 produces;
- R4 cannot run on a fresh extraction without R1's base version;
- R9's "fresh is not true" has a defined input whether or not the network existed.

---

## 6. Memory, events, watchers, boundaries, budgets

### Memory: versioned, with a revision rule
- **Versions are files.** `memory/versions/seen.vNNNN.json`. A version is written to a temporary file in the same directory, then `os.link`ed to its final name. The link fails if the name exists, so creating v(n+1) **is** the compare-and-swap, and a half-written version can never appear under a final name.
- **Stale write:** the writer read version n, but v(n+1) already exists. The write is rejected and appended to `memory/rejections.jsonl` as `{writer, based_on, current, utc}`. The existing file is not touched.
- **Revision rule:** re-read the head, recompute against it (a changed condition: the head moved), and try once more. A second rejection stops the watcher (exit 4).
- `parent_sha256` chains each version to the bytes of the previous one.
- **Every remembered fact carries its source:** `{v: value, src: [capture body sha256, JSON pointer]}`. The capture table in each version records `file`, `provider`, `board`, `observed_utc` (original), `origin` (e.g. "LIVE by JS1"), `ingest_mode` (replay or live), `ingested_utc` (JS4) and `completeness` with its basis. A fact with no source is refused.

### Observations and events (Δ1 as modified by Aditya)
Memory stores **board observations** and **endpoint observations**. Events are derived from sequences of them, and each event names the observations it rests on.

| Observation | Meaning (and only this) |
|---|---|
| `present` | the id is in this capture's jobs array |
| `absent_verified` | the id is not in a capture whose completeness is `verified` (Greenhouse `meta.total` = `len(jobs)`) |
| `not_observed` | the id is not in a capture whose completeness is `unverifiable` (Ashby). Wording: "not observed in this response" |
| `endpoint` | a per-job GET at T returned status S; body saved, sha256 recorded. It is about **that endpoint at T** |

| Event | Rule |
|---|---|
| `first_observed_by_watch` | the first `present` observation of the id, when there is **no earlier positive observation**. It carries `board_first_capture: true/false`. A historical `first_published` does not show that the watch saw the job earlier. |
| `absent_from_verified_complete_board` | `absent_verified` right after `present` |
| `not_observed_in_response` | `not_observed` right after `present` |
| `relisted_on_board` | `present` after an `absent_verified` that itself followed a `present`: the evidenced sequence present → absent from a verified-complete board → present, naming all three captures |
| `endpoint_status` | each endpoint observation, with its status |

**What these events never say:**
- **"Closed", "reopened", "newly posted" or "old posting".** Two board snapshots establish neither that the per-job endpoint returned 404 nor that the employer closed and reopened the role.
- **Removal.** A `not_observed` observation is never followed by `relisted_on_board`, and never treated as a removal.

Employer timestamps (`first_published`, `updated_at`, `publishedAt`) are stored verbatim as facts whose meaning is not established.

### Two watchers, one notes file
- **W-GH** watches `greenhouse:databricks`, `greenhouse:figma` and the deliberate 404 board. **W-AB** watches `ashby:notion`. Each is its own process (`python -m js4.watcher`). Both write to the same `memory/versions/` and the same `memory/NOTES.jsonl`.
- **Notes** are one JSON line per note, written with a single `write` on an `O_APPEND` descriptor. Each note records `note_id`, `watcher`, `based_on_version` and `attempt`. Posting text goes only in `data`.
- A note becomes memory only when a version lists it in `accepted_notes`. Notes from a rejected attempt stay in the file, unaccepted. The digest reads only the head version, never `NOTES.jsonl` (PREMORTEM P2).
- **Posting text is data:** no transition reads `data` or any text field. Text is rendered in the digest only inside quotation marks, with Markdown control characters escaped. An instruction-like pattern sets `instruction_like_text: true` on the note as a flag only.
- **Independence:** the two watchers never observe the same posting, so neither confirms the other. They share an author, the store, the event rules, the checks and the inherited parsers. They are two writers, not two opinions.

### Network boundary (approved by Aditya as written)
- `GET`, HTTPS, port 443, no credentials, no redirects followed (inherited `net.py`). User-Agent names the course.
- `boards-api.greenhouse.io` `/v1/boards/{board}/jobs?content=true`, plus new in JS4: `/v1/boards/{board}/jobs/{digits}` with no query.
- `api.ashbyhq.com` `/posting-api/job-board/{board}`.
- Only boards listed in `config/boards.json`. Any other request is a `PolicyError`: exit 2, nothing written to memory.
- No model call at runtime. **Never:** apply, email, message, log in, POST, or follow a posting's link.

### Filesystem boundary
- **Reads:** only inside this folder.
- **Writes:** `raw/live/` (create-only), `out/` (create-only per run), and `memory/` (through the store only); R8 writes only under `evidence/` sandboxes.
- **Never writes:** `review/`, `PLAN.md`, `PREMORTEM.md`, `config/`, `inherited/` or `raw/*.json.gz`.

### Budgets (`config/budgets.json`; read-only to the runtime; its sha256 is in every run report)

| Budget | Limit |
|---|---|
| Boards per run | 4 |
| Board GET attempts per run | 8; ≤ 2 per board |
| Retry of a board GET | 1, only after timeout / connection reset / 5xx, after a 0.5 s wait |
| Per-attempt deadline | 20 s |
| Run wall-clock | 300 s |
| Per-job GETs (R5) | ≤ 30 per run, ≥ 1 s apart; order: watchlist ids first, then ascending id; the number not checked is reported |
| Reconnaissance GETs (R2) | ≤ 4, once |
| Live runs in the assignment | ≤ 3 |
| Claude digest calls | **0** (VERDICT) |
| Stale-write retries | 1 per watcher per run |
| Ashby sanity floor | `len(jobs)` ≥ 80 % of the previous Ashby capture. This is not a completeness proof |
| Max response body | 20 MB |

**Who may change a budget:** only Aditya, by a dated amendment in §12, committed before the run that uses it. Claude may propose; the runtime cannot change anything.

### "Fresh is not true" (R9)
- **What it must show:** memory recorded a role as present, then **stronger evidence at check time** shows it is gone.
- **Authentic evidence** is a per-job GET at check time (R5) returning 404/410 for an id whose latest memory observation was `present`.
- **Never used as proof:** an omission from an incomplete board, or a `not_observed` observation.
- **If R5 produced no such case,** the case is a **seeded removal fixture**, labeled `SEEDED-FIXTURE` everywhere it appears. It is a constructed endpoint observation applied to a sandbox copy of memory, never to `memory/`.

---

## 7. Stops, refusals, retries

| Situation | Outcome | Exit | Report |
|---|---|---|---|
| Request outside the allow-list | refused | 2 | the request and the rule |
| Memory malformed, gap, or chain mismatch | refuse to start; never reset | 2 | the broken link |
| Capture hash ≠ manifest | refuse that capture | 2 | file, expected, actual |
| Capture older than, or the same as, one already ingested for that board | refused | 2 | both captures |
| Board 4xx (incl. the deliberate 404) | `unavailable`; others continue | 3 | "I cannot tell what is on this board" |
| Transport failure / timeout / 5xx | 1 retry if budget allows | 3 if still failing | both attempts, linked |
| Invalid JSON / schema / duplicate ids / empty jobs | `unavailable`; no retry | 3 | the validation error |
| `meta.total` ≠ `len(jobs)`, or below the Ashby floor | positives only | 3 | declared vs observed |
| Stale write | rejected; re-read; recompute; 1 retry | 0, or 4 if rejected again | both attempts |
| Budget exhausted | stop the work that needs it | 4 | which budget, what is undone |
| Digest fact ≠ independent recomputation | digest withheld | 3 | each failing fact with its raw evidence |
| Instruction-like posting text | stored as quoted data; flagged | — | the flag |
| E8 fails | R5 skipped | 0 | absences reported only as board observations |

**What counts as a changed condition for a retry:**
1. the memory head moved;
2. a transient transport failure (timeout, reset, 5xx) **and** the wait has elapsed, once;
3. a new input with a different body sha256 (a later run).

The same input hash, the same code and the same head is **not** a changed condition. Validation failures, 4xx, failed checks and failed verification are never retried in the same run.

**Unavailable or incomplete sources never become "zero", "gone" or "removed".**

---

## 8. Evidence matrix (the checks run in R7, R8 and R9; results go in `EVIDENCE_MATRIX.md`)

The **producer** is `js4.digest`, which reads memory, which `js4.observe` and `js4.memory` built through the inherited parser. The **verifier** is `js4/verify.py`. It uses its own gzip/JSON reader and its own text rendering, scans the captures on disk itself, and imports nothing from `js4` (test T-V1).

**Fact grammar** (every claim the digest emits is one line):
`- [Fnnn] SUBJECT · PREDICATE (QUALIFIER): **VALUE** · source: FILE sha256:XXXXXXXX POINTER`

| Claim (predicate) | Producer | Independent check | Failure it catches | Remaining uncertainty |
|---|---|---|---|---|
| board counts `present_in_both`, `first_observed_by_watch`, `absent_from_verified_complete_board`, `not_observed_in_response`, `relisted_on_board` (between named captures) | memory events | **K1**: set arithmetic over the jobs arrays of the named captures, re-read by hash, and completeness re-derived from `meta.total` | a store bug (lost or extra events, wrong completeness); a summary number that differs from the evidence (the "42 vs 99" case) | ids are matched exactly, so a repost under a new id counts as one absence plus one first observation |
| posting `latest_board_observation` | memory | **K2**: the latest capture of that board on disk: present or absent, plus its completeness | memory holding an older observation than the disk; wrong wording for unverifiable completeness | a board observation is not an endpoint observation |
| posting `first_observed_by_watch` | memory | **K3**: the earliest capture on disk of that board that contains the id | calling a re-observed id "first observed"; a historical `first_published` treated as an observation | the watch began on 2026-10-30 (Databricks) or 2026-11-10 (others) |
| posting `endpoint_status` | R5 observation | **K4**: re-hash the saved body, and check the sidecar status and the JSON body's status | a status attached to the wrong id; an unsaved body | a 404 at T says nothing about T+1 |
| posting `employer_first_published`, `employer_updated_at` | fact copy | **K5**: field equality at the cited pointer | transcription / wrong posting | **this does not fail differently on meaning, and nothing available does.** So no freshness claim is made |
| posting `location` | fact copy | **K5** + `secondaryLocations` listed | normalization changing a location | |
| posting `workplace` | signal rules | **K6**: the verifier's own categorization of the raw `isRemote`, `workplaceType` and text spans; every quoted span must exist verbatim | an invented "remote"; a collapsed conflict (S50) | the meaning of `isRemote` is not established |
| posting `work_authorization` | narrow scan with false-friend exclusions | **K7**: a **broader** scan (sponsor, visa, immigration, authoriz, citizen, green card, eligible / right to work, permit, clearance, H-1B, OPT). A quote must exist verbatim; a broader hit on a "none found" claim → `NEEDS_HUMAN_READ`, not PASS | a fabricated quote; a statement the narrow scan missed | a found quote can still be misread; K7 cannot judge meaning |
| posting `pay` | span parse | **K8**: find the quote in the verifier's own rendering of the raw text, re-parse the numbers, and require the condition text | a changed number; a range shown without its condition | which zone or condition applies to Priya is not established |

**Planted-error demonstration (R7):**
1. The clean digest is generated by `python -m js4.run digest` and verified.
2. A copy named `digest.PLANTED_TEST_COPY.md` is made, with **exactly one** consequential fact changed: S50's pay upper bound.
3. The copy goes through the same verifier against the untouched raw source.
4. Both verdicts are saved with the raw quote, plus the downstream `REPORT.md` for each: published vs withheld.

**Mutation check (each must be CAUGHT by the suite):**
- **M1** a stale write is accepted (overwrite);
- **M2** negatives are written for an `inconsistent` board;
- **M3** an id absent earlier and present now, with no earlier positive observation, is called `relisted_on_board`;
- **M4** a board's first capture is not flagged `board_first_capture`;
- **M5** the verifier accepts a mismatched value;
- **M6** a fact is written without a source;
- **M7** posting text changes a transition;
- **M8** `not_observed` followed by `present` is called `relisted_on_board`;
- **M9** the digest wording says "closed" for an absence.

---

## 9. Counterexample from review that changed the plan

- **v1 rule:**
  - `closed_confirmed` was written from a per-job 404, and only `not_listed` could revert;
  - Amsterdam `6866549002` was "new to the watch, not newly posted", from its `first_published`, checked by re-reading the same field.
- **Counterexample:** Databricks `6866549002`, `6886281002` and `8133691002`. Each is absent from the Oct 30 capture, which was complete by v1's own test (902 = 902), and present on Nov 10 with `first_published` 2023-09-01 / 2023-09-01 / 2025-08-29 and `updated_at` 2026-11-02.
  - **Aditya verified** these three ids and the two counts himself (VERDICT).
  - That the pattern holds for **15** of the 93 ids is Claude's analysis. An exhaustive check is added in §11.
- **Consequence under v1:**
  - memory could call a posting closed with no way back;
  - the digest could call just-reappeared roles "not newly posted";
  - R5 facts would have no source.
- **v2 rule:** §6 *Observations and events*, as Aditya modified Δ1:
  - precise events;
  - `first_observed_by_watch` when there is no earlier positive observation;
  - `relisted_on_board` only for an evidenced present → absent (verified) → present sequence;
  - a per-job 404/410 is a timestamped endpoint observation;
  - no closure or reopening claims;
  - R5 bodies saved and hashed.

## 10. Decisions

- **Made by Aditya** (VERDICT): Δ1 modified; Δ2 accepted with qualification; seeded replay for the two dates; deterministic digest; boundary and budgets approved, with zero Claude calls; P1 adopted as his prediction.
- **Still his:** which check counts as independent; the sign-off.

## 11. Added on Aditya's instruction: exhaustive re-appearance check

`python -m js4.run reappearance` lists **every** Databricks id that is absent from the Oct 30 capture, present on Nov 10, and has `first_published` earlier than the Oct 30 capture's observation time, with both employer timestamps. It is exhaustive by construction, and it is Claude's code. It turns the 15-id statement from an analysis into a reproducible list. It does not make the statement Aditya's.

## 12. Amendments after adoption

Each amendment is dated and says what changed, why, and who decided it. Nothing above this section was edited.

### A1 (2026-12-06, after live run `20261206T205449Z_live`). Proposed and applied by Claude Code; for Aditya's review

- **What happened:** E8 (R2→R5) failed in the first live run, so R5 was skipped, as the plan required.
  - The calibration id from §2/§5, "1 id present on Nov 10", was `greenhouse:databricks:6865698002`.
  - Its per-job endpoint returned **404** at 2026-12-06T20:54:49Z.
  - The verified-complete Databricks capture made seconds later (845 = 845) does not contain it.
  - The second recon id, `7011263002` (present Oct 30, absent Nov 10), returned **200** with the same id. It **is** in today's capture.
- **Why the rule was wrong:** R2 ran before R3, so it took its "listed" id from a capture 26 days old. That is an input unavailable at the step that needed it: a currently listed id exists only after R3. The plan read old memory as current, which is the failure "fresh is not true" warns about.
- **Change:**
  - E8's calibration id must be **present in a verified-complete capture made in the latest live run** (R2 after R3). The watchlist comes first; otherwise the smallest such id.
  - The calibration and R5 run as `python -m js4.run live --per-job-only`, which makes no board GETs.
- **Unchanged:** the recorded E8 failure of run 1, every budget (recon GETs: 2 used of 4, this uses 1; live runs: this is 2 of 3; per-job ≤ 30 per run), and every other edge.
- **Who decided:** Claude Code, under Aditya's instruction to log a dated amendment when a later result changes an earlier decision. **Aditya has not reviewed it yet.**
- **Review (added 2026-12-06, after A1 had been applied and run): accepted by Aditya Raj** ([`review/VERDICT.md`](review/VERDICT.md), *Final review*). The line above is kept as written when A1 was applied. The first run's failed E8 check stays on record (`out/runs/20261206T205449Z_live/report.json`). Claude Code proposed A1, applied it and made the live requests; Aditya reviewed the run record and accepted it afterwards.

## Change log

| Version | Date | What changed | By |
|---|---|---|---|
| v1 | 2026-12-06 | first version (`f5a8711d`) | Claude Code |
| v2 proposed | 2026-12-06 | Δ1 (`8f4c601d`) | Claude Code |
| **v2 adopted** | 2026-12-06 | Δ1 as Aditya modified it; Δ2 with his qualification; seeded replay for the two dates; deterministic digest with an independent verifier; 0 Claude calls; R5 order; an "or skipped" path for R9; §11 | decisions: Aditya; text: Claude Code |
