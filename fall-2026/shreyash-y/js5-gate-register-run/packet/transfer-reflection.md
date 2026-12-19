# Transfer reflection

*Shreyash's words, pasted at about 20:13 EST on 2026-12-13 after he judged the review's ten findings
([`inputs/answers-round4-2026-12-13.md`](../inputs/answers-round4-2026-12-13.md), sections 3 and 4),
copied unchanged. The evidence pointers under each part are Claude Code's. They link his sentences to the
records they rest on, and they are not his words.*

## What I will hand to an agent more readily, what I will keep practising, what stays mine

> I would now trust an agent more with collecting job postings and organizing evidence. I want to keep
> practising how to check that evidence and identify claims that are not supported. The final decision
> about what the agent can do and whether its results are good enough stays with me.

The evidence behind each part:

- **Collecting postings and organizing evidence.**
  - Day 4 evaluated 629 postings and skipped 626, each skip with a reason
    ([queue](../gate/review/20261213-day4-LIVE-4c91d50b32ba-queue.json)).
  - The evaluation set skipped all eight cases after the stage checks
    ([evalset](../evidence/js5/evalset-20261213T083154Z.md)).
  - The agent assembled the claim graph and the evidence index ([CLAIMS.md](../CLAIMS.md)).
- **Checking evidence and finding unsupported claims.** The review found claims stronger than their
  evidence, and Shreyash judged 9 of them genuine:
  - "cannot record a yes" (R1);
  - "fooled the JS4 agent" (R5);
  - "covered by test b11" (R6), which the branch count then disproved
    ([`race-branch-count`](../evidence/js5/race-branch-count-2026-12-13.txt)).

  His own first recovery review also cited the wrong result (R3).
- **What stays his.**
  - What the agent may do: A1, A2 and the register.
  - Whether its results are good enough: his yes on `4c91d50b32ba`, given in his terminal
    ([decision record](../gate/decisions.jsonl)).
  - The orphan claim "the two offered postings are good jobs for Alex" was removed because only he
    can judge it ([CLAIMS.md](../CLAIMS.md#removed-orphan-claims)).

**Restated at the end** (21:41 EST, [`inputs/answers-round6-2026-12-13.md`](../inputs/answers-round6-2026-12-13.md), "4. Transfer reflection"):

> I would trust an agent more with collecting and organizing information. I still want to practise checking evidence and finding mistakes myself. The final approval should always be my decision.

## The decision: narrow

> I would allow the agent to find, filter and prepare job proposals for my review. I would keep tracker
> writes disabled until the approval bypass is addressed and the atomic create is tested separately.
>
> The real run passed 8 out of 8 checks, but the review showed that some of our claims were stronger
> than the actual evidence. Applying, emailing and contacting recruiters will always stay outside the
> agent.

The evidence behind each reason:

- **"the approval bypass":** finding R1. Only `decide` checks for a terminal, and a direct call to
  `State.append_decision` is not blocked ([REGISTER.md section 2](../REGISTER.md#2-who-decides-who-can-pause-and-what-the-agent-may-never-do)).
- **"the atomic create is tested separately":** finding R6.
  - Since he wrote this, a test with the ledger read switched off was added at his request
    ([`tests/test_js5_review_fixes.py`](../tests/test_js5_review_fixes.py)). On fixture data, the
    atomic create alone let exactly one copy write in 15 of 15 races
    ([`race-noread-count`](../evidence/js5/race-noread-count-2026-12-13.txt)).
  - That is a fixture test, not a real run. Whether it meets his condition is his to say. Until he
    says so, tracker writes stay off under his decision.
- **"8 out of 8":** [`real-check.txt`](../evidence/js5/controlled-failure/real-check.txt). As he
  judged in R9 at 20:13 EST, only 7 of those 8 checks can detect a double use.
- **"stay outside the agent":** the never-list, which has no code path
  ([action-surface map](action-surface-map.md)).

**The decision, restated at the end** (21:41 EST, "3. Final decision — Narrow"):

> I approve using the agent to find, filter and prepare job postings. Tracker writes should remain disabled until the approval bypass is fixed. Applying and contacting recruiters stay with me.

**His final decision** (22:02 EST, [`inputs/answers-round7-2026-12-13.md`](../inputs/answers-round7-2026-12-13.md)):

> My decision remains narrow. I approve the final commit, GitHub push and assignment submission after the final checks and privacy scan. I do not approve full operation of the agent.

**How the narrowed use is enforced today.** Nothing in the code switches tracker writes off.

- No proposal is pending, so no tracker write can happen without a new proposal and a new yes typed by
  Shreyash.
- His decision is the control: he will not give a yes while it stands.
- A code switch, such as a register flag the gate reads, was not added. **Recorded as not done.**
