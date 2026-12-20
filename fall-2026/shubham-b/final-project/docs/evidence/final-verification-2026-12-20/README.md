# Final verification, 2026-12-20

> **State: saved by Claude Code on 2026-12-20 from outputs captured the same day between 20:54:05 and 20:55:36 UTC.** This is **FIXTURE** evidence (see [07-evidence.md](../../07-evidence.md)): local tests on the author's machine, with a stub model client, servers on 127.0.0.1, a fake GitHub and no API key. It is not a stranger run, not a clean-copy run, and not a run of committed code.

**Code under test.** Commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8` on branch `wip/r2-remediation-and-packet`, plus the uncommitted working tree listed in [environment.txt](environment.txt). The SHA-256 of `git diff -- src test` is `277af9a67bfb9af1aadd7b6f256aafd02cdef920747b82aabf371eee4d413696`, the same as in [cli-fix-verification-2026-12-20](../cli-fix-verification-2026-12-20/). Fingerprints of `git status`, `git diff` and the untracked files were taken before the first command and after the last one, and were identical. No file was changed, staged or committed by these runs.

## Results

Every command ran from the repository folder (`<repo>` in the files). Steps 2 to 4 added Vitest's JSON reporter to the command, so that each test's status is saved; the default reporter's output is unchanged.

| Step | Command (as run) | Started (UTC) | Exit | Test files | Tests: passed / failed / skipped | Saved output |
|---|---|---|---|---|---|---|
| 1 | `npm run typecheck` | 20:54:05 | 0 | — | no type errors | [typecheck.txt](typecheck.txt) |
| 2 | `npm test -- --reporter=default --reporter=json --outputFile.json=…` | 20:54:12.083 | 0 | 28 passed | 1107 / 0 / 0 | [npm-test.txt](npm-test.txt), [npm-test.json](npm-test.json) |
| 3 | `env -u A11YPROOF_ADAPTER_BROWSER npm run test:adapters -- --reporter=default --reporter=json --outputFile.json=…` | 20:54:18.337 | 0 | 6 passed, 5 skipped (11) | 47 / 0 / 49 | [test-adapters.txt](test-adapters.txt), [test-adapters.json](test-adapters.json) |
| 4 | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters -- --reporter=default --reporter=json --outputFile.json=…` | 20:54:30.771 | 0 | 11 passed | 96 / 0 / 0 | [test-adapters-browser.txt](test-adapters-browser.txt), [test-adapters-browser.json](test-adapters-browser.json) |
| 5a | `npx vitest run test/docs.test.ts` | 20:55:36 | 0 | 1 passed | 84 / 0 / 0 | [docs-test.txt](docs-test.txt) |
| 5b | relative-link and anchor check over 25 Markdown files (below) | 20:55:36 | 0 | — | 255 links, 0 broken | [link-check.txt](link-check.txt) |

The full command of each step, with its output redirection, is in the header of its saved file.

**Exit status.** Each exit status was printed by `echo EXIT=$?` in the same shell right after the command, in the session that ran it. It is not inside the raw outputs. Steps 2 to 4 also record `"success": true` in their JSON reports.

**Finish times.** Each `.txt` header gives the time its output file was last written. The type check's finish time was not recorded; it ended before step 2 started.

**No warnings.** No command printed a warning. One line of step 4 contains the word "error": it is the name of a test of the error path (`a run that throws: the run’s error is reported…`), which passed.

## Why 49 tests were skipped in step 3

The browser tests run only when `A11YPROOF_ADAPTER_BROWSER=1` (`BROWSER_TESTS` in `test/adapters/helpers.ts`). Step 3 ran without it, so these five files were skipped in full:

| File | Tests skipped |
|---|---|
| `test/adapters/browser-isolation.test.ts` | 22 |
| `test/adapters/browser.test.ts` | 8 |
| `test/adapters/browser-pages.test.ts` | 9 |
| `test/adapters/cli-exit.test.ts` | 3 |
| `test/adapters/gate-browser.test.ts` | 7 |
| **Total** | **49** |

Step 4 ran the same 11 files with the variable set, and all 96 tests passed, these 49 included. The browser and its version are in [environment.txt](environment.txt): Chromium headless shell 153.0.8010.12 (Playwright 1.63.0, revision 1243).

## How the links were checked (step 5b)

- **Files.** Every tracked Markdown file plus every untracked one not ignored by Git: `{ git ls-files '*.md'; git ls-files --others --exclude-standard '*.md'; } | sort -u`. The 25 files are in [link-check-files.txt](link-check-files.txt). This folder did not exist yet, so its README was not among them.
- **Checker.** [link-check.py](link-check.py), a short script written by Claude Code for this check and saved here unchanged. For every inline Markdown link whose target does not start with `http`, it checks that the file exists, relative to the linking file. When the link has a `#fragment` and points to a Markdown file, it checks that the fragment matches a heading in that file. It turns headings into anchors the way GitHub does for plain text (lower case, punctuation removed, spaces to hyphens).
- **Result.** "255 relative links checked, 0 broken".
- **Limits.** The script exits 0 even when it finds broken links, so the result is the printed count, not the exit status. It does not check external URLs. It does not check links written as HTML or as reference-style links. Its anchor rule is an approximation of GitHub's and was not compared with GitHub's own rendering.
- **The documentation tests** (step 5a, `test/docs.test.ts`) are separate. They check the wording rules of the docs, for example that the film's numbers appear only as targets.

## New evidence and earlier evidence

- **New in this folder:** the outputs above, captured on 2026-12-20 between 20:54:05 and 20:55:36 UTC.
- **Earlier, unchanged:** the other folders in [docs/evidence/](../), listed in [MANIFEST.md](../MANIFEST.md). The closest is [cli-fix-verification-2026-12-20](../cli-fix-verification-2026-12-20/) (11:43 to 11:44 EST the same day), with the same `src` and `test` code. Its counts match the ones here (28 files and 1107 tests; 11 files and 96 tests with the browser). The working tree here also includes the documentation edits made later that day.

## What was changed from the raw outputs

- In the `.txt` and `.json` files, the absolute path of the working folder is replaced by `<repo>`. Where the raw output named the temporary output folder, that path is replaced by `<scratch>`. Nothing else was changed, and the JSON files are still valid JSON.
- Each `.txt` file has a header above `==== BEGIN OUTPUT ====`, with the command, the times, the exit status, the result and the SHA-256 of its raw output.
- `link-check.py` and `link-check-files.txt` held no path and are saved unchanged.
- The raw outputs are kept locally, outside this repository, with their own checksum list, and are not published.

[SHA256SUMS.txt](SHA256SUMS.txt) lists every other file in this folder. It does not list itself.
