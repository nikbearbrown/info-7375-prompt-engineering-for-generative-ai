<!-- Verbatim `result` field of claude-review.raw.json. Reviewer: claude -p --model claude-opus-5-5, read-only tools (Read, Grep, Glob), no session persistence, no MCP. Started 2026-12-14T03:09:01Z. Review candidate: commit d043da90 (clean git-archive copy, prediction/decision option files removed). Models used: ['claude-haiku-5-5', 'claude-opus-5-5']. Not edited. -->

# Review of JS5: "the gate, the register, and the supervised run"

I found 14 problems, ordered by severity. I read files only; I did not run any code. Line numbers are from the copies in this review folder.

---

### 1. The gate cannot tell who approved, and four documents say it can — **high**
- **Where:** `src/js5/gate.py:63-69`; `APPROVAL.md:45`; `REGISTER.md:68`; `packet/action-surface-map.md:10`; `README.md:10`; `notes/f1-chat-2026-12-10.txt:8`; `tests/helpers.py:45-49`
- **What's wrong:**
  - The `approver` check is a comparison against a string in a JSON file. `decide` takes `--approver`, `--recorded-by` and `--how` as free text.
  - The predicate never reads the decision's `simulated` field. The test helper `approve()` builds decisions with `approver=gate.APPROVER` and `simulated=True`, and `test_valid_approval_writes_exactly_one_file` shows such a decision produces a write. A test fixture copied into `decisions/` would therefore write for real.
  - `APPROVAL.md:45` says the confirm code "is what Mayank types, so the record shows which proposal he looked at". But `js5.py:93` prints the confirm code, and the review sheet prints the exact `approve <code>` line. The F1 chat record says the decide command with `--confirm a2082777892b` was one "Claude Code had offered". So the confirm proves the command was built from the review sheet or terminal output. It does not prove Mayank looked at anything.
- **Overclaims built on this:**
  - `REGISTER.md:68`: "Items 1, 3, 7 and 8 are enforced in code … the predicate refuses any approver who is not Mayank". Never-item 7 ("approve its own proposal") is not enforced; anything that can write `decisions/` can pass condition 2.
  - `action-surface-map.md:10`: "anyone can write a file, but the predicate refuses any other approver".
  - `README.md:10`: "only 'Mayank Bhadrasen' can give it".
- **What the packet does admit:** `APPROVAL.md:66` ("Not a signature") and `CLAIMS.md:20` admit part of this. But CLAIMS row 10's "check that can disagree", recompute R8, re-reads the same string, so it cannot disagree with the claim.

### 2. "Mayank read the review sheet" rests on text Claude wrote — **high** (honesty)
- **Where:** `notes/f1-chat-2026-12-10.txt:13-19`; `decisions/D-20261210T100333Z-cfcc24f7.json:13`; `CONTROLLED-FAILURE.md:65`; `SIGNOFF.md:17`; `FRICTIONAL.md:29`
- **What's wrong:** Mayank's only verbatim words for the recovery decision are "I ran the approve command in terminal". Four other places say he read the review sheet:
  - the decision's `how` field: "typed by Mayank in the terminal after reading the review sheet";
  - CONTROLLED-FAILURE §9: "He read the review sheet and approved it";
  - SIGNOFF: "Mayank read the review sheet";
  - FRICTIONAL, first person: "I read the review sheet".
- **Evidence:** For the F1 decision the record shows Claude composed the command. The `how` text is very likely part of the offered command too; I'm unsure, because the offered command is not saved anywhere. FRICTIONAL is "compiled by Claude Code" yet speaks as "I".

### 3. The evaluation set cannot embarrass this proposal, and the report hides the rule-match rate — **high**
- **Where:** `eval/EVAL_SET.json`; `runs/…eval-locked/eval-report.md:5,12-14`; `claims/REPORT.md:10`; `APPROVAL.md:94-102`
- **What's wrong:**
  - **Four of the 10 cases matched for the wrong reason.** The rule matched in only 6 of 10. E3 and E4 (the "does not sponsor" cases) were skipped by other rules; E5 (the location case) was dead.
  - **Several rules are never tested.** Rule 5's skip ("does not sponsor") never fires. Rules 6 (OGS escalation) and 7 (remote conflict) have no case at all. After the fix, no case reaches the filter's location rule.
  - **Over-skipping is invisible.** Only K1 tests a keep that works; K2 is a known filter failure. An agent that skips everything would score 7/10, against this agent's 9/10.
  - **The 92.1% skip rate is unchecked.** No skipped posting was hand-sampled, so nothing tests it against false skips.
  - **Known false keeps are missing from the set.** "People Research Scientist, Recruiting" and "Recruiting Analytics Data Engineer" are both in the live queue (SIGNOFF.md:27), and neither is an eval case.
