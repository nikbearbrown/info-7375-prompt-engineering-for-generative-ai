# audit-note — predictions, the review, my verdicts, the Gap Account, the sign-off

> Packet document 9/10. Sections 1, 3, 4 and 5 are mine. Section 2 is filled only after my predictions are committed.

## 1. My predictions, before any review [ARUNDHATI]
Three findings I expect a reviewer to make, each with a file location, why, and whether I expect it to be genuine or a
false positive. (Chapter 15: a prediction has to forbid something.)

> Pasted by Arundhati in chat, 2026-12-11, unchanged, committed BEFORE any review was run. Drafting help:
> I wrote them; ChatGPT edited the wording (2026-12-11; see SOURCES.md).

**Prediction 1 — Workplace keyword-context error**

* What: The reviewer will identify a workplace-classification edge case where the word "hybrid" refers to something other than a hybrid work arrangement. I predict the reviewer will find that the conservative `unknown` result is appropriate, rather than recommend changing the classifier to `hybrid`.
* Where: `tests/test_workplace.py`, particularly `KnownMiss` and the `stripe:8352150` case.
* Why: The posting uses "hybrid" in the context of code/no-code automations. The classifier's known miss is already documented in the tests.
* Genuine or false positive: Genuine. The keyword ambiguity is real; treating it as a workplace arrangement would be a false classification.

**Prediction 2 — API evidence limitation**

* What: The reviewer will be unable to establish the full remote-location options for `stripe:8039548` from the API record alone. I predict the reviewer will not be able to verify the live-page options using only the API evidence.
* Where: The Gap Account entry for the Stripe API/live-page discrepancy; the source/API record for `stripe:8039548`. The exact source filename still needs confirmation.
* Why: The API record exposes only `location: "US"` and `offices: ["US"]`, while the live page shows remote options in Canada and the United States.
* Genuine or false positive: Genuine. This is a limitation of the available evidence, not necessarily a classifier defect.

**Prediction 3 — Approval gate and stale approval**

* What: The reviewer will find that approval is tied to a specific proposal fingerprint, and that a changed proposal or unavailable posting cannot proceed using an earlier approval. I predict the reviewer will not find that an old approval automatically transfers to a new proposal.
* Where: The approval/decision implementation and its tests. I don't have the exact source filenames or line numbers from the information in this conversation, so don't invent them.
* Why: Your controlled-failure exercise showed that the old approval did not carry over to the recovered proposal, and the gate blocked action when the new fingerprint had no approval.
* Genuine or false positive: Genuine if the current implementation and tests still enforce this behavior.

**Prediction 3 decision (2026-12-11):** keep, unchanged (Arundhati, in chat: "Prediction 3 — KEEP"). The review was
launched a few minutes before this reply, on the same unchanged text, so no prediction was edited after the review began.

## 2. The review (Claude, read-only; model label and date recorded)

Claude Opus 5.5 (`claude-opus-5-5`), 2026-12-11 ~20:05 UTC, fresh subagent, did not see these predictions. Full report:
[01-claude-review-2026-12-11.md](../evidence/review/01-claude-review-2026-12-11.md "F1 (high)").

| id | finding (short) | reviewer confidence |
|---|---|---|
| F1 | a posting's text can change after approval and still be released (act checks liveness, not content) | high |
| F2 | released URL is not the checked URL; url-1 look-alike host gets through | high |
| F3 | C-WORKPLACE not independent; 216 → 1 overstates (unknowns, self-agreement) | high |
| F4 | controlled failure: posting was already dead before approval, not "after"; approve has no liveness check | medium-high |
| F5 | 85% skip rate mostly the no-pay defer rule; dead cases never reach the shortlist stage | medium |
| F6 | owner/terminal rule is trust, not enforcement; C5 recomputation only checks a string | medium |
| F7 | privacy: real F-1/CPT + Boston details in the public folder, persona is Rohan | medium |
| F8 | redirects not re-checked; "opt in" escalates; weak link phrases; G4 redundant | low |

## 3. My verdict on each finding (genuine / false positive, with the evidence I looked at) [ARUNDHATI]

> Pasted by Arundhati in chat, 2026-12-11, unchanged (evidence lines still to add):

