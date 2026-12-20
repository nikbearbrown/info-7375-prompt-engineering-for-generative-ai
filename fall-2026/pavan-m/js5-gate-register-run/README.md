# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

INFO7375, Pavan Majji. Folder: `fall-2026/pavan-m/js5-gate-register-run/`

**Started from:** my own JS4 (`../js4-plan-evidence-memory`, final commit `10292a07`), copied unchanged in `161935b4`. Not used: the Reallocation Engine, Madison (link unconfirmed; my real résumé stays out of the repo), other students' work. Persona: Alex Morgan (fictional, `data/persona_alex.json`).

## Toolchain
Python 3.14.3 in a project venv; httpx 0.28.1; pytest 9.2.0 (`requirements.txt`). Claude Code (desktop app) wrote the gate and scripts against my APPROVAL.md and tests; Claude (claude.ai) reviewed my documents. Times are EST (UTC−5).

## Run it from a fresh clone
```bash
cd fall-2026/pavan-m/js5-gate-register-run
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v                       # 100 tests, no network
```
Gate and evaluation (no network, reads saved runs):
```bash
python scripts/gate_report.py --run out/js4/2026-12-12T172524 \
  --exclude 33acf0e2-5c11-46d7-9dc9-417f5537139b 12342ebb-dcd4-45e2-b875-fc5447fdb7d8 \
  --expiry 2026-12-13T17:25:24-05:00
python scripts/eval_embarrassment.py --run out/js4/2026-12-12T172524
python scripts/check_liveness_claim.py out/js4/2026-12-13T112314   # trigger run: FAILURE CAUGHT
python scripts/check_liveness_claim.py out/js4/2026-12-13T112612   # recovery run: ok
```
Live run (calls the 3 allowed hosts; updates out/memory/): `python -m agent.run_js4 --config config/boards.json`

## What ran
| When | What | Result | Commit |
|---|---|---|---|
| Dec 9 23:34 | Live run 1 | 9-day diff; memory v3→v4; liveness `nothing_to_check` | `a7024fcc` |
| Dec 12 17:25 | Live run 2 | memory v4→v5; liveness `nothing_to_check` again | `83820852` |
| Dec 12 | APPROVAL.md, then gate tests, then gate | 22→20 postings, fingerprints differ; verdict NOT_YET | `83820852`, `2bbf6808`, `355ed620` |
| Dec 13 00:41 | Controlled-failure prediction | written before the trigger | `09249e31` |
| Dec 13 11:23 | Trigger (live run) | independent check: FAILURE CAUGHT (5 KEEPs, 0 requests) | `fbb0221b` |
| Dec 13 11:25–11:26 | Recovery: endpoints re-validated live, rerun | 2 liveness requests, both 200; check ok | `6afd2e90` |
| Dec 13 | REGISTER.md, CLAIMS.md, packet 01–10, audit note | see Documents | `3016d326` … `4dd19074` |

## Documents
`APPROVAL.md` · `REGISTER.md` · `CLAIMS.md` (claim-to-evidence graph) · `evidence/controlled_failure/` (PREDICTION, RESULT, checks, commit order) · `evidence/gate/` (fingerprints, verdict, embarrassment eval) · `packet/01–10` (09 = audit note + Gap Account, 10 = decision) · `SOURCES.md` · `FRICTIONAL.md`

## Sign-off — Job-Search Agent 5

**Checked**
I checked fingerprint stability and proposal integrity through tests covering input-order independence, posting removal, expiry changes, changed proposals, expired approvals, unverified liveness, and unauthorized approvers. The 14 gate tests were written before Claude Code implemented agent/gate.py. The full test suite later passed all 100 tests.

I also checked the controlled failure and recovery using independent check records, reviewed the embarrassment evaluation, and opened the evidence files behind the 12 claims in CLAIMS.md. Eleven claims were supported; I removed the claim that every shortlisted job was live because only 2 of 20 were confirmed at the source.

Tests: `test_fingerprint_ignores_input_order`, `test_removing_one_posting_changes_fingerprint`, `test_changing_expiry_changes_fingerprint`, `test_changing_a_title_changes_fingerprint`, `test_old_yes_does_not_ride_on_changed_proposal`, `test_expired_approval_does_not_count`, `test_unverified_liveness_is_not_yet`, `test_new_memory_version_voids_approval`, `test_posting_absent_from_newest_response_voids_approval`, `test_agent_or_claude_cannot_approve`, `test_recorded_no_stays_no`, `test_someone_else_is_not_approval` (tests/test_gate.py); records: `evidence/controlled_failure/trigger_check.json`, `recovery_check.json`, `evidence/gate/eval_2026-12-12T172524.md`, `CLAIMS.md`.

**How**
I wrote the gate tests before the implementation, committed as 2bbf6808, before Claude Code's implementation commit 355ed620. I manually selected and judged the embarrassment cases, reviewed the claim-to-evidence records, and made the audit judgments myself.

I checked fingerprints by comparing the original and revised proposal results, and reviewed the controlled-failure and recovery records rather than relying only on the status messages. Claude helped review my documents, and Claude Code wrote the gate and scripts and inserted text into the packet. I reviewed the outputs, checked the links, and made the final decisions.

**Cleared by**
The approval gate was cleared by no one. Its recorded verdict was NOT_YET because source-level liveness was unverified and no approval record existed. I reviewed and decided on the APPROVAL.md and REGISTER.md changes after Claude's review. I also ran and reviewed the controlled-failure recovery and endpoint validation myself. Claude raised the audit findings, but I judged each one and recorded eight as genuine and one as a false positive.

**Not checked**
The missing-from-newest-response check has not been independently exercised against a different run.

The gate's APPROVED path has passed unit tests but has never approved a real proposal.

Only 2 of the 20 shortlisted postings were confirmed live at the source. Three Glean KEEP postings were not checked, and the 15 OpenAI postings rely on same-source checking.

Per-posting NO and SOMEONE_ELSE decisions are not implemented in the gate and still require manual handling.

The misleading nothing_to_check label remains unresolved.

**Not claiming**
I am not claiming that every shortlisted job is live, suitable for me, worth applying to, or compatible with my work authorization or sponsorship requirements. I am not claiming that the agent can independently make final job decisions, approve applications, or contact employers. The results show a supervised workflow with useful checks, but also unresolved limitations.

**Signed or withheld:** 
Signed: Pavan Majji — December 13, 2026.

I am signing to confirm that I stand behind the documented work, evidence, decisions, and limitations. This is not a declaration that the agent is ready for independent use. My decision for my own job search is Narrow: I will use it for collecting and organizing postings, while retaining responsibility for verifying opportunities and making application decisions.