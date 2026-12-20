# Pre-mortem

What this is: the prediction made before the controlled failure was triggered, the trigger, its
result and the recovery review, plus the risks written down before the build. It describes
branch `final/info7375`. Structure drafted by Claude Code on Dec 18, 2026. Every sentence marked
"Deepak's words" is his: the prediction (tracker rev 575), why Gate B is not recovered (rev 576)
and his recovery review (rev 610, Dec 19, 2026). Checked against the files on Dec 19, 2026.

Related: [plan.md](plan.md) (contract 1, the check bound to what the teacher saw),
[gates.md](gates.md), [evidence.md](evidence.md).

## The controlled failure

### Scenario

A teacher checks a part, then changes that part's outline through a real edit (Fix outline,
accepted). Then the teacher publishes. Afterwards the teacher recovers by checking the part again
and publishing.

On the heart (`fixtures/heart.png`), the part is the left ventricle. The edit is the Fix outline
of the left ventricle with the recorded points of the live run of Oct 30, 2026 (the same points
`services/api/tests/test_e2e_heart_replay.py` replays).

### Trigger

- Command: `make controlled-failure` (script `eval/failure/stale_check.py`).
- Offline and $0: the mock Meta client answers from `fixtures/recorded/`. The script installs the
  tests' network guard and compares the live ledger before and after.
- The script was written on Dec 18, 2026, before the prediction below was committed, and was not
  run before that commit.

### Prediction (Deepak's words, committed alone before the trigger)

Deepak, Dec 18, 2026, verbatim (tracker rev 575).

**What will happen:**

I expect that changing a part after it has been checked will make that check stale. Publishing should be refused with a 409 `checks_stale` response that identifies the changed part. After the part is checked again, publishing should be allowed and the approval record should be updated.

**What will catch it:**

The stale-check validation should compare the current edit state with the state associated with the previous check. A mismatch should prevent publication until the affected part is addressed.

**What would prove me wrong:**

It would prove my prediction wrong if publishing succeeded while relying on the old check, or if the system failed to identify the changed part and allowed an outdated approval to stand.

**One thing I'm not sure about:**

I am not completely sure whether the 409 response will identify only the changed part or also include related parts. I expect it to identify only the part that actually changed. A response listing unrelated unchanged parts would contradict that prediction.

**Order and reach, found in review** (finding F11, which Deepak judged "Genuine", tracker rev
632). The prediction was committed before the trigger ran, not before the check was built.
Contract 1 had specified a 409 `checks_stale` naming the parts on Dec 17, 2026 (`88b7173`,
14:31 ET), and it was implemented the same day (`d3fe926`, 15:48 ET), before this prediction
(`83703b2`, Dec 18, 22:49 ET). The trigger checks one part only, `r14`
(`eval/failure/stale_check.py:120` and `:163`), so it cannot show whether a 409 would also list
related parts, the point Deepak was not sure about.

### Result

Run by Claude Code on Dec 18, 2026, 22:53 to 22:54 ET (03:53 to 03:54 UTC on Dec 19), at commit `83703b2`, the commit that
holds the prediction. Evidence class: fixture and mock output. Raw output:
[`evidence/raw/2026-12-18-83703b2-controlled-failure.txt`](evidence/raw/2026-12-18-83703b2-controlled-failure.txt).
Exit 0: 5 of 5 steps as contract 1 says, 0 outbound attempts, the ledger unchanged (1,053 lines,
sha256 `8e60854b...` before and after).

| Step | Observed |
|---|---|
| 1. Upload the heart | 202, job done |
| 2. Check the left ventricle | 202; the part is `r14` |
| 3. Fix outline: three previews, then accept | previews 200, 200, 200 (each `ran`); accept 202; still `r14` |
| 4. Publish | **409 `checks_stale`**, parts `["r14"]`: "This part has changed since you checked it: left ventricle (r14). Check it again, or leave it unchecked, then publish." |
| 5. Check `r14` again, publish | check 202; publish 201, version 1; `r14` touchable, source `teacher` |

The check that caught it is code, not the model: `approval_records` refuses with 409
`checks_stale` (`services/api/app/figures.py:262-272`) when `check_state` finds a part whose
fingerprint now differs from the one its check stored (`services/api/app/pipeline/approvals.py:122-136`;
the fingerprint covers label, description, outline pieces, members, parent and children,
`approvals.py:45-64`).

