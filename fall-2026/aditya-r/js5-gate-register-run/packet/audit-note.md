# Audit note: predictions, the review, judgments, the Gap Account, and the sign-off

*Packet document 9 of 10. Its job: record predictions **before** the critique; record the reviewer's actual findings; judge each one, with located evidence; say what this kind of reviewer could never reach; and end with the sign-off.*
- **Reviews:** the whole packet, from the [brief](brief.md) to the [transfer-reflection](transfer-reflection.md).

## 1. Predictions, before the review (Claude Code, 2026-12-10)

- **When they were written:** before any reviewer saw the packet. The commit that adds this section comes before the commit that adds `review/`; see [SOURCES](../SOURCES.md).
- **Who made them:** Claude Code. Aditya did not make them.
- **The reviewer they are about:** a separate Claude Code agent (another instance of the same model family), reading the frozen candidate packet. It will not be shown these predictions.

| # | Predicted finding (location) | Why I expect it | I expect it to be… | This prediction is wrong if… |
|---|---|---|---|---|
| AP1 | **Same-author dependence.** The frozen eval expectations, the screen and the checker are all Claude Code's ([APPROVAL.md §13](../APPROVAL.md#13-the-evaluation-set-written-to-embarrass-the-proposal); [`js5/checker.py`](../js5/checker.py) docstring; [pre-mortem PM-9](pre-mortem.md)). So "17/19 agree" and "independent check" are weaker than they read. | it is the most visible structural weakness, and it is already admitted | **genuine**, already acknowledged | the reviewer accepts the checker as independent without comment |
| AP2 | **Seam, artifact ↔ eval set.** The [artifact](artifact.md) presents covered items as "worth Priya's reading time", while eval row P05 shows the screen includes a non-engineering job ([evidence §4](evidence.md#4-the-frozen-evaluation-set)). A covered item therefore carries no fit guarantee, and the artifact should say a human read is what makes it one. | it relates two documents that each look fine alone | **genuine** (partly addressed: the artifact's "does not say" list never mentions P05) | the reviewer does not connect P05 to the artifact or the brief |
| AP3 | **The recovery is a revert.** The controlled-failure "correction" only removes the planted reader ([`evidence/controlled_failure/README.md` §7](../evidence/controlled_failure/README.md#7-containment-and-recovery)). | a skeptical reader attacks "recovered with review" first | **genuine but already disclosed**: I would defend it with §7's "honest limit" | the reviewer calls the recovery substantive, or misses it |
| AP4 | **Unmeasured numbers presented as design.** The 7-day expiry and the budget of 5 are assumptions ([APPROVAL.md §4](../APPROVAL.md#4-expiry-and-timezone), [§11](../APPROVAL.md#11-attention-budget)). The expiry argument uses churn rates from one board (Databricks). | the numbers are argued, not measured | **genuine, minor** | the reviewer treats them as measured, or does not mention them |
| AP5 | **Seam, REGISTER ↔ the gate.** The decision record has no authentication: anyone can write `"reviewer": "aditya-r"` ([APPROVAL.md §7](../APPROVAL.md#7-how-a-decision-is-recorded)), yet [REGISTER §2](../REGISTER.md#2-owners-who-decides-who-can-pause) makes Aditya "the only reviewer". The authority is a convention, not an enforced control. | it connects two artifacts; acknowledged in §7, but not in the register | **genuine**; acknowledged in one place, not the other | the reviewer finds the authority claim adequately qualified in both |

**One prediction I expect to be a false positive** (stated so that it can fail):
- **AP6.** The reviewer will claim that the eval skip rate (52.6 %) and the screen's skip rate (78.9 %) are inconsistent, or cherry-picked.
- **Why I expect that to be false:** they have different populations, and both are reported with their denominators in [evidence §5](evidence.md#5-the-production-run-the-real-proposal).
- **This prediction is wrong if** the reviewer does not raise it, or raises it and is right about a flaw I missed.

## 2. The review

*To be filled from the actual review output, which is preserved verbatim in [`review/`](../review/).*

## 3. Findings, judgments and responses

*To be filled.*
- **The findings:** the reviewer's, listed with IDs and evidence locators.
- **Genuine or false positive:** **Aditya's judgment**, from his reply.
- **The responses:** revise, defend or acknowledge.

## 4. Predictions vs findings

*To be filled after the review.*

## 5. Gap Account

*To be filled after the review and Aditya's reply.*

## 6. Sign-off — Job-Search Agent 5

*To be filled only from Aditya's reply.*
