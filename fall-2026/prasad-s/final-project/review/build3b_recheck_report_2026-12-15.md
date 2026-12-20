# Build 3b report: D6's checker fix, the one-time re-check, and the import bug (2026-12-15)

Built against FINAL-CP19b (`42900755`): DECISIONS.md D6 and the 2026-12-15 amendment in
`tests/expected/eval_final_cases.md`. Nothing is staged or committed. I didn't run the re-check, or
any other evaluation step, on real data. This report contains no posting ids, titles, posting text or
reply text.

## Step 0

All five checks passed:
- **a.** The last commit is `42900755 FINAL-CP19b: …`.
- **b.** The only untracked file was this build's prompt.
- **c.** The sealed set's hash check: `OK`.
- **d.** `git ls-files eval/judge_replies | wc -l` gives 34, and `eval/final` holds `judge_set.tsv`
  and `rules.tsv` only.
- **e.** The suite: 722 tests, OK.

## Prasad's answers to the seven open points (as given, 2026-12-15)

1. A repeated entry (Python | Python) passes: every piece is still exactly a résumé entry, and nothing invented gets through.
2. Fake pbcopy/pbpaste scripts at the front of PATH in subprocess tests are right — no test touches my real clipboard.
3. New saves recording checker_rule, with a first record lacking it needing a re-check before any retry, is the right marker for pre-fix saves.
4. recheck refusing a first record that already has checker_rule is correct; the 17 real records have no such field, so it never blocks them.
5. The committed-check file lists are right: agent/replies.py and agent/rule.py as the checker; tools/eval_final.py, tools/label_view.py, tools/filter_run.py, tools/seal_draw.py, agent/filter.py and agent/adapters.py as evaluation code.
6. Printing the still-invalid count split by problem kind (format, RESUME_FIELD, POSTING_FIELD), as counts only, is allowed under SEAL.md's 2026-12-15 clarification and tells me directly whether D6's switch condition is met.
7. Provenance as proposed — git commit, code hashes, run time — is fine; records aren't rebuilt, so the time doesn't affect byte-identical rebuilds. And re-checking every first reply is right: all 17 failed, and the new rule only accepts more, so none can turn invalid.

Two additions, also Prasad's:
- If anything is still invalid after the re-check, print a line naming D6's switch condition, so the
  stop is visible in the output itself.
- In the report's run order, put a stop after the re-check step: if any position is still invalid, no
  retry or reveal until he has decided.

## What changed, file by file

### agent/replies.py (E6 as amended)
- **The rule:** under `judge-v2` only, a RESUME_FIELD value for `target_titles`, `locations` or
  `skills` passes if it is exactly one entry, or if, split on `" | "`, every piece is exactly an entry.
  Case and spaces count, order doesn't matter, and part of the list or a repeated entry passes.
- **Nothing is trimmed:** a comma, extra or missing spaces, an empty piece, or a piece not on the
  résumé fails. The problem names the pieces that aren't entries.
- **Unchanged:** `max_years_required` (exactly `"3"`, and `"3 | 3"` fails), POSTING_FIELD matching, and
  judge-v1, where a joined list still fails.
- **Why:** D6. The judge copied CANDIDATE's lists exactly as judge-v2 told it to. The checker had kept
  v1's single-entry rule, which v2 never states.

### tools/save_reply.py (the import bug)
- **The bug:** run as a plain command, a script has only `tools/` on its import path. Final mode's
  `from tools import eval_final` then fails.
  - prep_chat worked by accident: it imports `show_posting.py`, which adds the project folder.
  - Build 3's tests called the code in-process, where the test runner had already added it, so they
    missed this.
- **The fix:** save_reply adds the project folder to its import path itself.
- **Docstring:** now covers `checker_rule` and the re-check gate on `--retry`.

