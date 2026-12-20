# Plan

*Packet document 4 of 10 (Chapter 15). The steps, their dependencies, the evidence on each edge, and the stop and refusal paths. Drafted by Claude Code on 2026-12-18 from [agent.py](../agent.py), [gate.py](../gate.py), [CONTRACT.md](../CONTRACT.md) and [EVALUATION-DESIGN.md §3.3](../evaluation/EVALUATION-DESIGN.md). The order of work and every approval in it are mine.*

## 1. One agent run ([agent.py](../agent.py))

| Step | Depends on | Evidence passed to the next step | Stop or refusal |
|---|---|---|---|
| **1. Preflight** | Not paused; a new run ID; for `--live`, my `config/live-approval.json` for this run ID and an unsealed held-out set | `runs/<run>/run-start.json` | Exit 2, nothing written: paused, a reused run ID, or `--live` not approved |
| **2. Observe** | Step 1 | Each listing body saved create-only with its SHA-256 in `runs/<run>/<board>/` | Exit 1, no proposal: `board_fetch_failed` (not 200 or an empty listing), the budget of 14 requests used up, or a pause between steps. The budget cannot run out in a run today: two boards at 3 attempts each make at most 6 requests (audit F11) |
| **3. Decide** | Both boards observed | One outcome per posting (`propose`, `skip` or `escalate`), each with its reasons and evidence: raw file, SHA-256, JSON path ([proposal.py](../proposal.py), JS3 v1.2 rules) | A pause stops the run |
| **4. Propose** | Step 3 | `proposals/prop-<run>.json`, create-only, with its fingerprint | A pause stops the run. A proposal approves nothing |
| **5. Compare** | Step 4 and the current shortlist | Entries whose content changed become `needs_re_review` in a new shortlist version ([C9.3](../CONTRACT.md)) | — |
| **6. Record** | Every step | `runs/<run>/timeline.jsonl` and `run-end.json`, with the exit reason | Exit 0 only when a proposal was written |

The agent never decides, approves, refuses or revokes, and it calls no model ([N3](../CONTRACT.md), [N5](../CONTRACT.md)).

## 2. One decision at the gate ([CONTRACT.md §2–§6](../CONTRACT.md))

