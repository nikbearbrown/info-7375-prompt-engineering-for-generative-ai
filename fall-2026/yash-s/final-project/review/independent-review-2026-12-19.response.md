# Audit of the INFO 7375 final project (`fall-2026/yash-s/final-project/`)

The core gate code holds up well, and the evaluation reports its bad results honestly. Two things are not ready: several required deliverables are missing or empty, and the README and packet often contradict the saved records. Below, "Verified" means I read the code or records myself; "Inferred" means I reasoned from them but could not run anything.

## 1. Findings, most important first

### F1. Required deliverables are missing or empty — **High**
- **Where:** no `STRANGER-RUN.md` anywhere under `fall-2026/yash-s/`. The README has no recording link, filename or SHA-256 (`packet/data-boundary.md:24` says "Not made yet"). `packet/transfer-reflection.md:17-21` has three headings with nothing under them, including the ship/narrow/defer/stop decision. `SIGNOFF.md:70-76` has an empty "Why this part stays mine" and is not signed.
- **Why it matters:** each of these is named in the brief. They carry the "demo and stranger run" criterion and part of "packet integrity and the decision". The deadline is 2026-12-20, so this may be work in progress, but as it stands these items are absent.
- **To resolve:** add the stranger run (or a self-test from a clean clone, as the brief allows), the recording's link, filename and hash, the decision with its reasons, and the signature or the reasons for withholding it.
- **Verified** by Glob and Read.

### F2. The README and parts of the packet contradict the records — **High**
- **Where, in the README:**
  - `README.md:16` says "The rewording tool has not run", but line 15 of the same block reports 3→10 of 10.
  - `:18` says the controlled failure and the packet are not built.
  - `:57` says the controlled failure was "Not triggered".
  - `:58-60` say the audit note, the transfer reflection, the sign-off and SOURCES are "not written" or "not started".
  - `:113-114` say "The held-out labels are next" and the evaluation "waits for my labels".
  - `:180` says "The rewording comparison shows no change yet".
- **Where, in the packet:**
  - `packet/artifact.md:22-23` says the sample is "not yet evaluated".
  - `packet/gates.md:14` lists the sign-off (G8) as "Not started", though `SIGNOFF.md` is drafted.
  - `packet/data-boundary.md:30` says the privacy-scan command is "in evidence.md". `evidence.md:11` describes the grep but gives no command.
  - `packet/data-boundary.md:33` says "personal names inside posting text" goes into the sign-off's "Not checked" list. `SIGNOFF.md:44-53` does not include it.
  - `README.md:141` says the sparse clone shows the project "does not depend on its sibling folders". But the evaluation reads raw postings from JS5 (`evaluation/heldout/key_map.json:7`), so the evaluation cannot be reproduced from that clone.
- **What the records show instead:** `simulated/controlled-failure/*`, `evaluation/results/heldout.json` and `rewording-*.json` exist and are dated 2026-12-19.
- **Why it matters:** the brief requires the README to say what ran and what did not, and treats every link between documents as a claim. A reader cannot tell from the README what state the project is in.
- **To resolve:** rewrite the README status block and the scope table from the records, then check every cross-document claim again.
- **Verified.**

### F3. The held-out evaluation measures less than the documents suggest — **Medium**
- **Agent outcomes equal the strata.** Strata were defined by JS5's outcomes (`EVALUATION-DESIGN.md:51-55`). The tuned agent proposed all 8 S1 cases and skipped all 22 S2/S3 cases (`heldout.json` cases). It also matches JS5 on 1,090 of 1,090 removed postings (`evidence.md:23`). So the agent's held-out outcomes were known at the draw. The tuning changed none of the 30, and sealing before tuning protected nothing for this set. In effect the set scores JS5's 2026-12-12 decisions.
- **`needs_advice` drifted from its defined meaning.** It was pre-registered as "authorization or eligibility is unclear" (`EVALUATION-DESIGN.md:107`). The 7 held-out `needs_advice` labels give `main_factor` experience (6) or role (1), never authorization (`heldout/labels.csv`). The agent can only escalate on authorization wording (`proposal.py:9,148`). So 7 of the 9 disagreements ask for an output the agent has no rule to produce for that reason.
- **The labels were prepared with ChatGPT** (`SOURCES.md:59`), while `EVALUATION-DESIGN.md:164` still calls them "one person's judgment" and `README.md:113` says "I label it blind". This is disclosed in `SIGNOFF.md:52`, but the design document was not updated.
- **Why it matters:** the brief requires claims no stronger than the evidence and an honest account of what the sample can show.
- **To resolve:** state these limits in §6 of the design and in the README. Report S1 as "precision of JS5's proposals" and S2/S3 as "agreement with JS5's skips". Note the label-meaning drift.
- **Verified** from the results, labels and code.

