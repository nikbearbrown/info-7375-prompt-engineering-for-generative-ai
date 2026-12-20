# SOURCES.md

What I used, what I wrote, what Claude contributed, and the third-party licenses. Drafted by Claude (Claude Code) on 2026-12-19 from the git history and the author's instructions. The first-person sections state the author's own position and are the author's to confirm.

## What I wrote personally

| Item | Where | Commit(s) |
|---|---|---|
| The gate contract: who approves, what I must see, expiry, refusal, deferral, what the agent may never do | [`AUTHOR_GATE_CONTRACT.md`](AUTHOR_GATE_CONTRACT.md) | `9b502db` |
| Decision D6: lift Rule 16's unconditional refusal only for records with a valid SSH signature against a file I commit | [`AUTHOR_GATE_CONTRACT.md`](AUTHOR_GATE_CONTRACT.md) | `a0fba13` |
| The controlled-failure prediction, written before any trigger | [`CONTROLLED_FAILURE_PREDICTION.md`](CONTROLLED_FAILURE_PREDICTION.md) | `9b502db` |
| Every FRICTIONAL entry | [`FRICTIONAL.md`](FRICTIONAL.md) | `9b502db`, `a7e11d6`, `92d19ec`, `2b42ad0`, `6e02d7d`, `41c7b17` |
| The transfer reflection, including my NARROW decision | [`packet/transfer-reflection.md`](packet/transfer-reflection.md) | `98c117e` |
| Audit judgments: the Limit 3 judgment and its closure; the remaining "Author judgment" lines | [`packet/audit-note.md`](packet/audit-note.md) | `9ef4637` (the remaining lines are still pending) |
| The sign-off decision: sign, withhold or narrow | [`SIGN_OFF.md`](SIGN_OFF.md), "Signed or withheld" | Pending |
| The signing key (created on my Mac; private key never in the repository) and [`allowed-signers.txt`](allowed-signers.txt) | — | `b66b54e` |
| Both real approvals, run with `agent.approve` in my own terminal with my passphrase: `da1e60ea…` (2026-12-18) and `c45061b4…` (2026-12-19) | [`approvals/`](approvals/) | `81c0c0c`, `a84f7cc` |
| The end-to-end run on 2026-12-19: live loop, approve, independent check, supervised run | [`FRICTIONAL.md`](FRICTIONAL.md), `output/audit.jsonl` | `41c7b17` |
| Phase-by-phase instructions and every gate decision, including Option A, `--live` opt-in, retention, and running the held-out set before tuning | This conversation; [`SIGN_OFF.md`](SIGN_OFF.md), "Cleared by" | — |
| Spot-checks of held-out labels H03, H05 and H10 | [`FRICTIONAL.md`](FRICTIONAL.md) | `92d19ec` |

## What Claude Code contributed

Claude Code (Anthropic) wrote **all of the Python code and tests in this repository**, the packet drafts, REGISTER.md and the evaluation cases, under the author's phase-by-phase instructions.

