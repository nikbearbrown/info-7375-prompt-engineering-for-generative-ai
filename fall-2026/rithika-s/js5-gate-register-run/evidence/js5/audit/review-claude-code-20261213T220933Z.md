# Reviewer output: Claude Code CLI, non-interactive, read-only tools

- run at (UTC): 2026-12-13T22:09:33Z
- interface: claude -p (Claude Code CLI) 2.1.332 (Claude Code)
- command: claude -p "$(cat evidence/js5/audit/review-prompt.md)" --allowedTools Read,Glob,Grep --disallowedTools Edit,Write,Bash
- prompt: evidence/js5/audit/review-prompt.md
- output below is exactly as received, not edited

---

These settings did not load, so nothing in them is in effect, including hooks, permission rules and sandbox settings, though environment variables they already set can stay:
  /Users/rithikasr/.claude/settings.json (attribution.sessionUrl): Expected boolean, but received string
Fix each problem listed, then start Claude Code again. For settings sent with applyFlagSettings, shown as SDK inline settings, send them again instead.
I found 8 problems. Three are high severity: two of them let an approval count when it shouldn't, and the third makes the eval's "0 disagreements" result meaningless. I only read files; I didn't edit, create or run anything.

**1. The gate trusts the proposal file's own pre-screen and budget fields, so a hand-edited proposal can be approved**
- **Severity:** high
- **Where:** `js5/gate.py:88-90` reads `item.get("prescreen", {}).get("result")` and `js5/gate.py:43-44` reads `item.get("budget_status")`, both straight from the proposal JSON. `check_approval` (`js5/gate.py:96-97`) never rebuilds the proposal from `scope.source_raw` and never checks `source_raw_sha256`.
- **Why it matters:** The fingerprint only proves that an approval matches *some* file, not that the agent wrote that file. Someone could edit a proposal to set `"prescreen": {"result": "pass"}` and `"budget_status": "in_budget"` on every item. Running `js5.approve` against it would then produce a record that passes predicates 1–7. APPROVAL.md:15 says proposals are "never edited by hand", but no code enforces that. No test tries a forged proposal.

**2. "Only rithika-s may approve" is a string anyone can type, and the repo's own script writes approver records without going through the approval command**
- **Severity:** high
- **Where:**
  - Predicate 1 is just `approver in owners_cfg.get("approvers", [])` (`js5/gate.py:106`). The approver is whatever `--approver` says (`js5/approve.py:114`).
  - `--confirm` is the first 12 hex of a hash that any program can compute (`js5/approve.py:98-99`). So the docstring claim that it "shows the approver had that exact proposal open" (`js5/approve.py:8-9`) is not supported.
  - `--root` defaults to the real repo (`js5/approve.py:64`).
  - `tools/controlled_failure.py:59` hardcodes `"approver": "rithika-s"` and writes approval records without using `js5.approve` or `--confirm`.
  - The recovery "decision" and its reason are hardcoded in that script at line 100.
- **Why it matters:**
  - APPROVAL.md:66-68 says "Claude, the agent, Claude Code, and the tests can never write an approval record for real use." Nothing enforces this.
  - RESULT.md:71-73 says "the refuse decision for 4534631005 and its reason are mine." The record can't show that, because the script would write the same bytes no matter who ran it.

**3. The eval's expected outcomes come from the same rules being tested, so C2's "0 disagreements" can't fail**
- **Severity:** high
- **Where:**
  - `eval/EVAL_SET.json` has 10 items with `"decided_by": "rule (mechanical, APPROVAL.md section 4)"`.
  - The other 7 have `expected_outcome: "ESCALATE"`, with the reason "G2: US but not Boston/remote". Their `decided_by` says "kept Claude's 2026-12-08 draft" or "changed Claude's … draft" (e.g. lines 185, 233).
  - The `_comment` at line 2 still says "'TO_DECIDE' rows need Rithika's read".
- **Why it matters:**
  - APPROVAL.md:107-108 says each expected outcome was "**decided by Rithika** after reading the posting." In practice they are rule outputs or Claude drafts.
  - Rithika's actual judgments (`rithika_read_fit`: 6 of 7 "not fit", one "fit") are never compared with anything.
  - So CLAIMS.md C2 ("0 disagreements with my expected outcomes") measures whether the rule agrees with itself, not whether the gate agrees with a person.