### F4. The independent check confirms the trigger, not that the gate refused — **Medium**
- **Where:** `independent_check.py:171`. The exit code depends only on `raw_matches_card`.
- **What the check actually tests:**
  - The "refused" evidence is read from the gate's own log (`:116`), which is not independent.
  - "Shortlist unchanged" (`:128`, `transcript.txt:31`) is vacuously true, because no shortlist existed before or after.
  - `decisions/` is never checked, yet `pre-mortem.md:52` claims "no decision file".
  - If the gate had wrongly accepted the approval, the check would still exit 1, as it did here.
  - The driver script that made the change is not in the repository (`pre-mortem.md:44`).
  - No suite test covers `independent_check.py`.
- **Why it matters:** `SIGNOFF.md:23` says "a separate check confirms it" was refused, which overstates what the check does.
- **To resolve:**
  - Make the check fail unless no decision or shortlist file was added.
  - Seed a shortlist entry first so "unchanged" means something.
  - Commit the trigger script.
  - Add a test that runs the check against an approval the gate wrongly accepted.
- **Verified.**

### F5. Records cannot tell the human from an automated submitter — **Medium**
- **Where in the code:** `gate.py:238` trusts whatever `RequestCheck` the caller passes in. `gate.py:366` writes `"via": "review_page"` into every decision. `tests/test_agent.py:289` calls `submit(RequestCheck(1,1,1), …, "Yash Saraf")` and gets "added".
- **Where in the records:** `simulated/logs/gate-log.jsonl:1` logs Claude Code's headless-Chrome approval as approver "Yash Saraf". Its only failing condition is `card_changed`, so the host, origin and token checks all passed for an automated client.
- **Two consequences:**
  - Refusals don't store the reason text (`gate.py:346-349`). So "with a reason that says so" (`SIGNOFF.md:49`) is not in any record.
  - The 05:30 human decision cannot be told apart, in the records, from the 05:16 automated one.
- **Why it matters:** this is the heart of "bound to what they actually saw". `action-surface-map.md:24` ("Only my POST from the review page") claims more than the code enforces. The sign-off discloses part of this.
- **To resolve:** record the actual submitter or channel in the record and store refused reasons. Otherwise, narrow the claim so the "review page" check is described as protection against cross-site browser requests only (requests forged by another website).
- **Verified.**

### F6. The headline checks were printed, not saved — **Medium**
- **Where:** `evidence.md:9-11,17-18,23,26,29` are all marked "Printed". That covers the 213 passing tests, the 107/107 planted wrong versions, the reuse check (44/44), the 1,090/1,090 JS5 agreement, the pool count, the privacy grep and the browser checks.
- **Specific gaps:**
  - The README's sparse-clone figure, 205 run and 8 skipped (`README.md:157`), was never observed. The observed figure was 204 at 212 tests (`evidence.md:17`).
  - The wrong-version run is dated before the 2026-12-19 `pages.py` change and the new test. Yet `SIGNOFF.md:24` presents it as current.
- **Why it matters:** the brief asks for "saved evidence and raw outputs". These claims cannot be audited from the submission.
- **To resolve:** save each run's output with its date and the code hash, and rerun the wrong versions after the last code change.
- **Verified** that these outputs are not saved.

### F7. The file-system half of the permission policy is not enforced in code — **Medium/Low**
- **Where:** `policy.Policy` (`policy.py:61-124`) is never instantiated; Grep finds no `Policy(` call. `CONTRACT.md:139-148` is titled "Permissions, enforced in code" and lists read/write limits for each component. The docstring at `policy.py:8` says "every file the agent reads or writes goes through this module".
- **What is enforced:** the network rules (GET only, two hosts, no redirects). Write limits are only convention plus static source tests (`test_gate_regressions.py:749-771`).
- **To resolve:** route reads and writes through `Policy`, or reword the contract and the docstring.
- **Verified.**

### F8. The deliberate failure cases are weaker than reported — **Low/Medium**
- **D5:** the pre-registered criterion is "records why keyword overlap is insufficient" (`EVALUATION-DESIGN.md:126`). None of the three reasons meets it, yet `evidence.md:43` calls D5 "partially satisfied". By the student's own criterion, D5 was not met.
- **D2:** the H01–H08 "outcome skip" checks come from `evaluate.js5_outcome` returning early on JS5's recorded `listed: false` (`evaluate.py:212-216`, `failure_cases.py:328`). No agent code runs. The 8 JS5 404 bodies are only hash-checked.
- **D1–D5 were not rerun after tuning:** the saved report records the pre-tuning `proposal.py` hash, `11f0b783…`.
- **Verified.**