| Finding | My assessment |
|---|---|
| F1 — Text change | Genuine |
| F2 — URL not checked | Genuine |
| F3 — Not independent / 216 → 1 | Genuine |
| F4 — Dead before yes | Needs timestamp verification |

> Final verdicts after my reproduction (`evidence/review/02-my-reproduction.txt`) and the timestamps, 2026-12-11:

| Finding | Verdict | Evidence I looked at |
|---|---|---|
| F1 | Genuine | reproduced it myself: an old yes released a posting whose text changed |
| F2 | Genuine | reproduced it myself: an unofficial host was released |
| F3 | Genuine | (my earlier verdict) |
| F4 | Partly genuine (chose option B: "timeline is right, but the gate still did what I predicted: blocked a dead posting") | 8421434 404 at ≤19:24:57; proposal 19:25:37; my yes 19:34:01 |
| F5 | Partly genuine (option A: "'mostly the pay rule' is overstated, but dead postings were never tested at the shortlist stage") | recomputed breakdown: 13/20 hit the defer rule; 16/20 still skipped without it; 0 dead cases passed the filter |
| F6 | Genuine limitation (option A: "a typed name isn't proof it was me") — also a Gap Account item | gate.py `record_decision` compares a string; run.py checks isatty |
| F7 | Genuine; chose persona wording, no history scrub (option A) | the 2 first-person lines reworded to the persona on 2026-12-11; older local commits keep the original wording |
| F8 | Genuine for "opt in" (reproduced) and redirects; G4 redundant and weak link phrases are minor and acknowledged (option A) | 02-my-reproduction.txt; collect.fetch uses urlopen (follows redirects) |

> F5–F8 picked by Arundhati from options Claude wrote in chat ("A, A, A, A"), 2026-12-11.

## 4. Gap Account — what a reviewer of that kind could never reach [ARUNDHATI]
For each gap: would a better prompt, a second run or more evidence close it (contingent), or does it need me (situated)?

> Draft pasted by Arundhati in chat, 2026-12-11, unchanged — a classification of the review's findings (the Gap Account
> proper, what the review could NOT reach, is still to write):

| Finding | Likely gap type |
|---|---|
| F1 | Implementation/evidence gap; requires code inspection and possibly a new test |
| F2 | Implementation/evidence gap; requires URL binding and redirect tests |
| F3 | Evaluation-method gap; requires better metrics and independent validation |
| F4 | Historical evidence gap; requires timestamps and records |
| F5 | Measurement gap; requires skip-reason breakdown |
| F6 | Enforcement gap; requires an actual identity/authorization mechanism |
| F7 | Situated privacy gap; requires your judgment about what personal data belongs in the project |
| F8 | Mixed; investigate each subfinding separately |

### Gap Account — what the review could not reach

> Pasted by Arundhati in chat, 2026-12-11. Items 2 and 5 reworded to the persona per my F7 choice (marked; rewording confirmed 2026-12-13); otherwise
> unchanged. ChatGPT helped write it (Arundhati, 2026-12-11; see SOURCES.md).

1. **Posting closure (stripe:8421434):** The review could establish that the posting returned 404 at the recorded time, but could not establish the actual reason for closure or independently reconstruct its full availability history. *Contingent* — additional historical evidence may help.

2. **Hybrid location suitability:** The review could identify San Francisco hybrid roles, but could not decide whether their location and attendance requirements fit ~~my~~ *the persona's (Rohan's)* Boston-based co-op search. *Situated* — requires my decision.

3. **Human approval:** The review could inspect the username and terminal check, but could not establish who physically entered the approval. *Situated/enforcement* — requires stronger identity controls to verify.

4. **Live page versus API:** The API-only review could not see remote-location information that the live Stripe page displayed for Canada and the United States. *Contingent* — an additional approved evidence source could close this gap.

5. **Personal suitability:** The review could inspect job requirements, but could not decide ~~my individual~~ *the persona's* F-1/CPT eligibility or make ~~my~~ *the* Northeastern co-op decisions. *Situated* — requires my judgment and, where necessary, university confirmation.

## 5. Sign-off → [SIGNOFF.md](../SIGNOFF.md "Sign-off")
