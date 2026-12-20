I found 10 defects. The most serious: the "only Shreyash can approve" control is enforced only in the command-line front end, and four required deliverables are still missing.

### R1: high. "Only Shreyash can approve or resume" is enforced only by the CLI, not by the gate
- **Where:** `REGISTER.md` §2, lines 66–67; `claims.json` G1 and G8; `js5/cli.py:284`; `js5/state.py:216`; `js5/gate.py:231–238`.
- **Defect:** The terminal check sits only in `cli.main`. `State.append_decision` and `State.resume` accept any caller. `evaluate` then trusts any logged record whose `approver` string equals "Shreyash Yadav". A one-line `python3 -c` call needs no terminal and writes a record the gate cannot tell from his.
  - REGISTER.md says flatly that Claude Code "cannot record a yes".
  - G1's gap names only the pseudo-terminal route, not this one.
  - `how_given` is a fixed string, so it proves nothing about how the record was made.
- **Evidence:** `cli.py:284` `if argv and argv[0] in PERSON_ONLY and not _need_terminal(argv[0]):`. `gate.py:237` `if approver not in reg["approvers"]:`.
- **Fix:** Reword REGISTER §2, G1 and G8 to say a direct library call bypasses the check, and add that gap. Or move the check into `append_decision` and `resume`, which still would not authenticate anyone.

### R2: high. Four required deliverables are missing, and the README's own check fails
- **Where:** `README.md` lines 24–25, 69–70, 107–109, 154–162; `tools/validate_packet.py:13–14`; `packet/action-surface-map.md:29`.
- **Defect:**
  - `packet/` holds 8 files, not 10: `audit-note.md` and `transfer-reflection.md` do not exist. The README links to both, and the action-surface map sends its gap "to the audit note".
  - `validate_packet.py packet` will report both as missing and exit 1, so the README's "check it yourself" command chain fails.
  - The decision and the sign-off say "NOT WRITTEN YET".
  - His push decision does exist (`inputs/answers-round2-2026-12-13.md:15`) but is not carried into the README, which REGISTER §5 points to. It is also conditional ("no … private data") on records REGISTER labels personal.
- **Fix:** Write the two packet documents and Shreyash's decision and sign-off. Move his round-2 push decision into the README and settle whether `gate/` counts as private data.

### R3: high. The "recovery reviewed by someone other than the agent" rests on the wrong result
- **Where:** `CONTROLLED-FAILURE.md` lines 94–103 and 120–124; `claims.json` G9 (status "supported"); `FRICTIONAL.md:20`.
- **Defect:**
  - The only recovery carried out was Claude Code removing the duplicate W3 rows, after which the check passed 6 of 8. On the real gate "nothing needed recovering".
  - Shreyash's stated reason for accepting cites the real run's 8 of 8, not the W3 recovery. Claude Code's own note under his entry says so.
  - His review was one click on a summary that Claude Code worded.
  - The predicted failure never happened in the real agent, only in a deliberately wrong gate (W3).
- **Evidence:** FRICTIONAL.md:20 "I accepted the recovery because all eight independent checks passed." CONTROLLED-FAILURE.md:101 "the check passes 6 of 8".
- **Fix:** Mark G9 partly supported, or have Shreyash review the W3 recovery itself (the 6 of 8 result and the two uses still in the log) in his own words.

### R4: medium. The gate trusts the proposer's stage-check results and does not refuse rule-breaking postings
- **Where:** `APPROVAL.md:143–144`; `js5/gate.py:190–192`; `js5/proposal.py:112–113`.
- **Defect:**
  - APPROVAL.md says the gate refuses "a proposal that contains a posting that breaks a rule". In code, a failed check gives DEFERRED, not REFUSED.
  - The gate only reads the `checks` field the proposer wrote. An item with no `checks` key passes condition 3.
  - `rebuild` copies `claims` and `checks` forward and never re-runs S1–S5 at the effect boundary.
- **Evidence:** `gate.py:190` `checks = it.get("checks") or {}` and `:191` `if any(v != "pass" for v in checks.values()):`.
- **Fix:** Require `checks` S1–S5 on every item and re-run `stage.check_posting` on the fresh page in `act_at_boundary`, or correct APPROVAL §5 to say DEFERRED and admit the gate trusts the proposer.

