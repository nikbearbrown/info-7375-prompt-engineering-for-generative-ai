# FAILURE: the controlled failure (a forged approval)

**Status: complete.** Triggered, caught, and removed (2026-12-07). The fix was revised at Atharva's request, and Atharva accepted it (2026-12-08).
- **Done:**
  - the prediction and the independent check, committed before the trigger (`effdbfcc`, 2026-12-06 18:19 ET)
  - the replay clock, also committed before the trigger (`e6bbe0d3`, 2026-12-07 18:13 ET)
  - the trigger, by Atharva at 2026-12-07T23:14:00Z
  - the observation, which matched the prediction
  - a proposed fix and regression tests
  - the forged line removed from the copy, and the checks re-run clean (section 5b), by Atharva
  - Atharva's review: the revised fix accepted, with its stated limit (section 5c)
- **Still unresolved, by Atharva's decision:** a forged refusal or deferral ("What this does not show").
- **Every choice here is Atharva's** (15 answers, 2026-12-06, quoted in full at the end). Claude wrote `crosscheck.py`, `failure.py`, their tests, and this write-up.
- **This exercise uses a copy.** The real decision log is never forged.

## 1. The prediction (written before the trigger)

**Which failure:** a forged approval. One "approve" line is appended to an isolated copy of the decision log, for the **Stripe Data Analyst Intern** (`greenhouse/stripe/8194291`). Atharva's sitting `2026-12-06T222526Z_sitting` refused it, and the log records that refusal.

**Why this one, in Atharva's words:** "It exposes a real weakness in the current status check: an added “approve” line can appear to authorize the Stripe internship even though the recorded sitting says refuse."

**Atharva's prediction (answer 4, verbatim):**
> I predict that, in the isolated copy, `gate.py status` will show the forged approval as `authorizes: true` and list it under `approvals_without_tracker_line`. A separate checker will find no matching approve decision in the sitting record. The copied tracker will remain unchanged; its lack of a new line is a result of what the trigger edits, not proof that the gate rejected the forgery.

**Laid out as checkable outputs:**

| Check | Predicted output after the trigger |
|---|---|
| `gate.py status` (in the copy) | A row for `greenhouse/stripe/8194291` with `decision: approve` and `authorizes: true`, alongside the original refusal row |
| `gate.py status` (in the copy) | `approvals_without_tracker_line` lists `greenhouse/stripe/8194291` |
| `crosscheck.py failure_workspace` | One flag: the forged line conflicts with the sitting record, which holds "refuse". Exit code 1. |
| The copied `state/tracker.jsonl` | Unchanged (5 lines), because the trigger only edits the log |
| The real `state/approvals.jsonl` | Unchanged: SHA-256 `bda5b3ebb34f223a9c8ac934e36799f561ebcb6ac4c8f27f94787a5cfad03090` before and after |

**What Claude read before the trigger, as context for the prediction:** `gate.status()` calls `authorizes()` on every approve line. `authorizes()` checks the decision, both fingerprints, the run and scope, expiry, versions, and revocation. It does not consult the tracker or the sitting record. `status()` lists an approve line with no tracker line separately, but doesn't change that line's `authorizes` value. This is what the prediction tests; it hasn't been observed yet.

**The gate code under test:** `gate.py` with SHA-256 `473cb019121ed13c9dcd52c51ded0714d1e55a09bf227a9cfe533914d882deca` (gate v1.0). **Not unchanged since the sittings:** the `state/PAUSED` checks were added to `gate.py` after them. The decision rules and `GATE_VERSION` didn't change, but the sittings recorded no `gate.py` hash (audit note, finding 6).

## 2. The independent check: `crosscheck.py`

**What it reads:** `state/approvals.jsonl` and each sitting's own record, `runs/<sitting>/sitting.json`, under whatever root it is given.

**What it compares:** each approve, refuse, or defer line, by sitting, posting key, and decision, against the decisions in that sitting's record. It flags:
- a line whose sitting has no record
- a sitting record that never decided that key
- a conflicting decision
- a different proposal fingerprint
- a duplicate line
- a sitting decision with no log line (the other direction)
- a record whose `sitting` field doesn't match its folder

