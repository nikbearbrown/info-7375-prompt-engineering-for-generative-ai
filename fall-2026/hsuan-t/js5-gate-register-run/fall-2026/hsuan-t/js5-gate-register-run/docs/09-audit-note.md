# 09 — Audit note

A Claude reviewer reads the JS5 folder once. This prediction is committed before the review runs;
`check_order.py` prints `prediction-before-review: FAIL` when the commit holding this section comes
after the first commit of `audit/reviewer-raw.txt`; PASS when it is an older ancestor; and PASS with
a "same commit … not provable" note when both arrived in one commit (see Gap Account).

## Prediction

Written 2026-12-13, before the review. The reviewer will most likely say:

1. The evaluation set is small (8 postings) and written by the screen's author, so the skip rate
   shows the rules do what they say, not that they generalise.
2. No code checks the data boundary: nothing stops a real résumé from being committed.
3. The fingerprint covers posting fields, not the board list; a scope change is caught only by the
   Scope rule.
4. Some document sentences restate other documents instead of pointing at evidence.

Likely missed: whether the person-only fields were filled by the person; no file shows who typed them.

## Review

Claude raised eight points in the [review](../audit/reviewer-raw.txt) on 2026-12-13.
I accepted five as real issues (R1, R3–R6) and three as false positives (R2, R7, R8).
The [review table](../audit/REVIEW_TABLE.md) gives my reasons.

## Gap Account

- I expected the comments on the small test set (R4), résumé checks (R5), and repeated
  wording (R8). I disagreed with R8 because both documents link to evidence.
- Prediction 3 was close. I expected a question about what the fingerprint covers.
  The reviewer found that an empty board list passes the Scope check (R3).
- I wondered who filled the sign-off fields. The reviewer skipped that question but
  asked who drafted the files (R6). The F5 logs show Claude wrote the documents.
- I also missed future approval times (R1), fingerprint case (R2), and exit
  code 2 (R7). I marked R1 as real because the gate accepts an approval
  before its recorded time.

On `main`, both files first appear in `6ef7f89`, so `check_order.py` reports a same-commit
PASS. The local F5 branch preserves the prediction in `7878d5b` and the review output
in the next commit, `3480352`. This confirms the commit order. Git cannot tell us when
the reviewer started.
