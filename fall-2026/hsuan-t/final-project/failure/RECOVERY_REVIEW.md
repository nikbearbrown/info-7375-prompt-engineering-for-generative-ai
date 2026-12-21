# Recovery review: the planted bent quote (F10)

This file shows the recovery from the controlled failure and leaves the review to Isaac.
The prediction is in `PREMORTEM.md`. The trigger is `trigger.py`. The raw outputs are in `evidence/`.

## Order, as git shows it

| Step | Commit | What it holds |
|---|---|---|
| 1. Predict | `a30929e` | `failure/PREMORTEM.md`, written before any trigger ran |
| 2. Trigger (PLANTED) | `3a2cd04` | `failure/trigger.py`, `evidence/01-planted.json`, `evidence/01-planted.txt` |
| 3. Recover + rerun | `798104f` | `evidence/02-recovery.json`, `evidence/02-recovery.txt` |
| 4. This review | the commit that adds this file | the diff, before/after, and Isaac's empty section |

Check the order with: `git log --oneline -- failure/`.

## What failed, and what caught it

- **Planted failure.** After one real `claude -p` call on the seeded posting 9001 ("Backend Engineer, Payments"), `trigger.py planted` rewrote one quote in Claude's reply. The posting says "2+ years". The planted reply says "6+ years". This copies a real risk: the model bends a quote, and the rules then trust the number.
- **What would happen without a check.** Rule step 5 (years ceiling, 4 years for this profile) would skip a job that actually fits. The skip looks normal and gives no warning. The counterfactual run shows this: `skip (step 5)`.
- **What caught it.** `agent/quote_check.py` looks for every quote in the posting text. "6+ years …" is not in the posting, so `decide()` stops before the rules and returns `needs_isaac`.
- **Why the check is independent.** The check is plain string matching. It never calls Claude, and it reads the posting text itself, not Claude's summary of it. It shares no code with the extractor (`agent/extract.py`, `agent/claude/`). The only shared code is the field list in `agent/extraction.py`, which says where the quotes are in the reply. That file does not judge whether a quote is true.
- **Correction (Claude, 2026-12-20, after the audit, finding F8):** the sentence above is wrong. `agent/extract.py` also imports `plain_text` from `agent/quote_check.py`, so Claude and the check read the posting through the same HTML-to-text step. A fault in that step (audit F7) would be shared by both and the check would not see it. The check is still independent of the model's answer, but not of the text preparation. `PREMORTEM.md` makes the same claim; it is left unchanged because it is the dated prediction.

## The recovery

The recovery is to throw away the bent reply and use a clean extraction of the same posting (`trigger.py recovery`, one fresh `claude -p` call, no rewrite).
No code was changed: the check worked as designed, so a code fix would have been wrong. The fault was in the input to the rules, and `needs_isaac` kept it from becoming a decision.

### Diff: the `years_required` field the rules saw

```diff
- "years_required": {"years": 6, "quote": "6+ years of experience building backend services in Python"}   # 01-planted.json (PLANTED)
+ "years_required": {"years": 2, "quote": "2+ years of experience building backend services in Python"}   # 02-recovery.json (clean)
```

Claude's own raw reply in the planted run (saved unchanged in `01-planted.json`, `claude_raw_reply`) also said `2` and "2+ years". So the only bad data was the planted rewrite.

### Before and after

Before (`evidence/01-planted.txt`, 2026-12-20T20:16:28Z):

```
PLANTED  2026-12-20T20:16:28Z  data/seeded/stripe.json id 9001 (Backend Engineer, Payments)
bad quotes found by the check: ['6+ years of experience building backend services in Python']
verdict with the quote check ON: needs_isaac (step None) - quote not found in the posting: 6+ years of experience building backend services in Python
COUNTERFACTUAL, check switched OFF: skip (step 5) - step 5: asks 6 years > 4: "6+ years of experience building backend services in Python"
```

After (`evidence/02-recovery.txt`, 2026-12-20T20:16:39Z):

```
SEEDED (recovery rerun)  2026-12-20T20:16:39Z  data/seeded/stripe.json id 9001 (Backend Engineer, Payments)
bad quotes found by the check: none
verdict with the quote check ON: apply (step None) - all six steps pass
```

Both match the prediction in `PREMORTEM.md`.

### Limits

- The failure is planted, not seen in real runs. The held-out run (F9) had 0 made-up quotes.
- The check catches a quote that is not in the posting. It does not catch a real quote put in the wrong field, or a correct quote with a wrong number next to it.
- In the real loop, the recovery is manual: the card goes to Isaac at the gate. Nothing re-asks Claude on its own.

## Isaac's review

<!-- Isaac answered in Chinese in the chat with Claude on 2026-12-20. Claude translated each answer
into plain English and typed it here at Isaac's request. His original words are kept under each
answer. Claude did not add opinions of its own. -->

1. What did you look at to check this recovery (files, outputs, commits), and what did you see?

   I looked at the AI's explanation in our chat and at the results before and after the recovery:
   "2+ years" was changed to "6+ years"; with the quote check on, the posting came to me; with the
   check off, it would have been cut at step 5.

   > Original (Isaac agreed to this wording in chat): 「可以」

2. Is `needs_isaac` the right result for a quote that is not in the posting, rather than skip or apply? Why?

   Of course it has to be checked. If the original sentence is not found, it means the AI made it
   up, so the user must be told and decide for themselves.

   > Original: 「那當然要檢查啊 如果沒有查到原始句子 就代表 ai 亂編的，那就要報給使用者知道，讓使用者自己去判斷」

3. Is the recovery right (throw away the bent reply, extract again, no code change)? Would you trust the rerun's `apply`?

   I accept it. Ask again once and confirm again.

   > Original: 「第三題我接受，重新問一次 再確認一次」

4. What would you change: for example, an automatic re-ask after a bad quote, a check on the number next to the quote, or something else?

   Ask again once first; only if the answer is still the same, hand it to the user to decide.
   Checking that the number matches is also a good extra step. But how would we confirm it? Isn't it
   all done by the AI? If what it extracts is wrong, wouldn't the check be wrong too?

   > Original: 「重新問一次之後 如果還是依樣，才交給 user 判斷。檢查數字是否一致也是不錯的額外步驟。但要怎麼確認啊？ 不都是 ai 在做嗎？他抽出來如果是錯的，但判斷不就也是錯的」
   >
   > Note by Claude (context, not Isaac's answer): Claude replied that the number check would be
   > code, not AI: it reads the digits out of the quote, which has already been found in the
   > posting, and compares them with Claude's value. It still cannot catch a real quote put in the
   > wrong field (ISSUES 3.1). Both changes touch the decide path, which is frozen after held-out
   > (D29), so they are future work, not built now.

Reviewed by: Isaac Tai  Date: 2026-12-20
(Typed by Claude at Isaac's request in chat: 「同意簽名」. Answers translated from Chinese.)
