# 4. Plan: one run of Fair Rate on one bill

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 17, 2026, from Hemanth's decisions in [roadmap.md](../roadmap.md): the C1 choice, D5, D6. The build schedule is in the roadmap; this file plans one run. Items marked *(Claude's proposal)* await Hemanth.
>
> **Status:** draft, before any code.

## Steps

Each step hands the next one its evidence, and writes it to `runs/<id>/`.

| # | Step | Who / what | After | Evidence written | If it fails |
|---|---|---|---|---|---|
| S1 | Read the bill | code: `pdftotext`, or Tesseract for photos; masks the account number, name and address | upload | file SHA-256, page count, OCR text (masked) | no text at all → "can't verify" |
| G1 | **Gate 1** | **the person** | S1 | the masked text shown, its fingerprint, the decision (approve, refuse, defer), the time | refuse → "refused"; defer → the deferred list (12 h) |
| S2 | Fill the form | Claude API (call 1): utility, rate class, dates, kWh, supplier name and phone, price, charge, each with its quote | G1 = approve, and the text matches its fingerprint | the prompt, the reply, the model ID, the time | bad reply → counts as a failed check (rule 1) |
| S3 | Check the form | code: the 6 checks | S2 | pass or fail for each check | → C1 |
| C1 | **Hemanth's fixed rules** | code | S3 fails | which rule fired | see below |
| G2 | **Gate 2** | **the person**: each field beside the bill image, flagged fields highlighted | S3 passes, or C1 flags a field | the fields shown, their fingerprint, the decision (approve, fix, defer, refuse) | fix → back to S3 with a new fingerprint (only the fixed field's quote flag clears; updated Dec 20 after the review, #4); defer → the deferred list; refuse → "refused" |
| S4 | Look up prices | code: `rate_table.csv` | G2 = approve | the price rows covering every billing day | days not covered → "can't verify" |
| S5 | Compare | code: Decimal arithmetic, split at price changes | S4 | supplier cost, basic service cost, difference → `claims.json` | — |
| S6 | Word the answer | Claude API (call 2): calculator numbers only | S5 | the draft | → C2 |
| S7 | Verify the numbers | code: every $ in the draft must be in `claims.json` | S6 | each number matched | → C2 |
| C2 | Redraft or template | code | S7 fails | — | redraft (at most 2), then the fixed template |
| S8 | Answer | code: the answer and how to switch back | S7 passes or template | the final answer and its hash | — |
| S9 | Delete the bill | code | S8 | a deletion record | — |

## C1: Hemanth's fixed rules (his words, Dec 17)

1. **A quote isn't in the OCR text:** "re-read once and if it repeats, flag it".
2. **kWh × price ≠ charge:** "flag it for me".
3. **A date problem:** "re-read once and flag it". If you confirm at Gate 2 that the dates really are outside the price table → "can't verify" (Claude's addition, accepted by Hemanth Dec 19).
4. **The utility isn't in Massachusetts:** "ask him if he is living in massachusetts". **Narrowed Dec 19:** the mover estimate was cut, so every non-Massachusetts bill ends "out of scope" with no number.
5. **A required field is missing:** "tell the user the field is missing and cannot do it" ("can't verify").
6. **No supplier is listed:** "you're already on basic service" (the 4-zone comparison and the cheaper offers were cut on Dec 19). Updated Dec 20 after the review (#3): if the model says "yes, on basic service" but the bill names a supplier, the fields are flagged at Gate 2 instead (Claude's fix, from the review's suggestion; Hemanth: "all real, agree with your suggestions").

## Budgets: Hemanth's D6

- **2 redrafts.**
- **4 model calls** per bill.
- **60 seconds** per bill, not counting time at the gates.
- Hemanth's reason: "becoz we dont wanna storm the model with multiple retries".

Consequences *(Claude's notes)*:
- After a re-read, only 1 redraft fits under the cap.
- If the cap is hit during wording, the template is used (accepted by Hemanth, Dec 19).
- The step cap that follows is **13**.

## Exits (one per run)

- **done**
- **already on basic service**
- **can't verify** (names the field or dates)
- **out of scope**
- **deferred** (expires after 12 h)
- **refused**
- **over budget** (names the budget)
- **policy violation** (names the refused action)
- **stopped** (the window closed, Ctrl-C, or a web-page gate left for 30 minutes; the bill copy is deleted). Added Dec 20; updated after the review (#12).

**The model can't end a run.** Only the code's exits can.

## Replanning triggers

- A failed check: C1 picks re-read, flag or stop.
- A fix at Gate 2: back to S3, with a new fingerprint.
- A draft with a wrong number: C2.
- One model call left: only the template path is allowed.
- A price row missing for some days: no replan inside the run. Stop, and Hemanth adds a cited row.

## Links

- The gates in detail: [gates.md](gates.md)
- What could go wrong: [pre-mortem.md](pre-mortem.md)
- The data each step touches: [data-boundary.md](data-boundary.md)
