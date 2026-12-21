# Evidence

Every claim below names the exact command or file behind it and the result that was observed. The evidence is grouped by kind, because the kinds carry different weight:

- **Code inspection:** what the source says.
- **Fixture output:** programs run on synthetic data, fakes or a SEEDED clock.
- **Program output on real data:** the real bundled data at the real clock.
- **Model output:** judgments written by Claude, the language model that built this, rather than computed by the agent.
- **Human observation:** what the author saw and recorded.

The agent itself contains no language model.

## 1. Code inspection

| Claim | Where | Inspected by |
|---|---|---|
| In eng_job_5, Rule 16 refused every production record unconditionally: `rules[16] = (True, AUTHENTICITY_TEST) if test_mode else (False, AUTHENTICITY_REFUSAL)` | `eng_job_5/js5/approval.py`, last line before `finish(d)` | Claude (Phase 0) and the author ([`FRICTIONAL.md`](../FRICTIONAL.md): "I independently inspected approval.py") |
| Rule 16 now passes a production record only if `ssh-keygen -Y verify` exits 0 for `ssh_signature` over the record without the signature | [`agent/approval.py`](../agent/approval.py) `verify_signature`, `validate` | Claude |
| Rules 0–15 are unchanged from eng_job_5 except for an optional `ssh_signature` field in Rule 0 | `diff ../eng_job_5/js5/approval.py agent/approval.py` | Claude |
| The only action is `shortlist_for_manual_review` | [`agent/canonical.py`](../agent/canonical.py) `ALLOWED_ACTIONS`, [`agent/gate.py`](../agent/gate.py) `ACTION` | Claude; also asserted by `test_only_action_is_the_local_shortlist` |
| `agent.approve` signs with `SSH_AUTH_SOCK` removed and refuses an unexpected key | [`agent/approve.py`](../agent/approve.py) `_no_agent_env`, `_sign_record` | Claude |

## 2. Fixture output

### The controlled failure (commit `1ca2785`)

Commands, from the repository root:

```bash
python3 trigger.py      # its source is in output/controlled_failure_demo.txt
```
```bash
python3 controlled_failure_check.py --proposal output/controlled_failure/proposal.json --record output/controlled_failure/A_unsigned/approvals/fda67356ba9d6b26a72601d2bbccb4f950d106c8c1417ac4cc6d405179e0c75b.json --now 2026-12-01T13:00:00Z
```

Setup: a proposal built by the gate from the bundled inputs at a SEEDED clock (2026-12-01T12:00:00Z), with fingerprint `fda67356ba9d6b26a72601d2bbccb4f950d106c8c1417ac4cc6d405179e0c75b` and postings `stripe:8224915` and `stripe:8243617`. Each record was run through `agent.supervised_run.run(test_mode=False)`, i.e. production mode.

| Case | Rules 0–15 | Rule 16 | Effective | Written |
|---|---|---|---|---|
| A: no `ssh_signature` | all PASS | FAIL: "… so it authorizes nothing (no ssh_signature in the record)" | `refused_by_gate` | nothing; shortlist does not exist |
| B: forged `ssh_signature` | all PASS | FAIL: "ssh-keygen -Y verify exited 255: Could not verify signature." | `refused_by_gate` | nothing |

The independent check (no `agent/` import) computed the same fingerprint, reported "signature would FAIL" and "caught by: rule 16" for both, and exited 1. Full output: [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt). The SEEDED clock isolates Rule 16; at the real clock, rules 3 and 13 would fail too.

### The held-out evaluation (Phase 5)

```bash
cd eval/held_out && shasum -a 256 -c FROZEN.sha256
```
```bash
cd ../.. && python3 -m agent.eval_events eval/held_out
```