| Area | Files | Commit(s) |
|---|---|---|
| Adapting the copied JS5 modules: imports; Rule 16 rewritten to verify `ssh_signature` with `ssh-keygen -Y verify`; optional `ssh_signature` in Rule 0 | `agent/approval.py` (and the import lines of every copied module) | `3641a30` |
| SSH signing after the record is written; key-fingerprint check; ssh-agent excluded | `agent/approve.py` | `87dad9f` |
| The bounded loop: observe, decide, act, record, stop; `Policy`, `Budget`, `FileWriter`, `LivenessTool`, `GateRunner`; the TLS context with certifi | `agent/loop.py` | `87dad9f`, `86c9c32` |
| The evaluation runner | `agent/eval_events.py` | `3692992` |
| The independent checker (no `agent/` import) | `controlled_failure_check.py` | `1ca2785` |
| Tests: Rule 16, signing, loop, register, eval set; the fake `ssh-keygen`; fixtures | `tests/test_rule16.py`, `test_approve_signing.py`, `test_loop.py`, `test_register.py`, `test_eval_set.py`, `fake_ssh.py`, `conftest.py` | `87dad9f` → Phase 7 |
| The 25 evaluation events **and their expected labels** (the held-out labels were written after reading `gate.py`), and `FROZEN.sha256` | `eval/` | `ef543d7` |
| The controlled-failure trigger and evidence, including the forged-signature case | `output/controlled_failure_demo.txt` | `1ca2785` |
| The signing-test proposals with SYNTHETIC liveness (labelled) | `output/signing_test/` | Phase 6–7 |
| Documents: REGISTER.md; README; packet drafts (brief, data-boundary, action-surface-map, plan, gates, premortem, evidence, artifact, audit-note limits and dispositions); SIGN_OFF.md, STRANGER-RUN.md and transfer-reflection structures; DEMO_SCRIPT.md; this file | — | `ef543d7` → Phase 7 |
| Running: the offline loop, the held-out evaluation, the second live run (on the author's instruction), and re-runs of the independent check | — | — |

Claude never ran `agent.approve` on a real proposal, never signed anything, never created or read the private key, and never edited `allowed-signers.txt`.

## What came from eng_job_5 (my JS5, at `../eng_job_5`, not modified)

| Original | Here | Changes |
|---|---|---|
| `js5/gate.py` | `agent/gate.py` | Import lines only |
| `js5/approval.py` | `agent/approval.py` | Imports; Rule 16 and an optional `ssh_signature` in Rule 0 |
| `js5/canonical.py` | `agent/canonical.py` | None |
| `js5/evidence.py` | `agent/evidence.py` | Import lines only |
| `js5/supervised_run.py` | `agent/supervised_run.py` | Import lines only |
| `js5/approve.py` | `agent/approve.py` | Imports; SSH signing; usage text |
| `inputs/` (bundled JS2–JS4 data with `MANIFEST.json`) | `inputs/` | None (byte-identical) |
| `APPROVAL.md` | `APPROVAL.md` | None |
| `tests/test_gate.py`, `test_title_rules.py`, `test_r9_work_authorization.py`, parts of `conftest.py` and `test_register.py` | `tests/` | Imports; adapted fixtures |
| `js5/refresh_liveness.py` | The liveness rules in `agent/loop.py` | Adapted, not copied |

eng_job_5 was itself built across JS1–JS5 with Claude; see that project's SOURCES.md.

## The driver's seat

**What Claude did.** Claude read the code, proposed designs, and wrote the code, tests, evaluation cases and document drafts. It ran the offline checks and, when I said so, the live run. It reported what it observed, including failures: the TLS failure, the expired first proposal, and that its own held-out labels are not an independent test.

**What I did.** I decided what the agent may do and wrote it down before implementation: the gate contract, D6 and the prediction. I created the key, chose which public key the system trusts, reviewed each phase before the next, approved twice in my own terminal, ran the supervised step myself, and judged the limits.

**Why the approval decision stays mine.** The approval is the one point where the system's output becomes an action taken in my name. Rule 16 makes that technical: only a signature from my private key and passphrase authorizes the shortlist write, and Claude cannot produce one. It also has to stay mine in substance. Whether a posting deserves my time, given flags like `sponsorship_unverified` that nobody has checked, is a judgment about my own situation, and the agent's evidence cannot settle it. The agent can narrow the list. Only I can decide to act on it.

## Third-party software and data

| Component | Use | License / terms |
|---|---|---|
| Python 3.13 standard library | All agent code | PSF License |
| pytest 8.4.2 | Tests | MIT |
| certifi | CA bundle for TLS verification in `agent/loop.py` (optional import) | MPL-2.0 |
| OpenSSH `ssh-keygen` (built into macOS, `/usr/bin/ssh-keygen`) | `-Y sign` (`agent/approve.py`); `-Y verify` (Rule 16, `controlled_failure_check.py`) | BSD-style (OpenSSH) |
| Greenhouse and Lever public job-board APIs | Posting data (via JS2) and live liveness GETs (141 requests in total: 47 on 2026-12-18 and 94 on 2026-12-19) | Public endpoints; **terms of service not checked** |
| INFO 7375 course materials | The assignment and the ten-document packet structure | Course materials |
