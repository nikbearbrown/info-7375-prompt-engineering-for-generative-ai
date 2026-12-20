I found 15 problems: 8 in the code and tests (F1–F8) and 7 in the evidence and documents (F9–F15). Each group is ordered most serious first. I edited nothing and did not run the test suite, because running it would write cache files into the submission. File paths are relative to `js5-gate-register-run/`.

## Defects in the code

**F1. An approval still counts after a failed pre-release check.**
- **Where:** `agent5/gate.py:215-216` accepts any unexpired `approved` event for the fingerprint. It never looks for a later `release-refused` event, and `gate.py:250-255` logs the refusal without cancelling the approval.
- **Record:** in the simulated copy, approval `3236ffbc…` was still valid until 19:39:17 after the 19:13:34 refusal (`failure/…/project/approvals/gate-log.jsonl`, line 3). Calling `release` again with a 200 response would have released the shortlist on the old yes.
- **Why it matters:** APPROVAL.md:16 says "failed verification invalidates it", and CONTROLLED-FAILURE.md:15 (F4) says recovery requires a new approval. The gate does not enforce either. The recovery happened only because the operator chose to follow it. An approval can also be used for more than one release.

**F2. A shortlist of more than one posting per board can never be approved, so the attention budget and deferral path can't work.**
- **Where:** `agent5/checks.py:91-103` rechecks at most one posting per board during the run. `gate.py:85-86` marks every other reviewed posting "not-yet", and `gate.py:134-135` lets one "not-yet" block the whole proposal. `tests/test_gate.py:138` treats this as the expected result.
- **Why it matters:** APPROVAL.md:32 (A6) says review up to five postings and defer the rest, not block everything. The live run worked only because it kept exactly one posting.

**F3. A posting that explicitly refuses visa sponsorship is approvable, and the escalation flag is the same for every posting.**
- **Where:** `gate.py:78-87` sets `needed: True` for every posting. Sponsorship wording never leads to a refusal.
- **Record:** `eval/RESULT.md:19` (P2, "We are unable to sponsor…") came out KEEP / approvable. `eval/MY-FINDINGS.md:7,10` agrees it should be skipped, then leaves the code unchanged.
- **Why it matters:** this contradicts APPROVAL.md:24 (A4: say no when "contradicted by evidence") and APPROVAL.md:28 ("all deliberately unsuitable postings to be skipped"). A flag that is always on cannot signal "this needs someone else".

**F4. The proposal is built from run files that are never checked for changes.**
- **Where:** `agent5/approve.py:31-36` hashes only `report.md` and `proposed-memory.json`. `build_proposal` reads `status.json`, `decisions.json`, `checks.json` and the raw list (`gate.py:98-111`), and none of these are hashed (`runs/*/hashes.json`).
- **Why it matters:** the comment at `gate.py:95` ("its files are unchanged") overstates the check. An edited `decisions.json` or `checks.json` produces a proposal that the gate will show and accept for approval, and it can differ from the audited report.

**F5. Showing the proposal again restarts the 30-minute window.**
- **Where:** `gate.py:188-193` takes the expiry from the most recent `shown` event.
- **Record:** `approvals/gate-log.jsonl` lines 3-5. The same fingerprint was shown at 19:20:04 and 19:20:14, and the approval took the later expiry, 19:50:14.
- **Why it matters:** repeated `gate show` calls can stretch the A1/G1 expiry without limit.

**F6. The scope check ignores which boards were used.**
- **Where:** `gate.py:139-140` compares only `collection_dates`.
- **Why it matters:** APPROVAL.md:12 (A1) limits scope to Klaviyo and HubSpot. A run that includes another board passes the check and is never escalated.

**F7. Two tests give false assurance.**
- `tests/test_gate.py:76-78` compares runs `a-seeded` and `b-seeded`. The fingerprint includes `run_id`, so it differs even if nothing about the title is fingerprinted. The test cannot fail on what its name says it checks.
- `tests/test_eval.py:37` expects the London-location plant (P1) to be rejected, but the test fixture has no office list. On the real posting, P1 is KEPT via `offices[]='Boston'` (`eval/RESULT.md:18`). The test passes while the real behaviour is the opposite.

**F8. The evaluation code does not run the real gate and depends on a file outside the folder.**
- `agent5/evalset.py:27,115-126`: E4's SKIP reads `../js4-plan-evidence-memory/…`, which is outside the submission. In a standalone zip, E4 comes out UNKNOWN and the skip rate drops to 10/14.
- `evalset.py:68` always passes `contradicted=False`. `build_proposal` is never exercised.
- `evalset.py:108-126`: the E2–E4 SKIPs come from the evaluation script's own handling of closed postings, not from the agent's filter or gate.

