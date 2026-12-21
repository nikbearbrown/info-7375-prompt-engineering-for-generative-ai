# 6. Pre-mortem: Fair Rate

> **Authorship.** The **lead entry is Hemanth's prediction**, in his words, written before any code (Dec 17, 2026, recorded in [roadmap.md](../roadmap.md), D7). Claude Code (Opus 5.5) drafted the layout and the "other failures" table from its design review; that table is *(Claude's proposal)* until Hemanth accepts or changes it.
>
> **Status:** draft, before any code.

## Lead entry: the failure Hemanth predicts

> "The failure I expect is with the OCR itself and nothing more because the next part is just the calculation and checking against the rates csv" · "kWh misread, caught by kWh × price check".
> — Hemanth Rayudu, Dec 17, 2026

| | |
|---|---|
| **The failure** | OCR misreads the kWh on a photo of a bill |
| **Detection (an independent check)** | check 2: kWh × price must equal the supply charge, within $0.01. A misread kWh breaks the equation, because the charge is read separately |
| **Response** | Hemanth's rule 2, "flag it for me": the kWh is highlighted at Gate 2; the person fixes it from the bill image; the checks run again; the approval gets a new fingerprint |
| **Owner** | the person at Gate 2; Hemanth for the rule |
| **How we trigger it on purpose (Sat)** | a test-bill photo where the **supply line's** kWh is degraded so OCR reads a different number. The bill prints kWh on several lines, so the trigger must spoil the one the model reads |
| **Expected result** | check 2 fails → flagged at Gate 2 → fixed → re-check passes → the answer matches the answer key |
| **Residual risk** | if OCR misreads the kWh **and** the charge so they still agree, check 2 passes; only the person at Gate 2 catches that |

## Other failures the plan must handle

Drafted by Claude, **accepted by Hemanth on Dec 19**.

| Failure | Detection | Response | Residual risk |
|---|---|---|---|
| **A misread no arithmetic covers** (supplier phone or name). Seen in the Dec 17 spike: "1-800" read as "4-800" | the person at Gate 2, with the bill image beside the fields | fix at Gate 2 | a person who doesn't look closely |
| **Misleading success:** the quote is in the OCR text but the OCR was wrong | check 2 for the numbers; Gate 2 for everything else | the quote check is described honestly as "quote in OCR text" | as above |
| **Prompt injection:** hidden text on the bill telling the AI to say "no overcharge" | the model only fills a fixed form; code checks every number; the wording step never sees the bill | a tricky test bill is planted for this | the form's free-text fields could carry the injected text; they're shown as text, never acted on |
| **Stale prices:** a bill period not covered by `rate_table.csv` | S4 finds days with no price row | "can't verify", naming the dates | a price change not yet added to the table |
| **Text sent without approval** | the fingerprint check before the API call | the call is refused (policy violation) | none known |
| **Approval reused after a change** | Gate 2's fingerprint | the calculation is refused | none known |
| **Privacy exposure:** masking misses a name | Gate 1 shows the exact text | the person refuses | a person who doesn't read the text |
| **Duplicate or overwritten report** | the answer's hash is recorded; writes never overwrite | a new run id | — |
| **Budget runaway** (retries) | the 4-call, 2-redraft and 60-second caps | "over budget", or the template | — |
| **Evaluation grades itself** | answer keys come from a separate day-by-day calculation, plus at least 10 checked by hand | a mismatch is investigated, never tuned away | synthetic bills share our assumptions about layout and day counting |

## Links

- The rule that responds: [plan.md](plan.md), rule 2
- The gate that catches what checks can't: [gates.md](gates.md)
