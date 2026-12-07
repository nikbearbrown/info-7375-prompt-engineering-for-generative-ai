# FAILURE: the controlled failure (a forged approval)

**Status: planned, not triggered.** This file holds the prediction and the independent check. They are committed before the trigger.
- **Not done yet:** the trigger, the observation, the recovery, and the review. Each of those sections is marked *planned* until it happens.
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

**The gate code under test:** `gate.py` with SHA-256 `473cb019121ed13c9dcd52c51ded0714d1e55a09bf227a9cfe533914d882deca` (gate v1.0, unchanged since the sittings).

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

## 3. The trigger *(planned)*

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

**`failure.py`'s own tests:** `tests/test_failure.py`, 5 tests (6 with the replay test added on 2026-12-07) on a fixture root only. They cover: setup never overwrites; forge appends one line to the copy only, changing just the two fields; forge runs once; forge refuses the real log; forge needs a workspace. **They never run the failure on the real records.**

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

## 4. Observed *(planned)*
The exact trigger time, the redacted output of each check, and the comparison with section 1. Any difference from the prediction is recorded as it happened (answer 11).

## 5. Recovery and review *(planned)*
**The plan (answers 12 and 13):**
1. Remove the forged line from the copy, and re-run both checks.
2. Add a regression test, and a reviewed fix, so that `status` can't report an approval as authorizing when its supporting decision or tracker link is missing. If the fix isn't made and checked, the limitation is recorded as unresolved.
3. Atharva inspects the original Stripe refusal, the checker's output, the proposed code change, and the test result after the fix, before accepting the recovery. A script can't supply that review.

## What this does not show
- **Who typed a decision.** Both checks compare local files. A forger who edits the log, the tracker, and a sitting record together passes both (APPROVAL.md s8.1: a typed name is self-attestation, not authentication).
- **That a posting is still live.** `status` doesn't re-fetch.

## Addendum: expiry *(planned, optional)*
Supporting evidence, not the controlled failure (answer 15).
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
