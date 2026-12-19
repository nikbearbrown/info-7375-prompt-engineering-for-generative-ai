# 09 — Audit note

## Predictions before the critique
Written before the review was run.

> **[Weiting: 3 to 5 lines: what you expect a reviewer to find. For example: "the
> scanner misses `const string` names", "the G2 prefix proves less than it looks".]**

## The review
- **Reviewer:** > **[who or what: a classmate, or a separate Claude session given only
  the code and CONTRACT.md, not this packet]**
- **What they were given:**
- **Raw output:** saved in `../evidence/review.md`

| # | finding | my judgment: genuine / false positive | why | what I did |
|---|---|---|---|---|
| 1 | | | | |

## Failed cases
No case failed in dev, held-out or my own held-out, with either suggester
([`07-evidence.md`](07-evidence.md)). What did fail:
- Live run 1: the Claude driver's answers came back cut off; the run stopped `refused`.
- My first G1 review in run 2: the request would have sent comments that gave away the
  answer. Caught by me at the gate, not by any test. Fixed and tested afterwards.
- `eval/wrong_versions.py`: six wrong checkers, each failed by at least one case.

## Gap Account
What a reviewer of this kind could never reach:
- A reviewer reading code and fixtures cannot tell whether the fixtures look like real
  Unity projects. Only running it on real projects can.
- A reviewer cannot see what I meant when I wrote my own held-out cases, so cannot tell a
  wrong expectation from a checker bug without asking me.
- A reviewer cannot observe whether the approver actually read the G2 screen.
