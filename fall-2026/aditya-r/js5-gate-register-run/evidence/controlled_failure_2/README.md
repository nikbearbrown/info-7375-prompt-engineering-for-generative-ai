# Controlled failure PM-2: a consistently tampered capture (casebook entry)

- **Label:** **DELIBERATELY PLANTED**, in a **temporary copy only**. The repository's raw files were never modified.
- **Decisions:** every decision presented is **SYNTHETIC**.
- **Who requested it:** Aditya, on 2026-12-10: "if you can identify a distinct failure whose outcome you have not already observed, complete one additional concise demonstration." He also wrote that his acceptance "applies only to PM-1". The review of this recovery is the separately attributed technical review in [`review/PM2_REVIEW_2026-12-10.md`](../../review/PM2_REVIEW_2026-12-10.md).

| Step | Commit | UTC |
|---|---|---|
| Prediction Q-a to Q-e, independent check, recovery criterion | `61df12b7` ([pre-mortem PM-2](../../packet/pre-mortem.md#pm-2-a-consistently-tampered-capture-second-controlled-failure-requested-by-aditya-on-2026-12-10)) | written 05:03Z |
| Trigger code and independent check (`js5/failure2.py`, `scripts/verify_manifest.py`) | `b80fe7d2` | |
| Harness fix, found by **reading** the code before any run (a partial copy would have shown unrelated manifest entries as MISSING) | `7dba1834` | |
| **Formal trigger, before the fix** (the first run of any PM-2 code) | `f09ef227` → [`before_fix_observed/`](before_fix_observed/RESULT.json) | **05:04:43Z** |
| Recovery: the provenance check in `js5/inputs.py` and G3 | `6dcf5e35` | 05:06:21Z (run) |
| Technical review (T1–T8), then the revised recovery | `d68a44e7` → the next commit | |

**No smoke test came before the prediction.** The first execution of any PM-2 code was the formal trigger at 05:04:43Z.

## 1. Prediction

See the [pre-mortem](../../packet/pre-mortem.md#predictions-q-a-to-q-e-locked-here-none-observed). The central prediction was that **the checker and the gate would both miss it**, and only the manifest would catch it.

## 2. Input and planted change

- **Input:** S50 (`/jobs/24`) in `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz`.
- **Planted change:**
  - `workplaceType` "Hybrid" → "Remote";
  - "#LI-Onsite" removed from `descriptionHtml` and `descriptionPlain`;
  - the file re-gzipped;
  - the sidecar's `body_sha256` rewritten to `0bdbc377…`, so that the capture and its sidecar agree.

## 3. Command

```bash
python3 -m js5 failure2
```

The full output is [`formal/stdout.txt`](formal/stdout.txt); the full result is [`formal/RESULT.json`](formal/RESULT.json).

## 4–5. What the system reported, and what the independent check observed (before the fix)

[`before_fix_observed/`](before_fix_observed/RESULT.json), unedited:

| # | Observed | Prediction |
|---|---|---|
| Q-a | `run --rules S1.1` succeeded. S50 is **covered**, with "remote in the US (stated)", and the proposal covers 3 items (S50, `6233043004`, `5551532004`), fingerprint `65a43063…` | held |
| Q-b | the independent **checker: `PASS`** (38 OK); its capture-bytes row is OK | held: **the checker missed it** |
| Q-c | a synthetic approval through the demonstration gate: **`APPROVED`** | held: **the gate missed it** |
| Q-d | `scripts/verify_manifest.py`: exit 3, with exactly 2 entries not OK (the Notion `.json.gz` and its `.meta.json`) | held: **the manifest caught it** |

**The gap between report and evidence.**
- **What JS5 reported:** everything is consistent, and S50 can be held remotely.
- **What the provenance record shows:** the bytes changed after checkpoint 0.
- **Why the checks missed it:** every JS5 check compared the bytes with a sidecar that the same edit had rewritten.

**Why the manifest check is independent:**
- It compares raw file bytes. It parses no JSON and imports nothing from `js5`.
- It anchors to `MANIFEST.sha256`, written at checkpoint 0 (`9396346d`, before any JS5 code) from JS3/JS4's committed bytes, not to anything the run produces.

**What it shares with the run:** it lives in the same folder. Someone who also rewrites `MANIFEST.sha256` defeats it. Only the git history on GitHub, or JS4's own files, would then show the edit.

## 6–7. Containment and recovery

- **The correction (first version, `6dcf5e35`):** the bytes of every `raw/` file, and of its sidecar, must equal `MANIFEST.sha256`, and the manifest must list them. This is enforced in `js5/inputs.read_capture`, so both the run and the gate's G3 apply it.
- **Revised after the technical review:** the first version was narrower than its criterion. See "Corrections after the PM-2 technical review" below.
- **The bypass:** the keyword `provenance_check=False` exists so `failure2` can re-create the pre-fix state in its temporary copy. No CLI option reaches it (`test_cli_has_no_switch_to_disable_provenance`).
- **What was observed after the fix** ([`formal/RESULT.json`](formal/RESULT.json) → `Q-e (after the fix)`):
  - the same tamper made `run` **refuse**: "provenance: raw/live/…notion.json.gz differs from MANIFEST.sha256";
  - the gate rejected the saved tampered proposal with **`SCOPE_INVALID`** (G3);
  - on untampered inputs, the S1 proposal `da9e8562…` and the S1.1 proposal `3c7397bd…` were byte-identical to before;
  - the PM-1 replay was unchanged.
  - Q-e **held**.
- **The failed state remains reproducible:** `python3 -m js5 failure2` re-creates it, and checks that it is **byte-identical** to `before_fix_observed/` (`before_fix_state_reproduced_byte_for_byte: true`).
- **Tests:** `tests/test_boundaries.py::TestProvenance` (2 tests).

## 8. Remaining uncertainty

- **A broader tamper still defeats it.** If someone rewrites the capture, the sidecar **and** the manifest together, nothing inside the ZIP can tell. The anchor is then the GitHub history, or JS4's commit `936294af`.
- **Not every file is covered.** The planted board under `eval/` and the JS5-written files (persona supplement, configuration) are not in the manifest, so this check does not protect them.
- **This is one tamper on one posting.** It shows the gap and its fix, not a general integrity guarantee.
- **Unlike PM-1, this one fixed a real gap.** PM-1's recovery was the removal of a planted defect. Here the run, the checker and the gate all accepted tampered data, and now they do not.

## Corrections after the PM-2 technical review

- **The review:** [`review/PM2_REVIEW_2026-12-10.md`](../../review/PM2_REVIEW_2026-12-10.md), received 2026-12-10, committed verbatim in `d68a44e7` before any response.
- **Read-only:** `git status` afterwards showed no change to `js5/`, `evidence/` or `raw/`.
- **Its verdict:** "The PM-2 record holds up … The recovery is narrower than its own criterion: two of my seven tamper variants got past the fix with checker PASS and gate APPROVED."

**What Claude Code did:**
1. Reproduced T1, T2 and T8 as five regression tests **before** changing code. All five failed: [`review_variants/tests_before_fix.txt`](review_variants/tests_before_fix.txt).
2. Fixed the code.
3. Re-ran the tests. All five pass: [`review_variants/tests_after_fix.txt`](review_variants/tests_after_fix.txt).

| ID | Finding | Response |
|---|---|---|
| T1 (high) | the check was a `raw/` prefix test on a path that `scope.json` controls. A tampered capture moved to `captures/…`, or spelled `./raw/…`, passed. | **Revised.** `check_provenance` normalizes the path, refuses anything outside the folder, and requires **every** capture loaded as scope data, and its sidecar, to be listed in the manifest and to match it. There is no prefix exemption. Only the synthetic planted board of the eval harness is loaded unchecked, and it can never pass G3. |
| T2 (medium) | manifest-listed inputs outside `raw/` (filter, watchlist, persona) were not enforced | **Revised.** `load_all` checks the persona, the filter, the boilerplate and the watchlist against the manifest. The persona supplement is not in the manifest, because JS5 wrote it; its sha256 is bound into every proposal instead. |
| T3 (low) | the "PM-1 replay unchanged" claim was not in PM-2's output; Q-e's "three fingerprints" were two | **Revised.** Q-e now runs PM-1 into a temporary folder and compares all 17 files (`pm1_replay_identical: true`). The criterion's "three fingerprints" were the S1 and S1.1 proposals plus PM-1's planted fingerprint, and that last one is now covered by the PM-1 file comparison. |
| T4 (low) | the reproduction compared 4 of 10 files; a missing record gave `None` | **Revised.** All 8 before-fix files are compared (all except RESULT.json and stdout.txt, which also hold the after-fix part). A missing record now counts as not reproduced. |
| T5 (low) | the manifest was not written in one piece at checkpoint 0 | **Acknowledged.** The `raw/` lines date from `9396346d`. Two lines were added later: `config/watchlist.json` in `74724134`, and `evidence/churn/js4_DIFF.md` in `1e962dd5`, 26 seconds before the prediction. PM-2 depends only on the `raw/` lines. |
| T6 (low) | "before any code existed" and the run times are stronger than git can show | **Acknowledged.** Git shows commit **order**: the prediction (`61df12b7`) comes before the code (`b80fe7d2`), and the code before the first output (`f09ef227`). The run times 05:04:43Z and 05:06:21Z are the `date -u` outputs printed in this session just before each run. No output file records them, by design: outputs must replay byte for byte. |
| T7 (low/medium) | `--out` could delete any path | **Revised.** `failure` and `failure2` refuse an `--out` outside `evidence/` or the system temporary directory. `failure2` was added to the usage text. |
| T8 (low) | G3 did not re-check per-job captures; the "no switch" test was only a string search | **Revised.** G3 now re-reads the per-job captures (`test_t8_gate_rechecks_per_job_captures`), and `run` refuses unknown options (`test_t8_cli_run_refuses_unknown_options`). |

**Still open (disclosed):**
- **Rewriting the manifest too defeats the check.** If someone rewrites `MANIFEST.sha256` along with the capture, nothing inside the folder can tell. The reviewer confirmed this ("verify_manifest 25/25 OK"). The anchor is then the repository's history.
- **Who reviewed:** this recovery was reviewed by a Claude agent, not by Aditya.
