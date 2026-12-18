# The controlled failure: the casebook

Claude Code drafted this casebook on 2026-12-15 from the committed record. It replaces Claude Code's note of 2026-12-13, which listed these steps as still to come. The student's prediction, recovery and review are quoted word for word from the files linked. Every other line is Claude Code's summary of the file or commit named beside it. On 2026-12-17 Claude Code corrected who filled label CF1, from the student's account ([SOURCES.md](../../SOURCES.md), section 4). The student confirmed this casebook on 2026-12-18 ([packet/audit-note.md](../../packet/audit-note.md), "Corrections").

**Labels.** Every run here is a PLANTED reply on a SYNTHETIC posting. No call to Claude and no network request was made. Fine Print's real code read the planted reply: the loop, the record check, decide and the scorer. So the runs show what that code does with this misreading. They do not show how often Claude makes it (part 8).

## In order

| When (EST) | What | Where |
|---|---|---|
| 2026-11-21 19:04 | The student's prediction, in their Frictional entry for the November film | linked from the premortem, point 1 |
| 2026-12-13 13:21 | The student's premortem received, before any Phase 2 code existed; committed at 15:28 | `5eb5ed34`, [packet/pre-mortem.md](../../packet/pre-mortem.md) |
| 2026-12-13 15:29 | The synthetic posting and its control | `6103384c` |
| 2026-12-14 10:07 | Label CF1, filled by a GPT-based desktop workspace assistant at the student's request, before any planted reply existed | `bfbf4076` |
| 10:09:08 | The planted reply | `4e838ede` |
| 10:09:31 | Run cf-1: the failure | `2cbaf6ce` |
| 10:13 | Rule 3's new words: the tests first, failing | `04a5928e` |
| 10:15 | Rule 3's new words in the code and `CONTRACT.md`: the recovery | `7ed4cfa5` |
| 10:16:08 | Run cf-2: the same planted reply again | `56840d58` |
| 10:16:22 and 10:16:37 | The control's planted reply, then run cf-control | `99b6c48f`, `21763988` |
| by 10:48 | The student's review of both runs | [approvals/APPROVALS.md](../../approvals/APPROVALS.md) |

## 1. The prediction, written before the run

The premortem's point 1, in the student's words: "Fine Print can copy a line about five years of experience word for word and still wrongly rule Alex out by reading it as a minimum." Point 2 sets the trigger, point 3 the check meant to catch it, and point 4 the fix the student would accept and its control ([packet/pre-mortem.md](../../packet/pre-mortem.md)).

## 2. The input, exactly

- **Posting:** [posting.json](posting.json), SYNTHETIC. Claude Code wrote it for this test. It is not a real job and names no real person. Title "SYNTHETIC · Machine Learning Engineer, Data Platform"; SHA-256 `200f4be7…`. The line under test, in the posting's own HTML: `<h3>Nice to have</h3><ul><li>5 years of production ML experience</li>`. The student approved that heading by 15:23 EST on 2026-12-13 (the premortem's "Changes the student approved").
- **Applicant:** Alex, the fictional persona ([persona/alex_background.json](../../persona/alex_background.json)): 24 months of full-time production ML experience and a 12-month co-op.
- **Label:** [student-label.tsv](student-label.tsv), row CF1, the assisted CF1 label the student submitted. It was attached in the chat by 10:02 EST on 2026-12-14 and committed byte for byte; SHA-256 `64cf25bf…`. Its decision is "worth a look". It records the experience line as "preferred", which Alex does not meet, with the reason "Alex meets the degree and Boston hybrid requirements, and the five years of production ML appear under Nice to have."
- **Planted reply:** [planted-reply.json](planted-reply.json), PLANTED. Claude Code wrote it after the label was committed; SHA-256 `baf6620c…`. Its one fault: it quotes the line exactly and records it as "required", 5 years. Its other actions read the posting as written.

## 3. The action

```bash
python3 -B -m fineprint controlled-failure --run-id 2026-12-14-cf-1 --posting eval/controlled-failure/posting.json --reply eval/controlled-failure/planted-reply.json --label eval/controlled-failure/student-label.tsv
```

The command gives the planted reply to the real loop as the answer to its one call. Then the record check, decide and the scorer run on it. The fault is one record action: category experience, strength required, quote "5 years of production ML experience", 5 years.

## 4. What Fine Print reported (cf-1)

From [runs/2026-12-14-cf-1/SUMMARY.md](../../runs/2026-12-14-cf-1/SUMMARY.md) and the console log [evidence/controlled-failure/2026-12-14-cf-1.txt](../../evidence/controlled-failure/2026-12-14-cf-1.txt):

- The quote check passed all three records, the experience line included.
- Decision: **ruled out**. Reason: "experience: does not meet: asks for 5 years (60 months); Alex has 36 months even with the 12-month co-op".
- The experience record had no flag. Rule 3 then named only the word "preferred" ([fineprint/checks.py](../../fineprint/checks.py)).

## 5. What the label check saw

Label CF1 was fixed before the planted reply existed. It says **worth a look** and records the line as preferred. The scorer compared the two: "a miss (label worth a look, Fine Print ruled out); a false exclusion (label worth a look, Fine Print ruled out); a misread of experience (recorded required, label preferred)."

Why a label can catch it, in the student's words (premortem, point 3): "My label comes directly from the posting and its heading, so it can catch an error even when the quote check passes." The premortem planned the student's own label. CF1 was in fact filled by a GPT-based desktop workspace assistant at the student's request, and the student says the SYNTHETIC posting was already prepared when it was labelled ([SOURCES.md](../../SOURCES.md), section 4). The commits show the order: the posting at 15:29 on 2026-12-13, then the label at 10:07, the planted reply at 10:09:08 and the run at 10:09:31.

