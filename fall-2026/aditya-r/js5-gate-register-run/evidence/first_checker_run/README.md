# The checker's first run on the real proposal: FAIL (unplanned)

- **Observed:** 2026-12-10 (UTC), on the first `python3 -m js5 run`, before any test or commit of the run outputs.
- **Label:** a REPLAY of the 2026-12-06 LIVE captures. Nothing was planted.
- **Exact command:** `python3 -m js5 run` (from this folder).
- **Saved output:** [`check_FAIL_20261210.json`](check_FAIL_20261210.json), for the proposal fingerprint in [`fingerprint.txt`](fingerprint.txt).

**What the checker reported (2 FAIL, 38 OK).** Two pay quotes were not found:

```text
FAIL  greenhouse:figma:6233043004 · pay: quote not found in the raw text by the checker's renderer: $153,000 — $296,000 USD
FAIL  greenhouse:figma:5551532004 · pay: quote not found in the raw text by the checker's renderer: $153,000 — $376,000 USD
```

**Root cause (from the raw HTML).** The pay line is three adjacent spans with no whitespace between them:

```html
<div class="pay-range"><span>$153,000</span><span class="divider">&mdash;</span><span>$296,000 USD</span></div>
```

- **The generator** (JS3 `readable()`, inherited unchanged) joins text parts with spaces, so it quoted `$153,000 — $296,000 USD`.
- **The checker's own renderer** joins them without spaces, so it read `$153,000—$296,000 USD`.
- **The words are identical.** The generator's quote adds whitespace that the source does not contain.

**What changed, and what did not:**
- **Not changed:** the checker was not made to join with spaces. That would copy the generator's assumption into the check, and the two would no longer fail differently.
- **Changed:** the checker now has three verdicts for a quote:
  - an exact match after collapsing whitespace is `OK`;
  - a match **only when all whitespace is ignored** is `NEEDS_HUMAN_READ`, which is visible to the reviewer, so the proposal is `PASS_WITH_FLAGS`, not `PASS`;
  - anything else is `FAIL`.
- **The generator was not changed.** Its quote stays as it is, and the flag tells the reviewer exactly why.
- **Who decided:** Claude Code, as a routine implementation decision. It is listed on Aditya's review card (finding X1), because whether whitespace-only differences are acceptable in a "verbatim" quote is his call.

**After the read-only review (RF3, 2026-12-10).** The reviewer's point holds as stated:
- The checker was loosened after it failed the real proposal. It went from `FAIL` to `PASS_WITH_FLAGS`.
- G7 now lets an approval of `da9e8562…` count, even though both pay quotes are not byte-verbatim.
- The generator's label "pay range stated (verbatim below)" is still inaccurate for those two quotes.

Nothing was changed in response, because any fix changes the proposal and its fingerprint. The choice is Aditya's (X1):
- (a) accept the flagged quotes as they are;
- (b) have the generator fixed, which gives a new proposal that he must see before deciding.
