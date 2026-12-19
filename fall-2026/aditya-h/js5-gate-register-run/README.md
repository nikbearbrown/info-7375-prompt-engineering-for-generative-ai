# Job-Search Agent 5 — the gate, the register, and the supervised run

**Author:** Aditya Hasija (INFO 7375, Fall 2026)

**What it does:** the agent's shortlist is a **proposal**. Nothing is acted on without Aditya's yes, and the yes is **bound to a fingerprint** of the exact proposal, expires after **48 hours**, and stops counting if any approved posting has died. The run ends in a decision about Aditya's own use of the agent: **narrow**.

**Started from:** JS1–JS4 in this folder's siblings:
- the collector and policy (`jobwatch2/`, JS2);
- `filter-v1.2` and the evidence rules (`filter.py`, `evidence.py`, JS3);
- JS4's memory as of Dec 6 (`inputs/js4-memory-v3.json`, sha256 `37a3d0e5…`).

**Not used:** Madison, and the Reallocation Engine (except the fictional persona, via JS1).

| deliverable | file |
|---|---|
| **APPROVAL.md**, written and approved before the gate code (`917bcdd4`); the gate code and tests | [APPROVAL.md](APPROVAL.md) · `gate.py` · `tests/test_gate.py`, `test_gate_v2.py`, `test_end_to_end.py` |
| **REGISTER.md**, approved by Aditya | [REGISTER.md](REGISTER.md) |
| The controlled-failure record (predicted in `7a1e0f83`, before any code) | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) · `runs/controlled-failure-attempt{1,2}/` |
| The claim-to-evidence graph | [CLAIMS.md](CLAIMS.md) · `evidence/claims.json`, `claims-graph.json` |
| **The ten-document packet** (37/37 links verified by `linkcheck.py`) | [packet/](packet/01-brief.md) |
| The audit note, with predictions, findings, judgments and the **Gap Account** | [packet/09-audit-note.md](packet/09-audit-note.md) |
| The decision and transfer reflection (Aditya's words) | [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) |
| Provenance and the honest log | [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) |

## Language and toolchain

- **Python 3** (tested on 3.13.3), **standard library only**; macOS 15.5.
- **Network:** the 3 allow-listed job-board hosts only (JS2 policy).
- **No model is called by the agent.** Claude Code was the builder, and a Claude subagent was the auditor.

## Exact commands (run from this folder)

```bash
cd fall-2026/aditya-h/js5-gate-register-run
```
```bash
python3 -m unittest discover -s tests -v
```
```bash
python3 claims.py evidence/claims.json
```
```bash
python3 linkcheck.py packet/*.md
```
```bash
python3 gate_demo.py runs/20261214T002429Z/proposal-batch1.json runs/20261214T002834Z
```
```bash
python3 agent5.py evalset runs/20261214T002429Z
```

What each one does:
- **The tests:** 33, offline, including the whole propose → record → act → verify chain on fixture data.
- **`claims.py`:** recomputes every report claim from its record.
- **`linkcheck.py`:** opens every packet link and confirms the target says what the link claims.
- **`gate_demo.py`:** runs Aditya's real approval against changed, removed or added postings and expiry.
- **`agent5.py evalset`:** the evaluation set (v2).

**Live** (they fetch; `act` re-fetches to check liveness):
- `python3 agent5.py collect`
- `python3 agent5.py propose runs/<run>`
- `python3 gate.py record runs/<run>/proposal-batch1.json --verbatim "<your reply>" --number 1=approve 2=defer …`
- `python3 agent5.py act runs/<run>/proposal-batch1.json`

**To pause the agent:** `touch PAUSE`.

**Notes:**
- `inputs/` is copied in, so the agent runs from this folder alone.
- The controlled failure and the evaluation set read JS4's saved run in `../js4-plan-evidence-memory/` (it's in the repo, but not in a zip of this folder alone), and so do some packet links.
- `runs/` is about 82 MB: two live collections with raw responses.

## What ran (2026-12-13, EST)

| when | what | result | evidence |
|---|---|---|---|
| 19:21–19:22 (commit times) | APPROVAL, REGISTER and the controlled-failure prediction approved and committed; tests before code | — | `917bcdd4`, `7a1e0f83`, `921216c5` |
| 19:24 | **live run** (gate v1) | 253 new since Dec 6; **97.6% skipped** (all by the filter); 6 proposed (2 escalated); evaluation set v1 23/23 skipped | `runs/20261214T002429Z/` |
| 19:25 | **controlled failure** | attempt 1: 7 stale items, all still live (not triggered). Attempt 2: 65 stale items, **6 dead caught**. All 7 batches refused (test channel); the dead-posting reason also fired in 4. | `runs/controlled-failure-attempt*/` |
| 19:28 | **Aditya's review (v1):** 5 approve, 1 defer → act against a fresh listing → **approve**; 5 to the *local* list, nothing sent | gate demo: any change voids the yes | `approvals/db4f1202….json`, `gate-demo.json` |
| 19:33–19:35 | **independent audit** (started after the predictions commit `235a1145`) (Claude subagent); Aditya judged 10 findings | 8 genuine, 2 false positive | `packet/09-audit-note.md` |
| 19:33–19:37 | **gate v2** (test-first): escalation binds, conditional sponsorship escalates, failed board → defer; evaluation set v2 | v1 was fooled by 5 real "We do sponsor… however" postings | `b18db0f8` |
| 19:37–19:40 | **recovery under v2:** fresh collection; Aditya: 1 refuse, 2 defer, 3–6 escalate → act → **refuse** (nothing approvable) | **nothing acted on** | `runs/20261214T003751Z/`, `approvals/53313bfb….json` |

