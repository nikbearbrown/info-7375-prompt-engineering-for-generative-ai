# Independent packet review (Claude subagent, 2026-12-13 about 04:17–04:23 UTC, 11:17–11:23 p.m. ET December 12)

**Reviewer:** a fresh Claude subagent started from this Claude Code session. It got no conversation history.
- **What it got:** a `git archive` copy of `js5-gate-register-run/` at commit `a7b4d42`.
- **What was withheld:** `AUDIT.md` (so the owner's predictions couldn't steer it), `decisions.jsonl`, the JS4 originals, and the Git history.
- **Brief:** the assignment's Step 1–4 requirements. It was asked to rerun what it could and report findings by severity.

**Reviewer's report, condensed.** The wording is the reviewer's own, shortened. Each finding ends with a **"Claude check"** line. Those lines are the session's verification against the full checkout, not a verdict. The genuine / false-positive verdicts belong to Revan, in AUDIT.md.

1. **High: the only public evidence of a human review was written by AI.**
   - The first-person decision paragraph in `runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md` is listed in SOURCES.md:16 as drafted by the OpenAI assistant ("drafted the recovery notes"). The assistant also "checked the local approval record".
   - The log stores only the response time, so the ~5 min/card budget can't be checked.
   - The approval (04:05:45Z) came 58 s after the probe run started (04:04:47Z).
   - **Claude check:** the SOURCES wording is confirmed. The gate's log has no display timestamp (`_log` in js5_gate.py records `time` once, at decision). The review prompt was already open in another tab before the probe run started, so the 58 s gap is not the review time. But nothing in the packet shows that.

2. **High/medium: the packet can't show the F1 prediction was written before the run.**
   - PREMORTEM.md:3 still reads "Pre-run design, pending owner review".
   - before-v2.sha256 was regenerated after the first F1 run, and the relied-on run (03:58Z) is a rerun.
   - **Claude check:** in the full repository the PREMORTEM.md bytes are identical at `a1468f9`, `9a81f7c`, `e1657f4` and `a7b4d42` (sha256 prefix `c0d5f5397d22`). `a1468f9` predates the first F1 run (`9a81f7c`). So the prediction did come first. The finding stands for a packet-only reader, who has no Git history and no COMMIT_LOG.md. The "pending owner review" status line is stale.

3. **Medium: the checker ignores `reviewed_phrase` and `caveats`, and there is no trust anchor outside the folder.**
   - COMPARED (js5_independent.py:28) is `place, mode, status, fate, auth`.
   - If A07's phrase is nulled in snapshot.jsonl and both manifests are re-pinned, `check()` returns `[]` and a simulated yes is approved.
   - **Claude check:** confirmed in the code. This is a gap in Claude's implementation. Memory has no "reviewed phrase" field, and the phrase is hard-coded only in project.py. So the checker can verify a phrase that is present, but it can't notice one that has gone missing. The re-pinned-manifest attack is anchored only by Git.

4. **Medium: "independent" is partial.**
   - The same author wrote both scripts.
   - The gate calls the checker in-process and merges identical reason codes, so T2–T4 can't show which check caught the fault; only T5 runs it as a separate process.
   - A title edit is the easiest case to catch.
   - **Claude check:** confirmed. This matches my earlier mutation result: with the gate's own title check removed, F1 still passed through the checker.

5. **Medium: the fingerprinted policy text isn't the text that was adopted.**
   - The adoption line is dated December 12, but the wording was revised afterwards with "no new human clearance" (DESIGN_NOTES).
   - "Implementation details" in APPROVAL.md:5 is ambiguous compared with SOURCES.md:15.
   - **Claude check:** confirmed from the documents.

6. **Medium: the register is contradicted.** REGISTER.md calls `decisions.jsonl` personal and local only, and allows AI only sanitized material. SOURCES.md:16 says an OpenAI assistant "checked the local approval record".
   - **Claude check:** confirmed from the documents.

7. **Medium: the evaluation labels are AI-written and never confirmed.** They come from fixtures written by the AI but are called `human_label`. EVALUATION.md:3 still says "I need to confirm these labels". The seeded skip rate is exactly 3/6.
   - **Claude check:** confirmed. `human_label` is the field name in Claude's `probe_run.py`.

8. **Medium/low: missing pieces, and rules that can't fire in live mode.**
   - TRANSFER.md is missing and SIGNOFF is unsigned.
   - Live `review` always passes `pending=False`, and the CLI never asks for a reviewer, so `wrong_reviewer` can't fire.
   - The source rebuild runs before the fingerprint comparison, the reverse of APPROVAL.md's stated order; both reasons are still recorded.
   - **Claude check:** confirmed in js5_gate.py (`pending=False` at the review call sites; reviewer defaults to OWNER).

9. **Low: stale text, links whose targets don't say what the link claims, and other small issues.**
   - TEST_PLAN.md:17 "Only the first row ran to completion" predates the 86 passing tests, yet SIGNOFF links to it as coverage.
   - The APPROVAL.md:91 "[local decision log]" link goes to ACTIONS.md.
   - A RECOVERY_REVIEW.md was added afterwards to the earlier F1 folder.
   - The ET date label on the 03-58Z run could use a note.
   - verify_packet.py:42 queues with a simplified rule.
   - U1 has no record of being removed.
   - **Claude check:** confirmed. Partial exception: ACTIONS.md:9 does describe the decisions.jsonl writer, so that link points to a description of the log, not the log itself.

10. **Low: register gaps.** Retention says "after appeals" with no date. The JS3 MCP capture fix is unverified.
    - **Claude check:** confirmed from the documents.

**What held up (the reviewer's list):**
- The counts reproduce from snapshot.jsonl.
- verify_packet.py exits 0.
- before-v2.sha256 passes.
- f9b10a… recomputes from the rebuilt proposal. The clean and rebuilt proposals are byte-identical. The earlier run differs only in the policy hash, the altered copy only in the title.
- All simulations are labeled.
- 81 of 86 contract tests pass on the copy. The 5 failures need the JS4 originals.
- No network imports. The checker doesn't import the gate.
- SIGNOFF has 4 real "not checked" items.

**What the reviewer could not check:**
- the JS4 originals, so no `project.py | cmp`, and the checker couldn't run on real data;
- the private log, actual review time, and whether a human or an AI made the approval;
- the Git chronology;
- the audit note;
- JS3's SHORTLIST_ANALYSIS.md;
- whether the postings exist today.