### R5: medium. The "before" run of the evaluation set is not the JS4 agent
- **Where:** `APPROVAL.md:177` and §10 (lines 308–311); `claims.json` G6; `js5/evalset.py:9, 120–121`.
- **Defect:** The "before" run is filter v1.1 alone. It leaves out JS4's five claim checks, which the JS4 agent also ran.
  - JS4's still_listed check fails a 404, so C6 would not have fooled the JS4 agent.
  - Whether C5 and C7 fool JS4 depends on its sponsorship claim. That claim fails whenever a sponsorship sentence exists and the claim says none was stated.
  - "Fooled the JS4 agent on C7 and C8" is therefore stronger than the evidence.
- **Evidence:** `js4/checks.py:76` `if lk.get("status") == 404:` returns `"failed"`. `evalset.py:9` "run(stage_checks=False) is the agent as JS4 left it: filter v1.1 only".
- **Fix:** Run JS4's claim checks on C1–C8 in the "before" pass, or reword it as "filter v1.1 alone was fooled on…".

### R6: medium. The race evidence does not show the atomic ledger call deciding anything
- **Where:** `CONTROLLED-FAILURE.md:83–86`; `README.md:48`; `claims.json` G3; `tests/test_js5_gate_predictions.py:152–155`.
- **Defect:**
  - Part 6 says test b11 (15 of 15 runs) covers the case where both copies get past the read and `O_CREAT|O_EXCL` decides. The test only asserts one APPROVED and one INVALID. It never records which branch stopped the loser.
  - The two branches give different reasons (`gate.py:286` "already used (single use, case 10)" vs `gate.py:299` "single-use ledger already holds it"), so this could be counted, but it wasn't.
  - The README and G3 say the copies acted "at the same moment". In the run log, the loser's page lookups come after the winner's consume and write (`gate/audit.jsonl` records 10–13).
- **Fix:** Count the reason strings across the 15 runs and report how many times the atomic call decided. Change "at the same moment" to "started together".

### R7: medium. The register's inventory and retention leave files out
- **Where:** `REGISTER.md:42, 50`; `claims.json` G7; `js5/retention.py:61, 73`.
- **Defect:**
  - `evidence/js5/controlled-failure/w3-copy/gate/` holds copies of `decisions.jsonl` and `audit.jsonl`, which name Shreyash and REGISTER labels personal. They are inside the folder, unlabelled, and no cleanup covers them.
  - REGISTER says scratch copies live "outside the folder… not kept".
  - The "90 days" for proposals depends on `gate/archive/`, which nothing creates. `cleanup` never scans `evidence/`, `gate/proposals/`, `gate/review/` or `data/`.
  - G7's gap list names none of this.
- **Fix:** Add rows for `evidence/` (including w3-copy), `data/` and `gate/proposals` and `gate/review` with their real deletion status, and add them to G7's gap.

### R8: low. The brief's success state promises more than the code enforces
- **Where:** `packet/brief.md:22–27` vs `packet/action-surface-map.md:23–27`.
- **Defect:** The brief says a tracker row exists "only if" the gate's conditions held. The action-surface map admits anyone, including Claude Code, can append rows, and `verify` would not notice.
- **Fix:** In the brief, change "only if" to "a row written by `js5 act` exists only if", and link the gap.

### R9: low. One of the "8 of 8" checks cannot fail on a double use
- **Where:** `tools/check_single_use.py:65–66`.
- **Defect:** It globs one exact filename, so the count is always 0 or 1. The W3 run confirms it: the yes was used twice and this check still passed. The checker also relies on `consume` and `act` records written by the gate itself, so it is less independent than claimed.
- **Fix:** Say this check only shows the ledger entry exists, and count 7 real checks, or drop it.

### R10: low (needs `git log` to confirm). The time APPROVAL.md says it was written conflicts with the README
- **Where:** `APPROVAL.md:3` "about 03:10 EST" vs `README.md:143–144` (APPROVAL committed 02:58 at `0e8e8f5`; tests 03:04).
- **Defect:** As stated, APPROVAL.md was written after the tests, which contradicts "the gate came first".
- **Fix:** Check `git log --format=%ci 0e8e8f5 6dfa2a2` and correct whichever time is wrong.

**Not reviewed:** I had no shell in this read-only session, so I did not run the tests, the check scripts or `git log`. Commit times and the "361 tests / 15 of 15" figures are unverified. I also did not read `js5/canon.py`, `js5/register.py`, `tests/js5_wrong_versions.py`, the bodies of `tests/test_js5_gate_more.py`, `test_js5_register.py` and `test_js5_stage.py`, or `SOURCES.md`.
