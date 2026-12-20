# 09 — Audit note

## Predictions before the critique
Written before the review was run.

- I expect the reviewer to find that the scanner misses names stored in constants or passed through variables.
- The reviewer may notice an inconsistency between the contract and the implementation when handling variable arguments.
- G2 verifies the fingerprint but cannot prove that the user actually reviewed every finding.
- Claude's autonomy is limited: it picks the next step only from a list of moves the Python code builds, and it cannot stop the run early or change the Unity project.
- The evaluation cases may be biased toward patterns that the scanner already supports.

## The review
- **Reviewer:** a separate Claude session on claude.ai, outside this project, with no
  access to our conversation.
- **What they were given:** one file with `CONTRACT.md`, `config/budget.json` and every file
  in `stringwatch/`. Not the packet, the tests, the cases or the results. Asked to find
  contract mismatches, ways around the policy, budget and gates, scanner bugs, and whether
  the model decides too much or too little. It extracted the code and ran it on its own
  inputs; findings marked "(ran it)" come from that.
- **Raw output:** [`../evidence/review.md`](../evidence/review.md)


| # | finding | judgment | why | what I did |
|---|---|---|---|---|
| 1 | G2 fingerprint covers only the findings, not the project or coverage | genuine, serious | reproduced: a clean approval carried over to a partial run | fixed (A3); `test_a_clean_approval_does_not_carry_over_to_a_partial_run` |
| 2 | `StringToHash` is also used for state names | genuine | contract §3 assumed parameters only | documented, not fixed: needs state names indexed |
| 3 | shaders/input actions in `Packages/` or built in are not indexed | genuine | only `Assets/` is read | documented; real projects showed no false errors from it, both define their own |
| 4 | nested hash call gives a false `unverifiable` | genuine | `_classify` treated any `"` as an expression | fixed; test + `audit-04a/b` |
| 5 | variables and constants dropped silently | genuine (predicted) | contradicted rule 7 and rule 5 | fixed: same-file constants read, others listed as not checked; `audit-05a/b` |
| 6 | G1 checked by the caller, not by the Policy | genuine | Policy takes a boolean | documented |
| 7 | agent may write gate files; prefix proves little | genuine (predicted) | gates stop accidents, not someone with a shell | documented in the contract |
| 8 | `--driver claude` reads at most 30 scripts | genuine | one driver call per script, limit 30 | documented; raising it means many paid calls |
| 9 | redirects carry the API key | genuine, unlikely | urllib follows redirects with headers | fixed; redirect refused, test |
| 10 | unexpected errors skip report and trace | genuine | only 5 exception types caught | fixed; exit `error`, test |
| 11 | model fixes have no distance limit | genuine | verifier checks existence only | report labels model fixes; test |
| 12 | Input System names ignore case | genuine; **a held-out case was wrong** | Unity docs: "name comparisons are case-insensitive" | fixed; `input-01` corrected in its own commit; `audit-12` |
| 13 | old `.shadergraph` format | genuine, not reproduced | no old file to test | documented |
| 14 | time limit can be passed during HTTP calls | genuine | time checked before tools only | documented |
| 15 | `FindGameObjectWithTag`, `SetInteger` etc. not read | genuine | missing from the lists | the two common ones fixed (`audit-15a/b`); rest documented |
| 16 | names pooled across the project | genuine, design | one index per kind | documented |
| 17 | comment stripping after `'"'` | genuine, rare | char literals not handled | documented |
| 18 | receiver type ignores scope | genuine, rare | one type per name per file | documented |
| 19 | `"move": true` read as move 1 | genuine | `bool` is an `int` in Python | fixed; test |
| 20 | smaller contract/code differences | genuine | contract written before code | exits listed in A3; rest documented |
| 21 | shader `Properties` edge cases | genuine, not reproduced | | documented |

No finding was a false positive.

**Predictions against the review.** 1 and 2 (constants and variables, the rule 7
mismatch) were found (#5). 3 (G2 proves less than it looks) was found, and the review went
further than I predicted (#1, #7). 4 (Claude's autonomy is limited): the reviewer
disagreed in part: it said the driver's limits hold up and that the suggester has too
much authority (#11). 5 (cases biased toward what the scanner reads): found indirectly,
through calls and files the scanner does not read (#3, #15). Not predicted at all: the
G2 carry-over (#1) and the Input System case rule (#12), the most serious and the one that
showed a held-out case was wrong.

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
- The audit: 21 findings, none a false positive, and one held-out case (`input-01`) that
  expected the wrong answer. My evaluation had marked a correct Unity behaviour as an
  error, and every run agreed with it, because the code and the case were written with
  the same mistaken belief.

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
