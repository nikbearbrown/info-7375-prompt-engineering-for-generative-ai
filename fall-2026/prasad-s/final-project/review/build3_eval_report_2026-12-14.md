# Build 3 report: the sealed-set evaluation commands (2026-12-14)

Built against FINAL-CP13b (`00ff8f11`): the contract, `eval/judge_prompt_v2.txt`, E1 to E11 and
their 2026-12-14 amendment. Nothing is staged or committed. I ran no evaluation step on real data.
This report contains no posting ids, titles or posting text.

## Step 0

All six checks passed:
- **a.** The last commit is `fef4aff4 FINAL-CP13: …`.
- **b.** The only untracked file was this build's prompt.
- **c.** The expected cases are E1 to E11.
- **d.** `shasum -c` on the sealed set's hash: `OK`.
- **e.** `vault/final_labels.sha256` is one line in shasum's format. A program confirmed that it names
  `final_labels.tsv` and printed only true or false. I opened nothing it names.
- **f.** The suite: 711 tests, OK.

## What changed, file by file

### tools/eval_final.py (new)

Every command starts with E1's two checks, and every write is create-only (`"x"` mode). No message
names an id, a title or posting text.

- **E1, the seal checks:**
  - `vault/final_heldout_ids.tsv` must match its hash. This uses label_view's own check, with the
    same fixed refusal line.
  - `vault/final_labels.sha256` must be one line naming `final_labels.tsv`.
- **`rules` (E2):** judges the 20 sealed postings with FILTER v2 (`agent/filter.py`'s `V2_OPTIONS`:
  C1, C2, C3 at threshold 0, and C4).
  - **Corpus:** read the way `filter_run.py` reads it: every file checked against
    `vault/corpus_manifest.tsv`, and the latest copy of each posting.
  - **No liveness check:** FILTER v2 has none.
  - **Output:** `eval/final/rules.tsv` with columns `position, verdict, mapped, failed, missing`.
    C4's reason text is left out, because it quotes the posting.
  - **Screen:** counts only.
  - **Labels:** it never reads them, and E2 checks this through the interpreter's file-open audit
    event.
- **`draw` (E3):** writes `eval/final/judge_set.tsv` (position, group), in this order:
  - every posting the rules kept;
  - every posting the rules could not decide;
  - up to 5 risky cases: rejected, with exactly one failed condition;
  - up to 15 of the remaining rejected postings.

  Risky and random picks are the lowest by `sha256("35c8b2b0:<board key>:<id>")`. The draw reads
  only `rules.tsv` and the sealed id list. It refuses once any reply exists.
- **`prepare`, used by `prep_chat.py --set final` (E4):** refusals, in this order:
  1. the E1 checks;
  2. an argument that isn't a position 1–20 (the argument is never repeated);
  3. a missing `rules.tsv` or `judge_set.tsv`;
  4. any of these not tracked by git and unchanged from HEAD: `vault/final_labels.sha256`,
     `rules.tsv`, `judge_set.tsv` and `eval/judge_prompt_v2.txt`;
  5. a position outside the judge set;
  6. a position that already has a valid reply or a recorded abstention;
  7. a prompt that isn't `judge-v2`.

  All of these come before any posting is read.
- **`save`, used by `save_reply.py --set final` (E5, E7):**
  - **Saving:** the reply goes to `eval/judge_replies/position_NN.txt` byte for byte, with
    `position_NN.json` beside it. The JSON holds:
    - the position and the attempt;
    - the model;
    - the prompt version and the prompt's SHA-256;
    - your `--chat` text, as given;
    - the time;
    - the reply's SHA-256;
    - the judge-v2 checker's result: valid or invalid, the verdict, and the problems.
  - **Retry:** `--retry` saves `position_NN_retry.*`. It's allowed only after a first reply failed the
    checker, and a third attempt is refused.
  - **Abstention:** a failed retry also writes `position_NN_abstained.json`.
- **`reveal LABELS` (E9):** refusals, in this order:
  1. the E1 checks;
  2. a labels file that can't be read, or doesn't hash to `vault/final_labels.sha256`;
  3. any judged position without a reply, a retry after a failed reply, or an abstention;
  4. a reply file for a position outside the judge set;
  5. any of these not committed: the labels' hash, `rules.tsv`, `judge_set.tsv`, the prompt, and
     every file in `eval/judge_replies/`;
  6. `vault/final_labels.tsv` or the report already existing;
  7. labels that fail `label_view.check_final_labels`.

  Then it copies the labels byte for byte to `vault/final_labels.tsv`, checks the copy's hash again,
  and writes `eval/final/report.md`.
