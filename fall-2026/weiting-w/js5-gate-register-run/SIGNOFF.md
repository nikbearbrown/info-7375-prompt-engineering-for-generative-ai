# SIGN-OFF

The template the assignment specifies, filled in. A signature the record does not
support cannot be earned; withholding is an honest result.

## Checked

| # | what | how | where the record is |
|---|---|---|---|
| 1 | The gate's eight predicates each behave on something they should pass and something they should fail | by a test I wrote before reading Claude's code — the predicate table in APPROVAL.md §2 was written first, and the tests follow its rows | `tests/test_gate.py`, `reports/pytest.txt` |
| 2 | Changing one posting's `location` leaves the field-list digest unchanged and changes the byte digest | by recomputation — both digests printed side by side by the script, not asserted in prose | `reports/controlled-failure.md`, `tests/test_gate.py` |
| 3 | 2 of the 4 shortlisted postings are outside the persona's `locations_ok`, and all 4 carry empty `gate_evidence` | by hand first — I read the four locations in JS4's `decisions.json` — then by a test | `tests/test_findings.py` |
| 4 | `G4_location` is correct when it is asked, and is never asked for a posting that fails `G3` | with Claude's help; Claude found this and wrote both tests, including the one showing the gate working | `tests/test_findings.py` |
| 5 | The evaluation set's seven cases, their predictions, and which two predictions were wrong | by recomputation — predictions frozen in an earlier commit, outcomes written to a different file | `eval/cases.json`, `reports/evalset.md` |
| 6 | 2 of 3 postings written to fool the filter got through; one scored 10 with Berlin never examined | by recomputation, after committing the predictions first | `eval/fool_attempts.md`, `reports/fool.md` |
| 7 | Every claim in the report names a record, and every named record contains the string it is cited for | with Claude's help — Claude wrote the checker; I read the two citations it rejected and both were my errors | `graph/graph.md` |
| 8 | Every link in the ten-document packet resolves, and every "contains" citation's target really contains it | by recomputation | `reports/linkcheck.md` |
| 9 | The suite passes in **three** environments, three architectures and three Python versions — x86_64 Linux / 3.13.18, aarch64 Linux / 3.10.12, arm64 **macOS** / 3.14. The captures are at **68, 61 and 63** tests, because the suite grew between them and no capture was edited to match the present | by recomputation for the first; the second and third are runs on my own machine, and the macOS one I ran in Terminal myself, which is the only reason this row can say macOS | `reports/environments.txt`, `reports/pytest.txt` |
| 10 | I read the four-postings review sheet before refusing it. The narrowed sheet is the same two New York postings from that sheet, and its approval was recorded in the same second as the refusal, so it was not read between them | by hand, and the timestamps in `approval/spent.jsonl` show what they show. This is the one row nothing can check, and FRICTIONAL §4f says so rather than leaving the second apart to be found | `out/review_sheet-4ad61340.md`, `out/review_sheet-2012eec1.md`, `approval/spent.jsonl` |

## How

Mixed, and the mix is in the table above rather than summarised here. Rows 1 and 3
began by hand. Rows 2, 5, 6, 8 and 9 are recomputation. Rows 4 and 7 are Claude's work
that I read and judged. Row 10 is only my word.

I wrote no test code myself in this folder. I wrote the predicate table, the refusal
codes, the attention budget and the expected answers; Claude turned them into tests.
`SOURCES.md` says this at more length and less comfortably.

## Cleared by

| gate | cleared by | on what evidence |
|---|---|---|
| the four-item proposal | **Weiting Wang — refused** | two of four postings in cities the persona cannot work in, and the location gate never evaluated for any of them |
| the narrowed two-item proposal | **Weiting Wang — approved** | the same check applied directly, with the two postings dropped and recorded in the proposal's `narrowing.dropped` |
| the controlled failure and its recovery | **Weiting Wang — cleared** | I read `reports/controlled-failure.md` and confirmed the field-list digest was identical before and after, the byte digest was not, and the proposal was restored |
| amendment A1 | **Weiting Wang — cleared** | `a1-predicted-effect.txt` was committed before the code; `a1-observed.txt` records that its test-count prediction was wrong |

*The ordering facts the last two rows rest on were checked rather than asserted, after
the table was signed and without altering it: `reports/commit-order.txt` holds the
`git log` output showing that the first commit touching this folder contains
`APPROVAL.md` alone, that the controlled-failure prediction commit touches no file
under `approval/`, that amendment A1's prediction commit contains no `.py` file and is
an ancestor of A1's code commit, and that the reviewer-prediction commit precedes the
review-reply commit. It was produced on the approver's own machine.*

## Not checked

At least three real items. These are not hedges; each is something a reader might
reasonably assume I verified and I did not.

1. **Whether any of the four postings still exists.** Nothing in this folder touched a
   network. Every statement here is about a capture from 2026-11-11, and JS4 measured 23
   of 163 postings disappearing over eleven days. I did not open the four URLs.
2. **Whether the two seeded evaluation cases behave like real postings.** E5 and E6 are
   bodies I wrote. They are labelled SEEDED everywhere, and I have no evidence that a
   real recruiter posting or a real sponsorship clause is shaped the way I wrote them.
3. **The 452-posting corpus itself.** I have never read it. I have read four postings
   closely, a handful of grep hits, and summary counts produced by code. Every claim
   about what the corpus does and does not contain rests on a search I asked for, and
   finding 12 shows that my searches have been wrong about it before.
4. **That the tests cover what they appear to.** 68 tests pass. A reviewer found four
   separate places where a check did not check what it claimed, and in each case the
   tests were green. I have no reason to think the fifth has been found.
5. **Anything in JS1–JS3 beyond what JS5 touches.** The packet links into them as
   context. I did not re-audit them, and the defect this assignment turns on was in JS3
   for a month.

## Not claiming

- That the gate authenticates anyone. It checks that a name on a one-line allow-list was
  typed. Anyone who can write to this working tree can type it. Until 2026-12-13 it did
  not even check that much, because the tool supplied the name as a default.
- That the never-list is enforced. Six rules are enforced by this folder's code. Four
  are my rule alone, including "never store another person's data", and REGISTER.md
  §3.1a names four more that an earlier version of that table claimed as enforced and
  were not.
- That the controlled failure shows the design catches failures. It shows one known gap
  being caught by one check built to catch it, by the person who wrote both. A second
  gap of the same shape — the top-level `"narrowed"` field — was found by a reviewer,
  not by the mechanism.
- That the shortlist is good. Two of its four items should not have been on it.
- That 57% is a property of the agent. It is a property of seven cases I chose, two of
  which are seeded.
- That this folder's documents were safe to trust before the review. Fourteen findings,
  fourteen judged genuine.
- That there is separation of duties. One person wrote the rule, approved the proposal
  and judged the audit.

## Signed or withheld

Weiting Wang, December 13, 2026

*(name, date)*

*If the evidence above does not support signing, withholding is the honest result. What
is being signed, if it is signed, is not "the agent is correct" — the record says it is
not. It is: the decision in `DECISION.md` is mine, the refusal of the four-item proposal
is mine, the "Not checked" and "Not claiming" lists are complete as far as I know, and
I can explain any row in the "Checked" table.*
