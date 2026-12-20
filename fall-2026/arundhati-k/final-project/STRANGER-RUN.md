# Stranger run

**What the brief asks:** someone who did not help build it runs the project from the README on a clean machine. Who it
was, what they did, where they got stuck, and what I changed. If I could not find anyone, say so and describe how I
tested from a clean clone myself.

Who (name or role, with their permission): classmate in INFO 7375 (agreed 2026-12-18; role given by me, name not used)
When: only after the complete project is pushed, on the pushed commit (named below), so the run matches what I submit.
Commit they ran: `f4a63960`
Date and machine: 2026-12-19 (EST). Classmate's machine; operating system not yet confirmed. Python 3.15.2.
  *(Update, relayed by me 2026-12-19: macOS 26.7.3.)*
What they ran (exact commands they typed):

```bash
python3 -m unittest discover -s tests -t .
python3 eval/run_sponsor_eval.py --tag stranger
```

Where they got stuck: Not yet confirmed.
  *(Update 2026-12-19, classmate's words relayed by me, pasted verbatim by Claude Code:)* "I did not get stuck during setup or execution. Both commands ran successfully."
What I changed in the README or code (commit): No changes reported; awaiting confirmation.
  *(Update 2026-12-19, my text pasted verbatim by Claude Code:)* **What I changed in the README or code (commit):** Based on my classmate's feedback, I added a new "Reading the sponsor evaluation" section under Commands in the README. It explains where the evaluation reports are saved, why the filename uses the UTC date, and what precision, coverage, and wrong automatic matches mean. Claude Code drafted this section at my request after the stranger run, and I reviewed it. No code was changed because the classmate's tests and evaluation ran successfully. (this commit)

## Results reported by the tester (interim, 2026-12-19)

*My text, pasted verbatim by Claude Code (sent 2026-12-19, before 20:55 EST), placed into the fields above and below. The
tester's output file has been requested and is not yet in this folder.*

Automated tests:

* Result reported: 104 tests passed.
* Runtime: 0.335 seconds.
* Status: OK.

Sponsor evaluation:

* Reported output files:
   * `evidence/eval/sponsor-eval-2026-12-20-stranger.md`
   * `evidence/eval/sponsor-eval-2026-12-20-stranger.json`
* Precision, coverage, wrong matches, and D1–D5 results: awaiting output verification.
  Update — December 20, 2026: The classmate's generated evaluation output has been received and checked. The reported metrics and D1–D5 results are recorded below. *(my text, pasted verbatim by Claude Code)*

Feedback: Awaiting the tester's response.
*(Update 2026-12-19, classmate's words relayed by me, pasted verbatim by Claude Code:)* "The instructions were clear and easy to follow. The project ran successfully on my machine. It would be helpful to include a brief explanation of the sponsor evaluation metrics and where to find the generated report." Full answers in "Tester's feedback" below.

## Sponsor evaluation — tester's output

*Added by Claude Code, 2026-12-19:* the classmate pasted their eval report in Teams; it is saved verbatim in
[evidence/stranger/eval-output-pasted-via-teams-2026-12-19.md](evidence/stranger/eval-output-pasted-via-teams-2026-12-19.md)
(run 2026-12-20T01:57:28Z = 2026-12-19 20:57:28 EST). It shows entity precision 1/1, dataset coverage 1/5, to a person 1,
unknown 3, wrong automatic matches 0, and D1–D5 all **pass** — line-for-line the same as Arundhati's recovery run
(`evidence/eval/sponsor-eval-2026-12-19-recovery.md`, `99085d7d`).

## Tester's feedback

*The classmate's answers, relayed by me and pasted verbatim by Claude Code (sent 2026-12-19, before 20:56 EST).*

1. Were the setup instructions easy to follow?

Yes, the instructions were clear and easy to follow. I was able to clone the repository, check out the specified commit, and navigate to the final-project folder without any issues.

2. Did any command fail or produce an unexpected result?

No. Both commands ran successfully. The automated test suite completed with 104 tests passing in 0.335 seconds, and the sponsor evaluation generated the expected Markdown and JSON evidence files.

3. Was anything confusing or unclear?

The steps were straightforward overall. It was helpful to have the exact commands provided. I did not encounter any major confusion during setup or execution.

4. Did you notice anything that you think should be improved?

It would be helpful to include a short explanation of what the sponsor evaluation measures and how to interpret its precision and coverage results. It would also help to explain where the generated evidence files are saved so that someone testing the project for the first time can find them easily.

Additional feedback: I was able to run the project using Python 3.15.2 without installing additional dependencies or modifying the project files.

