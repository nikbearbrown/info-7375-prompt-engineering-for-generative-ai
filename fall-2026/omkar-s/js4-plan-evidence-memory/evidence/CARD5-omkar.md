# Card 5: the one card where Omkar and the checker differ

**Status: done by Omkar (2026-12-06): decision `not_checkable`, his test passes, full suite 63 OK, hand check 9/10. Step 4 not needed (no patch).** The checker is unchanged: card 5 stays `not_checkable`.

This sheet was set up by Claude Code on 2026-12-06, in answer to the JS2 feedback: "reproduce the defect yourself, write the test before the patch, read the diff, and decide on the evidence." **Every step marked [Omkar] is his to do.** Claude Code changes `js4/checks.py` only after his test exists, and only if he decides the checker should change.

## The case

- **Posting:** `greenhouse:klaviyo:8199437003`, "Software Engineer II - Flows Experience". Full text: `runs/handcheck/postings/greenhouse_klaviyo_8199437003.txt`.
- **Claude's claim:** `{"cities": ["Boston"], "workplace": "onsite", "quote": "Onsite in Boston, MA 5 days a week"}`
- **The employer's form fields:** location `Boston, MA | Boston, Massachusetts, United States`. Greenhouse gives **no workplace field**.
- **Omkar (2026-11-28):** agree, "posting says onsite in Boston 5 days".
- **The checker (C3, `js4/checks.py` `check_location`):** `not_checkable`. C3 checks only the structured fields, and those don't say onsite or remote. The quote is in the text, but C3 does not count prose as a check, because prose is what Claude read to make the claim.
- The same verdict came back on day 4 (2026-12-06, `runs/2026-12-06T08-07-19Z-day4-live/REPORT.md`).

**The question is a decision, not a typo:** when the board has no workplace field, is "the quote is in the employer's own text" enough to **verify** a workplace claim? Or should the checker **abstain**, as it does now?

## Steps

1. **Reproduce it** (Omkar runs this; about 20 s):
   ```bash
   python3 -c "from js4 import handcheck as h; c=h._cards()[4]; print(c['key']); r=h.verdict_now(c); print(r['result'], '|', r['why'])"
   ```
   Expected output (Claude Code's run, 2026-12-06): `not_checkable | the board gives no workplace field …`
   - [Omkar] ran it 2026-12-06 19:20 EST. Output:
     ```text
     greenhouse:klaviyo:8199437003
     not_checkable | the board gives no workplace field and the location 'Boston, MA | Boston, Massachusetts, United States' does not say remote, so 'onsite' cannot be checked against a structured field
     ```

2. **Decide what the checker SHOULD say** before anything changes:
   - [Omkar] `not_checkable` — "I kept `not_checkable` for prose-only claims in Card 5" (FRICTIONAL Part 1, 2026-12-06). This matches the checker as it is, so no patch is needed.

3. **Write the test before the patch.** The skeleton below was written by Claude Code. The expected result on the last line is the decision, and it is yours. Save it as `tests/test_card5.py`:
   ```python
   import unittest
   from js4 import checks

   class Card5(unittest.TestCase):
       def test_onsite_quote_but_no_workplace_field(self):
           claim = {"cities": ["Boston"], "workplace": "onsite", "quote": "Onsite in Boston, MA 5 days a week"}
           raw = {"location": {"name": "Boston, MA | Boston, Massachusetts, United States"}}
           text = "software engineer ii - flows onsite in boston, ma 5 days a week flows is how tens of thousands"
           r = checks.check_location(claim, "greenhouse", raw, text)
           self.assertEqual(r["result"], "not_checkable")  # Omkar's decision, step 2
   ```
   Then run `python3 -m unittest tests.test_card5 -v`.
   - If you chose `not_checkable`, the test passes now. The checker is right, and the test locks that in.
   - If you chose `verified`, the test fails now, which shows the defect. Ask Claude Code for the patch.
   - Saved as `tests/test_card5.py` on 2026-12-06 by Claude Code, from this skeleton with Omkar's decision (`not_checkable`) on the last line.
   - [Omkar] ran it 2026-12-06 ~19:20 EST: `test_onsite_quote_but_no_workplace_field ... ok`, `Ran 1 test`, `OK`. The test passes, so the checker already does what he decided.

4. **Read the diff** (only if a patch was made): `git diff js4/checks.py`.
   - Not needed: no patch was made, because the test passed and `js4/checks.py` is unchanged.

5. **Decide on the evidence:** re-run `python3 -m unittest discover -s tests -t .` and `python3 -m js4.handcheck report`.
   - [Omkar] ran both 2026-12-06 ~19:22 EST: `Ran 63 tests … OK` (with ResourceWarnings about unclosed files in `tests/test_memory.py` and `tests/test_watcher.py`, which aren't failures), then `9/10 agree -> runs/handcheck/RESULTS.md`. Card 5 is still the one difference in `RESULTS.md`, because that file compares his 2026-11-28 verdict ("agree" with Claude's claim) with the checker's verdict.