**4. Agreement only compares outcomes, which hides that the dead-posting and location cases never reached their checks**
- **Severity:** medium
- **Where:**
  - `tools/run_eval.py:91` compares `row["agent"] == row["expected"]` only, not the stage or reason.
  - In `evidence/js5/eval-run-20261213T214544Z.txt:4`, 4609736005 is refused at `filter` by R4, but its expected reason is "G1 dead".
  - At line 9, 4720050005 is refused at `filter` by R3/R4, but its expected reason is "G2 non-US (London) and G3".
  - At line 10, Kuwait is refused at `filter` by R4.
- **Why it matters:** APPROVAL.md §7 says the eval set contains "one dead posting" and "location mismatches" to embarrass the proposal. In the actual pipeline run, the filter refused all of them before the gate ran, so G1 and G2's REFUSE branch were never exercised. The eval reports them as agreeing anyway.

**5. G1 can never fail inside a real proposal, and the live check and DEFER outcome it promises don't exist**
- **Severity:** medium
- **Where:**
  - `js5/proposal.py:182`: `snapshot_ids = set(by_id)` comes from the same raw file the items are built from, so every kept item passes G1 automatically.
  - No code re-fetches the board, and no check in `prescreen` ever returns `DEFER`; `combine` just accepts it at `proposal.py:125`.
  - APPROVAL.md:74 describes "a fresh board list from the allow-listed host" and "If the live check could not run: **DEFER**". APPROVAL.md:94 lists "the live check could not run" as a DEFER source.
- **Why it matters:** CLAIMS.md withdraws O1 ("every shortlisted job is live"), but APPROVAL.md still describes a liveness check that isn't implemented. T8 only "passes" because it screens a Nov 10 posting against the Dec 6 snapshot, which never happens in `build_proposal`.

**6. REGISTER.md cites a pause "smoke check" that has no record**
- **Severity:** medium
- **Where:** REGISTER.md:68-69: "shown in the smoke check where the verifier failed predicate 5 with `config/PAUSE` present". A search of the whole folder finds no `predicate 5: FAIL` and no smoke-check output under `evidence/`.
- **Why it matters:** The pause control is backed by evidence that isn't in the repo. T5 only tests the gate, not the verifier. Separately, REGISTER.md:98 cites `evidence/js5/eval-run-*.txt` for "7 ESCALATE at stage prescreen", but that pattern also matches the prescreen-only run, which has no filter stage.

**7. The fingerprint doesn't cover the gate rules, so changing the rules doesn't invalidate an existing approval**
- **Severity:** medium
- **Where:**
  - The proposal scope (`js5/proposal.py:206-213`) records `filter_version` but no hash or version of `config/gate.json`.
  - Predicate 7 (`gate.py:88`) uses the stored pre-screen result instead of re-screening under the current rules.
  - APPROVAL.md:62-64's "It stops counting when…" list doesn't include a rule change.
- **Why it matters:** Suppose `g4_refuse_terms`, `pass_location_terms` or `attention_budget` is tightened after an approval. That approval keeps counting until it expires, even though it was screened under the old rules. REGISTER.md:66 says "changes to rules go through commits", but a commit doesn't touch existing approvals.

**8. The fingerprint tests would pass even if the proposal ignored posting content**
- **Severity:** low
- **Where:** `tests/test_js5_gate.py:170-200` (T2) edits the already-built dict, adding `"x"` or `+1`. Any hash over that dict would pass. No test changes a raw posting's `content` or `updated_at` and checks that `build_proposal` gives a new fingerprint.
- **Why it matters:**
  - If `content_sha256` were constant or `updated_at` were dropped, all 28 tests would still pass. C3 ("All 28 gate tests pass") would still hold, yet APPROVAL.md:34-35's "changing one word of one posting … changes the fingerprint" would be false.
  - The only end-to-end evidence is the controlled failure. That changed location and body, never `updated_at`, although APPROVAL.md:40-41 said the demo would change both "text and `updated_at`".
  - Related: an approval with no approves at all reports `outcome: "APPROVED"` (`gate.py:134`), as in T3/T5 and the recovery run.