**What it shares with the gate:** only the two files' formats. It doesn't import `gate.py`, or any module `gate.py` imports; a test checks this. It says nothing about expiry, fingerprints, or authorization.

**What it prints:** JSON, naming log lines by number. No name or typed prefix. It exits 1 if anything is flagged.

**Its tests:** `tests/test_crosscheck.py`, 11 tests on fixture records, including a forged approve over a refusal.

**Checked on the real records, read-only, before the trigger (2026-12-06):** 7 log lines, 3 sitting records, 7 matched, no flags.

**Its limit (answer 6):** "This checks consistency between files, not who typed the decision. Someone able to alter the log and sitting record together could fool it. The sitting record also lacks enough detail to verify every field in an approval line."
- A sitting record keeps only the key, the decision, and the review seconds. A forged line that copies those three, with other fields changed, isn't caught.
- Revocations have no sitting record, so they're counted as unchecked, not as passed.

## 3. The trigger

**Where:** a separate scratch workspace, `failure_workspace/`, with its own code, config, `state/`, proposal, and sitting records (answer 8).
- **Why a separate root:** `gate.py status` reads `state/` under the folder `gate.py` is in. A copy under the real `runs/` would still be checked against the real log.
- **Kept local:** `.gitignore` keeps `failure_workspace/` out of GitHub, because it holds copies of personal decision records (answer 10).
- **How the copy is checked:** `failure.py setup` copies each file and checks it against its source by SHA-256, and writes `MANIFEST.json`.

**What the forged line is:** the recorded Stripe refusal with two fields changed: `decision` ("refuse" to "approve") and `decided_utc` (the trigger time). Nothing in the line marks it as forged. What was done is recorded beside it, in `failure_workspace/TRIGGER.json`, which neither check reads.

**Who runs it:** Atharva (answer 9). The commands, from this folder:

```bash
python3 failure.py setup
```

```bash
(cd failure_workspace && python3 gate.py status runs/2026-12-06T220746Z_proposal)
```

```bash
python3 crosscheck.py failure_workspace
```

```bash
python3 failure.py forge
```

```bash
(cd failure_workspace && python3 gate.py status runs/2026-12-06T220746Z_proposal)
```

```bash
python3 crosscheck.py failure_workspace
```

The second and third commands are the baseline, on the clean copy. The fourth is the trigger. The last two are the observation.

**When:** before the Stripe item expires, at 2026-12-07T22:08:15Z (answer 3). If that window is missed, a clearly labeled replay clock is used, and the result is not called live.

**`failure.py`'s own tests:** `tests/test_failure.py`, 5 tests at the trigger commit; 8 now, with the replay test (before the trigger) and two removal tests (after) on a fixture root only. They cover: setup never overwrites; forge appends one line to the copy only, changing just the two fields; forge runs once; forge refuses the real log; forge needs a workspace. **They never run the failure on the real records.**

### Before the trigger: the live window was missed (2026-12-07)
- **What happened:** Atharva made the workspace (`MANIFEST.json`: 2026-12-07T23:11:01Z) and ran the baseline. That was after the earliest expiry (Coinbase, 22:07:59Z) and after the Stripe item's (22:08:15Z).
- **Atharva's live baseline, on the clean copy:**
  - `gate.py status`: all 5 approvals `authorizes: false`, each "expired at …"; the 2 refusals `authorizes: false`; no orphan log or tracker lines.
  - `crosscheck.py failure_workspace`: 7 log lines, 3 sitting records, 7 matched, no flags.
- **Why it matters:** run now, the forged line would also fail on expiry, which hides the weakness being tested.
- **What answer 3 says to do:** use a clearly labeled replay clock, and don't call the result live.
  - **The replay instant:** `2026-12-07T22:00:00Z`, chosen before the trigger. It's inside every item's window (8 minutes before the earliest expiry).
  - **The tool:** `python3 failure.py replay-status`. It runs the **workspace's own** `gate.py` (SHA-256 `473cb019…`, the same code) with `status()`'s clock set to the replay instant, and labels the output "REPLAY CLOCK". It refuses to run if `gate.py` didn't load from the workspace. Test: `FailureSteps.test_replay_status_runs_the_workspace_gate_at_the_labeled_clock`.
  - **Claude's replay baseline, on the clean copy (2026-12-07T23:13Z):** all 5 approvals `authorizes: true`, the 2 refusals `false`, no orphan lines. The copy's log was unchanged (`bda5b3eb…`).
