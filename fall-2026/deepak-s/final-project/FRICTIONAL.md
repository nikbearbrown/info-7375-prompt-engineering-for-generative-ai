# FRICTIONAL

The course asks for an honest log: what Deepak tried and what happened, what he checked,
changed or learned, what he accepted, changed or rejected from Claude, with links to commits,
prompts and tests.

## How these entries were written

On Dec 19, 2026, Deepak first skipped the episode choice: he picked all eleven pre-filled
episodes (tracker rev 619), chose "Narrow to 5 or 6" (rev 620), then answered "Skip" (rev 621).
Later that day he gave five accounts in his own words (revs 679 to 683), with this instruction:
"Use these five episode descriptions as draft accounts. Preserve them as my account, not as
claims that Claude independently verified my experiences."

So each entry has two parts:

- **Deepak's account**, verbatim from the tracker. Claude Code did not verify his experiences.
- **The record**, written by Claude Code from `TRACKER.html`, `git log` and the files, with
  dates. Where the record says something more exact than the account, both are left as they are.

Two episodes are on the pre-filled list and keep its names, with Deepak's names given under
them. Three are new, not on that list, and are added with their dates and tracker revs, as he
asked (rev 684): the answer path, H4 and H5.

## 1. The wrong bake-off cost, corrected

Deepak's name: "Bake-off cost correction". Pre-filled episode 10. Dec 17, 2026.

### Deepak's account (tracker rev 679)

- **I tried or expected:** I expected the proposed call budget to be based on an accurate estimate of the observed costs.
- **What I did:** I reviewed the cost calculation and compared it with the underlying figures.
- **From Claude, I accepted / changed / rejected:** Claude Code initially gave an incorrect figure. After the figure was corrected, I changed my cap decision from 43,000 to 25,000.
- **What I understand now, or still don't:** Cost decisions need to be checked against the actual measurements. An AI-generated estimate is not evidence until its inputs and calculation have been checked.
- **Next step:** Keep the corrected calculation and the reason for the revised cap in the project evidence.

### The record

- Decision "INFO 7375: the bake-off tool sends the S1 cap", Dec 17, 2026 (rev 519): the bake-off
  tool sends the S1 cap of 25,000 tokens, with no separate cap. It replaced his first answer
  that day, "Own cap 43,000".
- [`packet/plan.md`](packet/plan.md), contract 2: "His first answer, an own cap of 43,000,
  rested on my wrong statement that the tool still makes the 21,052-token call; he answered
  again once I corrected it." The 21,052 tokens came from Arm B's naming call, whose code was
  deleted in `6460df6`. Recorded in `1bbfef0` (rev 520).
- What Claude got wrong, as the record shows it: a statement about which calls the tool still
  makes, which set the worst case the cap was sized for.

## 2. Answer-path and cited part IDs

New, not on the pre-filled list. The account was given on Dec 19, 2026; the records it is
about date from Oct 30 and Dec 18, 2026.

### Deepak's account (tracker rev 680)

- **I tried or expected:** I expected answers to cite only valid parts of the figure.
- **What I did:** I reviewed the answer-path implementation and the evidence concerning the introduction of the part-ID enum.
- **From Claude, I accepted / changed / rejected:** I accepted the explanation that citations are restricted to region IDs and that line IDs cannot be cited. I also accepted the finding that the earlier unsaved answers must remain unknown.
- **What I understand now, or still don't:** A validation rule introduced later cannot establish what happened in earlier unsaved responses.
- **Next step:** Keep the historical uncertainty explicit and test future answers against the allowed part-ID list.

### The record

- Oct 30, 2026, 15:02 ET, `ecf5740`: the answer route. The schema did not list the allowed part
  ids, but code kept only ids of the figure's regions (`services/api/app/ask.py:204-206` at
  `ecf5740`).
- Oct 30, 2026, 18:03 ET, `4d32e47`: the schema's list of allowed part ids (`"enum": ids`)
  first appears.
- `eval/live/ledger.jsonl`: 242 answer calls (caller `ask`, model `muse-spark-1.3`) before
  `4d32e47`, all on Oct 30 between 15:22 and 17:59 ET, all HTTP 200. A ledger line keeps the
  question, not the answer. No Spark answer from that window was recorded: the six recordings
  from it are voice transcriptions (`fixtures/recorded/qa_ask_transcribe_*`).