### F9. Misses get a misleading rule-of-three bound in the results file — **Low/Medium**
- **Where:** `evaluate.py:269,271` divide by all cases.
- **What the saved file prints:**
  - `heldout.json:561`: misses "0 of 30 … up to about 10%". This pools strata the design says not to pool, and counts 8 proposed cases that cannot be misses.
  - `heldout.json:27`: S1 misses "0 of 8 … 38%", though no S1 case was skipped.
  - `heldout.json:573`: wrong keeps "2 of 30" (the README correctly says 2 of 8 proposed).
- **Why it matters:** the README text is careful here; the saved result is not. The per-stratum S2/S3 figures read correctly as false-omission rates.
- **To resolve:** divide misses by skipped cases or by keep labels, never pool strata, and print "n/a" when there are no keep labels.
- **Verified.**

### F10. GAP15 can be tested, and the sign-off misdescribes it — **Low**
- **Where:** `wrong_versions.py:352-355` says "No test can see it". But `Gate` takes an injected clock (`gate.py:120`). The clock is called in `submit` (`:356`), in `_log` (`:176`) and in `_add` (`:402`). A clock that jumps 25 hours on the third call would make only the add-time check fail with `expired`.
- **Sign-off wording:** `SIGNOFF.md:50` says the second check "is skipped". The real code does run it (`gate.py:409`).
- **Inferred** for testability (I could not run it); **verified** for the wording.

### F11. The run's request budget can never be reached — **Low**
- **Where:** `agent.py:55-57,146-148`. Two boards at 3 attempts each makes at most 6 requests, against a budget of 14. So the "budget used up" exit listed in `plan.md:10` cannot happen in a real run.
- The loop is also a single fixed pass. That is acceptable, but the budget's role in it is mostly nominal.
- **Verified.**

## 2. Brief requirements I checked and found met
- **The gate binds a decision to the card shown.**
  - It rebuilds the card from disk and compares hashes; it checks the saved card file's SHA-256 and that it belongs to the same posting (`gate.py:243-266`).
  - It refuses approval when the text is unavailable, checks the proposal fingerprint, expiry, `needs_advice`, revocation and supersession, and runs every check again at add time (`:268-343`, `:409`).
  - It requires a reason of at least 20 characters that does not copy the agent's reason (`reasons.py`).
- **Network policy is enforced in code:** `check_request` runs at `agent.py:149` and `liveness.py:47,75,112`; redirects are refused at `liveness.py:48`. Every test module imports `gate_harness`, which loads the network guard (`gate_harness.py:39-41`).
- **Pause fails closed** (`pause.py:71-93`), and records are written create-only (`gate.py:193,213`; `review_card.py:252`; `agent.py:133`; `evaluate.py:324`).
- **The held-out set runs once and only after its seals match:** `evaluate.py:145-169` refuses otherwise and checks the files are committed.
- **Bad results are reported honestly:** rewording 3/10, S1 0/8, misses not measurable, and the enrichment disclosure.
- **The controlled-failure records agree with each other:**
  - The card file is `d40f…`, and its `raw_sha256` `1c0d4af07e1b…` matches the timeline and the fixture listing.
  - The decision's `card_hash` and fingerprint match; the gate log's `decision_sha256` `fb92c…` matches the pre-mortem.
  - The prediction is quoted before the results.
- **The ten-document packet is present** except the withheld audit note: brief, data boundary with classes and retention, action-surface map, plan with stop and refusal paths, gates, pre-mortem, evidence split into four kinds, artifact, and the transfer reflection (only its evidence table is filled in; see F1). `SOURCES.md` covers AI contributions and licences, and the persona is fictional.
- **Counts reconcile:** 213 `def test` methods; 107 planted wrong versions plus 1 known gap.
- **Reuse claims spot-check correctly:** the `policy.py` diff changes only the docstring, and `proposal.py.diff` was re-pinned after tuning (the RD comments are in the diff).

## 3. What I could not check
- Git order and commit hashes (`7c1e2cd2` before `6255d355`; tuning `04610dd0` before unsealing `113243cf`; the seal commits). This copy has no `.git`.
- Recomputing any SHA-256: whether seals match, whether card filenames equal their hashes, and whether the raw file was restored to `1c0d4af…`.
- Whether the tests pass, whether the wrong versions are caught, the reuse check, the sparse-clone counts, the Python versions, and the headless-Chrome checks.
- When the ChatGPT label suggestions happened relative to sealing, and what ChatGPT was shown.
- The withheld `audit-note.md`, `FRICTIONAL.md` (prediction 5a, the D5 judgment, the pre-draw commitment) and `run_review.py`.
- Live-network behaviour, the recording, the stranger run, and whether GitHub matches Canvas.