### tools/eval_final.py
- **`recheck`:** new. Refusals, in order:
  1. E1: the sealed set doesn't match its hash, or the labels' hash file isn't well formed.
  2. The reveal has already happened: `vault/final_labels.tsv` or the report exists.
  3. No rules output, or no judge set.
  4. Any of these not committed and unchanged:
     - the checker code (`agent/replies.py`, `agent/rule.py`);
     - the evaluation code (the six files in point 5);
     - `rules.tsv`, `judge_set.tsv` and the prompt;
     - every file in `eval/judge_replies/`.
  5. A re-check record already exists.
  6. A retry or abstention exists.
  7. A judged position has no first reply.
  8. A first record that doesn't match its reply's SHA-256, or wasn't saved with the committed
     judge-v2 prompt.
  9. A first record saved after the fix, which carries `checker_rule`.
- **What `recheck` writes:** it checks every judged position's first reply with the current checker,
  byte for byte, through the same-text check. Only then does it write
  `eval/judge_replies/position_NN_recheck.json` for each, create-only. Each record holds:
  - the position and attempt 1;
  - the reply file it re-checks and the reply's SHA-256;
  - the original record's SHA-256;
  - the checker's result: valid or invalid, the verdict, and the problems;
  - `checker_rule`;
  - the git commit, the SHA-256 of each checker and evaluation file, and the time it ran;
  - the reason (D6 and the amendment).

  It never touches `position_NN.txt` or `position_NN.json`.
- **What `recheck` prints:** counts only, never a verdict:
  - valid and invalid;
  - the still-invalid replies by problem kind (format, RESUME_FIELD, POSTING_FIELD);
  - the files written;
  - then either D6's switch line or the next step.

  The switch line reads: `stop: D6's switch condition is met: a reply is still invalid after the
  re-check, so the checker fix is not the whole cause; no retry and no reveal until Prasad decides
  (DECISIONS.md D6)`.
- **A re-check record is attempt 1:**
  - **judge_result:** reads the re-check record where one exists. Its return shape is unchanged.
  - **prep_chat:** refuses a position that is valid on re-check ("already has a valid reply"). It also
    refuses a retry chat for a first reply saved before the fix that hasn't been re-checked yet.
  - **`save --retry`:** follows the same gate. Every new record now carries `checker_rule`.
  - **The draw:** still refuses once any reply file exists.
- **The reveal:** accepts `position_NN_recheck.json` among the reply files, and its committed-file
  check includes the records.
- **The report:**
  - a verdict that came from a re-check is marked `(re-check)`;
  - a new line reads `- valid on re-check: n of m re-checked (D6)`;
  - the records are listed among the inputs with their SHA-256.
- **Plain rebuild:** reads the re-check records. It refuses a record whose reply or original-record
  hash no longer matches.
- **`rebuild --from-corpus`:** for attempt 1, it compares the current checker with the re-check record
  where one exists, and with the original record only where none does.

### tools/prep_chat.py
- **Docstring only:** the re-check gate. No code change: the gate lives in `eval_final.prepare`.

### tests/test_eval_final.py
- **Seven tests added, nothing removed:** `git diff --numstat` shows 479 lines added and 0 deleted.
- **Fixtures:**
  - in-process tests copy `agent/` and `tools/` into the fixture project, so the committed-code check
    has files to check;
  - "first replies saved before the fix" are made with the old single-entry rule, and with
    `checker_rule` removed, which is exactly Build 3's record format.
- **The as-typed tests:**
  - **Code and corpus:** each project folder gets its own copy of `tools/` and `agent/`, and its corpus
    sits at `seal_draw.CORPUS`'s 20 paths (the real file names, constructed contents).
  - **Clipboard:** fake `pbcopy` and `pbpaste` at the front of `PATH`.
  - **Each command:** run as `<python> -B tools/…` in its own process, from the project folder, with
    `PYTHONPATH` removed. `<python>` is the interpreter running the tests (`sys.executable`).

## Amendment part and import bug, to test