- Today: the allowed ids come from the figure's regions (`services/api/app/ask.py:54-55`), the
  schema lists them (`:68`) and `final()` drops any other id (`:272`). Lines are kept apart
  from regions in the contract (`services/api/app/models/regions.py:166`, `:168`), so a line
  id cannot be cited.
- The same rule settled H4 on Dec 18 (entry 3).

## 3. H4 citation correction

New, not on the pre-filled list. Dec 18, 2026.

### Deepak's account (tracker rev 681)

- **I tried or expected:** I expected the tricuspid-valve answer to cite the valve line as supporting evidence.
- **What I did:** I reviewed the code explanation of how allowed cited IDs are constructed.
- **From Claude, I accepted / changed / rejected:** I changed the expected citations from the line ID to the two region IDs, `r5` and `r6`.
- **What I understand now, or still don't:** A line can appear in the prompt and be named in an answer without being an allowed citation ID.
- **Next step:** Keep expected citations limited to IDs that the schema actually permits.

### The record

- Dec 17, 2026 (rev 543): H4 first read "H4. Which valve lies between the right atrium and
  right ventricle? | expected: figure | cites: r5, r6, l1".
- Dec 18, 2026 (rev 546, "H4 drops l1"): "1. H4: drop l1." Recorded as answering "the check
  that only area ids can be cited (ask.py:54-55, :68)".
- Frozen that evening in `f1e4c39` (Dec 18, 19:52 ET):
  [`eval/heldout/model-questions.md:23`](eval/heldout/model-questions.md).

## 4. H5 point-symbol size issue

New, not on the pre-filled list. Dec 18, 2026.

### Deepak's account (tracker rev 682)

- **I tried or expected:** I expected the system to answer a question about the smaller-than-a-point-symbol pulmonary vein area.
- **What I did:** I reviewed what information actually reaches Spark in the prompt and image.
- **From Claude, I accepted / changed / rejected:** I accepted the finding that the tactile size flag is not passed to Spark and replaced the question with one supported by the supplied figure information.
- **What I understand now, or still don't:** Information present in the authoring or tactile representation is not necessarily available to the model.
- **Next step:** Build held-out questions only from information the model actually receives.

### The record

- Dec 17, 2026 (rev 543): H5 first read "H5. Which labeled pulmonary vein area is smaller than a
  point symbol? | expected: figure | cites: r12".
- Dec 18, 2026 (rev 547, "H5 replacement options"): recorded as answering "the check that the
  r12 flag is not sent to Spark"; he offered two replacements.
- Dec 18, 2026 (rev 551, "H5 is the semilunar version"): "H5. Which chamber is connected to the
  aortic arch by the semilunar valves? | expected: figure | cites: r14, r10".
- Frozen in `f1e4c39`: [`eval/heldout/model-questions.md:24`](eval/heldout/model-questions.md).

## 5. Gate B failed

Deepak's name: "Gate B touch accuracy". Pre-filled episode 6. Nov 4, 2026. Retrospective,
written Dec 19, 2026 from TRACKER.html and git log (the account itself was given on Dec 19).

### Deepak's account (tracker rev 683)

- **I tried or expected:** I expected the physical touch workflow to meet the four-millimetre accuracy goal.
- **What I did:** I carried out the 45-touch iPhone test on November 4.
- **From Claude, I accepted / changed / rejected:** I considered the corner-snapping proposal but kept it out of scope for this submission rather than claiming the failed test had been fixed.
- **What I understand now, or still don't:** The measured mean error was 7.93 mm, with a particularly poor result for target 9. One phone and one hand are not enough to establish general accessibility performance.
- **Next step:** Address the alignment issue and repeat testing with a documented protocol and broader participants and devices.

### The record

- `c54e789`, Nov 4, 2026, 18:45 ET: "Gate B: fail, mean 7.93 mm, median 4.0 mm, p95 25.77 mm
  over 45 touches on the iPhone" (rev 460). Data:
  `eval/gate-b/touch-test-2026-11-04T19-54-20-482Z.json`; summary:
  [`eval/gate-b/RESULTS.md`](eval/gate-b/RESULTS.md).
- Target 9 had the largest error: five touches, mean 27.41 mm, about 137 of the 357 mm summed
  over all 45 touches (from the per-target means in `eval/gate-b/RESULTS.md`).
- Whose touches: all 45 were his own hand (Deepak, Dec 19, 2026, rev 603: "Yes").
- The corner snap: "draft pull request 3, not built" (README, Limitations).
