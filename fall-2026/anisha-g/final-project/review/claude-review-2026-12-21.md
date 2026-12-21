1. The approval is not bound to anything the approver saw, so the fingerprint check cannot fail in the real flow.
   - Evidence: in js5/approve.py, `--approver` is a required command-line argument, supplied before the proposal is built or printed. The code then runs `appr = gate.approve(prop, a.approver, now)` and immediately `gate.decide(prop, appr, ...)` on the same `prop` object. The approval is also appended to state/approvals.jsonl before the decision, and it is appended even when the gate says REFUSE (row 1 of packet/05-gates.md).
   - Why it matters: APPROVAL.md §2–3 say a yes binds to "the exact shortlist" the person approved. Here the yes is given blind, and the fingerprint is computed from the object it is compared against, so it always matches. packet/05's column "What I saw … my action: approved all 4" describes a sequence the code does not have. No interactive confirmation follows the printed proposal.

2. "A fresh approval is always required after a failure" is a print statement, not an enforced rule. The gate would accept the old approval.
   - Evidence: tools/final_recover.py sets `g["fresh_approval_required"] = True` after `gate.decide` has run, and only prints a command. The recovered proposal is the approved narrowed proposal plus one posting minus that same posting. `fingerprint()` ignores the extra keys `recovered`, `narrowed_to` and `fingerprint`, so `fingerprint_now == fingerprint_approved`, and `gate.decide` returns APPROVE with the old approval (given fresh live records).
   - Contradiction: packet/03-action-surface-map.md lists this rule as "Enforced by tools/final_recover.py". Nothing in js5/gate.py, js5/approve.py or state/approvals.jsonl marks an approval as consumed or invalidated by a failure.
   - Why it matters: this is the same JS5 grader finding, fixed cosmetically.

3. The approver identity check is weaker than stated, and the approval store is writable by the agent.
   - getpass.getuser() reads the LOGNAME, USER, LNAME and USERNAME environment variables before the password database, so `USER=anishagaikar python3 -m js5.approve --approver Anisha …` passes on any account.
   - gate.decide only checks that `approval["approver"]` is the string "Anisha". Any code that builds that dict passes; final_trigger.py and final_recover.py call gate.decide directly with no login check.
   - Approvals are stored in state/approvals.jsonl, and `state` is in WRITE_DIRS (js4/policy.py). So the agent's own write permission covers the approval record.
   - Why it matters: packet/03 says "only Anisha" and cites the login check as the enforcement. The note "anyone at my unlocked laptop passes" understates the gap.

4. The controlled failure tests a stand-in report writer, not the agent's real report, and the "independent" check is set up by the same script that produces the claim.
   - The real report path in js4/run.py writes `"live": {"verdict": "supported", "check": "listed in today's board-list response"}` with no direct GET and no age limit. That is exactly the predicted failure (FAILURE_PREDICTION.md §1), and it is never run through js5/claimcheck.py.
   - Instead, tools/final_trigger.py writes a purpose-built "STALE writer". The same script writes the evidence file the claim points to (`live_records.json = live_at_appr + [real_404]`). The claim itself names which proposal and records file the checker opens (`c["proposal"]`, `c["live_records"]`), so a report chooses its own evidence.
   - The `all_live` branch never reads `c["value"]`. A claim of "not all live" against a 404 record would also come back CONTRADICTED.
   - The gate REFUSE on the constructed copy is overdetermined. The fingerprint changes because a posting was added, so REFUSE follows regardless of liveness.
   - Why it matters: "predicted, triggered, caught by an independent checker" is shown only for a failure built to be caught. The real failure mode remains in the production report.

