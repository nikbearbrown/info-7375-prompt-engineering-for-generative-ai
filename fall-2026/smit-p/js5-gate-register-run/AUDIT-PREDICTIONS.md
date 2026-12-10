# Audit predictions — written before the review

**2026-12-04 · Smit P.'s predictions of what a reviewer (a separate Claude agent reading this folder
cold) will find, chosen by Smit from options Claude offered, committed before the review started.**

1. **The gate is fooled by text.** Four seeded postings got through: keyword stuffing, "III", London
   in the text, a citizenship requirement. The gate trusts words and fields too much.
2. **An approval can be forged.** Anyone with folder access can write `approval.json`; the gate
   protects against a stale yes, not a forged one.
3. **The sample is tiny.** One proposed posting and one run day; the 99.8% skip rate is mostly
   obvious title rejects.
4. **Names are not scanned.** Posting text was scanned for emails, not for people's names.
5. **Recall is unmeasured.** Nobody labeled the 462 postings, so missed good jobs are invisible.

Not predicted (offered, not chosen): that the JS1 link points to an unmerged pull request; that the
reviewer would question how much of the Claude-written work Smit can explain.
