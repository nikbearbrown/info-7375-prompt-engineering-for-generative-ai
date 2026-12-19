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
From `../eval/results/`: every case that did not pass, with the reason.
> **[filled in from the held-out run]**

## Gap Account
What a reviewer of this kind could never reach:
- A reviewer reading code and fixtures cannot tell whether the fixtures look like real
  Unity projects. Only running it on real projects can.
- A reviewer cannot see what I meant when I wrote my own held-out cases, so cannot tell a
  wrong expectation from a checker bug without asking me.
- A reviewer cannot observe whether the approver actually read the G2 screen.
