# Build 1 report — the final's labeling mode and the seal check (2026-12-13)

Built by Claude Code from FINAL_CONTRACT.md (§5, §6) and tests/expected/label_final_cases.md, both committed in FINAL-CP4 (2949c628) before this build, with Prasad's answers to the nine open questions and his three added points. Nothing is staged or committed. This report contains no posting id, title, location or text.

## Before the build (Step 0)
- `git log -1 -- .`: 2949c628, subject starting "FINAL-CP4".
- `git status --short .`: empty.
- SEAL.md: `## Amendment — 2026-12-13 (final project)`.
- Case IDs in tests/expected/label_final_cases.md: L1–L6, S1, S2.
- `shasum -a 256 -c vault/final_heldout_ids.sha256`: `vault/final_heldout_ids.tsv: OK`.
- Test suite: 693 tests, OK.

The sealed file was never opened, printed or read by me. Its contents were read only inside the programs (label_view's seal check, seal_draw verify, shasum), whose outputs are "OK", "ok" or a test count.

## What changed, file by file

### tools/label_view.py
- **`--set js3|final`**, before the command, default `js3`. Without it, or with `--set js3`, every command runs the same code as before. The parser rejects abbreviations of the option (`allow_abbrev=False`), and any bad command line still prints the one fixed usage line. That line is unchanged because `test_command_line_errors_never_repeat_an_argument` pins its exact text.
- **`check_final_seal`** runs first in final mode, before any set file or corpus file is read. `vault/final_heldout_ids.sha256` must be one line, `<sha256>  vault/final_heldout_ids.tsv`.
  - If the sealed file's SHA-256 differs, or the sealed file can't be read, every command prints the one fixed line `error: refused: vault/final_heldout_ids.tsv does not match vault/final_heldout_ids.sha256; final mode does not run` and exits 1, with nothing on stdout (point 1 of the go-ahead).
  - A missing or malformed hash file gets its own one-line refusal, also exit 1.
- **`load_final_sets`** checks the seal, then runs `load_sets` unchanged, so every existing guard still applies: headers, recomputed ranks, JS3's set size of 30, and no posting in two sets. It then requires the final's set to hold 20 postings and orders it by rank across both groups (positions 1–20), as JS3 mode orders its 30.
- **`final_position_of`**: `show` takes a position from 1 to 20. Ids from JS3's set, the exposed set or the final's set are refused by kind and never repeated.
- **`cmd_final_list`, `cmd_final_show`, `cmd_final_template`, `cmd_final_check`** match the JS3 commands. `show` uses the same `find_job` and `show_lines`, so it prints exactly what JS3 mode prints. `find_job` gained a `set_name` keyword (default `"JS3's set"`), which only words the refusal for a posting missing from the corpus.
- **The labels check** now has one shared core, `_label_problems`.
  - `check_labels` (JS3; also called by tools/measure.py) calls it with the same size, set name, message wording and order as before.
  - `check_final_labels` calls it for the final's set, with JS3's set and the exposed set as the foreign sets, and adds one check: a posting named on two lines gives `line N (position p): this posting is already on line M`.
  - Messages name lines and positions only, never a cell.
- **The docstring** describes both modes. The `--help` text now mentions `--set`, and its "positions 1-30" wording became mode-neutral.

### tools/seal_draw.py
- **New subcommand `verify`** (`cmd_verify`, `differing_files`). There was no read-only re-derivation before: `replace-js3` compares the final and exposed files but refuses once the v2 file exists, writes the v2 file, never compares it, and reports a line number.
  - `verify` re-derives all three set files with `build` and `replacement_sets`, the code that wrote them. The sizes are fixed as SEAL.md §4 and §8 recorded them (`VERIFY_SIZES`: final 15+5, exposed 22+8, v2 22+8).
  - It compares each file with vault/ byte for byte and writes nothing.
  - It prints `ok` (exit 0), or `vault/<name>` for each file that differs or can't be read (exit 1). If the corpus or the seen list can't be read, it stops with an error naming that file path.
- **The docstring and the `--help` description** now cover `verify`.

### tests/test_label_final.py (new)
Eight tests, one per case, all on constructed folders in temporary directories. The label tests reuse tests/test_label_view.py's `Fixture` and add the hash file. The seal tests build a constructed corpus and run `draw` and `replace-js3` with the sizes SEAL.md records, then `verify`. No existing test file changed.

## Case to test

| Case | Test |
|---|---|
| L1 | `test_label_final.LabelFinalCases.test_L1_final_show_prints_the_posting_and_nothing_about_it` |
| L2 | `test_label_final.LabelFinalCases.test_L2_a_changed_sealed_file_stops_final_mode` |
| L3 | `test_label_final.LabelFinalCases.test_L3_overlapping_sets_still_refuse_in_final_mode` |
| L4 | `test_label_final.LabelFinalCases.test_L4_checking_a_good_labels_file_reveals_nothing` |
| L5 | `test_label_final.LabelFinalCases.test_L5_a_bad_labels_file_names_positions_not_contents` |
| L6 | `test_label_final.LabelFinalCases.test_L6_js3_mode_is_untouched` |
| S1 | `test_label_final.SealVerifyCases.test_S1_verify_says_ok_or_names_the_one_file` |
| S2 | `test_label_final.SealVerifyCases.test_S2_verify_writes_nothing` |

What each test checks:
- **L1:** the exact output for one Greenhouse and one Ashby posting: board key, id, cleaned title, location, then the text. It also checks that URL, date, department, compensation, group, rank and verdict words don't appear.
- **L2:** two changes — a byte added to the sealed file (a trailing blank line, which every other guard ignores), and a changed recorded hash. Each is run against all four commands, checking exit 1, empty stdout and exactly the fixed line. It also checks that JS3 mode still runs.
- **L3:** all three overlapping pairs, against all four commands.
- **L4:** a valid file gives exit 0, exactly `ok`, and leaves the file unchanged.
- **L5:** a missing row, a duplicate id, an id not in the set, and a verdict outside FILTER.md §5. Every output line must start with its line and position, and no evidence, bad verdict, id or board key may appear.
- **L6:** each command with no `--set` gives the same result as `--set js3`. It also checks the list order, a clean `check`, that a final id is still refused in JS3 mode, and that JS3 mode needs no hash file.
- **S1:** `ok`. Then, for each of the three files in turn, one byte flipped and then the file removed. Each run must print only that file's name, with no ids.
- **S2:** the folder's file list and every file's SHA-256 are identical before and after a passing run and a failing run.

**The tests can fail.** In a scratch copy outside the repo, I broke the code seven ways. Each break made at least one of these tests fail:
- no seal check: L2, L6
- no duplicate-id check: L5
- no overlap check: L3
- `show` printing a group line: L1
- `verify` always saying ok: S1, S2
- `verify` writing a file: S2
- final mode as the default: L2, L6

## Test count
- Before: 693 tests, OK.
- After: 701 tests, OK (`python3.13 -B -m unittest discover -s tests`). The same suite also passes on Python 3.16.0a1.

## Step 3 output
```
$ python3.13 -B -m unittest discover -s tests 2>&1 | tail -3
Ran 701 tests in 3.698s

OK

$ python3.13 -B tools/seal_draw.py verify
ok

$ git status --short .
 M tools/label_view.py
 M tools/seal_draw.py
?? tests/test_label_final.py
```
This report adds `?? review/build1_labeling_report_2026-12-13.md`.

## What the contract and the expected cases did not cover
These are the choices made, from the nine defaults and the three added points:
1. **`list` stays in final mode**, the same as in JS3 mode. You run it; I never ran it on the real files.
2. **A duplicate id is checked in final mode only.** That keeps JS3 mode's messages byte-identical. A row copied whole gives two messages, one for the repeated position and one for the repeated posting.
3. **"Positions only" means `line N (position p)`.** The verdict message lists FILTER.md §5's three words, not the row's word.
4. **`verify`'s sizes are constants**, as SEAL.md records them. If a set is ever redrawn at other sizes, `VERIFY_SIZES` must change with it.
5. **`verify` treats a missing set file as differing**, and names it. A missing corpus or seen-list file is an error that names the file path.
6. **The "once" and "after the judge prompt is frozen" conditions are not enforced** (see below).
7. **The usage line is unchanged**, because an existing test pins it.
8. **`--set` goes before the command.**
9. **`--set js3` is accepted**, and means the same as no option.

Found while building:
- **A missing or malformed hash file** gets its own refusal line rather than L2's fixed mismatch line, because nothing was compared. A sealed file that can't be read gets the fixed mismatch line. The hash file must use shasum's two-space text format; the `*` binary marker is refused.
- **L1 says "exactly four things"**, counting "board key and id" as one; `show` prints them on two lines, as JS3 mode does.
- **Final mode also depends on JS3's v2 file.** Because every existing guard is kept, a broken or wrong-sized v2 file makes final mode refuse too.
- **JS3 mode's `--help` text changed** (it now lists `--set`), and a JS3-mode command line that starts with `--set js3` is now accepted where it used to be a usage error. No command's output changed.
- **`verify` needs the sibling folders** `../js1-contract-and-watch/` and `../js2-loop-tools-diff/` for the corpus and the seen list. The tests don't need them; the real run does. In a clone without them it stops with an error naming the first missing file. This is FINAL_CONTRACT.md §7's issue, and the README should say so.
- **`replace-js3`'s existing mismatch message still includes a line number.** I left it unchanged; `verify` doesn't use it.

## What I did not check
- **That you open the final's set only once.** The tool writes nothing, so it can't count openings. Your commit order and your log are the evidence for this, not the tool.
- **That labeling happens after the judge prompt is frozen as v1.** The tool doesn't look at `eval/judge_prompt_v1.txt` or its commit. Again, your commit order and your log are the evidence.
- **Final mode on the real files.** I never ran `list`, `show`, `template` or `check` with `--set final` against this repo's vault/ or corpus. So it is unchecked whether all 20 sealed postings are found in the corpus (`show` refuses if one isn't) and how their text looks after cleanup.
- **Python 3.11.** It isn't installed here, so the 3.11 floor in FINAL_CONTRACT.md §7 is unchecked. I ran 3.13.17 and 3.16.0a1 only.
- **Other tools.** tools/measure.py, tools/audit.py and the judge-chat tools still work on JS3's set only. The judge-chat tool's final mode (FINAL_CONTRACT.md §5) is not part of this build.
- **`verify` against other sibling-folder states.** It ran once, with the sibling folders as they are on this machine today.
