# Evidence — Job-Search Agent 5

*Packet document 7 of 10 (Chapter 15). Written after the supervised run, the gate, the evaluation and the controlled failure. Drafted by Claude Code on 2026-12-13 from the committed records; the decisions it reports are mine.*

**How to read it:**
- Each claim carries a citation such as [C10]. It points to [the claim-to-evidence graph](../claims/CLAIM-GRAPH.md), which names the exact record and the value in it. [`claim_graph_check.py`](../claim_graph_check.py) re-reads every record, and its output is in [`checks/claim-graph-2026-12-13/`](../checks/claim-graph-2026-12-13/).
- A citation written [Cnn: unsupported] marks a claim that **no record supports**. It is listed so it is not mistaken for a result.
- **Labels:**
  - **LIVE:** the fresh run of 2026-12-12;
  - **HISTORICAL:** observed in JS4;
  - **SYNTHETIC:** constructed, or run on copies.

## 1. The order of the work

The order is the evidence that each decision came before the thing it governs. Each line below is checked against git's history:
- **Predictions, then policy, then code:** my FRICTIONAL predictions came before APPROVAL.md, and APPROVAL.md came before any gate code [C01]. The register and the six pre-run packet documents also came before the gate code [C02].
- **Proposal, then approval, then gate:** the live proposal was committed before my approval, and my approval before the gate applied it [C12].
- **Labels, then scoring:** all 53 evaluation labels were mine, committed before scoring [C19].
- **Prediction, then trigger, then recovery:** my controlled-failure prediction and its tools were committed before the trigger, and the trigger before the recovery [C25].

Commit order shows the order of commits; I set their times on my own machine (pre-mortem PM16).

## 2. The supervised live run (LIVE, December 12)

- **The run:** one supervised LIVE run, observed at 19:24:54 EST with seed 20261212, reusing JS4's code at commit `afc7b424` [C03].
- **Anthropic:** 718 postings listed. 98 were new and 5 reappeared since JS4's last run; 52 in memory were no longer listed. Its worker made 11 requests [C04].
- **OpenAI:** 904 postings listed. 73 were new and 3 reappeared; 56 were no longer listed. Its worker made 1 request [C05].
- **Requests:** every one went to a URL on the JS4 allow-list [C06].
- **Removals:**
  - **Anthropic:** all 8 no-longer-listed postings that were looked up answered **404**, and the 2 control lookups answered 200 [C07].
  - **OpenAI:** it has no lookup endpoint on the allow-list, so its 56 missing postings are only "not listed". That they were removed is **not** shown [C36: unsupported].
- **JS4's independent checks (S12) passed:** no problems, and no negative claim contradicted. 3 Anthropic and 7 OpenAI negative claims were left unverified [C08].
- **A real shared-memory conflict occurred, and the stale write was rejected.** OpenAI wrote memory version 6; Anthropic's first write was refused as stale, and it rebuilt and wrote version 7 [C09].

Raw evidence: [`runs/js5-live-2026-12-12/`](../runs/js5-live-2026-12-12/), [`checks/js5-live-2026-12-12/checks.json`](../checks/js5-live-2026-12-12/checks.json), [`checks/js5-live-2026-12-12.console.txt`](../checks/js5-live-2026-12-12.console.txt).

## 3. The proposal (LIVE)

- **The whole listing was evaluated:** all 1,622 listed postings. **44 were proposed**, every one `review` and none `confirmed`; 1,577 were skipped and 1 escalated. 10 went to batch 1, and **34 were deferred** by the 10-item attention budget [C10].
- **Binding:** the proposal's fingerprint, recomputed from the file, is `f39a3a95d419…`. Its expiry is 19:24:54 ET on December 13, 24 hours after observation [C11].
- **What expiry means for the deferred postings:** I reviewed batch 1 only, so batches 2–5 stay `pending`. From the proposal's expiry they count as "expired unreviewed" (APPROVAL.md §5). They are neither dropped nor approved.

File: [`proposals/prop-js5-live-2026-12-12.json`](../proposals/prop-js5-live-2026-12-12.json).

## 4. My review and the gate (LIVE)

- **My decision:** I reviewed batch 1 against Priya's fictional résumé. My approval 1 decided all 10: **2 approve, 8 refuse**, bound to the proposal's fingerprint [C13].
  - **Approved:** "Machine Learning Infrastructure Engineer, Safeguards Research" (Anthropic) and "Applied AI Engineer, Codex Core Agent" (OpenAI).
  - **Refused:** the other eight.
  - **Reasons are not in the record.** The approval record holds decisions, not reasons. Before deciding, I read a Claude Code review that compared each posting's full saved text with Priya's fictional résumé. It was given in the session and is not saved in this repository, and it recommended the same 2 approvals. The decisions were mine; my reasons belong in [FRICTIONAL.md](../FRICTIONAL.md).
- **What the gate did:** it added the 2 approved postings to shortlist version 1, and refused the 8 with my decision as the reason [C14].
  - **Liveness (P7):** it made 2 HTTPS GET requests, one per board's listing, both to allow-listed URLs. An observer that records every request independently saw the same 2 [C15].
  - **Live when added:** both postings were in their boards' fresh listings when the gate added them, at 19:50 ET on December 12. Nothing has checked them since [C16].
  - **Nothing else changed:** the apply left JS1–JS4 byte-for-byte unchanged [C18].
