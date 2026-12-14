# Part B: Ashwin's first draft and Claude Code's feedback (2026-12-06)

Ashwin sent a first draft of Part B in chat and asked whether it was "enough and correct" for full points, including
Relative Quartile. Claude Code gave feedback that named gaps and facts about the code, and drafted no wording. Ashwin
then wrote the second version, which is the one in `MY-DECISIONS.md` Part B. Both happened before any Dec 6 trigger
code existed.

## Ashwin's first draft (verbatim)

> B1. I choose the two-watcher race using today’s saved live responses. Run it on a separate copy labeled SEEDED so the test cannot change my live memory. This directly tests whether two watchers can lose each other’s updates.
>
> B2.
>
> 1. With the protected version, I expect one write to succeed and the other to be rejected as stale. After rereading and rebasing, the second watcher should succeed. With the deliberately wrong version, both writes may report success while one overwrites the other’s update.
> 2. If the protected notes start at revision r, they should finish at r+2 with both boards’ updates preserved. For the wrong version, I expect a lost update; the final file may contain only the last writer’s changes.
> 3. I will check the worker event logs for starting revisions, successful writes, stale rejection and rebase. I will compare the final notes with both watchers’ expected updates. A successful exit alone would not prove that both updates survived.
> 4. This protection would not catch incorrect source data, a parsing bug shared by both watchers, or a wrong claim inside an otherwise valid update. It protects the update process, not the truth of the postings.

## Claude Code's feedback (summary of the chat message, same points)

1. **A fact about the code:** the protected protocol can turn the second watcher away as a stale write *or* as
   lock-busy (wait 0.2 s, reread, rebase). The draft named only stale.
2. **"May" is hard to grade:** "may report success" / "may contain" cannot clearly fail; a premortem is marked held or
   not held. Saying what is not predicted (e.g. which board wins) is fine.
3. **"Revision r" is open:** the copy's starting revision is a setup choice (empty, or one older observation loaded
   first); naming it makes "r+2" checkable.
4. **Repetition:** the 2026-11-30 trigger already ran this race on Oct 31 / Nov 9 data with Claude Code's predictions;
   a grader may see it as the same mechanism again. Allowed; flagged so the choice is deliberate.
5. Q3 and Q4 were fine as written; the SEEDED separate copy matches PLAN §7.
6. Not part of B: independence (Part E) and injection-as-data on real data (only a fixture test so far).
7. Relative Quartile depends on other students' work, which Claude Code has not read and will not read.