- **The report (E10):** built only from the committed files: `rules.tsv`, `judge_set.tsv`, the
  replies' saved records, `vault/final_labels.tsv` and the sealed id list.
  - **Numbers for each arm:** fits missed out of fits, fits marked unclear, and non-fits kept out of
    non-fits, plus the count of unclear labels out of 20. When there are no fits, it says "the pool
    shows none".
  - **One row per posting:** position, id, label, the rules' verdict and failed conditions, the
    judge's verdict ("not judged", "invalid", or the verdict, marked "(retry)" where the retry gave
    it), and the full verdict.
  - **Inputs:** every input file's SHA-256.
  - **Deterministic:** no current time and no titles.
- **`rebuild [--from-corpus]` (E11):** writes nothing, and prints which mode ran.
  - **Plain mode:** reads only files in this folder. It redraws the judge set from `rules.tsv`,
    rebuilds the report from the saved checker results, and compares both byte for byte.
  - **`--from-corpus`:** also recomputes `rules.tsv` from the corpus and re-checks every reply against
    its posting.
  - **Result:** "identical: …", or one "differs: <file>" line per file, with exit code 1.
- **The same text in all three places:**
  - The judge's posting block is built from `label_view.find_job` and label_view's cleanup, the text
    you labeled. A missing field shows `(missing)`.
  - The rules judge the same corpus copy through the adapters.
  - Every command that reads a posting checks that the two cleaned versions match. Rules text isn't
    trimmed at its ends, and nothing else differs. On a mismatch it refuses, naming only the
    position.

### agent/replies.py (E6)

- **New argument:** `validate_reply`, `check_format` and `check_citations` take `version=None`.
- **judge-v2 only:** `version="judge-v2"` also accepts `VERDICT: cannot_tell` and the RESUME_FIELD
  `max_years_required`. That field's value must equal the persona's number as text (`3`).
- **v1:** with no version, behavior and messages are unchanged, and `VERDICTS` and `RESUME_FIELDS`
  are unchanged.
- **Other versions:** an unknown version raises a ValueError.

### tools/prep_chat.py, tools/save_reply.py, tools/chat_common.py

- **The new set:** `final` is added to `SETS`. Final mode hands the work to `tools/eval_final.py`. The
  other sets run exactly as before, and their tests are unchanged.
- **prep_chat in final mode:** prints `position`, `set`, `prompt_version` and `characters copied`. It
  refuses `--prompt`.
- **save_reply in final mode:**
  - It requires `--chat`, and refuses `--repeat` and `--prompt`.
  - It prints the paths, the byte count, and `checker: valid` or `checker: invalid (n problems)`.
    It never prints the reply's first line, because a reply quotes the posting.
  - In other modes, `--chat` and `--retry` are refused.
- **Docstrings:** updated for the new mode.

### tests/test_eval_final.py (new, 11 tests)

- **Fixtures:**
  - the constructed project comes from `test_label_view.Fixture`, with a corpus manifest, the
    persona, a copy of the committed prompt, and the sealed set's hash;
  - the constructed labels file sits outside the project folder.
- **Replies:** constructed text, labeled as not Claude output.
- **Git:** E4 and E9 make their own temporary git repository. Without git they skip, with the reason
  "git is not installed: the committed checks (E4, E9) need a temporary git repository". I checked
  this by running the file with `PATH` emptied, in a folder outside any repository: 11 ran, OK, 2
  skipped.

## Case to test

Every test has a case that works and a case that must refuse or catch a problem.