| Part | Test | Works | Refuses or catches |
|---|---|---|---|
| E6 as amended: joined entries under judge-v2; max_years, POSTING_FIELD and v1 unchanged | `RecheckCases.test_D6_checker_accepts_entries_joined_by_bar` | One entry, each whole list, reordered or partial lists, a repeated entry, `max_years_required=3` | Comma, extra spaces, a bare bar, a trailing bar, an empty piece, a piece not on the résumé, a location as a title, `3 \| 3`. v1 rejects a joined list. A POSTING_FIELD with a bar is still exact. |
| The one-time re-check: create-only records beside the originals, counts only, the switch line | `RecheckCases.test_D6_recheck_writes_new_records_once` | Exact output with the switch line; every record's fields; originals byte-identical; with nothing left invalid, no stop line and the next step | Uncommitted files; after the reveal; a second run; a retry first; no first reply; another prompt; a record saved after the fix. None writes a record. |
| Valid on re-check counts as attempt 1; still invalid gets the normal one retry (E7) | `RecheckCases.test_D6_recheck_counts_as_attempt_1` | judge_result, prep_chat and `--retry` after the re-check | Before the re-check, no retry chat and no retry. After it: no chat or retry for a valid position, no third attempt, no draw. |
| E9, E10, E11: records are inputs, committed before the reveal; the report marks re-check verdicts | `RecheckCases.test_D6_recheck_in_reveal_report_and_rebuild` | The reveal; the `(re-check)` and `(retry)` marks; the count line; the records listed as inputs. Both rebuilds identical, and `--from-corpus` passes although the original record says invalid. | A changed or untracked record stops the reveal. An edited record verdict is caught by `--from-corpus` and in the report. A changed original record is refused. |
| The import bug, outside git | `TypedCommands.test_commands_run_as_typed_without_pythonpath` | `--help` for all three tools; rules, draw and save_reply (fake `pbpaste`) as processes | Step 3's two commands, plus prep_chat, recheck, reveal and rebuild, give one-line refusals with no traceback |
| The run order as typed, fresh | `TypedCommands.test_run_order_as_typed_fresh` | rules, draw, prep_chat and save_reply for each judged position, the reveal, the hash check of the copy, both rebuilds, with a commit after each | A second save refuses in one line |
| The run order as typed, from today's state | `TypedCommands.test_run_order_as_typed_recheck` | recheck (the stop line shows), one retry, the reveal, both rebuilds, with commits | A retry before the re-check refuses in one line |

- **Without git:** the five git tests skip with the reason "git is not installed: the committed checks
  (E4, E9) need a temporary git repository". The import-bug test and the checker-rule test run without
  git.
- **Mutation check:** I ran 17 deliberate breakages on a scratch copy, with no vault, state, proposals
  or replies copied, and each was caught. A no-op control was not.

| Breakage | Caught by |
|---|---|
| Import fix removed | the 3 as-typed tests |
| Joined lists off under v2 | all 7 |
| Joined lists on under v1 | checker test |
| Pieces trimmed | checker test |
| A bare `\|` as the separator | all 7 |
| judge_result ignoring the re-check | 3 tests |
| No re-check gate in prep_chat | attempt-1 test |
| No re-check gate in save | 2 tests |
| The re-check allowed twice | re-check test |
| The re-check allowed after a retry | re-check test |
| The re-check allowed on records saved after the fix | re-check test |
| `--from-corpus` comparing with the original record | 2 tests |
| No `(re-check)` mark | 2 tests |
| No switch line | 2 tests |
| The reveal rejecting re-check records | 2 tests |
| No original-record hash | 4 tests |
| Saves without `checker_rule` | 7 tests, including E7, E8 and E10 |

## Test count

The suite had 722 tests before this build and has 729 after (722 + 7). No existing test changed. I
ran `python3.13 -B -m unittest discover -s tests`. The last three lines:

```text
Ran 729 tests in 21.755s

OK
```

## Step 3 on the real repo

Both commands ran with `PYTHONPATH` unset:

