# Stranger run

**What the brief asks:** someone who did not help build it runs the project from the README on a clean machine. Who it
was, what they did, where they got stuck, and what I changed. If I could not find anyone, say so and describe how I
tested from a clean clone myself.

Who (name or role, with their permission): classmate in INFO 7375 (agreed 2026-12-18; role given by me, name not used)
When: only after the complete project is pushed, on the pushed commit (named below), so the run matches what I submit.
Commit they ran: `f4a63960`
Date and machine: 2026-12-19 (EST). Classmate's machine; operating system not yet confirmed. Python 3.15.2.
What they ran (exact commands they typed):

```bash
python3 -m unittest discover -s tests -t .
python3 eval/run_sponsor_eval.py --tag stranger
```

Where they got stuck: Not yet confirmed.
What I changed in the README or code (commit): No changes reported; awaiting confirmation.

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

Feedback: Awaiting the tester's response.
