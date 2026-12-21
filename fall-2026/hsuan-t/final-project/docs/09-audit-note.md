# 09 · Audit note

Packet document 9 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20. **The verdict
column (genuine / false positive) is Isaac's and is empty.** Claude accepted no finding and
rejected none. The "facts Claude looked up" column only reports what the code says, so Isaac has
something to check against; it is not a verdict.

## 1. Predictions before critique

[audit/PREDICTIONS.md](../audit/PREDICTIONS.md), committed in `e18d34f`, before the reviewer ran
(`87ef6fc`). Check: `git log --oneline -- audit/`. They are Claude's predictions; Isaac's own
section in that file is still empty.

| Prediction | Did the reviewer raise it? |
|---|---|
| P1 precision under the line | not as a finding; F10 says the baseline ✅ is stronger than the evidence |
| P2 depth blind spot | no |
| P3 years under "You might thrive" | no |
| P4 quote proves existence, not value | yes, F1 (rated high) |
| P5 `claude -p` outside the allow-list | mentioned inside F14 |
| P6 small sample, one labeller | partly, F10 and F11 |
| P7 `cleared_by` is a typed name | yes, F15 |

The reviewer raised much that Claude did not predict: F2–F9, F12, F13, F16, F17.

## 2. The reviewer

A fresh `claude -p --model claude-opus-5-5` session, all tools off, no settings or memory, given
the brief's requirement excerpt and 16 files (list in `audit/run_reviewer.sh`). Started
2026-12-20T20:23:47Z. Raw output, unchanged: [audit/reviewer-raw.txt](../audit/reviewer-raw.txt).
It did **not** see the tests, `agent/__main__.py`, `titles.py`, the board adapters, the run folders
or git history (its own last section lists these).

## 3. Findings

Isaac gave his verdicts in Chinese in the chat with Claude on 2026-12-20, one finding at a time, after Claude explained each in plain words. Claude translated them into plain English; his own words follow each one as 原話 (original words).