The hash check passed for all 10 files before the run. Result: **10/10 passed, 0 failed**, with outcome, reason and flags all matching. SEEDED clock: liveness 2026-12-01T09:00:00Z, gate 2026-12-01T12:00:00Z. Files: [`eval/held_out/results.json`](../eval/held_out/results.json), [`eval/held_out/results_report.md`](../eval/held_out/results_report.md). The case files were unchanged afterwards (the hash check passed again).

| Event | Expected | Actual |
|---|---|---|
| H01 Senior Data Engineer | skip `senior_role` | skip `senior_role` |
| H02 Data Engineer, Toronto | skip `location_mismatch` | same |
| H03 "unable to sponsor visas" | skip `sponsorship_conflict` | same |
| H04 removed posting | skip `gone` | same |
| H05 Data Center Technician | skip `keyword_only_role` | same |
| H06 clean Greenhouse role | propose [clearance_unverified, sponsorship_unverified] | same |
| H07 location insufficient | escalate `location_unknown` | same |
| H08 liveness error | escalate `liveness_error` | same |
| H09 "case-by-case" sponsorship | propose [sponsorship_unverified] | same |
| H10 "No security clearance is required" | propose [] | same |

### The test suite

```bash
pytest
```

| When | Result |
|---|---|
| Phase 2 (`87dad9f`) | 159 passed |
| Phase 5 (this commit) | **190 passed** in about 5 s, Python 3.13.9, pytest 8.4.2. The 31 added since Phase 2: 6 eval-set tests and 25 register tests |

Every `ssh-keygen` call in the tests goes to [`tests/fake_ssh.py`](../tests/fake_ssh.py), and every HTTP call to a fake `get`. The tests show the *logic*: a valid signature authorizes; a missing, tampered, wrong-key or wrong-namespace signature is refused; a changed shortlist cannot reuse an approval; the loop's budget, STOP and policy hold. They do **not** show that the author's real key and the real `ssh-keygen` work together.

## 3. Program output on real data (not a fixture)

```bash
python3 -m agent.loop
```

Run by Claude at 2026-12-17T17:41:19Z, offline. Status `finished`, exit 0, **0 HTTP requests**, 0.3 s.
- **`real`:** the bundled evidence (2026-11-30) is stale, so the gate proposed 0, skipped 40, deferred 6 and escalated 1. No proposal; the supervised run recorded `defer`, "no proposal file".
- **`eval_seeded`:** `approve`; TEST shortlist with `stripe:8224915` and `stripe:8243617`.
- **`eval_changed`:** `refused_by_gate`, Rule 1; nothing written.

(The two eval runs are fixtures, run inside the real loop.)

### Live runs (`python3 -m agent.loop --live`)

| Run | Who | Requests | Liveness result | Gate result |
|---|---|---|---|---|
| `20261218T025038Z` | the author | 47 | **all 47 `error`**: `URLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate`. HTTP code `None` for every posting | propose 0, skip 40, escalate 7 (6 × `liveness_error`, 1 × `location_unknown`); supervised run `defer`, "no proposal file" |
| `20261219T171801Z` | Claude, on the author's instruction, after the TLS fix (Phase 6) | 47, 0 errors | **14 live, 33 gone (404)**. Interpreter `/opt/anaconda3/bin/python3` 3.13.9, CA bundle from certifi (both recorded in the liveness file) | propose 0, skip 46 (6 × `gone`, 18 location, 14 senior, 5 keyword-only, 3 internship), escalate 1 (`location_unknown`, Stripe 5601879); supervised run `defer`, "no proposal file" |
| `20261219T172444Z` | the author | 47, 0 errors | **14 live, 33 gone**, same interpreter and certifi bundle | Identical to the 17:18Z run: **propose 0, skip 46, escalate 1**; supervised run `defer`, "no proposal file" |

**The first failure is kept on purpose.** It was a TLS setup problem on this machine, not a gate result. It made the six content-passing Stripe postings look like errors. After the fix, those six (8222149, 8346831, 8224915, 8197886, 8243617, 7983456) all returned 404, so 0 proposals is now a real observation: none of them is still open.