- **Seam:** `REPORT.md:10` says "matched its expected outcomes in 9 of 10" and drops both the 6/10 rule match and CLAIMS row 6's own caveat ("rule 5 never fired on a real posting").

### 4. Under the final design, the F1 refusal of the approved items rests on a field you removed or on unapproved postings — **medium**
- **Where:** `CONTROLLED-FAILURE.md:31-45`; `notes/F1-PREDICTION.md:5,19`; `src/js5/fresh.py:20`; `README.md:15`
- **What's wrong:**
  - The prediction said a posting "on that list" would be dead or changed. All 10 approved items changed only `updated`, which §12 change 2 later made non-binding.
  - Under the current code, the old yes is refused only because the 53 *queued* postings changed. APPROVAL §6 says those are "unapproved".
  - The F1 `execute.json` was produced by code that no longer exists: the `updated` field has since been removed from `DATA_FIELDS`. The F1 case has not been re-run against the final gate.
  - `README.md:15` ("The gate refused: 9 of the 63 listed postings were dead") reads as if those deaths caused the refusal. All 9 were in the queue.
- **Factual slip:** `CONTROLLED-FAILURE.md:34` says "two of the title changes also changed the text; one changed only the title". In `execute.json`, all three title changes also changed `text_sha256`: 5489567008 (lines 568-586), 4973067008 (608-626) and 5468947008 (976-994).

### 5. The fresh check is less independent than claimed; Notion is checked the same way the builder fetched it — **medium**
- **Where:** `src/js5/fresh.py:16-18,54-63`; `notes/F1-PREDICTION.md:10-11`; `packet/evidence.md:37`; `packet/gates.md:11`; `CLAIMS.md:13`; `proposals/P-20261210T094826Z-2.review.md:20-22`
- **What's wrong:**
  - For Ashby, the "independent" check re-reads the same board-list endpoint the builder used 15 minutes earlier. JS4's own `EVIDENCE-MATRIX.md:14` rated exactly this recheck as one that "doesn't really [fail differently]: same endpoint".
  - Approved items 6, 7 and 8 are Notion postings. So `REPORT.md:7` ("Every posting on the approved shortlist answered HTTP 200") is literally false for 3 of the 10: each was only present in a list that answered 200.
  - `gates.md:11` says the fingerprint is "re-derived from live per-posting requests", which is untrue for those three.
  - `fresh.py` also imports `html_to_text` from the builder's own module and `text_sha256` from `proposal.py`. F1-PREDICTION says the check "uses its own parser" and leaves `html_to_text` off its shared-assumptions list. CONTROLLED-FAILURE §8 later admits the sharing.

### 6. The data labels contradict themselves, and provenance is mislabelled — **medium**
- **Where:** `REGISTER.md:23` vs `:30-31`; `packet/data-boundary.md:5` vs `:13`; `packet/action-surface-map.md:3`; `REGISTER.md:33,74`
- **What's wrong:**
  - The stated rule is "personal data stays local; GitHub gets the fictional persona only". The same tables put Mayank's personal chat answers and decisions "on GitHub once pushed". `action-surface-map.md:3` says "nothing personal is sent anywhere".
  - `REGISTER.md:33` labels the `claude -p` audit review as "no personal data in the prompts". The packet it would send includes the notes, decisions and personal files listed above.
  - `REGISTER.md:74` ("written by him") and `data-boundary.md:13` ("typed by him") describe the `notes/*chat*.txt` files. Claude Code wrote those files around short verbatim quotes, for example "Claude Code did not run that command".

### 7. The deferral route is called "exercised in the JS5 run", but it was not — **medium**
- **Where:** `REGISTER.md:91`; `packet/gates.md:25`; review sheet line 96
- **What's wrong:** The only deferral was E8, a SEEDED posting passed directly to `rules.decide` in the eval. It was never in a run or a proposal. The live run had "defer 0".
  - The person side of the route was never run: Mayank reading a deferred posting, and escalating to OGS if needed.
  - The one live escalation (5445806008) has no recorded follow-up.
  - By the register's own verb definitions (`REGISTER.md:8`), the route is "listed", not "exercised".
  - For the same reason, `REPORT.md:11` ("held for a person, not shortlisted") implies a shortlist step the planted posting never went through.

