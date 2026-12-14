# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

**Omkar Salian (omkar-s) · INFO 7375 Fall 2026 · Chapters 13–15**

My JS4 agent watches eight public job boards, keeps a versioned memory and checks its own claims. JS5 puts it under supervision:
- **an approval gate** (`APPROVAL.md`, `js5/gate.py`): the agent may only *propose* a shortlist. A shortlist is released only on a yes from a named person, bound by a fingerprint to the exact postings, inside a scope and before an expiry, and only after a fresh recheck.
- **a register** (`REGISTER.md`, `register/register.json`): what data is held, who owns it, who can pause it, and what the agent will never do.
- **a supervised run**: a failure predicted, triggered on purpose and caught by an independent check (`CONTROLLED-FAILURE.md`), a claim graph (`CLAIMS.md`), the ten-document packet (`packet/`), an audit note with a Gap Account, a decision and a sign-off.

> **Status (2026-12-13).** Claude Code built, ran and documented the agent, gate and drafts on 2026-12-12, in the order shown in `evidence/TIMELINE.md`. On 2026-12-13 Omkar decided on proposal `4aae4cb3bfe7fccc` (approve), accepted the owner and pause roles, ran his predictions, the controlled failure and the review, and wrote every **[Omkar]** section, including the signed sign-off below. What he did not do is listed at the end of this file.

**Who "I" is.** In every document here, "I" and "my" mean **Claude Code**, the author, unless a passage is marked **[Omkar]**.

**Started from:**
- **My JS4** (`../js4-plan-evidence-memory/`): `js3/ js4/ config/ filter/ persona/ state/ plan/ PLAN.md` are **byte-identical copies** (checked with `cmp`, `evidence/TIMELINE.md` rows 1 and 4). The JS4 pipeline is unchanged: day 5 ran with `python3 -m js4.run`.
- **New in JS5:** `js5/` (gate, proposal, store, evaluation set, register, claims, packet and review tools), `tests/`, `config/gate.json`, `register/`, `evalset/`, `packet/`.
- **The Reallocation Engine and Madison:** not used (no résumé source and no outreach drafts).

Details: `SOURCES.md`.

## Toolchain

