# Build 6 report: tools/verify.py and the packet wording in approve.py

Date: 2026-12-17. Built by Claude Code. Nothing is staged or committed.

The expected outcomes are in tests/expected/verify_cases.md: cases V1 to V10, the amendment of 2026-12-17 (FINAL-CP64b) and Amendment 2 (FINAL-CP64c). Both amendments were committed before this build.

This report contains no sealed ids, titles, posting text or reply text. The only file names it prints are record files, folders, and copies named by their fingerprints.

## What changed, file by file

### tools/verify.py (new)

One offline command, `python3.13 -B tools/verify.py`. It takes no arguments; `-h` or `--help` prints its docstring.

It runs twelve checks in order. Each prints one line ending in `PASSED: …`, `FAILED: …` (with one indented line per problem) or `SKIPPED: sibling corpus folders not present`. Each check runs inside its own try block, so an error in one becomes that check's FAILED line and the next check still runs (V2 and V3 together).

1. **Sealed ids hash.** vault/final_heldout_ids.tsv matches the value in vault/final_heldout_ids.sha256. The hash is computed internally and never printed.
2. **Labels hash.** vault/final_labels.tsv matches vault/final_labels.sha256.
3. **Seal re-derivation.** `tools/seal_draw.py verify` exits 0 and prints exactly `ok`. Needs the corpus.
4. **Final report rebuild.** `tools/eval_final.py rebuild` exits 0, its last line starts `identical: eval/final/report.md`, and it prints no `differs:` line.
5. **Final report rebuild from the corpus.** The same, with `--from-corpus`. Needs the corpus.
6. **Pair report rebuild.** `tools/pair.py rebuild` exits 0 and prints exactly `identical: eval/pair/report.md`.
7. **approvals.tsv format.** Every line has nine tab-separated columns. Each bad line is named: `approvals.tsv, line N: K columns, not 9`. There is no JSON check (Amendment 2).
8. **outbox/receipts.tsv format.** The same rule and wording.
9. **Approved copies.** Every file in proposals/approved/ is a regular file named `<64 hex>.md` that hashes to its name. Each failure names the exact file.
10. **Outbox copies.** Every outbox/*.md other than receipts.tsv hashes to its name and is byte-identical to the proposals/approved/ copy with the same name.
11. **Tests.** The unittest suite, run in a temporary copy by the same interpreter.
12. **Nothing written** (Amendment 2). Every folder and every file's SHA-256 under the project, excluding .git, is recorded before check 1 and again after check 11. Any entry created, removed or changed fails the check, and each is named.

Rules that apply across the checks:
- The counts in checks 7 to 11 come from the files, never from constants.
- Hidden files (names starting with ".") are not treated as copies.
- A missing record file, folder, hash file or report fails its check; it is never skipped.
- Checks 3 to 6 show only the tool's own status lines, which hold file names and the words ok, identical or differs.

**The summary line.**
- With nothing skipped: `summary: 12 checks: P passed, F failed, S skipped. Full verification.`
- With skips, the line ends instead with `Partial verification: S checks skipped (sibling corpus folders not present); a skipped check did not run and is not counted as passed.`
- With any failure, `Verification failed.` comes before the scope.

**Exit codes.** 0 means no check failed. 1 means at least one check failed. 2 means verify refused: an argument, or a Python older than 3.11.

**V4: no git, no sibling folders.**
- None of the twelve checks uses git. I confirmed that eval_final.py's plain rebuild, pair.py rebuild and seal_draw.py verify never call git, and verify.py doesn't either. A copy with no .git and no enclosing repository is therefore checked the same way.
- If either `../js1-contract-and-watch/` or `../js2-loop-tools-diff/` is absent, checks 3 and 5 are SKIPPED. Every other check still runs.
- If both folders exist but a file in them is missing, the tool's own error is reported as FAILED.
- eval_final.py, pair.py and seal_draw.py are unchanged.

**V5: Python 3.9.**
- The first statements are `import sys` and the version check. Python 3.9 can parse the whole file, so it never fails with a syntax error.
- An older Python gets exactly `refused: Python 3.11 or newer is required; nothing written.` on stdout and exit code 2, before any other import.

**V6: writes nothing.**
- verify.py imports only the standard library, nothing from the project, and sets `sys.dont_write_bytecode`.
- Every process it starts runs with `-B` and `PYTHONDONTWRITEBYTECODE=1`. The environment variable also covers processes that those processes start themselves.
- It opens project files only for reading.

**V7: the test copy.**
- The copy is made with `shutil.copytree` inside a `tempfile.TemporaryDirectory`, outside the project.
- It leaves out .git, every `__pycache__`, vault/ and eval/judge_replies/ (Amendment 2).
- The suite runs as `sys.executable -B -m unittest discover -s tests`, from inside the copy.
- The count is read from `Ran N tests`; the result is unittest's last line, and failing test names are listed.
- The copy is removed when the `with` block exits, whatever the result.

### tools/approve.py (V8 to V10)

**V8: the fingerprint prompt.**
- `confirm` takes the kind of file. For a file directly in packets/ it prints `Type the packet's full fingerprint (64 characters) to confirm:`, and the mismatch line says `this packet's fingerprint`.
- This applies to approve, refuse and withdraw (Amendment 2). For withdraw, the kind comes from the path given on the command line.
- Proposals keep `proposal's`.

**V9: the help text.**
- The help now reads "The approval command, for proposals (APPROVAL.md v2.6) and packets (FINAL_CONTRACT.md §3). Actions: approve, check, withdraw, refuse. Every answer is typed at a prompt."
- The action argument's help lists all four actions, and the file argument's help says `the proposal file (proposals/<file>.md) or packet file (packets/<file>.md)`.

**V10: refusing a packet.**
- refuse no longer asks a packet which posting the refusal turns on. The quote, persona-fact and reason prompts are unchanged.
- The refused line's detail holds only what was typed: the reason, plus the quote and persona fact when given. No posting answer is invented (Amendment 2).
- Proposals are still asked.

**Docstring.** Updated to APPROVAL.md v2.6, with a paragraph on these packet wording changes.

Every other behaviour is unchanged, for proposals and packets alike.

### tests/test_packets.py (one existing test changed, as approved in FINAL-CP64c)

In `test_K3_what_code_cannot_catch`:
- the two fingerprint-prompt assertions now say `packet's` instead of `proposal's`;
- the packet refusal no longer types an answer to the posting question, which is no longer asked.

What K3 tests is unchanged. No other existing test changed.

### tests/test_verify.py (new)

Eleven tests: one per case V1 to V10, plus a second V5 test for the real /usr/bin/python3. That second test skips with a reason when the system Python is 3.11 or newer.

**How V1 to V7 work.**
- They run the real tools/verify.py as a subprocess, copied into a constructed project folder in a temporary directory, outside any git repository.
- The project holds:
  - constructed vault hash pairs and a constructed eval/judge_replies/ file;
  - approvals.tsv with 7 lines, and receipts.tsv with 5 lines (line 2 is a held receipt with a non-empty ninth column);
  - 3 approved copies and 3 matching outbox copies;
  - a small constructed test suite;
  - stubs of seal_draw.py, eval_final.py and pair.py that print a fixed status.
- The stubs import a helper module and also start a process without `-B`, so any bytecode or stray file written into the project would show up.
- Each run gets its own TMPDIR outside the project, so the test can see that verify's temporary copy is gone afterwards.

**How V8 to V10 work.** They run approve.py in-process on test_packets.py's constructed project. V9 runs `--help` as a subprocess in an empty temporary folder.

**Deliberate faults.** As in Build 5, I broke the code on purpose 15 ways and confirmed the tests catch each, then restored both files byte for byte:
- verify stopping at the first failure;
- a skip counted as a pass;
- no `PYTHONDONTWRITEBYTECODE`;
- the copy keeping vault/;
- no before-and-after comparison;
- no hash comparison;
- exit 0 on failure;
- any output accepted from pair.py;
- no outbox-to-approved comparison;
- the test result ignored;
- one sibling folder treated as enough;
- the version check lowered to 3.9;
- refuse asking a packet for a posting;
- withdraw saying "proposal's" for a packet;
- the help naming v2.2.

The first run missed two of them: the missing environment variable and the missing hash comparison. I added the process the stubs start without `-B`, and a V1 sub-case with a sealed file that no longer matches its hash. After that, all 15 were caught.

## Case to test

| Case | Test | Works | Refused or caught |
|---|---|---|---|
| V1 | `test_V1_everything_passes` | All 12 checks PASSED, in order, none missing. The counts (7, 5, 3, 3, 3 tests) come from the files, and a second project with 2, 3 and 1 shows they are not constants. Exit 0, "Full verification", nothing sealed printed | A rebuild stub that says `differs`, and one that exits 0 printing nothing, both FAILED while the other checks still ran. Either sealed file changed by one byte fails its hash check, named without its contents |
| V2 | `test_V2_a_changed_approved_copy` | The unchanged copy passes | One byte appended: check 9 names `proposals/approved/<name>`, check 10 names the outbox copy that now differs, all 12 checks still report, exit 1 |
| V3 | `test_V3_a_malformed_receipt` | Line 2, a held receipt, with its nine columns passes | The ninth column and its tab removed from line 2: `outbox/receipts.tsv, line 2: 8 columns, not 9`. Together with V2 in the same run, checks 8, 9 and 10 all fail |
| V4 | `test_V4_without_the_sibling_folders` | No siblings, no .git and no enclosing repository: checks 3 and 5 read `SKIPPED: sibling corpus folders not present`, the other 10 pass, "Partial verification", exit 0 | One sibling folder alone is still skipped. A broken approvals.tsv still fails without the siblings, exit 1, and the skips stay skips |
| V5 | `test_V5_unsupported_python_version`, `test_V5_the_system_python` | The file parses as Python 3.9. A forced 3.11 passes the version check | Forced 3.9.6 and 3.10, and the real /usr/bin/python3 (3.9.6) with and without `-B`: exactly the one line, exit 2, tree unchanged |
| V6 | `test_V6_verify_writes_nothing` | Passing and failing runs, without `-B`, leave the tree identical with no `__pycache__`, and check 12 PASSED | A stub that writes eval/stray.txt: check 12 FAILED with `created: eval/stray.txt` |
| V7 | `test_V7_running_the_tests` | `3 tests, OK (Python 3.x.y, in a temporary copy, now removed)`. The suite confirms it runs under the same interpreter and that vault/ and eval/judge_replies/ are absent from the copy. Its own write stays in the copy, and TMPDIR is empty afterwards | A failing test: `4 tests, FAILED (failures=1)`, the failing test named, exit 1, TMPDIR empty |
| V8 | `test_V8_the_fingerprint_prompt` | Packet: the packet prompt and mismatch line in approve, refuse and withdraw. A wrong fingerprint records nothing | A proposal still says "proposal's" and never "packet's" |
| V9 | `test_V9_the_help_text` | `--help`: exit 0, names proposals, packets, the four actions, APPROVAL.md v2.6, FINAL_CONTRACT.md §3 and both path forms, and writes nothing | No older APPROVAL.md version is named |
| V10 | `test_V10_refusing_a_packet` | No posting question. The three other prompts appear. One refused line with detail `{"reason": …}` as typed, or with the quote when one is typed. No approved or outbox copy | An empty reason records nothing. A proposal refusal still asks for the posting and records it |

## Test counts

| Interpreter | Before (Step 0) | After |
|---|---|---|
| python3.11 3.11.16 | 749, OK (run in Build 5) | 760, OK |
| python3.12 3.12.16 | 749, OK (run in Build 5) | 760, OK |
| python3.13 3.13.17 | 749, OK (Step 0) | 760, OK |
| python3.16 3.16.0a1 | 749, OK (run in Build 5) | 760, OK |

The last three lines of each, after the build (`<python> -B -m unittest discover -s tests`):

```text
== python3.11 3.11.16
Ran 760 tests in 30.797s

OK
== python3.12 3.12.16
Ran 760 tests in 32.876s

OK
== python3.13 3.13.17
Ran 760 tests in 31.214s

OK
== python3.16 3.16.0a1
Ran 760 tests in 30.735s

OK
```

## Outputs

### `python3.13 -B tools/verify.py` on the real folder

`git status --short .` printed the same thing before and after this run.

```text
verify: final-project (Python 3.13.17)
 1. sealed ids hash: PASSED: vault/final_heldout_ids.tsv matches vault/final_heldout_ids.sha256
 2. labels hash: PASSED: vault/final_labels.tsv matches vault/final_labels.sha256
 3. seal re-derivation (tools/seal_draw.py verify): PASSED: tools/seal_draw.py verify: exit 0
      ok
 4. final report rebuild (tools/eval_final.py rebuild): PASSED: tools/eval_final.py rebuild: exit 0
      rebuild mode: plain (committed files in this folder only; trusts the checker results saved with each reply)
      identical: eval/final/report.md, eval/final/judge_set.tsv
 5. final report rebuild from the corpus (tools/eval_final.py rebuild --from-corpus): PASSED: tools/eval_final.py rebuild --from-corpus: exit 0
      rebuild mode: from corpus (recomputes the rules from the corpus and re-checks every reply against its posting, then the report)
      identical: eval/final/report.md, eval/final/rules.tsv, every reply's checker result, eval/final/judge_set.tsv
 6. pair report rebuild (tools/pair.py rebuild): PASSED: tools/pair.py rebuild: exit 0
      identical: eval/pair/report.md
 7. approvals.tsv format: PASSED: 7 lines, each with 9 columns
 8. outbox/receipts.tsv format: PASSED: 5 lines, each with 9 columns
 9. approved copies (proposals/approved/): PASSED: 3 approved copies, each hashing to its name
10. outbox copies (outbox/): PASSED: 3 outbox copies, each hashing to its name and matching its approved copy
11. tests (unittest, temporary copy): PASSED: 760 tests, OK (Python 3.13.17, in a temporary copy, now removed)
12. nothing written (the project tree before and after): PASSED: 435 entries, the same before and after
summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.
[exit 0]
```

The counts match your 2026-12-17 baseline: 7 approval lines, 5 receipt lines, 3 approved copies and 3 outbox copies. The test count is 760: the 749 of the baseline plus this build's 11.

### `/usr/bin/python3 -B tools/verify.py`

```text
refused: Python 3.11 or newer is required; nothing written.
[exit 2]
```

### The zip-like copy

How the copy was made:
- I ran `git -C <repository root> archive HEAD:fall-2026/prasad-s/final-project`, extracted into `/tmp/build6-zip-XXXXXX/final-project`. It held 348 files.
- Only final-project was in that folder, with no .git, and `git rev-parse` there said "not a git repository".
- HEAD (0ecc142e) does not yet hold this build, so I copied in the four build files: tools/verify.py, tools/approve.py, tests/test_verify.py and tests/test_packets.py. The copy is therefore HEAD as it will be after you commit this build.
- After the run I deleted it, and `ls` confirmed it was gone.

My first attempt ran git archive from inside final-project. Run from a subfolder, git archive keeps only paths under that subfolder, so a tree that already is the subfolder came out empty. Nothing ran in that empty copy, and it was deleted. The second attempt, from the repository root, is the one below.

```text
verify: final-project (Python 3.13.17)
 1. sealed ids hash: PASSED: vault/final_heldout_ids.tsv matches vault/final_heldout_ids.sha256
 2. labels hash: PASSED: vault/final_labels.tsv matches vault/final_labels.sha256
 3. seal re-derivation (tools/seal_draw.py verify): SKIPPED: sibling corpus folders not present
 4. final report rebuild (tools/eval_final.py rebuild): PASSED: tools/eval_final.py rebuild: exit 0
      rebuild mode: plain (committed files in this folder only; trusts the checker results saved with each reply)
      identical: eval/final/report.md, eval/final/judge_set.tsv
 5. final report rebuild from the corpus (tools/eval_final.py rebuild --from-corpus): SKIPPED: sibling corpus folders not present
 6. pair report rebuild (tools/pair.py rebuild): PASSED: tools/pair.py rebuild: exit 0
      identical: eval/pair/report.md
 7. approvals.tsv format: PASSED: 7 lines, each with 9 columns
 8. outbox/receipts.tsv format: PASSED: 5 lines, each with 9 columns
 9. approved copies (proposals/approved/): PASSED: 3 approved copies, each hashing to its name
10. outbox copies (outbox/): PASSED: 3 outbox copies, each hashing to its name and matching its approved copy
11. tests (unittest, temporary copy): PASSED: 760 tests, OK (Python 3.13.17, in a temporary copy, now removed)
12. nothing written (the project tree before and after): PASSED: 381 entries, the same before and after
summary: 12 checks: 10 passed, 0 failed, 2 skipped. Partial verification: 2 checks skipped (sibling corpus folders not present); a skipped check did not run and is not counted as passed.
[exit 0]
```

### `git status --short .`

```text
 M tests/test_packets.py
 M tools/approve.py
?? review/build6_verify_prompt_2026-12-17.md
?? review/build6_verify_report_2026-12-17.md
?? tests/test_verify.py
?? tools/verify.py
```

## What your cases did not cover

These are points where I chose, within the plan you approved:

- **Arguments.** verify refuses any argument except `-h` or `--help`, with exit 2 and the line `refused: verify takes no arguments; nothing written.` The cases don't name an argument refusal.
- **Where refusals are printed.** The V5 refusal and the argument refusal go to stdout, with the check results.
- **Hidden files.** These are ignored in proposals/approved/ and outbox/. A stray `.DS_Store` there is not reported.
- **What approvals.tsv is not checked for.** Nothing checks that each approved line has an approved copy, or that each "handed off" receipt names an outbox copy that exists. Your cases ask for column counts and for copies that match their names and each other.
- **Check 12 and .git.** Check 12 leaves out .git. verify runs no git command, but a change inside .git made by something else at the same time would not be seen.
- **Timeouts.** Each tool run and the test suite have a 30-minute timeout, reported as FAILED if reached. The real run finished well within that; I did not time it.
- **A test of verify's own temporary copy.** In the real folder, check 11's copy includes tests/test_verify.py, whose tests run verify on constructed projects. Nothing recurses into the real folder.

## What I did not check

- **The real rebuilds in tests.** The tests stub them. The real tools ran only in the two real-folder runs above.
- **Other machines.** I ran nothing on another machine or as another user. The zip-like copy ran on this Mac, with the same Python installs.
- **Python 3.9 in tests.** Only /usr/bin/python3 (3.9.6) was run. No other 3.9 or 3.10 interpreter was, and the test forces the version number for those instead.
- **Other folders and commands.** I did not touch approvals.tsv, outbox/, packets/, proposals/ or eval/ in the real folder, and never approved, refused or checked packets/packet-constructed-6.md there. I did not run `scripts/validate_course.py`. I edited no .md file except this report, and did not touch README.md.
- **Sealed contents.** I did not open, print or count the contents of vault/*.tsv, eval/judge_replies/* or the corpus files. verify read and hashed them internally, and printed only statuses, counts and file names.
- **Line coverage.** Not measured.