### 8. Past tense where nothing ran; broken links; required parts still pending — **medium**
- **Where:** `README.md:39,46`; `packet/audit-note.md:39,42`; `FRICTIONAL.md:3`; `packet/action-surface-map.md:14`; `packet/plan.md:15`; `brief.md:34`
- **What's wrong:**
  - **"Every command below ran on 2026-12-10"** (`README.md:39`) is not supported:
    - `revoke` never ran on a real decision; there is no `.revoked.json` file.
    - `check_links.py` has no saved output.
    - `check_links.py` would fail anyway: `notes/AUDIT-PREDICTION-OPTIONS.md` (linked from audit-note) and `notes/DECISION-OPTIONS.md` (linked from FRICTIONAL) do not exist.
  - **The `review/` folder does not exist.** The action-surface map says the audit prompt and response are saved there.
  - **The pre-review steps did not happen.**
    - The audit-note requires predictions "written before the critique", and they are still pending as this critique happens.
    - `plan.md:15` says "packet frozen by commit before the review", while `audit-note.md:42` shows the frozen commit as pending.
  - **The human parts are still empty:** every "Edge real? (Mayank)" cell in CLAIMS, the transfer decision, FRICTIONAL entries 1–4, and the sign-off.
  - **One link says more than its target:** `brief.md:34` calls its non-purpose list "the same never-list as JS1 (CONTRACT.md:79-85)". Only one item overlaps; JS1 has no "store other people's data" or "contact OGS" item.

### 9. The "locked" eval set and the tests don't match what APPROVAL says — **medium-low**
- **Where:** `APPROVAL.md:114` vs `eval/EVAL_SET.json:106-150`; `APPROVAL.md:125` vs `tests/test_gate.py:122-125`
- **What's wrong:**
  - APPROVAL §7, written at CP1, says the set has "8 gate cases". The set, also "locked at CP1", has 11. Either one of the two locked files was changed, or one is wrong. **Unsure which**; I have no git history to check.
  - §8 says "two `execute` calls … The test races two processes". The test races 8 processes on `consume()` alone, not on `execute`.

### 10. The record disagrees on whether the consumption marker is gitignored — **low-medium**
- **Where:** `CONTROLLED-FAILURE.md:70` vs `REGISTER.md:31`, `packet/audit-note.md:32`, `CLAIMS.md:19`, `.gitignore`
- **What's wrong:** CONTROLLED-FAILURE says `state/consumed/…` is "local and gitignored". The other three say it is committed, and `.gitignore` does not exclude it. Single use surviving a clone depends on which is true.

### 11. A second approval on the same day burns the decision and leaves no record — **low-medium**
- **Where:** `src/js5/execute.py:67-76`
- **What's wrong:** `consume()` runs before the shortlist is opened. The shortlist is opened with `O_EXCL` at the per-date path `shortlist/approved-<date>.json`. Any later valid approval on a day that already has a file is consumed, then fails with an uncaught `FileExistsError`. No `execute.json` is written, so the predicate's promise of a recorded refusal doesn't hold.

### 12. Expiry trusts `decided_at` from an unprotected file — **low-medium**
- **Where:** `src/js5/gate.py:48,73`
- **What's wrong:** Expiry is computed from `decided_at` in an editable JSON file. There is no check that `decided_at <= now`, so a future-dated decision stays valid longer than 24 hours. The stored `expires_at` is never read.

### 13. "Removed 17 of 89" undercounts what JS5's rules removed — **low**
- **Where:** `CLAIMS.md:15`; `REPORT.md:9`; `claims/recompute.txt:5-6`
- **What's wrong:** The recompute breaks it down as rule 3: 16, rule 4: 1, rule 6: 1. JS5's rules took 18 of the 89 off the list: 17 skipped and 1 escalated. CLAIMS credits "rules 3–7" with the 17, but only rules 3 and 4 skipped anything.

### 14. Small inconsistencies — **low**
- `README.md:38` says Python 3.9+; `js5.py:2` says 3.11+.
- Chapter line citations ("Ch13 L211" and others) come from a subagent extract that `notes/PROGRESS.md:7` marks "line numbers approximate".
- **Unsure:** `rules_code_sha256` differs between the replay proposal and the live-2 proposal (line 46 in both), but APPROVAL §12 change 1 logs only config-file changes. A rule-code change may be unlogged.

---

**What this review could not check.** I read files only, so I could not see anything that lives outside them:
- **Who acted:** whether Mayank, rather than Claude Code, typed each decide command, whether he read the sheet, and whether the chat excerpts are faithful. Only the session transcript or Mayank could answer that.
- **Commit history:** no git history was available. I could not check the CP1 lock order, the claimed "before code" and "before run" ordering, or whether EVAL_SET or APPROVAL changed after locking.
- **The boards themselves:** whether the 9 HTTP 404s mean the jobs were closed, whether any sponsorship or export-control reading matches what the employers actually do, and whether the board terms allow this use.
- **People and services:** whether OGS or the TA would accept their listed roles, and what Anthropic retains from `claude -p`.
- **The saved data:** I could not decompress the gzipped raw files, so I could not confirm the "0 email addresses" scan or that the recompute matches the raw data.
- **Whether any of the 10 approved postings is actually good for Priya or for Mayank.**

I left the scoreboard and other files untouched, since this was critique only. JS5 is due tonight at 23:59 ET. Most of finding 8 (the predictions, edge judgments, transfer decision, FRICTIONAL entries and sign-off) is work only you can do.