- **The category stays unconfirmed.** Both shortlisted postings are `review`, and the shortlist file says a `review` entry is not confirmed and not eligible [C17].
- **Not shown:**
  - that Priya is eligible for either role [C37: unsupported];
  - who typed the approval command: `--confirm` binds the approval to the proposal version, not to a person [C35: unsupported].

Files: [`approvals/prop-js5-live-2026-12-12.1.json`](../approvals/prop-js5-live-2026-12-12.1.json), [`shortlist/approved.v1.json`](../shortlist/approved.v1.json), [`shortlist/log.jsonl`](../shortlist/log.jsonl), [`checks/gate-apply-prop-js5-live-2026-12-12/`](../checks/gate-apply-prop-js5-live-2026-12-12/).

## 5. The evaluation set (LIVE, HISTORICAL and SYNTHETIC)

**The measured result:**
- **Outcomes:** of 53 cases, the agent **skipped 33 (62.3%)**, proposed 17, **escalated 3** and deferred 0 [C20].
- **Agreement:** its outcome matched my label on **all 53**, with 0 disagreements [C21].
- **What the numbers describe:** the set is deliberately stratified, so they describe these 53 cases, not the run's 1,622 postings [C24].

**What the result does not show.** It does not show that the agent's judgments are correct [C38: unsupported]:
- **Dead postings dominate the skips.** 16 of the 33 skips are dead postings, decided on liveness alone. Without them, 17 of 37 cases were skipped (45.9%) [C22].
- **Agreement at the top of the queue hid a weakness.** The 10 "top of the queue" cases (H19–H28) all agreed as `propose`, yet they are the same 10 postings I reviewed in batch 1, where I approved only 2 [C23]. In this set, `propose` means "worth my review", not "suitable".
- **Most labels were not blind.** I wrote most of them with the agent's routing knowable: HOW-TO-LABEL named the agent's answer for H19–H28, the LIVE cases' `kind` is the agent's routing, and dead cases follow a stated rule. So the agreement shows my labels are consistent with the documented rules more than it tests them.
- **The weaknesses my review found are not cases in the set:**
  - seniority wording in the description, not the title ("to lead the technical direction");
  - a customer-facing role titled "AI Engineer";
  - JS3 scores driven by title, topics and location.

Nothing was tuned on this set. Files: [`evaluation/results.json`](../evaluation/results.json), [`evaluation/expected.csv`](../evaluation/expected.csv), [`checks/eval-score-2026-12-13/summary.md`](../checks/eval-score-2026-12-13/summary.md).

## 6. The controlled failure, PM1 (SYNTHETIC, on copies)

My prediction is in [pre-mortem.md](pre-mortem.md#the-controlled-failure-i-will-trigger), with its Results below it.
- **Order:** the prediction and the tools were committed before the one trigger [C25].
- **The change:** exactly one value changed, in a copy. Posting `anthropic:5364804008`'s location became "London, UK" [C26].
- **The changed copy:** the gate refused all 10 batch-1 items under P2 (fingerprint mismatch). It made 0 requests and wrote no shortlist version [C27].
- **The unchanged control:** at the same fixed time, the gate accepted my approval and added both approved postings [C28].
- **The independent checker** shares no code with the gate. It confirmed the mismatch before and after the gate ran, and again after the recovery [C29].
- **My fresh decision:** recorded in the changed copy only, and bound to its new fingerprint, it refused the changed posting [C30].
- **The recovery run:** that posting was refused by my decision. The other 9 stayed refused, because the stale approval still failed P2. Nothing was added [C31].
- **Nothing genuine changed:** neither the trigger nor the recovery touched the genuine proposal, approval, shortlist or config [C32].

Files: [`demo/controlled-failure/result.json`](../demo/controlled-failure/result.json), [`demo/controlled-failure/recovery.json`](../demo/controlled-failure/recovery.json), [`checks/pm1-trigger-2026-12-13/`](../checks/pm1-trigger-2026-12-13/), [`checks/pm1-recovery-2026-12-13/`](../checks/pm1-recovery-2026-12-13/).

## 7. Tests and planted wrong versions

- **The offline suite and the wrong versions:** [C33].
- **Independence:** a test checks that PM1's independent checker imports none of this project's modules [C34].
- **What passing tests mean:** they cover the cases the tests encode. They are not a proof about others.

## 8. What this evidence does not show

- **That Priya is eligible for any role** [C37: unsupported].
- **Who approved:** the approver's identity [C35: unsupported].
- **OpenAI removals:** that OpenAI's missing postings were removed [C36: unsupported].
- **That the evaluation proves correctness** [C38: unsupported].
- **That the shortlisted postings are still open now.** They were checked once, when they were added [C16].
- **A real employer changing a real posting.** PM1's change was planted in a copy [C26].

The rest of the packet:
- [brief](brief.md) · [data-boundary](data-boundary.md) · [action-surface map](action-surface-map.md) · [plan](plan.md) · [gates](gates.md) · [pre-mortem](pre-mortem.md) · **evidence** · [artifact](artifact.md) · [audit-note](audit-note.md) · transfer-reflection (to come, mine).
- Also: [APPROVAL.md](../APPROVAL.md) and [REGISTER.md](../REGISTER.md).