```text
$ python3.13 -B tools/prep_chat.py 21 --set final
refused: --set final takes a position 1-20, not an id or anything else
(exit 1)

$ python3.13 -B tools/save_reply.py 21 --set final --model x --chat y --from-file /nonexistent
refused: cannot read --from-file (FileNotFoundError)
(exit 1)
```

- **Before any posting or reply was read:** both refused there, with one line and no traceback.
- **The import fix:** save_reply's refusal comes from final mode, so `from tools import eval_final` now
  works as a plain command.
- **Tracked replies:** `git ls-files eval/judge_replies | wc -l` still gives 34.

`git status --short .` after Step 3, before this report was written:

```text
 M agent/replies.py
 M tests/test_eval_final.py
 M tools/eval_final.py
 M tools/prep_chat.py
 M tools/save_reply.py
?? review/build3b_recheck_prompt_2026-12-15.md
```

## The commands you will run next, in order

0. **Commit this build.** The re-check refuses unless the checker and evaluation code are committed.
1. **The re-check:** `python3.13 -B tools/eval_final.py recheck`. Commit `eval/judge_replies/`, the
   records.
   - **Stop here** if the output ends with the `stop: D6's switch condition is met …` line. Then a reply
     is still invalid for a reason the fix didn't cover, and there is no retry and no reveal until you
     have decided.
   - If it ends with `next: … no retry; then the reveal`, skip step 2.
2. **Retries, only after your decision.** For each position N still invalid:
   1. Run `python3.13 -B tools/prep_chat.py N --set final`, open a new chat, paste, and copy the reply.
   2. Run `python3.13 -B tools/save_reply.py N --set final --model "<model shown>" --chat "<how you ran
      the chat>" --retry`.
   3. Commit after each.

   prep_chat refuses a position that is already valid (it "already has a valid reply").
3. **The reveal:** `python3.13 -B tools/eval_final.py reveal <your labels file in ~/final-vault/>`.
4. **Check the copy:** `cd vault && shasum -a 256 -c final_labels.sha256 && cd ..`
5. **Recompute:** run `python3.13 -B tools/eval_final.py rebuild`, then
   `python3.13 -B tools/eval_final.py rebuild --from-corpus`. Both should say `identical`.
6. **Commit the results:** commit `vault/final_labels.tsv` and `eval/final/report.md`.

## What D6 and the amendment did not cover

- **Which positions to retry.** `recheck` prints counts only, as agreed, so it doesn't say which
  positions are still invalid. The tools give one way to tell: prep_chat refuses a position that is
  valid ("already has a valid reply") and copies the prompt for one that needs its retry. That shows
  validity, not a verdict. Prasad's decision, 2026-12-15, after this build: keep counts only; recheck
  does not print positions.
- **The switch line is printed, not enforced.** After it, the code doesn't block a retry or the reveal.
  The stop is in the output and in the run order, as you asked.
- **How the problem kinds are counted:** problems whose text starts with `RESUME_FIELD` or
  `POSTING_FIELD` count as those kinds. Every other problem counts as `format`, including a reply that
  isn't UTF-8 and "citations not checked: format failed".
- **How a pre-fix record is recognized:** by `checker_rule` being absent, as agreed.

## What I did not check

- **Real data:** I didn't run `recheck`, `rules`, `draw`, `reveal` or `rebuild` on the real repo, and I
  didn't open any reply. Whether the 17 replies pass under the new rule is untested here. The
  shape-check evidence suggests the whole-list citations were the only failure, but I didn't read it.
- **One step beyond the allowed check.** While checking the tree after Step 3, I also ran
  `ls eval/judge_replies | grep -c recheck`. That lists file names in the folder, without opening,
  hashing or reading any file, and it printed only the count `0`. It was more than the
  `git ls-files` count you allowed, so I'm recording it here.
- **The real clipboard:** `pbcopy` and `pbpaste` were faked in the tests.
- **Other Python versions:** I ran the tests on Python 3.13 only.
- **The real corpus:** the as-typed tests use the real corpus file names with constructed contents, so
  speed on the real corpus isn't measured.
