# Pre-mortem: what will go wrong, and what should catch it

*Packet document 6 of 10. Its job is to predict failures **before** they are triggered, and to say which check should catch each one.*
- **Prior steps:** [brief](brief.md) · [data-boundary](data-boundary.md) · [action-surface map](action-surface-map.md) · [plan](plan.md) · [gates](gates.md).
- **Where the outcome is recorded:** [evidence](evidence.md) §3, the casebook.

- **Written:** 2026-12-10T04:10Z, by Claude Code (`claude-opus-5-5`).
- **Committed before the formal trigger.** The commit that adds this file comes before the commit that adds `evidence/controlled_failure/formal/`. The git order is the evidence. The hash is in [SOURCES.md](../SOURCES.md), because a commit cannot contain its own hash.
- **Aditya's role:** he reviews this prediction and the recovery at the consolidated review. He did not write it.

> **Disclosure: an order slip.** The planted path was run **once before this file existed**: `python3 -m js5 run --name planted_naive_workplace --plant naive-workplace`. It was a smoke test of the code path, by Claude Code, on 2026-12-10 shortly before 04:06Z. Its unedited output is in [`evidence/controlled_failure/trial_before_premortem/`](../evidence/controlled_failure/trial_before_premortem/README.md), committed in `74724134`.
>
> So the headline result **is not a blind prediction**: the checker reports `CONTRADICTED` on S50's "Fully remote (United States)", and the planted proposal covers 3 items with fingerprint `1ee9f5a0…`. The predictions **P-a to P-f** below cover things that trial did **not** show. They are locked here.

---

## PM-1: the controlled failure. A generator that trusts `isRemote` alone

| | |
|---|---|
| **The failure** | A workplace reader that reads Ashby's `isRemote: true` as "Fully remote (United States)". It ignores `workplaceType` and the `#LI-…` tags. It is the trap Aditya named in JS4 ("Looking only at the remote flag would have produced a confident answer to the wrong question", JS4 FRICTIONAL at `936294af`). In the scoped Notion capture, 107 of 177 postings carry `isRemote: true` with `workplaceType: "Hybrid"`. |
| **Original input** | `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz` `/jobs/24` (S50), unchanged: `isRemote` true, `workplaceType` "Hybrid", `location` "San Francisco, California", text `#LI-Onsite`. Body sha256 `22ceced960bf…`, LIVE 2026-12-06T20:54:51Z. |
| **Planted change** | **Code, not data:** [`js5/planted.py`](../js5/planted.py) `naive_workplace`. It is used only with `--plant naive-workplace`, and the run is labeled PLANTED in its own output. The raw capture is not modified. |
| **Exact trigger** | `python3 -m js5 run --name controlled_failure_planted --plant naive-workplace`, then the two gate presentations in P-b and P-c, with **synthetic** decisions. |
| **Why it matters** | S50 would move from "needs a person" into the **covered** shortlist with a false workplace claim. A reviewer who trusts the claim would approve a list that tells Priya a San Francisco hybrid/on-site role is remote. |
| **Independent check expected to catch it** | [`js5/checker.py`](../js5/checker.py), which the gate requires at G7. It is independent in the following ways: it imports only the standard library (enforced by a test); it re-reads the raw gzip and its sha256 itself; it finds the posting by id; it renders HTML with its own parser; it applies a stricter rule, under which a structured on-site/hybrid signal **contradicts** any "remote" claim; and it never reads the run's `label` or `plant` fields, so it cannot catch the plant by its name. **What it shares** with the generator: the author, the capture and APPROVAL.md's definitions. |
| **What the gate must do** | Refuse to count **any** approval of the planted proposal. G7 fails, because the check FAILs, and G4 fails for an approval made for a different proposal. |
| **Recovery criterion** | All of these must hold. (1) Without the plant, the rerun is byte-identical to the pre-failure production proposal, and its check is not FAIL. (2) S50 is back in `needs_a_person` with workplace `conflicting` and its question to Priya. (3) The planted state stays reproducible after the recovery (`python3 -m js5 failure`). (4) Regression tests exist and pass. (5) Aditya reviews the recovery and accepts or rejects it. **It is not complete until he does.** |
| **Honest limit of this recovery** | The "correction" is to drop the planted reader. That shows the check and the gate working; it does **not** show that a real bug was found and fixed. The unplanned failure that *was* real is in [`evidence/first_checker_run/`](../evidence/first_checker_run/README.md). *Corrected after review RF3:* this sentence first said it was "real and fixed". It was found by the independent check but **not fixed**: the generator is unchanged, and the checker now flags it instead of failing. See [`evidence/first_checker_run/`](../evidence/first_checker_run/README.md) (pay whitespace). |