| Case | Test | Works | Refuses or catches |
|---|---|---|---|
| E1 | `test_E1_seal_checks_first` | `rules` runs when both checks pass | A changed sealed set, or no labels' hash: every command (rules, draw, reveal, rebuild, prep_chat, save_reply) refuses and writes nothing. A hash line naming another file is refused. |
| E2 | `test_E2_the_rules_arm` | Exact `rules.tsv` for kept, cannot-tell, risky C2, risky C4 and two-failure postings. An Ashby posting with `isListed: false` is still worth. No text appears. The labels are never opened. | A second run, a corpus file that differs from the manifest, and two cleanups that disagree (names the position only) |
| E3 | `test_E3_the_judge_set` | Three pools against a set computed in the test: the standard pool; seven risky cases capped at 5; all rejected, where 15 are drawn | A second draw, and a draw after a reply exists |
| E4 | `test_E4_preparing_judge_chats` | The clipboard text is the prompt with label_view's block, including `CONTENT: (missing)`, and matches `label_view --set final show`. The screen shows position, set, version and count only. | Nothing committed; each of the four inputs changed after commit; a position outside the judge set; an id instead of a position; `--prompt`; a position that already has a valid reply |
| E5 | `test_E5_saving_replies` | A reply is saved byte for byte, with trailing bytes and `\r\n` kept, and every record field is checked. The `--chat` text is as given, with no tool-made wording. | A second save; no `--chat`; a blank `--chat`; the prompt saved instead of a reply; a direct create-only write |
| E6 | `test_E6_checking_replies` | judge-v2 accepts `cannot_tell` and `max_years_required=3` | judge-v2 rejects `max_years_required=4`. v1 rejects both, with its messages unchanged. An unknown version raises. |
| E7 | `test_E7_an_invalid_reply` | An invalid reply, a recorded retry that also fails, and the recorded abstention. A valid retry is used. | A third attempt; a retry after a valid reply; a retry with no first reply |
| E8 | `test_E8_the_full_verdict` | The judge's valid verdict governs (all three words, and a retry). After an abstention, or for a posting that wasn't judged, the rules' verdict is used. | A judged posting with a failed reply and no retry yet has no full verdict (refused) |
| E9 | `test_E9_the_reveal` | Everything committed: the labels are copied byte for byte, the report is written, and the copy matches the hash file's `final_labels.tsv` line | `/nonexistent/labels.tsv`; a labels file one word different; a missing reply; uncommitted replies; a second reveal. None leaves labels or a report. |
| E10 | `test_E10_the_report` | Exact numbers with denominators for both arms, including "fits marked unclear". The judge counts, the rows, every id, and no title, text or time. | "the pool shows none" when there are no fits; a labels file that fails label_view's check |
| E11 | `test_E11_recomputing` | Plain and `--from-corpus` both say identical. With the corpus removed, plain mode still works and opens nothing outside the folder (audit event). | An edited report gives "differs" in both modes. A saved checker result the reply doesn't support is caught by `--from-corpus`. `--from-corpus` without the corpus refuses. |

**Mutation check.** I ran 21 deliberate breakages on a scratch copy with no vault, state or
proposals, and each was caught by the test named:

| Breakage | Caught by |
|---|---|
| Changed seed | E3, E10 |
| Risky cap of 6 | E3 |
| `cannot_tell` left out of the judge set | E3 and others |
| No git check in prep_chat | E4 |
| Any position allowed | E4 |
| "not stated" instead of `(missing)` | E4 |
| Overwrite allowed | E5 |
| Tool-made chat wording | E5 |
| No abstention | E7, E8, E10 |
| An unclear fit not counted as missed | E10 |
| No labels hash check at the reveal | E9 |
| No readiness check at the reveal | E9 |
| No report comparison in the rebuild | E11 |
| No reply re-check in the rebuild | E11 |
| No same-text check | E2 |
| The judge's word used after an abstention | E8, E10 |
| A draw after a chat | E3 |
| Risky cases labeled random | E3, E10 |
| v1 loosened | E6 |
| A third attempt allowed | E7 |
| A no-op change (control) | nothing, as expected |

The overwrite breakage first survived, because every caller checks before writing. I added a direct
create-only check to E5, and it is now caught.

## Test count

The suite had 711 tests before this build and has 722 after (711 + E1 to E11). No existing test
changed. I ran `python3.13 -B -m unittest discover -s tests`. The last three lines:

```text
Ran 722 tests in 5.727s

OK
```

## Step 3 on the real repo

```text
$ python3.13 -B tools/prep_chat.py 1 --set final
refused: eval/final/rules.tsv does not exist; no judge chat before the rules arm and the draw
(exit 1)

$ python3.13 -B tools/eval_final.py reveal /nonexistent/labels.tsv
refused: cannot read the labels file (FileNotFoundError); nothing revealed
(exit 1)
```

- **What prep_chat refused on:** the first missing input, `rules.tsv`. The judge set doesn't exist
  either.
- **E1 on the real repo:** both commands passed E1's checks first. The sealed set matched its hash,
  and the labels' hash file was well formed.
