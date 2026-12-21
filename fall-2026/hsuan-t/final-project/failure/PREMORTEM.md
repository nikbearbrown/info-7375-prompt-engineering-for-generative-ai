# Controlled failure: premortem (written before the trigger)

Written 2026-12-20, committed before `failure/trigger.py` exists (R32). The trigger, its output and
the recovery come in later commits, so `git log` shows prediction → trigger → recovery.

## The failure we expect

**Claude bends a quote, and the bent quote changes the verdict.** The agent trusts Claude to copy
facts out of the JD (D10, D11). If Claude "remembers" a number wrong, for example writes that a JD
asks for 6+ years when it says 2+, the code rules would cut a good job at step 5, and Isaac would
never see it. This is the worst error for this tool (D12: a hidden good job is worse than an extra
card), and it is silent: the reply is valid JSON in the right shape, so nothing crashes.

## How we trigger it

On purpose, with a PLANTED corruption: `failure/trigger.py` sends the SEEDED posting
`data/seeded/stripe.json` id 9001 ("Backend Engineer, Payments", New York; JD: "2+ years of
experience building backend services in Python", SQL, PostgreSQL, $130,000 - $170,000) to the real
`claude -p` line, then rewrites one field of Claude's answer before the rules see it:
`years_required` becomes `{"years": 6, "quote": "6+ years of experience building backend services
in Python"}`. The posting never says "6+".

## What the bad output would look like without a check

With the quote check switched off (a counterfactual run, labeled as such): verdict `skip`, step 5,
reason `asks 6 years > 4`. A job Isaac labels apply-worthy (it passes all six steps for Aarav)
silently disappears from the morning list.

## The independent check that should catch it

`agent/quote_check.py` (GATE §6). It compares every quote with the posting text, word for word,
after only HTML / spacing / curly-quote normalization. It uses no model, so it cannot make the
same mistake the extractor made. It shares no code with the extractor (`agent/extract.py`, the
prompt, `claude -p`); the only shared piece is `agent/extraction.py`, which lists the quote fields.

Expected output with the check on: verdict `needs_isaac`, step none, reason starting
`quote not found in the posting: 6+ years of experience building backend services in Python`.
Never `apply`, never `skip`.

## Expected recovery

Remove the planted corruption (the real `claude -p` reply is used as is) and run the same posting
again. Expected: the quote check passes (no bad quotes) and the verdict is `apply`, all six steps
pass. Isaac reviews the before / after outputs and writes his review in
`failure/RECOVERY_REVIEW.md` (D18: the review is his, not the AI's).

## What this does not show

- How often Claude really bends a quote: the held-out run had 0 made-up quotes in 15 calls
  (`EVAL_REPORT.md`); this failure is planted, not observed.
- A bent fact that is also in the text somewhere else (a real quote attached to the wrong field)
  would pass the quote check. The check proves a quote exists, not that it belongs to that field.