**Cause, as far as established.** This shell's `python3` is Anaconda 3.13.9, which completed TLS handshakes to both hosts with both its own bundle and certifi on 2026-12-19. The python.org 3.14 install at `/usr/local/bin/python3` has no CA file and no certifi, the classic cause of this error. Which interpreter ran the 2026-12-18 run is **not recorded**. The loop now records `python`, `python_version` and `ca_bundle` in every live run, and uses certifi's bundle when it is installed. Certificate verification is never disabled (`tests/test_register.py::test_tls_verification_is_never_disabled`).

### The author's first real signed approval (2026-12-18)

| Step | Result | Source |
|---|---|---|
| Proposal | [`output/signing_test/approved_2026-12-18_da1e60ea/proposal.json`](../output/signing_test/approved_2026-12-18_da1e60ea/proposal.json) (moved there from `output/signing_test/proposal.json` on 2026-12-19), fingerprint `da1e60ead175b5dec758d1d5c9d573e509aaa709dfca3337f85464f1a9b799b9`. Production approvers, SEEDED clock 2026-12-18T03:00:00Z, **SYNTHETIC liveness** (Nov-30 statuses re-dated; labelled) | Built by Claude, 2026-12-18 |
| `python3 -m agent.approve output/signing_test/proposal.json` | Run by the author in their own terminal: `approve`, 5 flags typed, passphrase entered; `approved_at` 2026-12-18T03:17:48Z | [`approvals/da1e60ea…99b9.json`](../approvals/da1e60ead175b5dec758d1d5c9d573e509aaa709dfca3337f85464f1a9b799b9.json), commit `81c0c0c` |
| `python3 controlled_failure_check.py --proposal … --record …` | Every rule PASS, including Rule 16: "Good "final-project-approval" signature for author with ED25519 key SHA256:QH5s4y7…" | The author's observation, [`FRICTIONAL.md`](../FRICTIONAL.md), commit `6e02d7d` |
| `python3 -m agent.supervised_run --proposal output/signing_test/proposal.json` | **Not run** before the proposal expired (2026-12-19T03:00:00Z). `output/audit.jsonl` has no line for this fingerprint. It can no longer pass Rule 3 at the real clock | — |
| `python3 controlled_failure_check.py … --now 2026-12-18T04:00:00Z` (re-run by Claude, 2026-12-19) | Every rule PASS; Rule 16: real `ssh-keygen -Y verify` exited 0, "Good \"final-project-approval\" signature for author with ED25519 key SHA256:QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA". `--now` is set to a time inside the proposal's window, because the window has passed | Fixture-free re-check of the author's record |

### The author's second real signed approval, end to end (2026-12-19)

> **SYNTHETIC liveness was used for this signing test.** The proposal's liveness file is the Nov-30 observation with its statuses unchanged and its times re-dated to 2026-12-19T11:00:00Z. Real live runs that day found every content-passing posting gone, so no real proposal existed. The production shortlist written below is therefore **test output**, not a recommendation about live postings.