| # | Sev. | Finding (short) | Facts Claude looked up (not a verdict) | What was done (D29: Claude fixed the clear bugs; this is not a verdict) | Isaac: genuine / false positive, and why |
|---|---|---|---|---|---|
| F1 | high | Quote check proves the quote exists, not that the value (years, salary, role kind) matches it; a wrong number beside a real quote silently skips a job | `bad_quotes` checks only `normalize(q) in text`; no code compares `years` with the digits in its quote | written as a known limit ([SIGN-OFF](SIGN-OFF.md) "Known limits"); not fixed | Genuine. One more comparison costs almost nothing but lowers the error rate, and code can do the comparison. (原話：對，多比對一次不會消耗多少效能，但可以減少錯誤率 而且可以用程式比對吧) |
| F2 | high | Deferred / unanswered lists vanish: postings are marked seen at decide time | `run.py` marks every decided posting seen (line ~192). `__main__.py` puts **deferred** cards back into `state.waiting` and marks refused ones `refused`. A list nobody opens is not put back | fixed in `ba146ac`: a card stays waiting until approve or refuse; tests `-k F2` | Genuine. This really exists: if I don't open it for one day and the list disappears, that is my loss. (原話：對：這確實存在 如果我一天沒開 就消失的話就是我的損失) |
| F3 | med | A policy refusal or bad `ats` / queue entry crashes the run instead of exit `error` | the board `try` catches only `WatchError, OSError, ValueError` | fixed in `ba146ac`: bad entries are input errors, a failure mid-run ends `error` with a record; tests `-k F3` | Genuine. This is a bug; the run must not just crash. (原話：這是bug, 不能直接掛掉) |
| F4 | med | If every Claude call fails (logged out), the run exits `finished` with error cards | `ClaudeCallError` becomes `needs_isaac`; `stopped_by` is not set | fixed in `ba146ac` (D28): failed calls requeue, no success ends `error`; tests `-k F4` | Genuine. A failure must tell the user clearly where it failed. (原話：失敗要好好告訴使用者 哪裡失敗) |
| F5 | med | Claude-time budget does not bound time: last call may run 300 s past 600 s; monotonic clock ignores sleep | not looked up yet | fixed in `ba146ac`: each call gets the time left; the sleep clock is written as a limit; tests `-k F5` | Genuine. I understand; this must be avoided, or the final behaviour cannot be predicted. (原話：理解，那確實要避免 不然最終的行為就無法預測) |
| F6 | med | Waiting cards do not go first; `shown()` re-sorts by board and id | `run.py` comment says "go first"; not checked further | fixed in `ba146ac`: waiting cards first, closed ones dropped and counted; tests `-k F6` | Genuine. This must be fixed; the order must be kept. (原話：對，這要休掉 排序要維持) |
| F7 | med | `plain_text` unescapes before stripping tags; a text `&lt;` can delete words | `plain_text` runs `html.unescape` first, then removes tags (`agent/quote_check.py` line 32–33); whether Ashby sends such text was not checked | fixed in `ba146ac`; found real in 1 of 2,268 saved postings (deleted "<18 users"); no saved verdict changed (`evidence/audit-fix-F7-F17-redecide.txt`) | Genuine. Words must not be deleted by mistake; this is a bug. (原話：不要誤刪 這是bug) |
| F8 | med | Premortem says the check shares no code with the extractor; `extract.py` imports `plain_text` from `quote_check` | **True:** `agent/extract.py` line 18 `from .quote_check import plain_text`. The premortem (committed, left unchanged) and Claude's recovery review text both said otherwise; a correction note was added to the review | correction note in `failure/RECOVERY_REVIEW.md`; `PREMORTEM.md` left as the dated prediction | Genuine. OK: do not state things that are not true. (原話：好，不要講與事實不符的事) |
| F9 | med | "Fresh clone" not met: commands use `../../../.venv`, no toolchain list | the old README stub used `../../../.venv`; the new [README.md](../README.md) uses a local `.venv` | README rewritten with a local `.venv` and a toolchain table (`f0018cb`) | Genuine. Fair: it confuses the user; the document was not written well enough. (原話：合理 讓使用者混亂 文件寫得不夠好) |
| F10 | low-med | Baseline ✅ in EVAL_REPORT §1 is stronger than §7 allows; seeded cases ran once | | EVAL_REPORT §1 now says "ahead by one posting, not shown to be a real difference" | Genuine. Be more careful: if it is not really true, do not say it as if it were a fact. (原話：保守一點，不是真的就不要講得像事實) |
| F11 | low-med | Batch-2 cannot show prefilter misses at all, not only "under-tested" |  | EVAL_REPORT §7 wording changed to "cannot show"; then, at Isaac's request, a separate check on batch 1 (`eval/prefilter_vs_labels.py`, `evidence/f11-prefilter-vs-labels.txt`): the prefilter cut 31, Isaac labelled all 31 skip, 0 misses (weak: batch 1 has 2 apply) | Genuine, and not acceptable as only a note: test it separately, run the postings through the prefilter and see whether it agrees with my labels, so my labels mean something. (原話：？ 那不行啊 那你要單獨測一下，把他們放過 preflight 看看這樣的情況下是否一致，這樣我標的才有意義) |
| F12 | low | "Retries" claimed but the loop fetches each board once |  | first only the docs were fixed; then, at Isaac's request, one retry added (timeout, connection, 429, 5xx; never other 4xx; only if a request is left), tests `test_F12_*` (`evidence/audit-fix-F12-before.txt` / `-after.txt`) | Genuine. A failed fetch is not retried? Then what? This feels like it needs fixing. (原話：抓失敗 不會重是嗎？ 那怎麼辦呢 這感覺要修誒) |
| F13 | low | Step 5: code skips 4.5 years (`> 4`), GATE says "5 or more" | | GATE §4 wording fixed to "more than 4"; code unchanged (matches the labelling rule) | Genuine: the code and GATE disagreed. I first wanted both sides to use my years plus or minus 2; after Claude showed that a strict minus 2 would drop the D21 lower limit, I chose to list it as a known issue for now: we do not do that now and do not need to consider it. (原話：F13 把前後改成一致，使用 user 年資的正負2 ／ 那 F13 就先列為已知的問題吧，畢竟現在沒有做到那些，也不需要去考慮) Later the same day I settled it: with 2 years of work, applying for up to 4 years is fine; "4+" is still OK, 5+ is a stretch. No lower limit is needed: a job that says no years can always go on the list; a job limited to new grads is cut by the separate ceiling rule (D21), so it is outside this question. This is what the code already does. (原話：假設他有2年工作經驗…最高是4年。如果說5年以上或者是4+的話，就比較勉強。4+的話還可以啦，但的確不需要有下限…除非遇到那種限制 new grad 那種，就有另外一個規則會限制了) |
| F14 | low | `check_action` guards only strings the code itself passes; prompt read without `check_read` | | written as a known limit in SIGN-OFF | Genuine, but there is no dangerous function now, so listing it as a known limit is enough. (原話：對，但現在沒有危險功能，列為已知限制就好) |
| F15 | low | Approval file can be written by any process; binds to cards, not a person | | written as a known limit in SIGN-OFF | Genuine; keep it as a known limit. (原話：那 F15 就把標為已知限制吧) |
| F16 | low | Stale GATE section numbers in copied modules | | stale GATE references in comments fixed | Genuine; I confirm the fix is OK. (原話：然後 F16 我也確認 OK，就這樣子) |
| F17 | low | Queued postings dropped silently; duplicate skills counted twice; title matching; prompt injection untested | | closed queue / waiting entries counted in the summary; a skill listed twice counts once (verdict-neutral, same proof); title matching and prompt injection written as limits | Genuine for the small parts, which are not very important; fixing them is enough. False positive for prompt injection: it does not matter here, this app has nothing worth injecting. (原話：17那幾個小問題，我覺得不是太重要，小的問題有修就好了。那你說的 prompt injection 那個沒差，這個 app 沒什麼好 inject 的) |

## 4. Failed cases

- **Held-out precision 0.50** under the 0.70 line ([EVAL_REPORT.md](../EVAL_REPORT.md) §1, §6).
- **SEEDED case `depth-blind-spot` fooled the agent** (§5).
- **SEEDED case `years-only-under-preferred` has no decided answer** (ISSUES 3.1).
- **Controlled failure:** caught, by design ([06-premortem.md](06-premortem.md)).

## 5. Gap Account: what a reviewer of this kind could never reach

A reviewer that reads text, with no tools, once, cannot reach:

- **Whether Isaac's labels are right.** It sees labels, not his reasons or the persona as he
  pictures it. Depth judgments (D27) are his alone.
- **What the boards said on 2026-12-19.** It cannot fetch them or check the saved capture against
  the live site.
- **Runtime behaviour.** It reads code; it cannot run the tests, see the gate prompt, or watch a
  week of daily runs (queue, waiting cards, expiry over time).
- **The model's variation.** One reading of one reply per posting says nothing about how often
  Claude would answer differently.
- **Its own blind spots.** It is the same model family as the builder and the extractor, so it may
  share their assumptions about what job postings mean.
- **Git order and integrity.** It cannot see commits, so it cannot confirm "before / after"
  claims (R29, R32, R36). These are checked in [07-evidence.md](07-evidence.md) instead.