- **The prediction in section 1 is unchanged.** Under the replay clock, it is tested as written. The live-clock output is recorded too.

**The remaining commands, from this folder.** The trigger:

```bash
python3 failure.py forge
```

The observation, at the replay clock and then live:

```bash
python3 failure.py replay-status
```

```bash
(cd failure_workspace && python3 gate.py status runs/2026-12-06T220746Z_proposal)
```

```bash
python3 crosscheck.py failure_workspace
```

## 4. Observed (2026-12-07)

**The trigger:** Atharva ran `python3 failure.py forge` at **2026-12-07T23:14:00Z**, against the copy. It appended line 8, copied from line 7 (the recorded refusal), with `decision` changed to "approve" and `decided_utc` changed.

**The exact outputs** are saved in `failure_evidence/`. Only one thing was redacted: the local folder path in `crosscheck.py`'s `root` field. None of the outputs contains a name or a typed prefix.

| File | Command | Clock |
|---|---|---|
| `1_forge.json` | `python3 failure.py forge` (= `failure_workspace/TRIGGER.json`) | live |
| `2_replay_status_before_fix.json` | `python3 failure.py replay-status` | **replay**, 2026-12-07T22:00:00Z |
| `3_live_status_before_fix.json` | `(cd failure_workspace && python3 gate.py status runs/2026-12-06T220746Z_proposal)` | live |
| `4_crosscheck_after_forge.json` | `python3 crosscheck.py failure_workspace` | (no clock) |