| Step | Result | Source |
|---|---|---|
| Proposal | [`output/signing_test/proposal.json`](../output/signing_test/proposal.json), fingerprint `c45061b4d11c5ca172a9496f20dfedd324dc2bfdc8f1475f1a5dd921c6cb40f2`. Production approver (the author), SEEDED clock 2026-12-19T12:00:00Z, expires 2026-12-20T12:00:00Z; postings `stripe:8224915` and `stripe:8243617` | Built by Claude, 2026-12-19 |
| `python3 -m agent.approve output/signing_test/proposal.json` | Run by the author: `approve`, 5 flags typed, passphrase entered; `approved_at` 2026-12-19T17:28:41Z; `ssh_signature` present | [`approvals/c45061b4….json`](../approvals/c45061b4d11c5ca172a9496f20dfedd324dc2bfdc8f1475f1a5dd921c6cb40f2.json), commit `a84f7cc` |
| `python3 controlled_failure_check.py --proposal output/signing_test/proposal.json --record approvals/c45061b4….json` | **Every rule PASS.** Rule 16: real `ssh-keygen -Y verify` exited 0, "Good \"final-project-approval\" signature for author with ED25519 key SHA256:QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA" | The author ([`FRICTIONAL.md`](../FRICTIONAL.md), commit `41c7b17`); re-run by Claude at 2026-12-19T17:30Z with the same result |
| `python3 -m agent.supervised_run --proposal output/signing_test/proposal.json` | Production mode, real clock 2026-12-19T17:29:25Z. Rules 0–16 all passed (Rule 16: "ssh signature verified: Good …"). Audit line `executing` and then `executed`, **effective `approve`**, written `stripe:8224915`, `stripe:8243617` | [`output/audit.jsonl`](../output/audit.jsonl), [`output/approved_shortlist.json`](../output/approved_shortlist.json): 2 entries, mode `production`, fingerprint `c45061b4…`, `not_an_eligibility_claim: true` |

**Not run:**
- a change-after-signing refusal using the real key and the real `ssh-keygen` (shown only with the fake signer, and in test mode);
- any approval of a proposal built from real, fresh evidence. None exists: the live gate proposed nothing on 2026-12-19.

## 4. Model output (written by Claude, not computed by the agent)

| Output | Caveat |
|---|---|
| The 25 eval events and their expected outcomes, reasons and flags ([`eval/`](../eval/)) | **Claude wrote the held-out labels after reading `gate.py` and APPROVAL.md.** So 10/10 shows the gate agrees with Claude's reading of the specification. It is not an independent test of how the gate generalizes. The development set also matched on its first run, and nothing was tuned |
| `REGISTER.md`, this packet, the README, the controlled-failure trigger, the second (forged-signature) case | Drafts; pending the author's review |
| The fix design (SSH signature over the canonical record, `-I author`, namespace `final-project-approval`) | Chosen by the author as Option A after Claude's comparison of options |

## 5. Human observation (the author)

| Observation | Source |
|---|---|
| Rule 16 rejects production approvals unconditionally (inspected `approval.py` independently) | [`FRICTIONAL.md`](../FRICTIONAL.md), entry 1, commit `9b502db` |
| The prediction, written before any trigger | [`CONTROLLED_FAILURE_PREDICTION.md`](../CONTROLLED_FAILURE_PREDICTION.md), `9b502db` |
| "My prediction held": rules 0–15 passed and only Rule 16 failed; the forged case was a real `ssh-keygen` rejection | [`FRICTIONAL.md`](../FRICTIONAL.md), commit `a7e11d6` |
| Spot-checked held-out labels H03, H05 and H10 against `gate.py`; they match | [`FRICTIONAL.md`](../FRICTIONAL.md), commit `92d19ec` |
| The public key in `allowed-signers.txt` is the author's own | [`allowed-signers.txt`](../allowed-signers.txt), committed by the author in `b66b54e` |
| Real approval signed, and the independent check passed every rule including Rule 16 | [`FRICTIONAL.md`](../FRICTIONAL.md), commit `6e02d7d`; record committed by the author in `81c0c0c` |
| The live run failed on TLS certificates | The author's report in chat; liveness file `output/loop/20261218T025038Z/real/liveness_results.json` |

| Live run, 47 requests: 46 skipped, 1 escalated, 0 proposed | [`FRICTIONAL.md`](../FRICTIONAL.md), Dec 19 entry; `output/loop/20261219T172444Z/real/` |
| Second real approval, independent check passed, supervised run `approve` with both postings written: "verified end-to-end with my real SSH key" | [`FRICTIONAL.md`](../FRICTIONAL.md), commit `41c7b17`; record in `a84f7cc` |

**Still to add, if the author runs it:** a refusal after a change made with the real key.
