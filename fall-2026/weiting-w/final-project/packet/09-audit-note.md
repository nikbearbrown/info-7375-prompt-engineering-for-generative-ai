# 09 — Audit note

## Predictions before the critique
Written before the review was run.

- I expect the reviewer to find that the scanner misses names stored in constants or passed through variables.
- The reviewer may notice an inconsistency between the contract and the implementation when handling variable arguments.
- G2 verifies the fingerprint but cannot prove that the user actually reviewed every finding.
- Claude's autonomy is limited: it picks the next step only from a list of moves the Python code builds, and it cannot stop the run early or change the Unity project.
- The evaluation cases may be biased toward patterns that the scanner already supports.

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
- Hard cases, rule suggester: 9 of 15 failed, all renames, all by giving no fix. Expected:
  the rule cannot know that `MoveSpeed` was renamed `Speed`. Claude passed all 15.
- Real projects: the budget stopped both runs after 100 scripts; Boss Room's Git LFS
  pointer for `TagManager.asset` produced 16 false errors; `GetMask(new[] {...})` was not
  read. All three fixed under Amendment A2 (`CONTRACT.md` §12).
- Live run 1: the Claude driver's answers came back cut off; the run stopped `refused`.
- My first G1 review in run 2: the request would have sent comments that gave away the
  answer. Caught by me at the gate, not by any test. Fixed and tested afterwards.
- `eval/wrong_versions.py`: six wrong checkers, each failed by at least one case.

## A deliberate trade-off: why the rule stops at 2 edits
The rule suggests a fix only when exactly one defined name is within 2 edits. I kept 2
after seeing the hard-case results, for three reasons:
- Unity names are often short. At 3 edits, `Hit` and `Run`, or `Jump` and `Run`, become
  "close", and the rule would offer unrelated names as fixes. A wrong fix is worse than
  no fix.
- Raising it would not solve renames anyway: `IsOnGround` to `IsGrounded` and `Use` to
  `Interact` are far more than 3 edits apart.
- Changing the rule after seeing a test set's results is tuning to the test. Real typos
  (a missing letter, two letters swapped, wrong case) are within 2 edits; every typo case
  in held-out was fixed.
Renames are left to the optional Claude suggester, behind G1 and the verifier.

## Gap Account
What a reviewer of this kind could never reach:
- A reviewer reading code and fixtures cannot tell whether the fixtures look like real
  Unity projects. Only running it on real projects can; I did that on two
  ([`07-evidence.md`](07-evidence.md)), and it found three problems no review had.
- A reviewer cannot see what I meant when I wrote my own held-out cases, so cannot tell a
  wrong expectation from a checker bug without asking me.
- A reviewer cannot observe whether the approver actually read the G2 screen.
