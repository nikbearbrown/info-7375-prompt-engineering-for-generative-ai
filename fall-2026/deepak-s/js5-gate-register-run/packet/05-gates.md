# 05 Gates

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**The approval gate.** [APPROVAL.md](../APPROVAL.md#2-the-approval-predicate) "What must be true for an approval to count" defines it:
- a yes binds the proposal's fingerprint, scope and expiry;
- only I may give it;
- it stops counting on any change, expiry, a newer run, a failed fresh lookup, or a revocation.

**Verdicts.** REFUSE, DEFER and ESCALATE are defined in [APPROVAL.md](../APPROVAL.md#4-refuse-defer-escalate) "goes to the university career services office, a human".

**What cleared it on day 3.**
- I recorded APPROVE for the day-3 proposal ([approval record](../approvals/approvals.json) "Deepak Kumaran T S").
- The gate run just after the approval returned APPROVE, but it reused the lookups taken before the approval: it names the 20:58:32Z lookups file, [gate output](../proposals/20261213T205808Z-v1/gate-after-approval-check.json) "lookups-20261213T205832Z.json", and its after_approval field is false. TA review 1 found this. The gate now defers any item whose lookup is older than the approval, when run with --after-approval.
- The real pre-action check ran at 22:09:02Z with fresh lookups taken after the approval, and returned APPROVE for all 3 items: [pre-action check](../proposals/20261213T205808Z-v1/gate-pre-action-fresh.json) "approved by Deepak Kumaran T S at 2026-12-13T21:01:57Z".

**What the gate refused.**
- A SEEDED copy with one title changed: [gate output](../proposals/SEEDED_changed_20261213T205808Z-v1/gate-old-approval.json) "fingerprint mismatch: approvals name d050bba131b7" ([demo](../evidence/phase3/fingerprint_demo.txt) "fingerprints differ: True").
- The same proposal after a SEEDED closure: [trigger](../evidence/phase3/controlled_failure_trigger.txt) "closed after approval: fresh lookup HTTP 404". The closure was injected as one replaced network response, below policy.check() and the gate's own URL builder: [where it was injected](../CONTROLLED_FAILURE.md#notes-added-after-the-review-finding-f3) "the transport raised HTTP 404 with the captured body instead of opening a connection".

**"Not yet" and "this needs someone else" (added after the review, finding F7).** The day-3 proposal had 3 items against a budget of 5, and filter v1 rejects every authorization posting before the gate. So the real day-3 run returned only APPROVE and REFUSE. To show the other two verdicts, scripts/verdicts_demo.py built two SEEDED proposals from real postings, did real fresh lookups (all HTTP 200) and called the gate with no approval records:
- DEFER: the 3 real day-3 items with a budget of 2. The third item was [deferred](../evidence/phase4/verdicts_demo.json) "over the attention budget (2); deferred to the next review, not approved", and the approved list stayed empty.
- ESCALATE: the real day-2 posting lever:palantir:0a838e66 got [ESCALATE](../evidence/phase4/verdicts_demo.json) "goes to university career services (a human); the agent sends nothing", from its clearance text.
- Unit tests check the same paths: [test_gate.py](../tests/js5/test_gate.py) "def test_queue_over_budget_is_deferred_never_auto_approved" and [test_gate.py](../tests/js5/test_gate.py) "def test_authorization_item_escalates".
- Limits:
  - In the real pipeline, ESCALATE is reached only through the evaluation runner, which runs every check on every item. A posting that filter v1 rejects never reaches the gate.
  - Predicate 5 (the attention budget) counts items. It cannot check that I actually read each posting.
  - The demo passed an empty approvals list. With the committed approvals file, the DEFER demo proposal comes from the same collection run as my approved one, so it would be refused as a fingerprint mismatch instead. Before the fix in TA review 1, any approval for any run had that effect, so DEFER "no approval yet" could not be reached in real use. A test now covers an approval for another run: [test](../tests/js5/test_gate_ta_review.py) "def test_approval_for_another_runs_proposal_does_not_refuse_this_one".

**Proof the gate's tests bite.** 17 wrong versions were patched in, 9 from the brief and 8 added after the TA reviews, and each was caught: [mutation check](../evidence/mutants/mutation_check.txt) "wrong versions: 17, caught: 17".

**Earlier gates reused.**
- JS2's loop gate (exits, budgets, repeat rule): [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#3-repeat-rule) "Any further identical fetch in the same run is refused".
- JS3's abstention gate: [JS3 FILTER.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md#4-abstention-when-the-agent-must-say-i-cannot-tell) "instead of keep or reject when".
