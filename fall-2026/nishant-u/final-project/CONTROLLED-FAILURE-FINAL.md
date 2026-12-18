# CONTROLLED FAILURE (final project): an approved posting closes before apply

**Status (2026-12-18 UTC): the real trigger ran and did NOT fail; the failure was then shown SIMULATED.**
Nishant U's live `apply --live` on `d-2026-12-17-01` was approved (both postings live). The refusal below
comes from a labelled SIMULATED replay in the git-ignored snapshot. The recovery's review decision is
done: Nishant U approved a 1-posting SIMULATED batch, and the SIMULATED apply wrote a shortlist in the
snapshot only. The JS5 controlled failure is a separate,
earlier record ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)).

The failure under test is [CONTRACT-FINAL.md](CONTRACT-FINAL.md) item 1, in Nishant U's words: "If an
approved posting closes before apply (no new run in between), apply's live re-check must REFUSE".

## Prediction (written before the trigger)

Written by Nishant U on 2026-12-17 EST (2026-12-18 04:18 UTC), before step 1 and before any trigger:

1. At least one of the 8 approved jobs will have closed, so the agent will refuse to write the shortlist.
2. Why: it's been a week, so I'm guessing at least one job has closed.
3. The check I expect to catch it: the live re-check.
4. If it refuses: run a fresh check, then review and approve a new batch.

Note before the trigger (Nishant U, 2026-12-17 EST / 2026-12-18 UTC): after reviewing on the page, I refused 6 of
the 8 (more than 3 years) and approved 2. The prediction stands: I expect at least one to have closed.

## The independent check

The gate's fingerprint is rebuilt from local memory. With no new run in between, memory has not changed,
so the fingerprint still matches, and the gate alone would let a closed posting through. The independent
check is `agent5/recheck.py`. It sends a live GET for each Greenhouse posting
(`/v1/boards/<board>/jobs/<id>`) and re-fetches the Ashby list once. That is a different source from the
memory the fingerprint reads. It runs only after the gate's own conditions hold.

## What the dry run showed (temporary copy, SIMULATED approval, deleted afterwards)

On 2026-12-18 Claude Code ran these steps in a temporary copy of this folder: propose, review, an approval
typed in the copy only, apply without `--live`, and apply with a SIMULATED replay. The real `approved/`,
`memory/` and `notes/` were not touched, and no live request was sent.

