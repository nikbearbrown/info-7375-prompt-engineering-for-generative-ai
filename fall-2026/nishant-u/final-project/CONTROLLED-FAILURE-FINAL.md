# CONTROLLED FAILURE (final project): an approved posting closes before apply

**Status (2026-12-18 UTC): steps 1–3 done, the trigger (step 4) NOT run.** Steps prepared by Claude Code on
2026-12-18. Nishant U reviewed on the page and approved a 2-posting batch as `d-2026-12-17-01`; Claude Code
took the step-3 snapshot. No live request has been sent. Step 4 is for Nishant U to run. The JS5 controlled failure is a separate,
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

**TO BE WRITTEN BY NISHANT**: whether you take this path, what you reviewed, and your decision on the new
batch.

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
location and text were compared, and the live per-job text matched the saved Dec 12 text. No false
"changed" alarm. Records (commit `bc15696e`): `runs/2026-12-18-controlled-failure/apply-live.txt`,
`approved/d-2026-12-17-01.md`, the last line of `approved/outcomes.jsonl`.

**The real trigger did not produce the failure.** Anything below that shows a refusal is SIMULATED.