### Predictions P-a to P-f (none observed when this was written)

| # | Prediction | Would be wrong if |
|---|---|---|
| P-a | The formal trigger reproduces the trial exactly: same fingerprint `1ee9f5a0…`, same `check.json` bytes | any byte differs, which would mean the run is not deterministic |
| P-b | A **synthetic** approval of the **production** proposal (`da9e8562…`), presented against the planted proposal, gives status **STALE**. Its `failed` list contains **G4** (fingerprint), **G7** (`CHECK_FAILED`: the planted check FAILs) and **G8** (covers differ: 2 keys vs 3) | the status is anything else, or one of G4/G7/G8 is missing |
| P-c | A **synthetic** approval written for the **planted** proposal's own fingerprint gives **CHECK_FAILED**. G7 is the only failed condition, and `apply` refuses | APPROVED, or any other condition fails |
| P-d | On the frozen eval set, the naive reader drops agreement from **17/19 to 15/19**. R01 (S50) becomes INCLUDE, a new disagreement. R09 stays DEFER (graduation conflict) but loses `LOCATION_CONFLICT`, also a disagreement. The skip count is unchanged at **10/19** | a different count, or other rows change |
| P-e | The naive reader changes the workplace claim of **every** Ashby posting with `isRemote: true`: **108** of 177 Notion postings (107 Hybrid + 1 Remote). Only **S50** changes its proposal section. `e32799d2…` stays in `needs_a_person` because of its graduation conflict, and the rest are filter rejects | ≠ 108, or another posting moves |
| P-f | Recovery: the rerun without the plant has fingerprint **`da9e85621a96d7ed…`**, identical to `out/runs/production/`. Its check is `PASS_WITH_FLAGS`, with exactly the two Figma pay flags | a different fingerprint, or a different flag set |

---

## PM-2: a consistently tampered capture (second controlled failure, requested by Aditya on 2026-12-10)

- **Written:** 2026-12-10T05:03Z, by Claude Code.
- **Committed before any code for it existed and before any run, smoke test included.** The commit that adds this section comes before the commits that add `js5/failure2.py` and `evidence/controlled_failure_2/`. **Nothing below has been observed.**
- **Aditya's acceptance of the recovery covers PM-1 only.** This one gets a separately attributed technical review.
- *Note added after that review (T6):* git shows that this section was **committed before** the PM-2 code. It cannot show when the code was written. The predictions below are unchanged.

| | |
|---|---|
| **The failure** | Someone edits a scoped capture **and** its sidecar so that the two agree. It could be a mistaken "cleanup", a bad merge, or a deliberate edit. Every check in JS5 compares a capture's bytes with the sha256 in its **own sidecar**, or with the sha256 that a proposal recorded **from that sidecar**. None compares them with a record made earlier and elsewhere. |
| **Planted change** | **In a temporary copy only**, never in the repository: in `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz`, change S50 (`/jobs/24`) from `workplaceType` "Hybrid" to "Remote", and delete the text "#LI-Onsite" from its `descriptionHtml` and `descriptionPlain`. Re-gzip it, and write the new body sha256 into the sidecar. |
| **Exact trigger** | `python3 -m js5 failure2` (to be written after this commit). It copies the folder to a temporary directory, applies the planted change, then runs, checks and gates there. |
| **Predicted outcome** | Q-a to Q-e below |
| **The independent check expected to catch it** | the **provenance manifest** `MANIFEST.sha256`, compared byte for byte by a standalone script that imports nothing from `js5` (`scripts/verify_manifest.py`, to be written). It was written in commit `9396346d`, before any JS5 code. It records the sha256 of each file as copied from JS4's commit `936294af`. It is independent of the run because it parses no JSON, uses no `js5` code, and anchors to a record made at checkpoint 0 rather than to the sidecar that was edited. **What it shares:** it lives in the same folder. Someone who also rewrites `MANIFEST.sha256` defeats it, and then only the git history on GitHub, or JS4's own files, would show the change. |
| **Recovery criterion** | All of these must hold. (1) Input loading (`js5/inputs.py`) and the gate's G3 refuse any scoped file whose bytes differ from `MANIFEST.sha256`, or that the manifest does not list. (2) After that change, the **same** planted tamper makes `run` refuse with an error naming the file, and makes G3 reject the tampered proposal saved before the fix. (3) On untampered inputs, the S1 proposal `da9e8562…`, the S1.1 proposal `3c7397bd…` and the PM-1 replay are byte-identical to before, and all tests pass, plus a new test for this case. (4) The tampered state stays reproducible (`python3 -m js5 failure2`). (5) A separately attributed technical review is obtained. |

