# Final Project — Premortem

**Date:** December 10, 2026
**Author:** Swathi Baba Eswarappa

## 1. The failure I predict
I think the most likely failure is matching two different employers that have very similar names. This could result in one employer incorrectly showing another employer's past filing history.

I will use two synthetic employers called Northstar Analytics Inc. and Northstar Analytics Group LLC, clearly marked as SEEDED test data, to test whether the system confuses them. I predict there could be 1–3 incorrect matches out of the 40 held-out cases before any fixes.

The Northstar pair is one of my 5 deliberate failure cases, not one of the 40 held-out real employers, so the 1–3 prediction counts only real held-out cases. In step 2, I will check that no real filing in the DOL extract uses these names. If one does, I will rename the seeded employers.

## 2. Why I think it will happen
Employer names in job postings and DOL records may be written differently, with abbreviations, missing words, or different company suffixes. Comparing names alone may not be enough to identify the correct legal entity.

## 3. How I'd notice
I would compare the match against the labels I prepared before running the system. If the legal entity or filing history does not match my expected result, I would flag it as a failure.

A separate check will verify that no filing is linked to more than one employer. For the seeded cases, it will also check that the filing is linked only to the expected legal entity.

## 4. What I'll do if it happens
I would refuse an incorrect match or defer it if I need more evidence and record my decision. Before fixing the issue, I would add a test that reproduces the failure, verify the fix by running the test, and keep the original held-out result unchanged.

The receipt will save my decision, the date, the employer, the evidence I reviewed, the reason for my decision, and the SHA-256 fingerprint of the proposal I saw. An independent reviewer will review the fix, and I will check the test results before accepting it.
