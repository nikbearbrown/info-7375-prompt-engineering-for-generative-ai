# SIGN_OFF.md — Job-Search Agent (final project)

- **Prepared by:** Claude (Claude Code), 2026-12-19, Phase 6, for the author to check, amend and sign or withhold.
- **State described:** the repository at the Phase 6 commit. `pytest` reported **191 passed** (Python 3.13.9, pytest 8.4.2).

## Checked

Each property is listed with the test or run that checks it. "How" says exactly what was done.

| # | Property | Checked by | How |
|---|---|---|---|
| 1 | An unsigned production record cannot authorize the action | `tests/test_rule16.py::test_unsigned_production_record_refused_by_rule16_only`; `output/controlled_failure_demo.txt` case A | Test: validate a production record with rules 0–15 satisfied and no `ssh_signature`; assert `failed == [16]`. Demo: `supervised_run.run(test_mode=False)` on such a record gave `refused_by_gate`, failed `[16]`, nothing written (commit `1ca2785`) |
| 2 | A forged signature is rejected by the real `ssh-keygen` | `output/controlled_failure_demo.txt` case B; `controlled_failure_check.py` | Real `/usr/bin/ssh-keygen -Y verify` on a forged armored string: exit 255, "Could not verify signature." Rule 16 alone failed |
| 3 | A real signature from the author's key verifies | `controlled_failure_check.py` on `approvals/da1e60ea…99b9.json` | The author ran `agent.approve` with their key and passphrase (commit `81c0c0c`), then the independent check: every rule PASS, "Good final-project-approval signature for author with ED25519 key SHA256:QH5s4y7…" |
| 4 | A correctly signed production record passes all 17 rules | `tests/test_rule16.py::test_signed_production_record_authorizes` | With a fake signer: `failed == []`, `authorized is True`, `effective == "approve"` |
| 5 | A record edited after signing is refused | `tests/test_rule16.py::test_tampered_record_fails` | Six fields each changed after a fake signature; verification fails |
| 6 | A signature from another key is refused | `tests/test_rule16.py::test_wrong_key_fails` | Fake ssh-keygen checks the key against the allowed-signers file |
| 7 | A changed shortlist cannot reuse an approval | `tests/test_rule16.py::test_changed_shortlist_cannot_reuse_signed_approval`; loop run `eval_changed` | A posting changed after approval: Rule 1 fails. Loop run gave `refused_by_gate`, Rule 1 |
| 8 | A signature does not bypass rules 0–15 | `tests/test_rule16.py::test_signature_does_not_bypass_other_rules` | Signed records with forbidden reviewer still refused |
| 9 | Rule 16 fails closed on errors | `tests/test_rule16.py::test_missing_signature_fails_without_calling_ssh_keygen` | Missing signature, empty key file, non-armored string each return refusal |
| 10 | Test mode is unchanged | `tests/test_rule16.py::test_test_mode_rule16_unchanged_and_never_calls_ssh_keygen` | No ssh-keygen called in test mode |
| 11 | `agent.approve` signs only the documented bytes | `tests/test_approve_signing.py::test_signed_payload_excludes_only_the_signature` | Payload captured and verified |
| 12 | The loop writes only under `output/` | `tests/test_register.py::test_loop_never_writes_outside_output` | File hashes compared before and after full loop run |
| 13 | No POST/PUT/DELETE | `tests/test_register.py::test_every_http_method_in_agent_code_is_get` | AST scan of agent/ |
| 14 | Only the two ATS hosts | `tests/test_loop.py::test_policy_refuses_other_hosts_and_credentials` | Policy raises for other hosts |
| 15 | TLS verification never disabled | `tests/test_register.py::test_tls_verification_is_never_disabled` | Context checked |
| 16 | Request and time budgets hold | `tests/test_loop.py::test_request_budget_exhaustion` | Budget of 5: exactly 5 GETs then budget_exhausted |
| 17 | STOP and PAUSE stop the system | `tests/test_loop.py::test_stop_file_stops_before_any_action` | STOP gives incomplete; PAUSE gives defer |
| 18 | Apply, email, message refused | `tests/test_register.py::test_forbidden_actions_are_refused` | Five forbidden action names each fail |
| 19 | `allowed-signers.txt` not writable by agent code | `tests/test_register.py::test_no_agent_code_writes_allowed_signers` | Source scan; policy raises |
| 20 | No private key committed | `tests/test_register.py::test_no_private_data_or_private_key_in_tracked_files` | Scan for private-key headers |
| 21 | Held-out set frozen and matched gate | `tests/test_eval_set.py::test_held_out_is_frozen`; `eval/held_out/results_report.md` | 10/10 match |
| 22 | Live liveness check works after TLS fix | `python3 -m agent.loop --live`, 2026-12-19T17:18:01Z | 47 requests, 0 errors |
| 23 | Real signed approval acts in production | `output/audit.jsonl`; `packet/evidence.md` | Author ran `agent.approve` (record `c45061b4…`, commit `a84f7cc`), then `agent.supervised_run`: all rules PASS, effective approve, 2 entries written |

## Cleared by (the author's own gate decisions)

| Decision | Where recorded |
|---|---|
| Build on eng_job_5 rather than start over | `FRICTIONAL.md`, `9b502db` |
| Controlled-failure prediction committed before trigger | `CONTROLLED_FAILURE_PREDICTION.md`, `9b502db` |
| Gate contract: who approves, what must be seen, expiry, refusal | `AUTHOR_GATE_CONTRACT.md`, `9b502db` |
| D6: lift Rule 16 only for SSH-signed records | `AUTHOR_GATE_CONTRACT.md`, `a0fba13` |
| Created signing key and committed public key | `allowed-signers.txt`, `b66b54e` |
| Keep --live opt-in | `README.md` |
| Retention policy confirmed | `REGISTER.md`, Phase 5 |
| Run held-out set before tuning | `FRICTIONAL.md`, `92d19ec` |
| Approved signing-test proposal `c45061b4…` with real key | `approvals/c45061b4….json`, `a84f7cc` |

## Not checked

1. A change-after-signing refusal with the real key (shown only with fake signer).
2. Any proposal built from real, fresh evidence (live gate proposed nothing; signed proposal uses SYNTHETIC liveness).
3. Independent labels — held-out labels written by Claude after reading gate.py; author spot-checked H03, H05, H10.
4. Greenhouse and Lever terms of service.
5. Whether the signing key is loaded into ssh-agent on the author's Mac.
6. Which Python ran the failed 2026-12-18 live run.
7. A stranger run with pytest available. Gnanasudharsana ran the loop successfully but could not run pytest because pip was not in PATH. See STRANGER-RUN.md.
8. The bundled Lever text for named individuals.

## Not claiming

- **No eligibility claim.** This agent does not show any posting is open to an F-1 OPT candidate.
- **No identity claim.** It does not prove a human, rather than whoever holds the key and passphrase, approved a record.
- **No generalization claim.** It does not show the gate generalizes beyond the 47 bundled postings and 25 synthetic events.
- **No end-to-end claim with live evidence.** Each link has been shown separately; no proposal built from live evidence was approved.
- **No protection against tampering.** A process running as the author's macOS user could edit code or allowed-signers.txt. This would be detectable in git, not prevented.

## Signed or withheld

Decision: NARROW

Name: Sreevarshan Sathiyamurthy

Date: December 19, 2026

Reason: The agent loop, gate, and approval workflow are verified
end-to-end with synthetic liveness. I narrow the permitted use
to offline analysis and locally approved shortlists only. I
withhold authorization for real job applications, emails, or
any irreversible action. The production gate requires my SSH
key and passphrase for every approval.