5. The evaluation cannot really say no, and its headline numbers hide the one result that matters.
   - Held-out had 12 items, not the 15 the rule specifies (only 1 keep was available). Across both sets the agent kept 4 postings, and only 1 matched my keep labels: dev #7 kept correctly; dev #15 and #16 kept but must-skip; held-out #9 kept but must-skip. Precision on keeps is 1/4, and 0/1 on held-out.
   - "Agreement 10/12" and "skip rate 92% = my 92%" are driven by easy skips: 404s, French-language internships, senior roles.
   - No pass/fail threshold was written down before the evaluation.
   - The labels are not fully blind. make_heldout.py puts "NOT listed today; its own URL returned 404" in the row, which states the outcome for the gone rows.
   - Six of 12 rows were chosen by the filter's own score ("6 highest-scoring rejects"), so the sample is selected by the system under test.
   - "Before any tuning" is vacuous, since filter v1.2 was never tuned between the sets.
   - packet/07 concedes the sample is "too small to estimate an error rate", yet result.md reports rates to whole percentages.

6. The proposal that is gated is not the shortlist the loop produces.
   - js4/run.py S6 filters only `diff["new"]` (the 120 new postings) into out/dec21/shortlist.json.
   - js5/approve.py `build()` and js5/evaluate.py filter `today.values()`, meaning all roughly 1,700 listed postings. That is why the dec21 proposal contains "FP&A Analyst, Cloud Finance", a dec13 dev posting.
   - Why it matters: the human gate, the evaluation and the loop act on three different sets. The claim that the loop proposes a shortlist and the human approves it is not true of the code as written.

7. The must-skip list is the 32 evaluation labels, so the gate protects only postings already labelled, and the held-out labels feed the production gate.
   - Evidence: in js5/approve.py, `must_skip = {r["id"] for r in rows + rows2 if r["must_skip"]}` covers dev and held-out only.
   - Any new posting passes the must-skip rule automatically. Gate row 1 refused only because 3 of the 4 postings happened to be dev labels.
   - Using held-out labels operationally means "held-out" no longer means unseen by the system.

8. Several writes bypass the permission policy, contradicting packet/03 ("every JS5 write goes through it").
   - tools/make_heldout.py writes eval/heldout/candidates.md and candidates_ids.json with raw `Path.write_text` and `mkdir`. `eval/` is not in WRITE_DIRS.
   - js5/approve.py calls `Path(f"out/{a.run}").mkdir(...)` before any policy check. An `--run ../x` argument creates a directory outside the project.
   - `Policy(Path("."))` and all the relative paths depend on the current working directory, so the write root moves with wherever the command is launched.
   - I cannot see js5/io.py or js4/fetch.py, so I cannot confirm that io.write and fetch actually call the policy.

9. A fresh clone, or a rerun today, would not reproduce the evidence.
   - js5/claimcheck.py still reads `eval/candidates.md`, `eval/candidates.frozen.sha256` and `out/eval/result.json`. The final project moved these to eval/dev/, eval/heldout/ and out/eval/<set>/result.json, so `my_labels_skip`, `eval_count` and `eval_fooled` raise FileNotFoundError. Whether out/report/report.json uses those kinds I cannot see.
   - `check()` defaults to `datetime.now()`. Rerunning final_recover.py more than 2 hours after 06:27 turns the recorded "1 SUPPORTED, 0 contradicted" into CONTRADICTED, so the recovery evidence cannot be reproduced.
   - make_heldout.py and final_trigger.py need state/versions/seen.v0004.json, which logs/BUG_logs_dir_dec21.txt says was missing from the fresh copy and had to be copied in by hand.
   - That log already records two fresh-copy crashes (logs/ missing, memory versions missing).
   - logs/final_tests.txt claims "10 of 10 wrong versions caught" but shows only 1 of the 10 lines.

10. Gate rules contradict the written decisions or never apply at action time.
    - ESCALATE_TO is still "the university's international student office". APPROVAL.md §7 says that is wrong and that I decide, leaving the posting pending.
    - The WORK_AUTH regex `visa\b` matches the card network Visa, which appears in Stripe card-network and payments postings. This would cause false escalations; I cannot see posting texts to count them.
    - §2c says a yes stops counting if a job closes or 24 hours pass. No step consumes an approval later and re-runs the gate, and the agent has no act step. So expiry and the 2-hour live-check rule are only exercised in unit tests, never in the real flow, where the live check is always about 1 second old.