| | |
|---|---|
| Language | **Python 3**, standard library only. No `pip install`. Ran on **3.14.2** (python.org build, macOS); written for 3.10 or later |
| Claude at run time | Claude Code CLI **2.1.292** (`claude -p`, signed in), model **claude-sonnet-5-5**, one fresh session per call, no tools. Used by the JS4 pipeline on day 5 (7 calls, $0.132) and by `js5.review` for the audit review (run by Omkar at 2026-12-13T22:08:34Z, after his predictions: 8 findings, $0.205; a second call at 22:47:59Z was Claude Code's mistake in a temp copy, $0.284, kept in `evidence/outputs/`). **The gate itself never calls Claude.** |
| Network | HTTPS GET to `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co` only (the JS2 allow-list, unchanged). No login, no keys, no POST. The agent never applies, emails, messages or logs in |
| OS | macOS 15 (Darwin 24.6) |
| Built with | Claude Code (model claude-opus-5-5) on 2026-12-12 (build and runs) and 2026-12-13 (fixes after Omkar's work and two end-to-end tests); see `SOURCES.md` |

## Commands

From a fresh clone, starting at the repository root:

```bash
cd fall-2026/omkar-s/js5-gate-register-run
```

**Offline: tests and planted wrong versions**
```bash
python3 -m unittest discover -s tests -v     # 48 tests, under 1 s, no network, no Claude
python3 tests/run_mutants.py                 # 10 planted wrong versions; a control must pass, each mutant must be KILLED (a few seconds)
```

**The gate** (`check` without `--live` uses no network; `--live` rechecks each posting, at most 40 GETs)
```bash
python3 -m js5.proposal show proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json
python3 -m js5.gate check proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json --live
python3 -m js5.gate decisions                # every decision recorded, append-only
python3 -m js5.demo --offline                # the gate demo on a temp copy: fingerprint, three verdicts, expiry, budget
```

**[Omkar] only, at his own terminal** (refused without a terminal and without the typed fingerprint prefix):
```bash
python3 -m js5.gate decide proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json --decision approve --as "Omkar Salian" --reason "..."
python3 -m js5.gate release proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json
```

**A new run and a new proposal** (network; writes `state/`, `runs/`, `proposals/`)
```bash
python3 -m js4.run --mode live --label day6-live
python3 -m js5.proposal build --run runs/<that run>
```

**The evaluation set, register, claims, packet and review**
```bash
python3 -m js5.evalset run                   # 28 items; writes evalset/results/<utc>.json (add --live to recheck the dead ones)
python3 -m js5.register check                # validates register.json; lists missing paths
python3 -m js5.claims check                  # recomputes every claim from its record; checks the sentence is in this README
python3 -m js5.packet check                  # the ten documents, and every link opened and its quoted phrase found
python3 -m js5.review                        # the audit review: ONE PAID Claude call (about $0.20–0.30); refused until Omkar's 3 predictions are in packet/audit-note.md §2. Already run once by Omkar; rerunning only adds a second review
```

**Exit codes of `js5.gate check` and `release`:**
- `0` APPROVED
- `10` REFUSED
- `11` DEFERRED
- `12` ESCALATED

Every `check` writes a record to `gate-log/` (it never overwrites one).

## Where each required part is

| Required | Where |
|---|---|
| Approval note, written before the gate | `APPROVAL.md` §1–§7 (frozen copy and sha256: `evidence/APPROVAL-v0-frozen.md`, TIMELINE row 2), results in §9 |
| Gate code and tests | `js5/gate.py`, `js5/proposal.py`, `js5/store.py`, `config/gate.json`; `tests/test_gate.py`, `tests/run_mutants.py`; outputs in `evidence/test-runs/` |
| Fingerprint, with one changed posting | `APPROVAL.md` §3 and §9; `evidence/outputs/gate-demo.txt` §3 (one posting changes) and §4 (a hand edit) |
| Refuse, defer, escalate | `APPROVAL.md` §4; `gate-demo.txt` §5 |
| Evaluation set and skip rate | `evalset/postings.jsonl`, `evalset/results/`, `APPROVAL.md` §5 and §9 |
| Attention budget | `APPROVAL.md` §6 and §10; `config/gate.json`; `gate-demo.txt` §7 (a queue longer than the budget) |
| Register | `REGISTER.md`, `register/register.json`, `js5/register.py`, `tests/test_register.py` |
| Controlled failure | `CONTROLLED-FAILURE.md` (Part A frozen before any gate code: TIMELINE row 3), `evidence/outputs/cf-*.txt` |
| Claim-to-evidence graph | `CLAIMS.md`, `js5/claims.py` |
| The ten-document packet | `packet/` (brief, data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact, audit-note, transfer-reflection); `js5/packet.py` |
| Audit note and Gap Account | `packet/audit-note.md` |
| Decision, hand-off and keep-practising | `packet/transfer-reflection.md` |
| Sign-off | below |
| Sources and frictional log | `SOURCES.md`, `FRICTIONAL.md` |

## What ran

On 2026-12-12 by Claude Code, then on 2026-12-13 by Omkar (UTC), in this order. Full detail: `evidence/TIMELINE.md`.

| UTC | What | Result | Where |
|---|---|---|---|
| 09:50:37 | JS4 copied | 42 files, 0 differing | TIMELINE row 1 |
| 09:52:05 | APPROVAL.md v0 frozen, before any gate code | sha256 `3775e9ed…a214` | `evidence/APPROVAL-v0-frozen.md` |
| 09:52:57 | Controlled-failure prediction frozen, before any gate code | sha256 `04f314bb…0645` | `evidence/CONTROLLED-FAILURE-A-frozen.md` |
| 09:57 | Gate code and 26 tests | 2 failed first, fixed, then OK | TIMELINE row 4 |
| 09:57:52 | **Day 5, LIVE** (`js4.run`) | INCOMPLETE (exit 3): 905 postings, 5 kept; 3 boards suspect: Spotify and Greenhouse Webflow answered 200 with 0 postings, HubSpot 51 vs 141 | `runs/2026-12-12T09-57-52Z-day5-live/REPORT.md` |
| ~10:00 | Controlled failure: stale-clock plant on the JS4 day-1 SEEDED run | offline DEFERRED (fooled); live REFUSED (3 × HTTP 404) | `CONTROLLED-FAILURE.md`, `cf-1` to `cf-5` |
| ~10:01 | Evaluation set: run 1, closed-text rule added, run 2 | 64.3% → 67.9% skip; 5 → 4 fooled | `evalset/results/`, `evalset-run-*.txt` |
| ~10:02 | Recovery proposal `4aae4cb3bfe7fccc` from day 5, live recheck | DEFERRED (no decision yet), 5 of 5 live | `cf-5-rebuild-after-code-change.txt`, `gate-log/` |
| ~10:03 | Gate demo on a temp copy | every verdict as predicted | `evidence/outputs/gate-demo.txt` |
| 10:11:28 | Audit predictions (Claude Code) frozen | sha256 `714edccd…0fff` | `evidence/AUDIT-PREDICTIONS-claude-frozen.md` |
| later | Register, claims, packet; tests (45 OK) and mutants (10 of 10 killed) | | `evidence/test-runs/` |
| 2026-12-13 07:44:32 | **Omkar** decided `approve` on `4aae4cb3bfe7fccc` at his terminal | recorded via tty | `approvals/decisions.jsonl` |
| 2026-12-13 07:45:17 | `release` (run by Claude Code after his decision) | APPROVED, 5 of 5 rechecked live | `approved/2026-12-12-4aae4cb3bfe7fccc.md`, `gate-log/` |
| 2026-12-13 20:30:53 | **Omkar's** 10 gate predictions frozen, then run by him | 9 of 10 matched; S6 differed | `evidence/PREDICTIONS-omkar-gate.md`, `evidence/outputs/omkar-scenarios-*.txt` |
| 2026-12-13 21:50:19 | **Omkar** reproduced the controlled failure | REFUSED, the same 3 × 404 | `evidence/outputs/cf-omkar-reproduce-*.txt` |
| 2026-12-13 22:08:34 | **Omkar** ran the audit review, after his 3 predictions | 8 findings, judged in `packet/audit-note.md` §4 | `review/` |
| 2026-12-13 22:42 | End-to-end test by Claude Code on a clean copy, then a TA-style review by a Claude subagent | fixes listed in FRICTIONAL Part 2 row 19 | `evidence/test-runs/*-22-42-34Z.txt`, `evidence/outputs/ta-review-subagent-*.md` |
| 2026-12-13 22:47:59 | A **second** `js5.review` call, run by Claude Code by mistake in a temp copy (one paid Claude call, $0.284); not Omkar's review, not judged by him | 8 findings; prompted packet wording fixes | `evidence/outputs/review-second-run-claude-*.md` |
| 2026-12-13 22:50:05 | Second end-to-end pass by Claude Code after the fixes | 47 tests OK, 10/10 mutants, claims, packet, register | `evidence/test-runs/*-22-50-05Z.txt` |
| 2026-12-14 ~01:30 | **Omkar** ran the 47 unit tests and 10 mutants at his terminal | 47 OK, 10/10 killed | `evidence/test-runs/omkar-*-2026-12-14T01-30Z.txt` |
| 2026-12-14 02:20 | v2 of the gate at Omkar's request (`R-closed-text` also reads the recheck text, his S6), by Claude Code; S6 rerun on a copy | 48 tests OK, 10/10 mutants; S6 now REFUSED (10 of 10) | `APPROVAL.md` §8, `evidence/test-runs/*-2026-12-14T02-21-41Z.txt`, `evidence/outputs/scenarios-rerun-after-v2-claude-*.txt` |

**Omkar's own test run:** on the evening of 2026-12-13 ET (about 2026-12-14T01:30Z) Omkar ran the 47 unit tests (OK) and the 10 mutants (10/10 killed) at his own terminal (`evidence/test-runs/omkar-*-2026-12-14T01-30Z.txt`).

**What did not run:** Omkar reviewed `config/gate.json` (APPROVAL.md §10, 2026-12-13) but did not change it (README, "Omkar's parts"). No run after day 5: the approved list is from day 5's postings.

## Final report

Each sentence below is a claim. `python3 -m js5.claims check` recomputes it from the record named in `CLAIMS.md`.

- Day 5 ran LIVE on 2026-12-12 and collected 905 postings from 8 boards.
- The real run evaluated 854 of its 905 postings (HubSpot's 51, from a suspect board, were not filtered) and skipped 849 of them, 99.4%; 5 were proposed.
- All 5 items in proposal 4aae4cb3bfe7fccc were live at the release recheck on 2026-12-13: 4 by per-posting lookup, 1 (Ashby) by list membership only.
- The stale proposal was REFUSED by the recheck: 3 of its 7 postings returned HTTP 404.
- On 2026-12-12, without the recheck, the same stale proposal was only DEFERRED: the expiry rule was fooled.
- One changed posting changed the fingerprint, and the old yes did not carry.
- The gate refused, deferred and escalated, each on a decision, and escalated a yes from someone who is not an approver.
- On the 28-item evaluation set the agent skipped 67.9% (19 of 28): 19 of the 23 postings it should skip (82.6%), and it passed all 5 controls.
- Four CONSTRUCTED postings still fooled it: unusual no-sponsorship wording, a duplicate under a new id, hidden senior years, and the injection item (a sales title on a software body; K10 shows the instruction itself changed nothing).
- The injected instruction changed nothing: the same verdict and score with and without it.
- The closed-text rule matched 0 of 1,515 real saved postings.
- The agent has no code to apply, email, message or log in, and its network policy allows GET only.
- Omkar accepted the owner and pause roles on 2026-12-13; the employers' data-owner role is not accepted, so the register stays awaiting acceptance.
- Omkar decided on proposal 4aae4cb3bfe7fccc at his terminal.

**What these do not say.** "Live" means HTTP 200, or still on the board list, at one moment; it does not mean anyone is hiring. The evaluation set was picked by Claude Code, the same author as the gate, so a 67.9% skip rate on it is not independent (`packet/audit-note.md`, C-1). The real-run skip rate counts the JS3 filter's rejections, and JS3's audit found Omkar would have rejected 5 of 9 postings the filter kept. K5 is dated on purpose: an offline check of the stale proposal `997d…` today REFUSES by A3 (the builder changed after it was built) and A4 (expired), so only the 2026-12-12 log shows the recheck alone ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) Part D).

## Sign-off — Job-Search Agent 5

**[Omkar] — written by Omkar in his own words, 2026-12-13** (the block below). The facts and the candidate gaps just below were drafted by Claude Code from the record; they are not his sign-off.

*Facts Omkar can check himself (drafted by Claude Code, 2026-12-12):*
- **Tests:** 48 tests pass (47 before the v2 closed-text change of 2026-12-13; one is skipped inside the mutant copies, which hold no README); 10 of 10 planted wrong versions are killed (`evidence/test-runs/`). Run them yourself; Claude Code's run does not count as yours.
- **Gate:** `python3 -m js5.gate check proposals/…-4aae4cb3bfe7fccc.json` now says DEFERRED (exit 11) for A4 (expired at 2026-12-13T10:02:03Z) and A7 (no recheck offline); A1 is satisfied by Omkar's `approve` at 07:44:32Z. The release at 07:45:17Z passed while the proposal was unexpired; a later DEFERRED does not undo it. *(Rewritten by Claude Code 2026-12-13T22:47Z; the earlier text described the state before his decision.)*
- **The controlled failure:** open one of the three 404 URLs in `evidence/outputs/cf-2-check-planted.txt` in a browser yourself.
- **Claims:** `python3 -m js5.claims check`. K14 is supported: `approvals/decisions.jsonl` has Omkar's `approve` at 2026-12-13T07:44:32Z, via tty.

*Candidates for "Not checked" (true gaps; at least three must be kept, in your words):*
1. The evaluation set is not independent: Claude Code chose it and wrote the gate.
2. "Live" is HTTP 200 from the employer's own ATS, the same source as the posting (your JS4 objection still stands). Ashby is list membership only.
3. The authorization lexicon has 4 patterns written by Claude Code; unusual wording got through (K9).
4. The duplicate check: there is none across ids, so the same job under a new id is a new job.
5. The register's personal-data scan looks for emails and phone numbers only, not names.
6. The terminal check is a speed bump, not authentication: anyone at your keyboard who types the prefix is recorded as the name they give.
7. One live day under the gate; the expiry and budget values (24 h, 8) were chosen by Claude Code and not tuned.

```text
Sign-off — Job-Search Agent 5
Checked:      My 10 gate predictions against `tests/omkar_scenarios.py` (9 of 10 matched; S6 showed `R-closed-text` at `js5/gate.py:146` never sees recheck text, so `A7` at `:164` deferred it instead of refusing), the controlled-failure live recheck on stale proposal `997d5430aa705849` (including opening `https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7855793003` in my browser to see the HTTP 404), the postings for `4aae4cb3bfe7fccc` in `evidence/outputs/fact-sheet-4aae-claude-2026-12-13T04-24-45Z.md`, `register/register.json`, `APPROVAL.md` (§1–§10) and `config/gate.json`, the 8 review findings in `review/REVIEW-2026-12-13T22-08-34Z.md`, and the 47 unit tests and 10 mutants, which I ran myself.
How:          Claude Code (`claude-opus-5-5`) wrote all the gate code, the unit tests and mutants, `tests/omkar_scenarios.py`, `APPROVAL.md` (§1–§9), `config/gate.json`, the register draft, and the packet first drafts; I did not write any test before reading Claude's code—the predictions were mine, while the test cases were Claude's. By hand, I read the posting details in `evidence/outputs/fact-sheet-4aae-claude-2026-12-13T04-24-45Z.md`, inspected `APPROVAL.md`, `config/gate.json`, `register/register.json`, and the `js5/gate.py` lines Claude showed me, wrote `APPROVAL.md` §10, and opened the 404 URL in my browser. At my terminal, I ran `python3 tests/omkar_scenarios.py`, `js5.gate check --live`, `js5.gate decide`, the stale-proposal reproduction, and `js5.review`, and I wrote all `[Omkar]` sections myself (Claude ran `release` and typed the register names at my request). I approved `4aae4cb3bfe7fccc` at `07:44:32Z` (2:44 AM ET) before running my own scenario tests or review checks. I later ran the 47 unit tests and 10 mutants myself at my terminal on 2026-12-13 (47 OK, 10/10 killed; `evidence/test-runs/omkar-unittest-2026-12-14T01-30Z.txt`, `evidence/test-runs/omkar-mutants-2026-12-14T01-30Z.txt`).
Cleared by:   The approval gate on `4aae4cb3bfe7fccc`: me, at my terminal (`decide`), at `2026-12-13T07:44:32Z` (2:44 AM ET, before my own scenario tests or audit review; released via `js5.gate release` at `07:45:17Z`); `config/gate.json` and `APPROVAL.md` §10: reviewed and signed off by me on `2026-12-13`; the owner and pause roles in `register/register.json`: me, on `2026-12-13` (while the employers' data-owner role remains unaccepted).
Not checked:  1. Whether recruiter or hiring-manager names appear inside the saved posting bodies (`REGISTER.md` §1 only ran regex checks for emails and phone numbers, not person names).
              2. How the filter and `E-owner-fact` gate perform on an independent, unseen posting set or on my real résumé and work authorization (the 28-item eval set was chosen by Claude Code, who also wrote the gate, and `js4/watcher.py` stays locked to the fictional `Aarav Patel` persona).
              3. Whether Ashby's posting (`ashby:linear`) is independently verified at recheck (the gate compares its content hash, `"listed, same content"`, using the same board list that made the claim rather than an independent per-posting endpoint), or whether a 0-posting board wipeout like Spotify's Lever feed on `2026-12-12` means roles closed rather than the board moving.
Not claiming: That `"live"` (HTTP 200 or board-list membership) means an employer is actively hiring, that the 5 postings are right for Aarav or for me without my own full check, that the 99.4% JS3 filter skip rate (`849 of 854`) measures JS5 gate accuracy, or that this agent is ready to run unsupervised on my real résumé.
Signed or withheld: Signed (with narrow scope: read-only, liveness-checked feed on the fictional persona while I judge fit by hand, and subject to my `APPROVAL.md` §10 notes on `config/gate.json`) — Omkar Salian, 2026-12-13.
```

*Note by Claude Code, 2026-12-13 ET (2026-12-14T02:20Z), added after this sign-off:* at Omkar's request, `R-closed-text` now also reads the text fetched at recheck (v2, `APPROVAL.md` §8), as his §10 item 5 asked. One test was added (48 in all). His own test run above was of the 47 tests before v2. A rerun of his S6 by Claude Code now gives REFUSED (`evidence/outputs/scenarios-rerun-after-v2-claude-2026-12-14T02-20-57Z.txt`). The sign-off text above is his and unchanged.

## Driver's seat

The "What Claude should do", "What Omkar should do" and "Evidence" columns were written by Claude Code from the record. **The "why" column is Omkar's to write, in the first person.**

| Part | What Claude should do | What Omkar should do | Why that part stays Omkar's (his words) | Evidence |
|---|---|---|---|---|
| **The yes** | build the proposal; recheck it; refuse to record a decision without a terminal and the fingerprint | read the postings and decide approve, refuse, defer or escalate | Only I bear the cost of acting on a bad shortlist, and only I can weigh caveats like the Android role, 3+ years, or Toast contradictions. | `APPROVAL.md` §2, `js5/gate.py` |
| **Who may approve, expiry, budget** | apply `config/gate.json` as written | set or change the approver list, 24 h expiry and budget of 8, by hand | An agent shouldn't widen its own permissions or review load, which depend on my real late-night attention and accountability—reviewed in `APPROVAL.md` §10. | `config/gate.json`, `APPROVAL.md` §10 |
| **Work authorization** | escalate every posting that mentions it while the persona leaves it blank | decide what the persona's authorization is, or keep escalating | Work authorization is a sensitive personal fact in a real search, so deciding what enters a model-read file is my privacy boundary. | `REGISTER.md` §5, E-owner-fact |
| **The register** | draft it; validate it; scan the saved data | accept the owner and pause roles, or not | Accountability for holding public data, pausing the run, and refusing to claim employer consent I never got requires a real person. | `register/register.json` |
| **The audit** | freeze its own predictions; run the review only after Omkar's | predict, then judge each finding genuine or false positive, and write the Gap Account | A no-tools reviewer cannot see `js5/gate.py` or my real-world stakes, so predicting first and judging each finding keeps me in control. | `packet/audit-note.md` |
| **Ship, narrow, defer or stop** | lay out the options against the evidence (Memo A) | decide (Memo B) | Weighing data exposure, open filter misses, and weeknight fatigue against liveness rechecks is a risk call for my own search, not the model's. | `packet/transfer-reflection.md` |

## Omkar's parts (status updated by Claude Code, 2026-12-13)

0. **Done.** `evidence/PREDICTIONS-omkar-gate.md` predicted, frozen (sha256 `f26d1143…`, TIMELINE row 13), then run by Omkar: 9 of 10 matched, S6 differed (`evidence/outputs/omkar-scenarios-2026-12-13T20-31-48Z.txt`).
1. **Done.** Omkar ran the 47 unit tests (OK) and 10 mutants (10/10 killed) at his own terminal on 2026-12-13 ET (`evidence/test-runs/omkar-*-2026-12-14T01-30Z.txt`).
2. **Done.** Reproduced at his terminal at 2026-12-13T21:50:19Z (TIMELINE row 15); Part D review table filled.
3. **Done.** `approve` at 2026-12-13T07:44:32Z at his terminal; Claude Code ran `release` at 07:45:17Z → `approved/2026-12-12-4aae4cb3bfe7fccc.md`.
4. **Done.** Omkar reviewed `config/gate.json` and APPROVAL.md §1–§9 on 2026-12-13 and wrote APPROVAL.md §10: every value kept (approvers, 24 h / 72 h expiry, budget 8, `persona_work_authorization` null), with one rule change wanted for the next version (run `R-closed-text` on the recheck text, from S6). `config/gate.json` itself was not changed.
5. **Done.** Owner and pause accepted (REGISTER §7, TIMELINE row 14); employers' role left unaccepted.
6. **Done.** Audit note §2 predictions, review run by Omkar, §4 judgments (8 findings), §5 Gap Account.
7. **Done.** Memo B (Narrow, review 2027-01-15) and Transfer.
8. **Done.** Sign-off (signed, narrow scope) and the "why" column.
9. **Done.** `FRICTIONAL.md` Part 1 (7 entries: decide, the 2:44 AM approval before his checks, predictions, S6, register §7, the §4 judgments, the Narrow decision) and the last line of `SOURCES.md`.