- **Before any posting was read:** both refused before reading any posting or the labels.
- **Nothing written:** no `eval/final/`, `eval/judge_replies/` or `vault/final_labels.tsv` was
  created.

`git status --short .` after Step 3, before this report was written:

```text
 M agent/replies.py
 M tools/chat_common.py
 M tools/prep_chat.py
 M tools/save_reply.py
?? tests/test_eval_final.py
?? tools/eval_final.py
```

## The commands you will run, in order

Commit after each numbered step.

1. **The rules arm:** `python3.13 -B tools/eval_final.py rules`. Commit `eval/final/rules.tsv`.
2. **The draw:** `python3.13 -B tools/eval_final.py draw`. Commit `eval/final/judge_set.tsv`. Its
   first column lists the positions to judge: positions only, no ids.
3. **One judge chat per position N in the judge set:**
   1. Run `python3.13 -B tools/prep_chat.py N --set final`. The prompt is now on the clipboard.
   2. Open a new chat, paste, and copy the reply.
   3. Run `python3.13 -B tools/save_reply.py N --set final --model "<model shown>" --chat "<how you
      ran the chat, in your words>"`.
   4. If it prints `checker: invalid`, run `prep_chat.py N --set final` again, use a new chat, and save
      with the same command plus `--retry`. If that fails too, the abstention is recorded for you.

   Commit `eval/judge_replies/` as you go. The reveal needs every reply committed.
4. **The reveal:** `python3.13 -B tools/eval_final.py reveal <your labels file in ~/final-vault/>`.
5. **Check the copy:** run `cd vault && shasum -a 256 -c final_labels.sha256 && cd ..`. It should
   print `final_labels.tsv: OK`.
6. **Recompute:** run `python3.13 -B tools/eval_final.py rebuild`, then
   `python3.13 -B tools/eval_final.py rebuild --from-corpus`. Both should say `identical`.
7. **Commit the results:** commit `vault/final_labels.tsv` and `eval/final/report.md`, last.

## What the contract and the expected cases did not cover

These are my choices.

- **Names and columns:**
  - the file and column names (`rules.tsv`, `judge_set.tsv`, `position_NN[_retry].{txt,json}`,
    `position_NN_abstained.json`);
  - the judge-set group names (`kept`, `cannot_tell`, `risky`, `random`);
  - `-` for "none" in `rules.tsv`.
- **When the checker runs:** at save time, so `save_reply` can say whether a retry is needed.
  - Its problems are stored in the reply's JSON. They can quote the reply's own citations.
  - The screen shows only the problem count.
- **Replies quote postings.** A judge-v2 reply cites posting text in its POSTING_FIELD lines, and E9
  needs the replies committed before the reveal. So quoted posting text enters the repo before the
  labels do. SEAL.md's 2026-12-13 clarification covers chats. Whether it also covers committing
  replies is your call.
- **Which inputs need a commit:**
  - `draw` does not require `rules.tsv` to be committed. prep_chat requires it before the first chat.
  - The reveal also requires the prompt to be committed.
- **The report's words:** both the judge and the rules are shown as worth, not_worth or unclear, and a
  verdict that came from a retry is marked "(retry)".
- **When a retry is valid:** the retry's verdict is the judge's verdict.
- **Hidden files** such as `.DS_Store` in `eval/judge_replies/` are ignored. Any other stray file
  there stops the reveal, naming the file.
- **Refusals in final mode:** `--prompt` in prep_chat and save_reply, `--repeat` in save_reply, and
  `--chat` or `--retry` in the other modes.
- **Text equality:** the two cleanups are compared after trimming both ends, the only difference
  between them.

## What I did not check

- **Real data:** I didn't run `rules`, `draw`, `prep_chat`, `save_reply` or `reveal` on the real files.
  The same-text check has never run on the 20 real postings. If label_view and the rules disagree on
  one, `rules` refuses and names its position.
- **The clipboard:** `pbcopy` and `pbpaste` in final mode are untested. The tests pass a copy function
  and `--from-file`.
- **Real replies:** I haven't seen how a real Claude reply to judge-v2 fares against the checker.
- **Other Python versions:** I ran the suite on 3.13 only.
- **Speed:** label_view's `find_job` re-reads every corpus file for each posting, so `rules` and
  `--from-corpus` read the corpus about 20 times. The tests can't measure how long that takes on the
  real corpus.
- **Rendering:** I haven't seen the report rendered as Markdown anywhere.