## Gaps in the evidence and documents

**F9. CONTROLLED-FAILURE.md misdescribes the check that caught the failure.**
- **Where:** CONTROLLED-FAILURE.md:32-33 says the check "does not read the collection's list response or the approval record".
- **What the code does:** `release` calls `build_proposal`, which reads the raw list (`gate.py:108`), compares the recheck against those values (`gate.py:243`), and reads the approval events (`gate.py:215`).
- **Also:** `failure.py:80` counts any exit code 2 as "caught", including "no approval". `failure.py:52,71` checks that the real project is untouched by comparing only a file count.
- **Why it matters:** the brief asks for an *independent* check. This claim of independence is overstated.

**F10. No saved live record shows what happens when one posting changes.**
- **Record:** the two proposals have identical posting fields: the same `description_sha256`, title, pay and location (`runs/2026-12-13T18-56-41Z-live/gate-proposal.json` and `runs/2026-12-13T19-14-09Z-live/gate-proposal.json`, lines 10-34). Only `scope.run_id` differs (line 47).
- **Why it matters:** CONTROLLED-FAILURE.md:27 presents the new fingerprint `fc3984e4…` as part of the recovery, but it changed only because the run ID changed. The brief asks to "show what happens when one posting changes". That is shown only in seeded tests and in the simulated 404.

**F11. The deferral case in REGISTER.md does not stop anything.**
- **Where:** REGISTER.md:36 (R5) names insufficient sponsorship information as the "stop and ask a person" case.
- **Contradiction:** APPROVAL.md:43 (G2) says unknown sponsorship must not block release. The record shows the posting was released at 19:21:31 (`approvals/gate-log.jsonl` line 6) with sponsorship "insufficient" (`runs/2026-12-13T19-14-09Z-live/report.md`).
- **Why it matters:** the brief's deferral case requires a stop, and the record shows no stop happened.

**F12. Nothing in the record shows that the approver, rather than Claude Code, gave the approvals.**
- **Record:** CONTROLLED-FAILURE.md:24,28 says Claude Code ran both `approve` commands. The gate checks only a name string (`gate.py:178`) and logs "not proof of identity" (`gate.py:201`).
- **Why it matters:** the brief asks who is allowed to approve. A2 says "Only I can approve", but nothing saved separates the approver's own yes from Claude Code's call.

**F13. The evaluation does not cover what APPROVAL.md A5 promised, and the skip rate is padded.**
- **Promised:** APPROVAL.md:28 promised misleading salary claims and expected every unsuitable posting to be skipped.
- **Delivered:** `eval/LABELS.md:9-24` has no salary item. The only authorization mismatch (P2) is planted, and 2 of 3 plants fooled the agent.
- **Skip rate:** the 11/14 in `eval/RESULT.md:22` includes three closed postings (E2–E4). They are not in today's list, so the agent never judged them.
- **Also:** the P1 plant left `offices[]=Boston` in place, so it describes a different posting from the one LABELS.md:22 names. The live run's own skip rate (1 KEEP of 177) is not reported anywhere.

**F14. The data section of REGISTER.md falls short of Step 2.**
- **Labels:** REGISTER.md:12 and :14 use "Public-derived", which is not one of the brief's three labels (public, synthetic, personal).
- **Retention and deletion:** most rows say only "retained". Only the transcripts row gives an end point and a deletion method (REGISTER.md:18).
- **Missing files:** `failure/`, `eval/`, `config/boards.json`, `config/budgets.json` and the derived run files have no row.
- **Contesting a result:** REGISTER.md:32 (R4) gives no channel or process for someone affected to raise a concern.

**F15. Two statements contradict the saved records.**
- **README.md:12** says "JS5 starts with **empty** memory". `state/PROVENANCE.md`, `state/memory.json.events.jsonl` (revision 1, 2026-12-06) and both run reports ("memory baseline revision 1") show it started from JS4's Dec 6 memory.
- **FRICTIONAL.md:8,10** says "35 gone" and "postings removed". The report says "not observed (needs recheck)" (`runs/2026-12-13T18-56-41Z-live/report.md:7,9`). Only two postings were individually rechecked (404). These sentences are written in past tense but no record backs them, which breaks the brief's honesty rule.