---

## Sign-off — Job-Search Agent 5

*Drafted by Claude Code on 2026-12-13; reviewed and signed by Aditya in chat on 2026-12-13 (signature transcribed verbatim).*

**Checked**
- **The fingerprint binds the yes to the exact proposal:** `test_gate.py::Fingerprint`, plus `gate_demo.py` on the **real** approval (a changed title, sponsorship check, removed item or added item each give **refuse**).
- **The predicate:** who approves, the channel, expiry, scope, revocation and timing (`Predicate`, `ApprovalTiming`).
- **Escalation binds; conditional sponsorship escalates:** `test_gate_v2.py` (after the audit).
- **Dead postings void an approval at act time:** `Predicate.test_dead_approved_item_voids_whole_approval`, the end-to-end `test_dead_by_act_time_refuses`, and the live controlled failure (6 dead caught).
- **The attention budget:** `AttentionBudget` (batches of 10, never auto-approved).
- **Pause:** `Pause`, `PauseEverywhere`.
- **Report numbers:** recomputed from records (`claims.py`), with C6 taken from a second record.
- **Packet links:** each link's claim verified by opening its target (`linkcheck.py`, 37/37).

**How**
- **By hand (Aditya):**
  - APPROVAL.md and REGISTER.md approval;
  - every item decision (v1 and v2);
  - the predictions;
  - judging all 10 audit findings;
  - the decision and the transfer reflection.
- **Tests written before the code:** committed before the implementation (`921216c5` before `96ce621d`). The v2 tests were written before the v2 code (they failed first in the session; same commit `b18db0f8`, so this is shown only by the session, not provable from the repo).
- **By recomputation:** `claims.py`, `linkcheck.py`, `gate_demo.py`.
- **With Claude's help:** all the code, the drafts, the runs; the audit (a Claude subagent); the Gap Account draft.

**Cleared by**

| gate | cleared by | when / evidence |
|---|---|---|
| APPROVAL.md (the rules of the gate) | Aditya | chat, 2026-12-13; `917bcdd4` |
| REGISTER.md (data, owners, never-list) | Aditya | chat, 2026-12-13 |
| shortlist v1 (5 approve, 1 defer) | Aditya, then `gate.verify` against a fresh listing | `approvals/db4f1202….json`, `act-proposal-batch1.json` (approve) |
| shortlist v2 (1 refuse, 1 defer, 4 escalate) | Aditya, then `gate.verify` | `approvals/53313bfb….json`, act → refuse |
| the escalated items | **nobody yet**: they need a recruiter or an immigration advisor | open |
| the audit findings | Aditya (genuine or false positive) | `packet/09-audit-note.md` |

**Not checked**
1. **That a human made the approvals.** It's provable only from the local chat transcript, not from the repo (Gap Account 1).
2. **Re-triage at act time.** An older proposal keeps its older triage (APPROVAL change log, "Still not fixed").
3. **Each site's terms of use** in detail; **recruiters' consent** for names in public postings.
4. **Liveness independent of my own parser.** The fresh listing uses the same `ats.parse` as the proposal.
5. **Fit with Maya's real goals.** Every decision used the persona and Aditya's judgment, not a real candidate's.
6. **Accuracy.** No accuracy rate against hand labels exists in JS5; the 95% orphan claim was removed for that reason.

**Not claiming**
- That the agent can be trusted to decide alone. The decision is **narrow**.
- That a 97.6% skip rate means the skips are right. It shows the filter is strict.
- That the evaluation set is independent. 10 of its 28 rows are by construction (marked).
- That the agent applies, emails, messages or logs in. It never does.

**Signed or withheld:** Signed: Aditya Hasija, 2026-12-13

## Driver's seat

| task | Claude should | Aditya should | why that stays with Aditya | evidence |
|---|---|---|---|---|
| the rules of the gate | draft APPROVAL and REGISTER from Aditya's choices | choose the expiry, budget and sponsorship rule; approve the text | the gate decides what may be done in Aditya's name | `917bcdd4`; REGISTER approval |
| **whether a posting is worth acting on** | propose, triage, show the evidence | **decide each item; own the override of an escalate** | it's a judgment about a real person's time and eligibility; v1 let a yes ride over an escalate | approvals, v1 #6 |
| whether to believe a check | build checks; run an independent audit | **judge each finding genuine or false positive** | the auditor is another Claude model, so agreeing with it isn't verification | 09-audit-note |
| the decision (ship, narrow, defer, stop) | gather the evidence | **decide** | it's Aditya's search and risk | 10-transfer-reflection |
| publishing | stop and ask | approve the push | public posting is Aditya's to authorize | nothing pushed without approval |