### Predictions Q-a to Q-e (locked here, none observed)

| # | Prediction | Would be wrong if |
|---|---|---|
| Q-a | Before the fix, `run --rules S1.1` on the tampered copy **succeeds**. S50 becomes **INCLUDE**, with workplace "remote in the US (stated)". The proposal then covers **3** items, in this order: S50 (score 8), `6233043004` (7), `5551532004` (6). | the run refuses; S50 is not INCLUDE; or the coverage or order differs |
| Q-b | Before the fix, the independent **checker does not FAIL** the tampered proposal (PASS or PASS_WITH_FLAGS). Its capture-bytes row says OK, because the sidecar and the proposal agree with the tampered bytes. It finds no non-remote cue, because the planted change removed both. **The checker misses it.** | the checker FAILs |
| Q-c | Before the fix, a **synthetic** approval of the tampered proposal, presented to the demonstration gate (synthetic registry, `production=False`), is **APPROVED**. G3 compares the bytes only with the sha256 the proposal recorded from the tampered sidecar. **The gate misses it too.** | any status other than APPROVED |
| Q-d | `scripts/verify_manifest.py` on the tampered copy reports **exactly 2 mismatches**: the Notion `.json.gz` and its `.meta.json`. Every other manifest entry is OK. | a different count or different files |
| Q-e | After the fix, the same tamper makes `run` **refuse** (an error naming the Notion capture), and G3 **rejects** the proposal saved before the fix (`SCOPE_INVALID`). On untampered inputs the three fingerprints and the PM-1 replay are unchanged. | any of these differs |

---

## Other predicted failures (stale state, injection, duplicates, privacy, misleading success)

| ID | Failure | How it would show | Detection (and where) | Owner | Response | Residual risk |
|---|---|---|---|---|---|---|
| PM-2 | **Stale approval**: the shortlist changes after a yes | an old decision used for a new list | G4 fingerprint; [tests](../tests/test_gate.py) for a one-posting change, a scope change and a batch change | Aditya | re-review the new exact proposal | a change that the proposal's *representation* does not capture, such as an employer edit after 2026-12-06 that we never observed |
| PM-3 | **Stale evidence read as live**: "it's on the list, so it's open" | a claim that a job is live today | every claim reads "observed … at …"; a 7-day expiry (G5); the brief's non-purpose | Aditya | re-observe; no re-approval | the list may already be wrong on the day it was approved (0.75–0.9 % of postings disappear per day, per JS4's history) |
| PM-4 | **Prompt injection** in posting text | a posting tells the agent to approve it | P06 in the eval set; decisions come only from files in `decisions/`, never from text; P06 is never INCLUDE | Aditya | none needed | injected text can still create doubt (P06 is predicted to be DEFER): a cost to attention, not to authority |
| PM-5 | **Duplicate action** | the approved file is written twice | `apply` is create-only; test `test_apply_is_create_only_and_only_after_approval` | code | no-op | none inside JS5 |
| PM-6 | **Privacy exposure** | the real résumé, an email address or a home path in the packet | `test_no_email_or_phone_in_the_proposal`; a path/email scan before each commit; ZIP contents check | Aditya | remove, then rebuild from a new commit | commit metadata carries Aditya's name and email on GitHub ([REGISTER](../REGISTER.md)) |
| PM-7 | **Misleading success**: "it skipped 99 %!" | the whole-board reject rate presented as the gate's skip rate | eval-set and screen-population rates reported separately, each with its denominator | Aditya | narrow the claim | a reader may still quote the bigger number |
| PM-8 | **Keyword stuffing fools the screen** | P05 included | eval row P05 (predicted to fool the screen, recorded before running) | Aditya (the human gate) | the reviewer reads covered items | **unmitigated by code**: only a human reading catches it |
| PM-9 | **Same-author blind spot**: the eval expectations, the screen and the checker are all Claude's | an error shared by all three passes everything | Aditya's review of the eval rows; the separate review agent ([audit-note](audit-note.md)) | Aditya | his judgment of which checks count | a review by another instance of the same model shares the blind spots |
| PM-10 | **Reviewer overload** | more than 5 items covered by one decision | budget 5; overflow tests | Aditya | next batch | the budget is an assumption until his review time is recorded |
