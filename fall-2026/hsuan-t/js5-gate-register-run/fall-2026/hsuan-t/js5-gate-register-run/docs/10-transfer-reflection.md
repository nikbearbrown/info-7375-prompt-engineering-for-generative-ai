# 10 — Transfer reflection

The decision below is copied from my [README sign-off](../README.md). The two sections after it
are my own ideas; Claude put them into English for me on 2026-12-13.

## Decision: narrow

Would I rely on this agent for my own search tomorrow? Not as it is. In the
[supervised run](../runs/supervised-2026-12-14T012150Z/run.log) only 3 of 67 postings got an
answer, 50 failed with connection errors (5 Cloudflare, 45 OpenAI) and 14 Stripe postings were not
fetched because there is no board API. The skip rate of 0.75 in [EVAL_REPORT.md](../EVAL_REPORT.md)
comes from 8 postings I wrote myself, so it does not show the screen works on real postings.

## One thing I'd hand to the agent more

Calculating and verifying. I would let the agent run the check once for real, instead of only
reading its code. If I only read the code, I have not run it, and I may still miss the problem.
A real run shows problems that reading does not. For example,
[recompute_skip.py](../recompute_skip.py) recounts the skip rate from the raw run records, and
`verify.py` runs every check and prints PASS or FAIL. When the agent runs these, I can judge the
result without reading all the code myself.

## One thing I keep practicing

Predicting before I run. A prediction is how I expect my program to behave. It is also the other
side of what I want the program to achieve. When the program actually runs, the result shows
whether the two match. This also tests whether I really understand what the system does. In JS5
I wrote the [controlled failure prediction](../failure/PREDICTION.md) and the
[audit prediction](09-audit-note.md) first, and committed them before the run and the review.