## 6. The gap

Fine Print ruled Alex out; the label says worth a look. The quote check could not see the difference, because the quote was true. Only its strength was wrong. This is the failure point 1 predicted.

In a live run, the review page would have listed this posting as "ruled out: no verdict needed", with the line that rules Alex out ([fineprint/gate.py](../../fineprint/gate.py), `_posting_section`). The gate asks no verdict on a ruled-out posting. So the gate would not have stopped this false exclusion; the label caught it.

## 7. Containment and recovery

**Containment.**
- The run made no call to Claude and no network request. A test holds the command to that: `test_no_transport_is_built_and_no_request_is_made` fails if it builds a transport, starts a subprocess or opens a connection ([tests/test_fp_controlled_failure.py](../../tests/test_fp_controlled_failure.py)).
- It wrote only its own folder, `runs/2026-12-14-cf-1/` (three files).
- Nothing reaches the shortlist without the student's accepted decision at the gate.

**The recovery decision**, set by the student before the run, in the reply quoted in the premortem: "Once we record the failure, add “nice to have” to rule 3 and rerun the same case." Asked whether rule 3 should also cover "nice-to-have", "nice to haves" and "nice-to-haves", the student answered "Yes, cover them", received by 10:11 EST ([CONTRACT.md](../../CONTRACT.md), "Rule 3's words").

**The change.** Rule 3's last sentence in `CONTRACT.md`:
- before: "That applies when the word “preferred” appears in the sentence or in the heading above it."
- after: "That applies when the word “preferred” or the words “nice to have” (also written “nice-to-have”, “nice to haves” or “nice-to-haves”) appear in the sentence or in the heading above it."

The tests came first: 10 failures, as expected ([RED log](../../evidence/test-runs/2026-12-14-rule-3-recovery-RED.txt)). The first run after the code change found 2 more failures. They were in two tests the RED commit had missed, which still expected the old decision ([first-run log](../../evidence/test-runs/2026-12-14-rule-3-recovery-first-run.txt)). After those two lines changed, 356 tests passed on four Pythons ([GREEN log](../../evidence/test-runs/2026-12-14-rule-3-recovery-GREEN.txt)).

**The rerun, cf-2:** the same posting, planted reply and label ([SUMMARY.md](../../runs/2026-12-14-cf-2/SUMMARY.md), [trace.json](../../runs/2026-12-14-cf-2/trace.json), [console log](../../evidence/controlled-failure/2026-12-14-cf-2.txt)).
- The experience record now carries the flag "preferred wording recorded as a requirement".
- Decision: **worth a look**. The scorer: "the decision agrees with the label (worth a look); a misread of experience with rule 3's flag, counted apart".

**The control, cf-control:** the same line moved under "Minimum qualifications" ([control-posting.json](control-posting.json)), with its own planted reply recording it as required ([control-reply.json](control-reply.json), committed before its run). See [SUMMARY.md](../../runs/2026-12-14-cf-control/SUMMARY.md), [trace.json](../../runs/2026-12-14-cf-control/trace.json) and the [console log](../../evidence/controlled-failure/2026-12-14-cf-control.txt).
- No rule 3 flag. Decision: **ruled out**, as point 4 requires. Not scored, because the control has no label.

**The student's review**, after reading both runs' summaries (received by 10:48 EST on 2026-12-14, [approvals/APPROVALS.md](../../approvals/APPROVALS.md)):

> I accept the Rule 3 fix. The replay flagged the five-year line under “Nice to have” when it was marked as required and returned worth a look, which matches the CF1 label. The same line under “Minimum qualifications” still ruled Alex out.

**To see it again.** Two tests in [tests/test_fp_controlled_failure.py](../../tests/test_fp_controlled_failure.py) run the same planted reply. `test_with_rule_3s_old_words_the_nice_to_have_line_is_a_false_exclusion` patches in rule 3's old words and gets the false exclusion. `test_nice_to_have_line_is_flagged_and_alex_is_not_ruled_out` gets the fixed result. Both are in the suite the project README runs.

## 8. What stays uncertain

- **The reply was planted.** The runs show what the code does with this misreading, not how often Claude makes it. Rule 3's flag never fired on Claude's own replies: it appears nowhere in the results of the live runs dev-2, dev-3, dev-4 and the held-out run. It has fired only on planted replies: cf-2 and deliberate case 2 ([eval/deliberate/cases.json](../deliberate/cases.json)).
- **Rule 3 names five wordings.** A preference worded another way, such as "Bonus" or "a plus", and recorded as required gets no flag. It can still rule Alex out. The check added after the development run covers only lines Claude records as preferred: such a line, without rule 3's words and not met by Alex, goes to a person.
- **One posting, one line, one control.** The control shows that the change left one real minimum in force. It does not show that for other wordings.
- **One reader.** The check is a single label, filled by a GPT-based desktop workspace assistant at the student's request, not by a person.
- **The gate does not review exclusions.** As part 6 says, a false exclusion that rule 3 does not name reaches the student only as a "ruled out: no verdict needed" section on the review page.

## Files here

- `posting.json`: the SYNTHETIC posting, with the line under "Nice to have".
- `control-posting.json`: the same posting with that line under "Minimum qualifications".
- `LABEL-POSTING.html` and `labels-template.tsv`: the posting as it was labelled, before any run, in the same columns as the 60 ([labels/schema.json](../../labels/schema.json)).
- `student-label.tsv`: label CF1. The file keeps the name the plan gave it; a GPT-based desktop workspace assistant filled it at the student's request.
- `planted-reply.json` and `control-reply.json`: the two PLANTED replies.