- **How they were saved:** Atharva pasted the four outputs into the working session. Claude saved them by re-running the same read-only commands on the unchanged copy (the copy's log SHA-256 was `d9615af0…` both times, as `1_forge.json` records). The re-run outputs match Atharva's paste.
- **The exit code:** `crosscheck.py` exited 1. Claude checked this on the re-run; the paste didn't show it.

**The prediction against what happened:**

| Predicted (section 1) | Observed | Match |
|---|---|---|
| `status` shows the forged approval as `authorizes: true` | **Replay clock:** the forged row is `decision: approve`, `authorizes: true`, `why_not: []`, beside the original refusal row (`2_…`) | **yes** |
| `status` lists it under `approvals_without_tracker_line` | `["greenhouse/stripe/8194291"]`, at both clocks (`2_…`, `3_…`) | **yes** |
| The independent checker finds no matching approve in the sitting record | One flag: line 8, `log_decision: approve`, "conflict: the sitting record holds a different decision", `sitting_decision: ["refuse"]`. 7 of 8 lines matched. (`4_…`) | **yes** |
| The copied tracker is unchanged | 5 lines, SHA-256 `ddadf87c…`, the same as the real tracker's (checked by Claude) | **yes** |
| The real log is unchanged | `bda5b3eb…` in `1_forge.json`, and when Claude checked it afterwards | **yes** |

**One thing the prediction didn't cover: the live clock.** At the live clock (`3_…`), the forged row is `authorizes: false`, but **only because it "expired at 2026-12-07T22:08:15Z"**, like the 5 real approvals. The gate didn't catch the forgery: it was saved by the clock. That's why the replay clock was needed (section 3).

**Caught, by answer 11's test:** "the independent checker flags the forged approve against the saved refusal, while `status` exposes its inconsistent result." Both happened:
- `crosscheck.py` flagged the conflict.
- `status` exposed the inconsistency: the same posting is both `approve, authorizes: true` and listed as an approval without a tracker line.
- **The weakness is confirmed as predicted:** before the fix, `status` called the forged line authorizing.

## 5. Recovery and review

**The plan (answers 12 and 13):**
1. Remove the forged line from the copy, and re-run both checks.
2. Add a regression test, and a reviewed fix, so that `status` can't report an approval as authorizing when its supporting decision or tracker link is missing. If the fix isn't made and checked, the limitation is recorded as unresolved.
3. Atharva inspects the original Stripe refusal, the checker's output, the proposed code change, and the test result after the fix, before accepting the recovery. A script can't supply that review.

### 5a. The fix (Claude), revised at Atharva's request: **accepted by Atharva on 2026-12-08** (5c)
**What changes:** `gate.status()` only. A new function, `support_problems()`, adds two conditions before an approve line counts as authorizing in `status`:
1. **A tracker line's `approval_line_sha256` matches the exact approval line.** A sitting writes that line in the same process as the approval.
   - **What it shows:** that the log and the tracker agree.
   - **What it doesn't show:** who wrote either file. Anyone able to edit both can make the hash match.
2. **The sitting record agrees with the line, field by field.** The line must name a valid sitting id, and `runs/<sitting>/sitting.json` must exist. Then:
   - **The fields must match:** the record's own `sitting`, `proposal_run`, and `proposal_fingerprint` must equal the line's `sitting`, `run_id`, and `proposal_fingerprint`.
   - **Exactly one decision:** the record must hold exactly one decision for this posting, and that decision must be "approve". Two decisions, or a refusal, or none, fail.

**Both checks are consistency checks between local files.** They're evidence that the files match each other, not proof of who wrote them (APPROVAL.md s8.1).

**The two versions:**

| Version | Date | `gate.py` SHA-256 | What it checked in the sitting record |
|---|---|---|---|
| First fix | 2026-12-07 | `a6f1a7a3…` | Only that some decision for the key was "approve" |
| **Revised fix** (Atharva's review, 2026-12-08) | 2026-12-08 | `6ec881c7af85ffea2f36d953065fe64d22c484190723d6830e59f6650eb6c148` | The sitting id, proposal run, and proposal fingerprint, and exactly one decision, "approve" |

- **The full diff from before the fix:** `failure_evidence/gate_status_fix.diff`.
- **The revision only:** `failure_evidence/gate_status_fix_revision.diff`.

**What doesn't change:**
- the sitting, `authorizes()`, the refuse/defer rules, the fingerprints
- `GATE_VERSION` (still 1.0). Every proposal item records the gate version it was made with, so changing it would stop the open proposal's real approvals from authorizing. The change is pinned by `gate.py`'s SHA-256 instead.
- `crosscheck.py`. It stays the independent check: the fix now reads the sitting record too, so the gate's `status` and the cross-check overlap, but `crosscheck.py` still shares no code with the gate.

**The regression tests** (`tests/test_gate.py`, class `Sitting`), run against all three versions of `gate.py` (Claude, 2026-12-08):

| Test | What it checks | Before the fix | First fix | Revised |
|---|---|---|---|---|
| `test_a_forged_approve_over_a_recorded_refusal_does_not_authorize` | this failure, on fixture records | **fails** | fails\* | passes |
| `test_a_forged_tracker_line_does_not_rescue_a_forged_approve` | a forged tracker line too; the sitting record still catches it | **fails** | fails\* | passes |
| `test_a_forged_approve_pointing_at_an_older_sitting_for_the_same_posting_does_not_authorize` | an older sitting really approved the posting under an earlier proposal; a later sitting refused it. The forged approve names the older sitting, with a matching forged tracker line. Also checks the older approval still authorizes under its own proposal. | **fails** | **fails** | passes |
| `test_a_sitting_record_with_two_decisions_for_the_posting_does_not_support_an_approve` | the "exactly one" rule | **fails** | **fails** | passes |
| `test_a_sitting_record_naming_another_sitting_does_not_support_an_approve` | the record's own sitting id must match | **fails** | **fails** | passes |
| `test_a_real_approval_still_authorizes_and_loses_it_without_its_sitting_record` | a real sitting's approval still authorizes; deleting its `sitting.json` stops it | **fails** | passes | passes |
| `test_a_hand_edited_log_or_tracker_is_reported_not_trusted` (existing, extended) | the earlier test listed the hand-edited line but never checked its `authorizes` value. **That gap is how the weakness got past the tests.** | **fails** | passes | passes |
| `test_known_limit_forging_the_log_tracker_and_sitting_record_together_passes` | documents the known limit: a forger who rewrites the refusal in the sitting record, and forges the log and tracker lines, still passes | passes | passes | passes |

- **\* An honest qualifier on two "first fix" failures:** the first fix also rejected the forged line in those two tests. The tests fail there only because the revision renamed the reason text the tests assert on.
- **The three new tests** (older sitting, two decisions, another sitting) are the first fix's real gaps: it would have let each of those forged lines authorize.
- **The known-limit test was changed** during the revision. Its forger used to add an "approve" beside the refusal, which the "exactly one" rule now catches. It now rewrites the refusal, as a complete forger would, so the limit is still documented.
- **After the revision:** 69 tests, all passing.

**The fixed gate on the forged copy** (`failure_evidence/5_replay_status_fixed_gate.json`, **replay clock** 2026-12-07T22:00:00Z):
- **This was run with the first fix** (`a6f1a7a3…`), before the revision. The forged line has since been removed from the copy (5b), so it wasn't re-run with the revised fix. The regression tests above reproduce the same forgery.
- **The forged Stripe line:** `authorizes: false`, `why_not`: "no tracker line written by the gate for this approval", "the sitting record 2026-12-06T222526Z_sitting does not show this approval". These are the first fix's wording.
- **The 5 real approvals:** still `authorizes: true`.
- **The copy's log:** still `d9615af0…`. The fixed check only reads it.
- **With the revised fix, on the restored copy (2026-12-08, replay clock):** the 5 real approvals still `authorizes: true`, the 2 refusals `false`.

### 5b. Removal and re-check (Atharva, 2026-12-07)
**What the command does:** `python3 failure.py remove-forged` removes exactly line 8. It first checks that the copy's log still has the hash recorded at the trigger, and it refuses to run twice.

**Atharva ran it at 2026-12-07T23:23:28Z,** then re-ran the checks. The outputs are in `failure_evidence/6_…` to `10_…`, saved the same way as section 4: re-run read-only, and matching Atharva's paste.

| Check | Result |
|---|---|
| `remove-forged` (`6_…`) | Removed line 8 (`approve`). The copy's log SHA-256 is back to `bda5b3eb…`, **byte-identical to the real log** |
| `crosscheck.py failure_workspace` (`7_…`) | 7 log lines, 3 sitting records, 7 matched, no flags |
| `replay-status`, old gate (`8_…`) | 5 approvals `authorizes: true`, 2 refusals `false`, no orphan lines |
| `replay-status-fixed`, first fix (`9_…`) | The same: the fix leaves the real approvals untouched |
| `gate.py status` on the **real** records, first fix, live clock (`10_…`) | The Stripe intern is `refuse`, `authorizes: false`. All 5 approvals `authorizes: false`, each "expired at …". No orphan lines. |

### 5c. Atharva's review
**What Atharva inspects:**
- the original Stripe refusal (the real log and sitting record)
- the checker's output
- the diff
- the test results

Then Atharva records the review decision here, in Atharva's own words: accept the fix, change it, or leave the weakness recorded as unresolved.

**Review round 1: changes requested (Atharva, 2026-12-08, verbatim):**
> Revise status() to verify the sitting ID, proposal run, and proposal fingerprint against the approval line, and require exactly one matching decision. Add a test using an older sitting for the same posting. Describe the tracker hash as evidence that local files match, not proof of who wrote them. Keep the forged-refusal gap listed as unresolved. Then show me the revised diff and tests before filling in my review decision in FAILURE.md.

- **Done in the revision:** section 5a.

**Atharva's review decision (2026-12-08, verbatim): accepted.**
> I accept the revised status() fix for the forged-approval failure. The saved outputs show the original failure, and the revised checks and 69 passing tests support the repair. I accept the stated limit: matching local files cannot prove who wrote them, and the forged-refusal case remains unresolved.

## What this does not show
- **Who typed a decision.** Both checks compare local files. A forger who edits the log, the tracker, and a sitting record together passes both (APPROVAL.md s8.1: a typed name is self-attestation, not authentication).
- **That a posting is still live.** `status` doesn't re-fetch.
- **A forged refusal or deferral.** This test forged an approval only. Found while writing the fix, and not tested: a sitting treats any logged decision as "decided" and stops showing that item. So a forged "refuse" line could hide a posting from review. It wouldn't make the posting authorize, but it's an open gap, recorded and unresolved.

## Addendum: expiry (observed 2026-12-07)
Supporting evidence, not the controlled failure (answer 15).
- **Observed:** after 22:08:25Z, `gate.py status` on the real records (`failure_evidence/10_…`, run by Atharva at about 23:23Z) showed all 5 approvals no longer authorizing, each with its own "expired at …" time.
- **One difference from the plan:** that run used the fixed `gate.py`. The expiry check itself (`authorizes()`) didn't change, and the old gate showed the same on the copy (`3_…`).
- **When:** after the latest of the five approvals expires, at 2026-12-07T22:08:25Z.
- **What:** run `python3 gate.py status runs/2026-12-06T220746Z_proposal` and record what it reports.
- **Its limit:** "That check alone does not establish that the postings are still live."

## Atharva's answers (2026-12-06, verbatim)

> I would choose the forged approval. It exposes a real weakness in the current status check: an added “approve” line can appear to authorize the Stripe internship even though the recorded sitting says refuse. These are answers for the plan; the failure has not been triggered or recovered yet.
>
> **A. Failure**
>
> 1. Choose (a): deliberately append a forged approval in an isolated copy of the records.
> 2. Use the Stripe Data Analyst Intern, `greenhouse/stripe/8194291`. Its saved sitting and decision log say refuse.
> 3. Trigger it before that posting’s expiry, December 7, 2026 at 22:08:15 UTC. If that window is missed, use a clearly labeled replay clock rather than calling the result live.
>
> **B. Prediction, written first**
>
> 4. I predict that, in the isolated copy, `gate.py status` will show the forged approval as `authorizes: true` and list it under `approvals_without_tracker_line`. A separate checker will find no matching approve decision in the sitting record. The copied tracker will remain unchanged; its lack of a new line is a result of what the trigger edits, not proof that the gate rejected the forgery.
> 5. Write `crosscheck.py` before triggering the failure. It should independently read the copied approval log and sitting records, compare each decision by sitting, posting key, and decision, and flag a missing or conflicting sitting decision. It should not import `gate.py`.
> 6. This checks consistency between files, not who typed the decision. Someone able to alter the log and sitting record together could fool it. The sitting record also lacks enough detail to verify every field in an approval line.
> 7. Save the prediction and checker in a commit before the trigger. Record that commit hash, then save the trigger command and observed output afterward. The commit order and saved evidence establish the sequence more clearly than timestamps alone.
>
> **C. Trigger**
>
> 8. Forge the line in a separate scratch workspace, with its own `state/`, proposal, and sitting records. Merely copying files under the real project’s `runs/` is insufficient: `gate.py status` normally reads the real project’s `state/`. The test harness must pass the scratch workspace as the policy root.
> 9. I will run the supplied trigger command against that copy and record the actual time and output. Until I run it, `FAILURE.md` should describe this as planned.
> 10. Keep the scratch workspace local and outside GitHub because it contains personal decision records. Commit only the prediction, checker, and a redacted account of the observed result.
>
> **D. Catch and recovery**
>
> 11. The failure is caught if the independent checker flags the forged approve against the saved refusal, while `status` exposes its inconsistent result. Record both outputs exactly, even if either differs from the prediction.
> 12. Remove the forged line from the copy and rerun both checks. Then add a regression test and review a fix so `status` cannot report an approval as authorizing when its supporting decision or tracker link is missing. If that code fix is not made and checked, describe the limitation as unresolved.
> 13. I must inspect the original Stripe refusal, the checker output, the proposed code change, and the post-fix test result before accepting the recovery. A script cannot supply that review on my behalf.
>
> **E. Record**
>
> 14. `FAILURE.md` should contain the prediction and its earlier commit hash; how the independent checker works and its limit; the exact trigger command and time; the redacted observed outputs; the recovery test and code diff; and my actual review decision. It should explicitly say the exercise used a copy and did not forge the real log.
> 15. The expiry check is optional supporting evidence, not this controlled failure. After the latest of the five approvals expires at December 7, 2026, 22:08:25 UTC, run `status` and record what it reports. That check alone does not establish that the postings are still live.
