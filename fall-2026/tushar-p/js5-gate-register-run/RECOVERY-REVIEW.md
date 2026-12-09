# JS5 recovery review

Tushar Patel · INFO 7375 · December 8, 2026

I accept the recovery at `0973fc26` for the five-posting review from the saved December 4 data. G5 now catches all seven Notion cases. The independent check agrees, and the isolated cases C09 and C10 still refuse for sponsorship. The valid sponsorship control and the BIN example now match their original labels. [Amendment](APPROVAL-AMENDMENT-1.md) · [Recovery results](evidence/recovery/RECOVERY.md)

| Choice | My decision |
|---|---|
| **R1. G5’s 200-character gap** | **Accept for JS5.** Looking for the whole requirement in one sentence is reasonable. The 200-character limit is a practical cutoff. I have no evidence that 200 is the right number. Longer clauses and requirements spread across sentences are untested. |
| **R2. Splitting after `U.S.`** | **Accept with a known limit.** The change fixes the control and still splits `in the U.S. Our offices`. A capitalized word can also continue the same sentence, as in `U.S. Employment Authorization`, so I will list that case as unchecked. |
| **R3. Masking `Visa` in payment-network sentences** | **Accept for this run and record the gap.** This fixes the Stripe BIN example. The test for a posting with both kinds of wording does not settle what happens when `Visa` starts a real immigration clause in the same payment-network sentence. That exact case goes in Not checked. |
| **R4. Country list and office prefixes** | **Accept.** `7292520` should escalate because the location text includes the US while the office field points to Canada. A prefix like `IN-` or `CA-` is too ambiguous to settle location on its own. When G3 fails and the office points outside the US, the fields agree and eligibility still fails. The fixed list can miss other spellings and formats. |
| **Missing office field** | **Accept the allow in this fixture.** I meant that the office field alone cannot settle location. `8128744` still had US cities in the posting and passed the other checks. If the location text also leaves US eligibility unknown, the agent should defer. A real conflict still needs escalation. |
| **Optional rerun errors** | **Accept as recorded.** The optional run completed 21 cases and hit three runner ID collisions. C09, C10 and C21 each have a valid targeted recovery result, so I do not need another rerun before this packet. I will keep the three errors visible and report the original **15/16** target-block score as scored. |

I accept the C21 scorer change. Its targeted rerun shows the replay refused, wrote nothing, and left the setup file untouched. The two natural gone cases also reached `status_gone` on saved 404 evidence. Both had eligibility failures too, so I will report them outside the core rate and give neither credit as an isolated status test.

## Not checked for sign-off

- The corrected check’s **50/50** is a development-set score. The recovery used these rows, so I have no independent estimate of how it does on new posting text.
- All five live picks appeared in C01, C16, C13, C04 and C14. Their separate allows are fixture results. I still need to review the combined packet and its saved evidence.
- I have not checked longer or cross-sentence G5 clauses, uppercase continuations after `U.S.`, a real `Visa sponsorship` clause in the same sentence as payment-network wording, or location formats outside the country list.

I will use the recovered build to make a fresh packet. I will check the five rows, the observation dates, the sponsorship notes and the destination before deciding whether to type `APPROVE` with the new fingerprint.