Against the prediction, as facts only (the judgment is Deepak's, below): the 409 named one part,
`r14`, the one that changed. Run 1 does not show the approval record: its script did not read
the published version's `approvals.json`.

**Run 2, adds the approval-record check, written after run 1** (Deepak's request, tracker revs 584
and 586). Step 6 was added in `5e61292`, after run 1, and run 2 ran on that commit. Raw output:
[`evidence/raw/2026-12-18-5e61292-controlled-failure-run2.txt`](evidence/raw/2026-12-18-5e61292-controlled-failure-run2.txt).
Exit 0: steps 1 to 5 as in run 1, and step 6 as expected, 0 outbound attempts, the ledger
unchanged. Step 6: version 1's `approvals.json` lists one part, `r14`. Two checks of `r14` are
stored. The record's fingerprint is the second check's, not the first's, and its view is the
second check's, not the first's.

### Recovery and review

The recovery is the path contract 1 names: check the part again on the draft as it is now, then
publish (step 5). No code was changed for it.

Deepak's review, in his words (what he checked, and whether he accepts it):

On Dec 19, 2026, Claude Code showed him three facts from the run 2 raw file, each with its line:
line 59, the refusal (409 `checks_stale`, parts `["r14"]` only, with its message); line 72, the
recovery (check 202, publish 201, version 1, `r14` touchable, source `teacher`); line 74, the
approval record (`"checks stored": 2`, the fingerprint and view of the second check, not the
first). Asked whether he accepts the recovery, he answered: "I checked these and accept"
(tracker rev 610). That day `make controlled-failure` also gave 6 of 6 from a fresh clone
(`STRANGER-RUN.md`, record 2).

## The uncontrolled failure: Gate B on the iPhone

Evidence class: human observation (45 touches by one hand on one phone, Nov 4, 2026; who touched is not
recorded in `eval/gate-b/`; asked on Dec 19, 2026 whether all 45 were his own hand, Deepak answered
"Yes", tracker rev 603) and the measured file. That file also flags the video's "x over y scale
1.0963 (suspect)" (`eval/gate-b/RESULTS.md:11`).

| | |
|---|---|
| Prediction | Target mean fingertip error 4 mm or less, p95 8 mm or less (`eval/gate-b/RESULTS.md`) |
| Observed | 45 touches: mean 7.93 mm, median 4.0 mm, p95 25.77 mm, max 77.96 mm. Fail (`eval/gate-b/RESULTS.md`, from `eval/gate-b/touch-test-2026-11-04T19-54-20-482Z.json`, commit `c54e789`) |
| Gap | Target 9 had a mean of 27.41 mm over five touches, including the first touch at 77.96 mm (`eval/gate-b/RESULTS.md`) |
| Recovery | Not recovered. The README names the next fix: snap each tapped corner to its printed L mark (draft pull request 3, not built) (`README.md`, Limitations) |
| Why not recovered yet | Deepak's words, below |

Why it is not recovered yet, Deepak, Dec 18, 2026, verbatim (tracker rev 576):

> Gate B was not recovered because the November 4 iPhone test showed that the touch accuracy was not reliable enough. Across 45 touches, the mean error was 7.93 mm, above the 4 mm goal. The largest problem was target 9, which had a mean error of 27.41 mm and an initial error of 77.96 mm.
>
> The proposed corner-snapping improvement, which would align tapped corners with the printed L marks, was considered but kept out of scope for this submission. The test also involved only one phone and one hand, so it is not enough to establish reliable performance across users and devices.
>
> To recover Gate B properly, the alignment issue needs to be addressed and the touch test repeated under a documented protocol. Testing with additional devices and users, including blind and low-vision participants, would be needed before making a broader accessibility claim.

## Risks written before the build

`PLAN.md` section 15, "Risks", is in the repo's first commit (`8cf10c9`, Oct 24, 2026, 01:43
-0400, "Add the planning kit as it arrived"). Its rows are unchanged since then (`git log -L` on
those lines shows only that commit). That commit came before any product code: the tracking spike
started at 02:45 (`d62973e`), the cost meter at 13:31 (`9eab058`) and the hand tracker worker at
16:47 (`d7a609a`), all on Oct 24.

| Risk as written on Oct 24 | What happened | Evidence |
|---|---|---|
| No blind tester in time | No tester session or expert review | `README.md`, Limitations |
| SAM weak on thin line art | Concept prompts found the whole heart and none of its parts (Oct 29) | `PLAN.md` section 17; `spikes/sam.md` |
| Fingertip error too high | Gate B failed (above) | `eval/gate-b/RESULTS.md` |
| API latency | Release to first spoken word p50 5.0 s on a Mac, against a 2.0 s budget | `README.md`, Limitations; `eval/qa/VOICE.md` |
| Hand made sheet quality | not assessed | |
| Credits | $5.533716 spent over the live ledger (tracker rev 557) | `eval/live/ledger.jsonl`; `python3 scripts/tracker.py spend` |
| Scope creep | not assessed | |
| Official rules conflict | not assessed | |