- `propose --run-id 2026-12-12-r7-live` gave 22 entries, with `greenhouse:faire:8623235002` excluded
  (Nishant U's 2026-12-12 refusal). The reviewed batch of 8, in round-robin order:
  `greenhouse:faire:8396231002`, `greenhouse:instacart:7778693`, `ashby:poshmark:b71bc1f1-…`,
  `greenhouse:faire:8618124002`, `greenhouse:instacart:7793089`, `ashby:poshmark:cf124dba-…`,
  `greenhouse:faire:8660923002`, `greenhouse:instacart:7793391`. The fingerprint depends on `created_at`,
  so your proposal will have a different prefix to type.
- `apply` without `--live` refused with `recheck_required` and sent nothing.
- The re-check of this batch uses **6 per-job GETs (W-GH budget 6) and 1 Ashby list GET**, 7 of the 10
  requests. Only one retry is left. If two postings both return a 5xx, the second counts as `unverified`.
- **A bug the dry run found, now fixed:** the replay served Poshmark `cf124dba` unchanged, yet the re-check
  called it "changed: title". Memory keeps the raw title `'Staff, Applied AI Scientist '` (with a trailing
  space) and `make_posting` strips it. Fixed test-first in commits `da8b26a1` (tests) and `a39506ca` (fix):
  whitespace-only differences no longer count as changes. After the fix, the SIMULATED replay refused
  only `recheck_gone`.
- **Not checked offline:** no saved record contains a live Greenhouse per-job body (JS4 saved only each
  per-job status). So nobody has confirmed that the per-job endpoint's `content` gives the same text as the
  Dec 12 list's. If it differs, every Greenhouse posting would show `changed: text`, a false alarm. If
  that happens, record it as found; don't explain it away.

## The batch under test (what actually happened before the trigger)

| When (UTC) | What | Record |
|---|---|---|
| 2026-12-18 04:18:44 | Proposal `41ef3f46…`: 22 entries; the 8-entry batch above, fingerprint `3dcd4235…` | `approved/proposals/2026-12-12-r7-live-41ef3f465d52.json` |
| 2026-12-18 04:38:56 | Nishant U refused 6 of those 8 on the review page: "Requires more than 3 years of experience (my rubric: more than 3 years is not fit)". Not refused: #4 `greenhouse:faire:8618124002`, #5 `greenhouse:instacart:7793089` | `approved/outcomes.jsonl` (commit `35ef599d`) |
| 2026-12-18 04:39:28 | Proposal `9c1be03e…`: 16 entries (the 6 refusals and faire 8623235002 excluded). With `--budget 2` the batch is exactly #4 and #5, fingerprint `81f0f23c…` | `approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json` |
| 2026-12-18 04:42:28 | Nishant U approved that batch on the review page (port 5050) as `d-2026-12-17-01`, budget 2, typed prefix `81f0f23cb6d2`. The record's `opened_keys` and `views` are empty: the page logged no "Full posting text" opens | `approved/decisions/d-2026-12-17-01.json` |
| 2026-12-18 04:43:15 | Step-3 snapshot in `runs/scratch-cf-fallback/` (git-ignored); decision, proposal, outcomes and memory byte-identical to the real ones; no `approved/d-2026-12-17-01.md` | sha256 below |

Snapshot sha256 (same in the real root at snapshot time):
`ee2e06c8…652d0f` decision, `1c37e4bf…f0479e` proposal `9c1be03e`, `c6ad80b3…f5138d` outcomes.jsonl,
`6ce9b673…a23f2b` memory.json.

**What this changes for the re-check:** both approved postings are Greenhouse, so the live re-check sends
**2 per-job GETs and no Ashby list GET** (of W-GH's 6 checks and 1 retry). The dry-run figures above
(8 entries, 7 requests) were for the 8-entry batch. With 2 postings instead of 8 there are fewer chances
that one has closed; if neither has, step 6 is the labelled SIMULATED fallback. The per-job text caveat
above still applies to both.

## Steps

Run from `fall-2026/nishant-u/final-project` in Git Bash. Check that there is no `PAUSE` file and that
`git status` shows nothing staged.

**1. A fresh proposal from the Dec 12 data** (done: `41ef3f46`, then `9c1be03e` after the refusals; writes `approved/proposals/…json`; a proposal authorizes
nothing; it expires 48 hours after you create it):

```bash
python -m agent5 propose --run-id 2026-12-12-r7-live
```

**2. Review on the local page** (done: refusal of 6, then approval `d-2026-12-17-01`; 127.0.0.1 only; it
prints its local URL and stops after one decision per session). Port 8765 is blocked on Nishant U's Windows
machine, so 5050 was used:

```bash
python -m agent5 review-page --proposal approved/proposals/2026-12-12-r7-live-41ef3f465d52.json --port 5050
python -m agent5 review-page --proposal approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json --budget 2 --port 5050
```

Or in the terminal instead: `python -m agent5 review --proposal <file>`, then
`python -m agent5 approve --proposal <file> --decision-id d-2026-12-<DD>-01 --approver "Nishant U" --typed-prefix <12 chars>`.
Approving, refusing or deferring is your decision.

**3. Snapshot for the fallback, before any apply** (done 2026-12-18 04:43:15 UTC; the folder is git-ignored; an apply consumes the
decision, so the fallback needs an unconsumed copy):

```bash
mkdir -p runs/scratch-cf-fallback/runs
cp -r memory approved data config PLAN.md runs/scratch-cf-fallback/
cp -r runs/2026-12-12-r7-live runs/scratch-cf-fallback/runs/
```

**4. The trigger: apply with the live re-check** (sends 2 GET requests, at most 3 with the one retry; when
to run it is your choice, before proposal `9c1be03e` expires at 2026-12-20 04:39 UTC):

```bash
python -m agent5 apply --decision d-2026-12-17-01 --live
```

| What apply prints | What it means |
|---|---|
| `refused by the live re-check`, `recheck_gone`, a key with `http_status` 404/410 | An approved posting closed. The failure happened and the check caught it |
| `recheck_changed` | A posting's title, location or text differs from the approved entry (see the text caveat above) |
| `recheck_unverified` | Something could not be confirmed (3xx, 403, 429, a 5xx after the one retry, or the budget) |
| `approved/d-…md` written | Nothing closed or changed. The failure did not occur live; go to step 6 if you want the SIMULATED fallback |

Every outcome is appended to `approved/outcomes.jsonl` with the re-check's per-posting results. Save the
terminal output under `runs/2026-12-18-controlled-failure/` (the UTC date of the run; use the actual date).

**5. Reviewed recovery** (only after a refusal). The refusal says "Require a fresh review and approval". One
path, using existing commands: a new live run (up to 10 GETs; updates the real memory and notes), a new
proposal, a review, a decision, and `apply --live`:

```bash
python -m agent5 run --live --run-id 2026-12-<DD>-r8-live --label "controlled-failure recovery"
python -m agent5 propose --run-id 2026-12-<DD>-r8-live
python -m agent5 review-page --proposal approved/proposals/2026-12-<DD>-r8-live-<fp12>.json --port 5050
python -m agent5 apply --decision d-2026-12-<DD>-02 --live
```

**Not applicable:** this path follows a real refusal, and the real trigger was approved. The recovery was run
SIMULATED instead (Results, step 7). *(Revised 2026-12-18 (final audit F1, Nishant U's verdict: genuine, revise). Before: "TO BE WRITTEN BY NISHANT: whether you take this
path, what you reviewed, and your decision on the new batch.")*

**6. SIMULATED fallback, only if step 4 found nothing closed.** Run it in the step-3 snapshot, never in the
real root. Label everything it produces SIMULATED. Which batch key plays the closed posting is your choice;
the tool has no default.

```bash
python -m agent5.replay_fallback --root runs/scratch-cf-fallback \
  --proposal runs/scratch-cf-fallback/approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json --budget 2 \
  --gone <KEY CHOSEN BY NISHANT: greenhouse:faire:8618124002 or greenhouse:instacart:7793089> \
  --out runs/scratch-cf-fallback/replay-SIMULATED
python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-17-01 \
  --recheck-replay runs/scratch-cf-fallback/replay-SIMULATED/manifest.json
```

Then copy `replay-SIMULATED/`, the last line of `runs/scratch-cf-fallback/approved/outcomes.jsonl` and the
terminal output into `runs/2026-12-18-controlled-failure-SIMULATED/` (use the actual date). A refusal there shows that the
check works on a replayed 404. It is not evidence that any posting closed.

## Results (written after the trigger)

### The real trigger (live, 2026-12-18 04:46:21Z)

Nishant U ran `python -m agent5 apply --decision d-2026-12-17-01 --live` in Git Bash. **Outcome: `approved`.**
Both postings were live, and `approved/d-2026-12-17-01.md` was written. **The prediction ("at least one will
have closed") was wrong.** The live re-check worked on real data: 2 per-job GETs (W-GH `check` 2, no retry,
no Ashby request, 0.344 s), both HTTP 200, both `result: same`, `changed: []`, no `note`. So the title,
location and text were compared, and the live per-job text matched the saved Dec 12 text. *(Revised 2026-12-18 (final audit A6, Nishant U's verdict: genuine, revise): that
inference rests on `agent5/recheck.py` `_compare`, which returns `note` only when no saved body exists and
otherwise counts any text difference, an empty or a missing `content` as `changed`; pinned by
`tests/test_final_recheck_text_compared.py`, commit `b170a03c`.)* No false
"changed" alarm. Records (commit `bc15696e`): `runs/2026-12-18-controlled-failure/apply-live.txt`,
`approved/d-2026-12-17-01.md`, the last line of `approved/outcomes.jsonl`.

**The real trigger did not produce the failure.** Anything below that shows a refusal is SIMULATED.

### The record, in Chapter 15's eight steps

| Step | Real trigger (live) | SIMULATED fallback (snapshot only) |
|---|---|---|
| **1. Prediction** | Written by Nishant U and committed alone before anything ran (`ce9e32eb`, note `f867afb3`): at least one approved job will have closed; the live re-check will catch it; the agent will refuse to write the shortlist; recovery is a fresh check, then a new review and approval. | Same prediction; the fallback was run because the real trigger did not fail. |
| **2. Input** | Decision `d-2026-12-17-01` (Nishant U, budget 2): `greenhouse:faire:8618124002`, `greenhouse:instacart:7793089`, fingerprint `81f0f23c…`, from proposal `9c1be03e` built on the 2026-12-12 r7 run. No new run in between, so the gate's fingerprint, built from memory, still matched. | The same decision in the snapshot (unused there). Replay manifest from `agent5.replay_fallback`: faire 8618124002 served from the saved Dec 12 list as a per-job 200; **instacart 7793089 answered 404, Nishant U's choice of the posting that plays "closed"**. |
| **3. Action** | `python -m agent5 apply --decision d-2026-12-17-01 --live`, run by Nishant U in Git Bash at 04:46:21Z. | `python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-17-01 --recheck-replay runs/scratch-cf-fallback/replay-SIMULATED/manifest.json`, run by Claude Code at 04:49:30Z. |
| **4. Reported outcome** (what the agent said) | `"outcome": "approved"`, file `approved/d-2026-12-17-01.md`. | `"outcome": "refused by the live re-check"`, `"message": "The approved batch is no longer valid. Require a fresh review and approval."`, `reasons: ["recheck_gone"]`, entry instacart 7793089 `gone`, HTTP 404. Exit 1. |
| **5. Observed outcome** (what the records show) | `outcomes.jsonl`: 2 GETs (W-GH `check` 2, no retry, no Ashby), both HTTP 200, both `same`, `changed: []`, no `note`, so title, location and text were compared and matched. The shortlist file exists with both postings. Matches the report. | The snapshot's `outcomes.jsonl` line: faire 8618124002 `same` (200), instacart 7793089 `gone` (404), `result: refused`. No `approved/d-2026-12-17-01.md` in the snapshot. Matches the report. The real `approved/outcomes.jsonl` has no such line. |
| **6. Gap** | **Prediction vs actual: wrong.** No approved posting had closed. **Report vs records: none.** The agent reported what the records show. The feared false alarm (live per-job text differing from the saved list text) did not occur for these 2 postings. | Report vs records: none. The re-check refused, as CONTRACT-FINAL item 1 requires, but on a 404 that Claude Code constructed, not on a real closure. |
| **7. Containment / recovery** | Nothing to contain: nothing closed, the shortlist is correct as of 04:46:21Z. | Containment: the refusal wrote no shortlist. Recovery, per prediction item 4, SIMULATED in the snapshot: a fresh check (run `2026-12-18-r8-SIMULATED`: a replay of the saved Dec 12 bodies with instacart 7793089 removed from the list and answered 404; 4 replayed requests, no request sent) marked 7793089 `gone` in the snapshot's memory. A new proposal from it (`44ede6c2`, 15 entries) no longer contains 7793089. **The review and approval of a new batch is Nishant U's decision and has not been made** (command below). **Update 2026-12-18: Nishant U's recovery decision.** On the review page (snapshot root, `--budget 1`) Nishant U approved the batch `greenhouse:faire:8618124002` as `d-2026-12-18-01-SIMULATED` (fingerprint `f6dbd340…`, 04:57:43Z; the record's `opened_keys` and `views` are empty). Apply in the snapshot with a SIMULATED re-check replay in which nothing is gone (`replay_fallback --nothing-gone`): **approved**, 1 replayed check, `same`, exit 0, 04:59:51Z; shortlist `d-2026-12-18-01-SIMULATED.md` written **in the snapshot only**. The SIMULATED recovery is complete. Records: `runs/2026-12-18-controlled-failure-SIMULATED/recovery/`. |
| **8. Remaining uncertainty** | Only 2 postings were re-checked live, so "per-job text equals list text" is shown for 2 postings, not in general. One week of age did not close either of them; nothing about how often postings close follows from 2. | The refusal shows the code path on a replayed 404. It does not show a real closure. Real Greenhouse per-job 404s were recorded in the r7 run (`runs/2026-12-12-r7-live/W-GH/checks.json`, e.g. faire 8568728002) for postings that had left the list, so the endpoint does return 404; whether a 404 means "closed" or only "moved" is still open (JS5 Gap Account). This batch never returned one. *(Revised 2026-12-18 (final audit A7, Nishant U's verdict: genuine, revise). Before: "Real Greenhouse per-job 404s for closed postings were recorded … so the endpoint does return 404 for closed postings")* A replay run stamps `last_seen` with the replay time, not Dec 12. *(Corrected 2026-12-18: this cell said `replay_fallback` could not build a replay with nothing gone and that the recovery was unfinished. `--nothing-gone` was added test-first, `6a898771`, `3d267dd0`, and the SIMULATED recovery was completed.)* The recovery's re-check was also replayed, so it shows the apply path after a fresh approval, not that faire 8618124002 is still open now; the last real evidence for it is the live 200 at 04:46:21Z. |

Records: real, `runs/2026-12-18-controlled-failure/` and `approved/` (commit `bc15696e`); SIMULATED,
`runs/2026-12-18-controlled-failure-SIMULATED/` with its [LABEL.md](runs/2026-12-18-controlled-failure-SIMULATED/LABEL.md)
(commit `0ad02e11`).

### The recovery decision: review the SIMULATED recovery batch (Nishant U; done 2026-12-18 with `--budget 1`)

```bash
python -m agent5 --root runs/scratch-cf-fallback review-page \
  --proposal runs/scratch-cf-fallback/approved/proposals/2026-12-18-r8-SIMULATED-44ede6c26069.json --port 5050
```

It writes only into the snapshot. The default budget is 8. Pass `--budget N` for a smaller batch; how big a
batch to review is your choice. With the default budget the batch is faire 8618124002, instacart 8240305,
faire 8747498002, instacart 8372846, faire 8801507002, instacart 8444149, faire 8801834002 and
faire 8804205002 (prefix `2b53bd02bfe8`). It includes E7 (faire 8747498002) and E9 (instacart 8372846),
recorded on 2026-12-12 as known false accepts. Use a decision id that says SIMULATED, for example
`d-2026-12-18-01-SIMULATED`. Approve, refuse or defer is your decision.

Decided: approved `greenhouse:faire:8618124002` (budget 1) as `d-2026-12-18-01-SIMULATED`; see step 7.

Why a 1-job recovery batch: "Smallest batch, quickest honest review." (Nishant U, 2026-12-18)

Reflection on the wrong prediction: "I guessed without data; I should have checked how often jobs close." (Nishant U, 2026-12-18)