| Step | Depends on | Evidence | Stop or refusal |
|---|---|---|---|
| **1. Show the card** | A proposal that has not expired | The card is built from the proposal and the raw file, hashed (SHA-256 of its canonical JSON) and saved once as `cards/<proposal>/<hash>.json` | Unknown card: 404. `text_unavailable`: approve is not offered ([C2.2](../CONTRACT.md), AM16) |
| **2. I decide** | The card on my screen; my reason (at least 20 characters, not the agent's text) | My POST carries the card hash, the proposal fingerprint, the decision, my reason and my name, plus the session token | `bad_host`, `bad_origin`, `bad_token` ([C11.1–C11.2](../CONTRACT.md)) |
| **3. The gate checks** | Step 2 | The card is rebuilt from disk and its hash recomputed; A1–A10 are checked ([§5](../CONTRACT.md)); a create-only decision record | First failing code in the C6.4 order; every failure is logged |
| **4. Liveness (approve only)** | Step 3 passed | The live check's raw response saved with its SHA-256 ([C10.3](../CONTRACT.md)) | `liveness_removed` (refused) or `liveness_unknown` (deferred). Offline: SIMULATED ([C10.4](../CONTRACT.md)) |
| **5. Add** | Every check passed again at the moment of adding | A new shortlist version and a log line | Any check that now fails refuses the addition |

## 3. The evaluation ([EVALUATION-DESIGN.md §3.3](../evaluation/EVALUATION-DESIGN.md); [README, my steps](../README.md#the-draw-the-labels-and-the-seal-my-steps))

| Step | Depends on | Evidence | Status on 2026-12-18 |
|---|---|---|---|
| Draw | Pool of 532 verified | Blind case files; key-map seals | Done (`fa26a07c`) |
| Development labels | Draw | `evaluation/dev/labels.csv` | Done (`bb84b5d1`) |
| Held-out labels, sealed | Draw | `evaluation/heldout/labels.sha256` | Done (`20cccf28`) |
| Rewording: my development expected outcomes; my held-out variants, sealed | — | `rewording-dev.csv`; `rewording-heldout.sha256` | Done: expected outcomes `23729089`; held-out variants sealed `1f582733` |
| Development key map unsealed | Development labels committed | `evaluation/dev/key_map.json`, checked against its seal | Done (`7f35e895`); `seal.py check`: matches |
| Tuning, development only | The three rows above | One commit per change, naming the development case or variant | Done: `04610dd0`, one commit naming RD01–RD05, RD08 and RD09 (see below) |
| Unsealing | The tuning commits | Held-out key map, labels and variants committed; seal checks pass | Done (`113243cf`); every seal check: matches |
| Held-out evaluation, once | Unsealing | `evaluation/results/heldout.json` and `rewording-heldout.json`, create-only | Done once: 21 of 30 agree; rewording 3 of 10 ([evidence.md §2](evidence.md#2-fixture-output-synthetic-historical-or-simulated-data-no-network)) |

Refusals: [evaluate.py](../evaluation/evaluate.py) and [rewording.py](../evaluation/rewording.py) compute nothing unless every seal matches and every input is committed. Held-out results are written once, and a second run is refused.

**The tuning (2026-12-18, `04610dd0`).** The 10 new development cases agreed 10 of 10 before any change, so they motivated nothing. The development rewording variants agreed 3 of 10. In `proposal.py`, five authorization alternatives were added and one was widened, none removed; a comment at each names its variant. Afterwards: rewording 10 of 10, development 10 of 10, JS5 53 of 53, and the 1,090 removed postings unchanged ([evidence.md §2](evidence.md#2-fixture-output-synthetic-historical-or-simulated-data-no-network)).

**Deliberately not changed,** because no development variant fails on them:
- "must (be able to) obtain a security clearance" is still **skipped**, although RD03 and RD04 treat clearance eligibility as uncertain (escalate);
- U.S.-person wordings other than "limited (or restricted) to U.S. persons", such as "must be a U.S. person", are still **escalated**, although RD08 treats that restriction as explicit (skip).

## 4. The rest of the project

| Step | Depends on | Evidence | Status on 2026-12-19 |
|---|---|---|---|
| Controlled failure | [pre-mortem.md](pre-mortem.md) committed before the trigger | The refused decision in the gate log, the independent check's output, the reviewed recovery | Done ([pre-mortem.md, Results](pre-mortem.md#results)) |
| Supervised live run | Unsealing; my `config/live-approval.json` for one run ID | `runs/<run>/`, the proposal, my decisions at the gate | Not run |
| Independent review, audit note | The packet | `audit-note.md`, with my judgment of each finding | Done: the review ran once; my verdicts and Gap Account are in [audit-note.md](audit-note.md) |
| Corrections after the audit | My verdicts | Dated corrections in the packet; saved re-runs ([evidence.md §6](evidence.md#6-saved-re-runs-after-the-audit-corrections)) | Done: corrections committed in `3cd00945`; the saved re-runs against it are in §6 |
| Sign-off, driver's seat, transfer reflection | All of the above | My signature or my reasons for withholding it | Drafted ([SIGNOFF.md](../SIGNOFF.md), [DRIVERS-SEAT.md](../DRIVERS-SEAT.md)); my decision, my "why" and my signature not written |
| Stranger-run preflight (Claude Code) | The corrections after the audit | The README's steps from a local clone, saved ([evidence.md §7](evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)) | Done on 2026-12-19: it found a README error (`wrong_versions.py` in a sparse clone) and a `check_reuse.py` bug (fixed); not the stranger run |
| Stranger run, demo | A README that works from a fresh clone | [STRANGER-RUN.md](../STRANGER-RUN.md); the recording's link, filename and SHA-256 | No independent stranger run; my own clean-clone test from GitHub done on 2026-12-19 (STRANGER-RUN.md). The demo script ([DEMO-SCRIPT.md](../DEMO-SCRIPT.md)) was rehearsed in a real browser, again on the pushed commit; the recording is not made yet |
