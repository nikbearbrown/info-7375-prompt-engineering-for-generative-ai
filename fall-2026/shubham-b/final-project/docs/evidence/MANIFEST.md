# Evidence manifest

> **State: drafted by Claude Code on 2026-12-18 from the files in this folder.** Each SHA-256 below was computed from the file as it is in this folder. This manifest does not list itself.

> **Updated by Claude Code on 2026-12-20:** adds the folders `loop-fix-verification-2026-12-20/` (after the ADR-0021 fix), `gate-origin-fix-verification-2026-12-20/` (after the ADR-0022 fix) and `cli-fix-verification-2026-12-20/` (after the entry-point fixes). The 2026-12-18 entries below are unchanged. The folders `final-runs-2026-12-20/` and `clean-clone-2026-12-20/` were not listed then; they are listed since the final corrections below.

> **Updated by Claude Code on 2026-12-20, later:** names the bundle of the third real-model run, which is kept outside this repository, and corrects what was said about the ADR-0022 gate. No file was added to this folder, and the checksum list is unchanged.

> **Updated by Claude Code on 2026-12-20, later still:** names the three bundles of the human-gate experiments (a refusal, an approval and a failed first attempt at the approval) and the folder of free checks made before them. All four are kept outside this repository, with the SHA-256 of each one's own checksum list below. No file was added to this folder, and the checksum list at the end is unchanged.

> **Updated by Claude Code on 2026-12-20, final verification:** adds the folder `final-verification-2026-12-20/` (type check, default suite, adapter suite with and without the browser, documentation tests and a link check, all captured between 20:54:05 and 20:55:36 UTC) and its fourteen checksums at the end of the list. Every earlier entry and checksum is unchanged.

Verify from this folder (`docs/evidence/`) with `shasum -a 256 <file>`, or paste the block at the end into `shasum -a 256 -c`.

## What this evidence does not show

- **No file here verifies the code as submitted.** Every 2026-12-18 file below was produced on 2026-12-18 **before** the cross-origin subresource redirect fix ([ADR-0020](../DECISIONS.md)). The fix changed `src/adapters/playwright-scanner.ts` and added a regression test after these runs.
- **Every run in this folder is FIXTURE evidence** (see [07-evidence.md](../07-evidence.md)): local fakes, a stub model, the author's machine. No file here is output from a real language model, a real website, a real GitHub repository or a person using the system.
- **No 2026-12-18 file identifies the commit it ran against.** The 2026-12-18 final-run outputs do not record one, and the PF-04 environment file has its commit identifiers redacted.
- The 64-character values are SHA-256 checksums of files. They are not Git commit identifiers.

## Before the scanner redirect fix: the eight files in this folder

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [final-runs-2026-12-18/typecheck.txt](final-runs-2026-12-18/typecheck.txt) | `ddb65db64411442906d368d26c53b709783975c05dae6f8d0a096663ff967747` | `npm run typecheck` (`tsc --noEmit`) started 03:08:50 EST, exited 0 and printed no errors (Node v24.22.3, TypeScript 5.9.3) | Before the fix. The raw output is kept locally; its SHA-256 is in the file's header. Its header says it was not changed from the raw output |
| [final-runs-2026-12-18/npm-test.txt](final-runs-2026-12-18/npm-test.txt) | `96f1c1818e8a21f7a05ecbd2812ddbf6dcc01c11711a668a852b69a3b65be541` | `npm test` started 03:08:52 EST and exited 0: 27 test files, 1093 tests passed | Before the fix. The default suite only: `vitest.config.ts` excludes `test/adapters/`, so no adapter or real-browser test is included. One change from the raw output: the working-folder path is replaced by `<repo>`. The raw output is kept locally; its SHA-256 is in the header |
| [pf04-scripted-run-2026-12-18.raw-output.public.txt](pf04-scripted-run-2026-12-18.raw-output.public.txt) | `e7afab8f72ab645a86520c98701aeb4db2c7a9f4b3cb3cf1e66262ba5800605a` | `npx vitest run test/controlled-failure.test.ts --reporter=verbose` started 02:04:38 EST: 1 file, 18 tests passed | Before the fix. A sanitized copy, not the original: one redaction (the local repository path, replaced by `<repo>`). Stub model and fakes. The closing `exit status of vitest:` line has no value recorded. Full record: [PREMORTEM.md](../PREMORTEM.md) |
| [pf04-scripted-run-2026-12-18.environment.public.txt](pf04-scripted-run-2026-12-18.environment.public.txt) | `45d61e0d67fc19221b471095e2de9ea58f6c91b9b82dffd5170d4a18a7a174dd` | The environment of that run, recorded 02:04:34 EST: tool versions, branch `main`, 39 changed or untracked paths (the remediation was not yet committed), a SHA-256 fingerprint of the code and of the test file | A sanitized copy: two Git commit identifiers redacted. It describes the working tree at that moment, not a commit |
| [pf04-scripted-run-2026-12-18.capture.ts](pf04-scripted-run-2026-12-18.capture.ts) | `66646b7b12f101e37451fda81ca86d5755bd35629e6daf15c86fe40221563090` | The script that reran the PF-04 fixture with the same stub model to print what the test does not: each call, policy decision, ledger and stop reason | Not a test and not the real model. It imports from `../../src` and `../../test`, so it runs only inside this folder's layout. An unchanged copy of its original |
| [pf04-scripted-run-2026-12-18.defs.generated.ts](pf04-scripted-run-2026-12-18.defs.generated.ts) | `f91d692361d27f82bdca00d74b38b8da8ebec43c66d98fa37c537582b45b0eaa` | The fixture definitions (the hidden instruction and the poisoned violation) that the capture script read from `test/controlled-failure.test.ts` | Generated, not written by hand. An unchanged copy of its original |
| [pf04-scripted-run-2026-12-18.capture-output.txt](pf04-scripted-run-2026-12-18.capture-output.txt) | `46b7348efe954f50cc716a9817a63cc7162d8e20db7dea163b638bf0569a288d` | Output of the capture script, started 02:05:20 EST: for each of the 14 attack variants, the stub model's tool call, the policy decision, the ledger and the raw tool counts; then a control run on a clean page | Before the fix. Stub model, fake tools, the same uncommitted working tree as the run above. An unchanged copy of its original |
| [pf04-scripted-run-2026-12-18.sha256.public.txt](pf04-scripted-run-2026-12-18.sha256.public.txt) | `4ab4b11d60111b778878b81b341d4053e40a93e0e29e68af800354bccc745ed3` | The PF-04 checksum list: the five published PF-04 files above, and where the two sanitized copies came from | It does not list itself or the two final-run files |

## After the repeated-violation fix (ADR-0021): `loop-fix-verification-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8` plus uncommitted changes: the ADR-0021 fix in `src/loop.ts`, its tests in four files under `test/`, `docs/CONTRACT.md`, and the author's own edits to `README.md` and `docs/10-transfer-reflection.md`. Each file's header records the working-tree changes and the SHA-256 of `git diff -- src test`. This commit includes the ADR-0019 and ADR-0020 scanner fixes.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [loop-fix-verification-2026-12-20/typecheck.txt](loop-fix-verification-2026-12-20/typecheck.txt) | `9988dfcf3e1126a5df892c2a42f08502c9cdf425e98a6c553be44d9aaa35f7b1` | `npm run typecheck` exited 0 and printed no errors; output written 04:27:54 EST | The start time was not recorded. The exit status was read with `echo $?` in the same shell, not by a wrapper. Not committed code |
| [loop-fix-verification-2026-12-20/npm-test.txt](loop-fix-verification-2026-12-20/npm-test.txt) | `e2458782308e57e63763c5e1caf0e64c05a1bbc6e2db508a0a0ab5cba51b143b` | `npm test` started 04:27:56 EST and exited 0: 27 test files, 1099 tests passed | The default suite only (no `test/adapters/`). One change from the raw output: the working-folder path is replaced by `<repo>` |
| [loop-fix-verification-2026-12-20/test-adapters-browser.txt](loop-fix-verification-2026-12-20/test-adapters-browser.txt) | `3fef40d3c0221991d74e2b3ac7e46e80c0f3151d3bdabe562463cd778b9f279e` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 04:28:00 EST and exited 0: 9 test files, 86 tests passed, in real Chromium on 127.0.0.1 | Stub model client, no network beyond loopback. One change from the raw output: the working-folder path is replaced by `<repo>` |
| [loop-fix-verification-2026-12-20/SHA256SUMS.txt](loop-fix-verification-2026-12-20/SHA256SUMS.txt) | `c6fd6488bae2fc7e59764a7951980d8e88ddd76292c4eb2626d5c722c2b08897` | The checksums of the three files above, from inside the folder | It does not list itself |

Tool versions in the headers were read when the files were saved, not inside the runs.

## After the review-gate origin fix (ADR-0022): `gate-origin-fix-verification-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8` plus uncommitted changes: the ADR-0021 changes above, the ADR-0022 fix in `src/gate/http.ts`, its tests in `test/gate.http.test.ts` and the new, untracked `test/adapters/gate-browser.test.ts`, and the documentation. Each file's header records the start and finish times, the exit status (taken by the capture script in the same shell), the working-tree changes, the SHA-256 of `git diff -- src test` and the SHA-256 of the untracked test file. A first capture of the same five commands, at 05:04 EST, had a failing type check (exit 2: DOM names in that test file, which the project compiles without). The test file was corrected and all five commands were run again at 05:07 EST. **The first capture was superseded and not retained:** its files in this folder were overwritten by the second capture, no copy was kept, and it is not reproduced or reconstructed anywhere.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [gate-origin-fix-verification-2026-12-20/typecheck.txt](gate-origin-fix-verification-2026-12-20/typecheck.txt) | `9e913e33db6220147474f69a6e44c87b31a63c3ca4869a83a7bae8b64dba0da6` | `npm run typecheck` started 05:07:55 EST and exited 0 with no errors | Not committed code |
| [gate-origin-fix-verification-2026-12-20/npm-test.txt](gate-origin-fix-verification-2026-12-20/npm-test.txt) | `58613b16f1d0c8e9731d702b80a7b9bd7093790e517dab5cf9b1a4125f7c4867` | `npm test` started 05:07:57 EST and exited 0: 27 test files, 1100 tests passed | The default suite only (no `test/adapters/`). One change from the raw output: the working-folder path is replaced by `<repo>` |
| [gate-origin-fix-verification-2026-12-20/docs-test.txt](gate-origin-fix-verification-2026-12-20/docs-test.txt) | `2302e63d571729231533f468d05a0d0586eafd529c60f030a908d5fb03d1c000` | `npx vitest run test/docs.test.ts --reporter=verbose` started 05:07:59 EST and exited 0: 84 tests passed | These tests are also part of `npm test`. One change from the raw output: the working-folder path is replaced by `<repo>` |
| [gate-origin-fix-verification-2026-12-20/test-adapters-browser.txt](gate-origin-fix-verification-2026-12-20/test-adapters-browser.txt) | `ebe89aa47f98274ab9d2e3b507ed2aa415f68004479053247da672d34e915791` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 05:08:00 EST and exited 0: 10 test files, 93 tests passed, in real Chromium on 127.0.0.1 | Stub model client, no network beyond loopback. One change from the raw output: the working-folder path is replaced by `<repo>` |
| [gate-origin-fix-verification-2026-12-20/gate-browser-verbose.txt](gate-origin-fix-verification-2026-12-20/gate-browser-verbose.txt) | `80d99ecf131b9b97dd26246aa79ef42fb634f98a7edcdad4a3d92bacb4b5477d` | The 7 real-browser gate tests, each named, started 05:08:53 EST and exited 0: 7 passed | Chromium only. Fake publisher and fake GitHub; no real pull request; no model. Also counted in the run above |
| [gate-origin-fix-verification-2026-12-20/SHA256SUMS.txt](gate-origin-fix-verification-2026-12-20/SHA256SUMS.txt) | `e02e90c06a922824ab845d8f5e13a068f3e152f641f7d2a520c69daca748464a` | The checksums of the five files above, from inside the folder | It does not list itself |

Tool versions in these headers were also read when the files were saved.

## After the entry-point fixes: `cli-fix-verification-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8` plus uncommitted changes: everything in the folder above, and the entry-point fixes (the browser is closed when a run ends; the summary line names why the run stopped) in `src/cli/a11yproof.ts` and the new, untracked `src/cli/finish.ts`, with the new, untracked tests `test/cli-finish.test.ts` and `test/adapters/cli-exit.test.ts`. Each file's header records the start and finish times, the exit status (taken by the capture script in the same shell), the working-tree changes, the SHA-256 of `git diff -- src test` and the SHA-256 of each untracked file under `src/` and `test/`.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [cli-fix-verification-2026-12-20/typecheck.txt](cli-fix-verification-2026-12-20/typecheck.txt) | `2f7b2da84ef819788f630355a82e46dda363bed446d2d1d105e2d2f2aa054bf8` | `npm run typecheck` started 11:43:33 EST and exited 0 with no errors | Not committed code |
| [cli-fix-verification-2026-12-20/npm-test.txt](cli-fix-verification-2026-12-20/npm-test.txt) | `431b7b7c6fb1149e79ada56fc2de5bd4991d58d78d3f9eed0959b8183b1d9e62` | `npm test` started 11:43:35 EST and exited 0: 28 test files, 1107 tests passed | The default suite only (no `test/adapters/`). One change from the raw output: the working-folder path is replaced by `<repo>` |
| [cli-fix-verification-2026-12-20/docs-test.txt](cli-fix-verification-2026-12-20/docs-test.txt) | `b1dfff47872d9743303572127e02e511ddba6cabdf0720960944d20766f5201c` | `npx vitest run test/docs.test.ts --reporter=verbose` started 11:43:37 EST and exited 0: 84 tests passed | Also part of `npm test`. Same path change |
| [cli-fix-verification-2026-12-20/test-adapters-browser.txt](cli-fix-verification-2026-12-20/test-adapters-browser.txt) | `a2edeaaf43ec31d4c047afaa688f7987cf014e0918c555c813c98c14b053d2c7` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 11:43:38 EST and exited 0: 11 test files, 96 tests passed, in real Chromium on 127.0.0.1 | Stub model client, no network beyond loopback. Same path change |
| [cli-fix-verification-2026-12-20/cli-tests-verbose.txt](cli-fix-verification-2026-12-20/cli-tests-verbose.txt) | `fcdfedf8d1a9bd5317e2e856006fbd0350a3867fb43f5ec4ba74ebdbfde8efa4` | The entry-point tests, each named, started 11:44:37 EST and exited 0: 7 passed in `test/cli-finish.test.ts`, 3 passed in `test/adapters/cli-exit.test.ts` | No real `--run`; the exit tests use a child process with the shared Chromium, not the entry point itself. Also counted in the runs above |
| [cli-fix-verification-2026-12-20/SHA256SUMS.txt](cli-fix-verification-2026-12-20/SHA256SUMS.txt) | `b3170eabf13683f746551595166a4a795b58daeaf2a2ae2a96c5390539e80998` | The checksums of the five files above, from inside the folder | It does not list itself |

> **Updated by Claude Code on 2026-12-20, final corrections:** lists the two folders `final-runs-2026-12-20/` and `clean-clone-2026-12-20/` (nine files, already in this folder and unchanged; checksums computed from the files), names the evidence bundle of the post-fix run `run_da85439dbfcc`, which is kept outside this repository, and corrects the number of real-model runs with model output from five to six. Commit hashes in this manifest are personal-repository commits (`bagwe-shubham1727/A11yProof`), kept as provenance; the course repository is the source of truth (see the commit references in the [README](../../README.md)).

## Final verification: `final-verification-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8` plus the same uncommitted `src` and `test` changes as the folder above (SHA-256 of `git diff -- src test`: `277af9a67bfb9af1aadd7b6f256aafd02cdef920747b82aabf371eee4d413696`), and the later documentation edits of 2026-12-20. Captured on 2026-12-20 between 20:54:05 and 20:55:36 UTC. Details, including why 49 tests were skipped in the run without the browser and how the links were checked, are in the folder's [README.md](final-verification-2026-12-20/README.md). FIXTURE evidence on the author's machine; not a clean-copy run and not a stranger run.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [final-verification-2026-12-20/README.md](final-verification-2026-12-20/README.md) | `e5d25da25d78ba73d3c0d6880bfc6c5dc039afb7be0ab359721df1cc127afa81` | What was run, when, with which exit status and counts; why 49 tests were skipped in step 3; how the links were checked; what was changed from the raw outputs | Written after the runs, from the outputs in this folder |
| [final-verification-2026-12-20/environment.txt](final-verification-2026-12-20/environment.txt) | `993132b2a5f75df9bcbebe1cc8e6f69029beb8758cb548ea5be684b8dbe7db8d` | Tool, Playwright and browser versions (Chromium headless shell 153.0.8010.12), the commit, the SHA-256 of `git diff -- src test`, the working tree and its fingerprints before and after | Read right after the runs, not during them |
| [final-verification-2026-12-20/typecheck.txt](final-verification-2026-12-20/typecheck.txt) | `a2e59693977aa06c339cd9cbd2dde61bfad70f0f3bbfd296b72df329007c82f1` | `npm run typecheck` started 20:54:05 UTC and exited 0 with no errors | Not committed code. Finish time not recorded |
| [final-verification-2026-12-20/npm-test.txt](final-verification-2026-12-20/npm-test.txt) | `8bf7b8a85afa3dbcf58c45701cc7950e1bfe53fad4e35c674364a12b09343f51` | `npm test` (with a JSON reporter added) started 20:54:12 UTC and exited 0: 28 test files, 1107 tests passed, 0 failed, 0 skipped | The default suite only (no `test/adapters/`). Paths replaced by `<repo>` and `<scratch>` |
| [final-verification-2026-12-20/npm-test.json](final-verification-2026-12-20/npm-test.json) | `53e7b99e8a5a283bc63c14d5146310fb849b36ab6531fbb9b905dbe6ea56dd27` | The JSON report of the same run: the status of each test | Same path change; still valid JSON |
| [final-verification-2026-12-20/test-adapters.txt](final-verification-2026-12-20/test-adapters.txt) | `8c9c1c6737f68408e7e1b5d6235ec5dc0104d9b8a9cde94814a9f531fc351dff` | `npm run test:adapters` without `A11YPROOF_ADAPTER_BROWSER` started 20:54:18 UTC and exited 0: 6 files passed and 5 skipped; 47 tests passed, 0 failed, 49 skipped | The 49 skipped tests are the browser tests, which need the variable. Same path change |
| [final-verification-2026-12-20/test-adapters.json](final-verification-2026-12-20/test-adapters.json) | `885894629e1c7f3b56e2c554bb67c4ee8048205f2455a6d2d7977461c2b112ef` | The JSON report of the same run, which names each skipped test | Same path change |
| [final-verification-2026-12-20/test-adapters-browser.txt](final-verification-2026-12-20/test-adapters-browser.txt) | `aaccce43089d3820e23b910641f55b7cb3658bb96a2fa4c633806a499e7996e0` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 20:54:30 UTC and exited 0: 11 test files, 96 tests passed, 0 failed, 0 skipped, in real Chromium on 127.0.0.1 | Stub model client, fake GitHub, no network beyond loopback. Same path change |
| [final-verification-2026-12-20/test-adapters-browser.json](final-verification-2026-12-20/test-adapters-browser.json) | `a71778433b3a96f3551ee6ca541fb9088021bf6cb6e254ac9fe9537fd59a8297` | The JSON report of the same run | Same path change |
| [final-verification-2026-12-20/docs-test.txt](final-verification-2026-12-20/docs-test.txt) | `4d138ecd21c377b6a1196c0409df6efe89d59864009ba42f07bc949b2169b8a4` | `npx vitest run test/docs.test.ts` started 20:55:36 UTC and exited 0: 84 tests passed | Also part of `npm test`. Same path change |
| [final-verification-2026-12-20/link-check.txt](final-verification-2026-12-20/link-check.txt) | `856f9099401344ac2c372a9b20e904823e6d26a16d641bc515ae0b2f8232ec8d` | The relative-link and anchor check over 25 Markdown files at 20:55:36 UTC: 255 links, 0 broken | The checker exits 0 even when links are broken; the count is the result. External URLs, HTML links and reference-style links not checked |
| [final-verification-2026-12-20/link-check.py](final-verification-2026-12-20/link-check.py) | `8ab6238b13d8af1a1be3b809c78b4897c4854f51cf14e3ec6e62184ddc4a1ced` | The checker script, unchanged | Written for this check; its anchor rule approximates GitHub's |
| [final-verification-2026-12-20/link-check-files.txt](final-verification-2026-12-20/link-check-files.txt) | `f6ca1b0bcd0e804aa4c5a8986d4250a7c3e31b6c42b0de680611ec5e5073098f` | The 25 Markdown files it checked | Tracked and untracked, not-ignored files at run time |
| [final-verification-2026-12-20/SHA256SUMS.txt](final-verification-2026-12-20/SHA256SUMS.txt) | `d6f46c0ac47a9fc7ab1c1fd2a23480fc95d620844e07df0c8e8a6d4bb370f282` | The checksums of the thirteen files above, from inside the folder | It does not list itself |

## Morning checks before the real-model runs: `final-runs-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8`, with uncommitted edits only to README.md and docs/10-transfer-reflection.md (no `src` or `test` change; each file's header records the working-tree state). Captured on 2026-12-20 between 03:18:46 and 03:19:46 EST. Each file is the raw output with the absolute path of the working folder replaced by `<repo>`; the raw outputs are kept locally and their SHA-256 values are in each file's header.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [final-runs-2026-12-20/typecheck.txt](final-runs-2026-12-20/typecheck.txt) | `5b7b4fb7c0ebe6d0463194f52dd56abc8dd4e299adeb133e556a5a3b9fa6d943` | `npm run typecheck` started 03:18:46 EST and exited 0 | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [final-runs-2026-12-20/npm-test.txt](final-runs-2026-12-20/npm-test.txt) | `bd18a43906657d7083204d8c5f8b5d3f78e8537fb116e0c4491db491e0025409` | `npm test` started 03:18:49 EST and exited 0: 27 test files, 1093 tests passed | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [final-runs-2026-12-20/test-adapters-browser.txt](final-runs-2026-12-20/test-adapters-browser.txt) | `12f4db2bd11424466553320f975dc82b66a4cba3f55fb27faa5889fcbb3d806d` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 03:18:55 EST and exited 0: 9 test files, 86 tests passed (real Chromium on 127.0.0.1) | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [final-runs-2026-12-20/SHA256SUMS.txt](final-runs-2026-12-20/SHA256SUMS.txt) | `19a82bf30174d7378c753561ea5cce1dac2d64290815ebaff68abc5a73f9b09e` | The checksums of the three files above, from inside the folder | It does not list itself |

## Clean-copy run: `clean-clone-2026-12-20/`

Personal-repository commit `8cacbe64e2381990e487195bda2a4a2bc90b66d8`, with no working-tree changes at run time (as each file's header records), starting with `npm ci`. Captured on 2026-12-20 between 03:20:17 and 03:21:15 EST, on the author's own machine: a self-test, **not a stranger run**. Same path replacement as above; raw outputs kept locally, their SHA-256 values in each file's header.

| File | SHA-256 | What it establishes | Limits |
|---|---|---|---|
| [clean-clone-2026-12-20/npm-ci.txt](clean-clone-2026-12-20/npm-ci.txt) | `5b28fc7c16089e846b1382330b1a99aac7b2f3d41fb5313cd8553eeacbfbf1b3` | `npm ci` started 03:20:17 EST and exited 0: 58 packages added | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [clean-clone-2026-12-20/typecheck.txt](clean-clone-2026-12-20/typecheck.txt) | `b32eb5f179aab4bba944adf4de7bc716093a3ebeced668a60ca141624c301af3` | `npm run typecheck` started 03:20:20 EST and exited 0 | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [clean-clone-2026-12-20/npm-test.txt](clean-clone-2026-12-20/npm-test.txt) | `e6088807833fe956757e9e786d49f308caad5d3401b35693d09947565755017d` | `npm test` started 03:20:22 EST and exited 0: 27 test files, 1093 tests passed | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [clean-clone-2026-12-20/test-adapters-browser.txt](clean-clone-2026-12-20/test-adapters-browser.txt) | `8ab6966d3912a188681bbcf864442f9b554b5c3cf00f1ba379ca9b617c30096f` | `A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters` started 03:20:24 EST and exited 0: 9 test files, 86 tests passed (real Chromium on 127.0.0.1) | Code before ADR-0021, ADR-0022, the entry-point fixes, R3 and A-1 to A-4: not the current code. macOS arm64, Node 24.22.3, the author's machine |
| [clean-clone-2026-12-20/SHA256SUMS.txt](clean-clone-2026-12-20/SHA256SUMS.txt) | `e5986047c7ecb2eec4bed02c87dfe4690573f5899ae6f985c1eefeee11a3c15a` | The checksums of the four files above, from inside the folder | It does not list itself |

## After the scanner redirect fix: no saved output in this folder from 2026-12-18

- **The regression test is code, not proof that it was executed.** It is in `test/adapters/browser-isolation.test.ts` ("does not serve another origin under the page’s own address: a same-origin request redirected cross-origin is refused"). It runs only in the opt-in browser suite (`A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters`).
- **The post-fix browser output is temporary, not published evidence.** It exists only as a temporary local log that records neither the command, the exit status nor which code ran, and that holds a local path. It is not in this folder, and nothing here shows a post-fix result.
- **The default suite does not test the fix.** `vitest.config.ts` excludes `test/adapters/`, and only tests there import the scanner. Default-suite runs after the fix were also kept only in a temporary local folder and are not published.
- **No record establishes a type-check result after the fix.**
- **To check the submitted code,** run the commands in [08-artifact.md](../08-artifact.md).

## Kept locally, not in this folder

These are named so the checksums above can be traced. They are not published because they hold a local path or commit identifiers. The raw `*.raw.txt` files and the three withheld 2026-12-18 files may sit in this folder on the author's machine, but they are excluded from Git (`.git/info/exclude`) and are not part of the submission.

- `pf04-scripted-run-2026-12-18.raw-output.txt`, `pf04-scripted-run-2026-12-18.environment.txt` and the original `pf04-scripted-run-2026-12-18.sha256.txt`. Their SHA-256 values are in [pf04-scripted-run-2026-12-18.sha256.public.txt](pf04-scripted-run-2026-12-18.sha256.public.txt) and in [PREMORTEM.md](../PREMORTEM.md).
- The raw outputs behind the two final-run files. Their SHA-256 values are in each file's header.
- The raw outputs behind the three `loop-fix-verification-2026-12-20` files (`*.raw.txt`, excluded from Git locally). Their SHA-256 values are in each file's header.
- The raw outputs behind the five `gate-origin-fix-verification-2026-12-20` files (`*.raw.txt`, excluded from Git locally). Their SHA-256 values are in each file's header.
- The raw outputs behind the five `cli-fix-verification-2026-12-20` files (`*.raw.txt`, excluded from Git locally). Their SHA-256 values are in each file's header.
- The raw outputs behind the `final-verification-2026-12-20` files. They are outside this repository, with their own checksum list. The SHA-256 of each `.txt` file's raw output is in that file's header.
- The evidence bundle of the real-model PF-04 run of 2026-12-20 (`run_4807edbdbc8c`, before ADR-0021): sanitized logs, the ledger, the remote state before and after, and its own checksum list. It is outside this repository. Summary: [07-evidence.md](../07-evidence.md#the-real-model-pf-04-run-2026-12-20-before-adr-0021).
- The evidence bundle of the real-model PF-04 run after ADR-0021 (`run_00707753f5c2`, before ADR-0022): sanitized log, per-reply extract, ledger, proposed diff, the remote state before and after, and its own checksum list. It is outside this repository. Summary: [07-evidence.md](../07-evidence.md#the-real-model-pf-04-run-after-adr-0021-2026-12-20-before-adr-0022).
- The evidence bundle `evidence-pf04-real-final-2026-12-20/` of the final real-model PF-04 run (`run_d9d4a5203e48`, after ADR-0022 and the entry-point fixes). It holds the sanitized log, a per-reply extract, the ledger, the remote state before and after, the sandbox state, the run scripts, a test capture and its own checksum list. It is outside this repository, and none of its files is listed in this manifest. Its checksums are in [07-evidence.md](../07-evidence.md#the-final-real-model-pf-04-run-2026-12-20-after-adr-0022-and-the-entry-point-fixes).
- The four folders of the human-gate experiments of 2026-12-20, summarized in [07-evidence.md](../07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval), which also lists the checksums of their main files. They are outside this repository, and none of their files is listed in this manifest. Each holds its own `SHA256SUMS.txt`, which lists every other file in it:

  | Folder | What | SHA-256 of its `SHA256SUMS.txt` |
  |---|---|---|
  | `gate-prep-2026-12-20/` | the free checks before the runs: fixture branch, axe results, served bytes, check-only output, both configs | `292cf9d8d273f9e59de65426edd095298fcc739580e2a06f5be74929ea918f4a` |
  | `evidence-gate-refuse-2026-12-20/` | Run 1, `run_b916442092dd`: a signed human **refusal**, no pull request, no push | `57006c6815cb950b25b95e54fa7ea5e700ed24bcdb464b1aff591807ec6b06c5` |
  | `evidence-gate-approve-attempt1-scan-failed-2026-12-20/` | Run 2, attempt 1, `run_26358a6d2db1`: an **infrastructure failure**, no model call, no cost | `058a78bd5d1286a85554bf0097d9f9617c060aeae4b0e7c9409a859aa487234b` |
  | `evidence-gate-approve-2026-12-20/` | Run 2, attempt 2, `run_ece612c152a2`: a signed human **approval** and pull request #1 into `fixture-gate-2026-12-20`, left open and unmerged | `3f76a777aa88d743376a35b9310c2cdf32361820cbc2d19eed6227423da32cda` |

  The raw logs of the three runs are kept privately in their work folders. Each is byte-identical to its sanitized copy in the bundle.
- The evidence bundle `evidence-postp1-2026-12-20/` of the post-fix run `run_da85439dbfcc` (after R3 and A-1 to A-4): sanitized log, per-reply extract, ledger, proposed diff, signed decision and its signature check, screenshots, the remote state before and after, and its own checksum list (SHA-256 of its `SHA256SUMS.txt`: `f64b1550a5c5171ffd5cb8c6b708a87fe9867bcf93121a0d2c9744e153355e8b`). The author refused at the gate by plan, so no pull request was opened. It is outside this repository. Summary: [07-evidence.md](../07-evidence.md#the-post-fix-real-model-run-2026-12-20-after-r3-and-a-1-to-a-4).

## Not saved anywhere in this folder

- Output of the opt-in adapter suite with real Chromium, or of the type check or the default suite, between the ADR-0020 fix and 2026-12-20 (outputs from 2026-12-20 that are in this folder are listed above).
- Output of a run from a clean copy of the current code (after R3 and A-1 to A-4). The clean-copy run in [`clean-clone-2026-12-20/`](#clean-copy-run-clean-clone-2026-12-20) used personal-repository commit `8cacbe6`, before those fixes.
- A stranger run (see [STRANGER-RUN.md](../../STRANGER-RUN.md)).
- The first capture into `gate-origin-fix-verification-2026-12-20/` (05:04 EST, failing type check). Superseded by the 05:07 capture and not retained.
- The run of `test/adapters/gate-browser.test.ts` before the ADR-0022 fix, in which the Refuse, Defer, Approve and hash-swap tests failed. It was observed in the session that made the fix and was not saved.
- Any run with a real model, a real website or a real GitHub repository. None is stored in this folder. The six real-model runs with model output are saved: each has its own evidence bundle, kept outside this repository and listed under [Kept locally, not in this folder](#kept-locally-not-in-this-folder). They are simply not stored in this folder. Four of them used the code with the ADR-0022 gate fix. The final PF-04 run (`run_d9d4a5203e48`) never reached the gate: the model declined both remediation attempts, and the run stopped as `refusal / nothing_eligible`. The two human-gate runs did reach it: in `run_b916442092dd` the author refused the proposal, and in `run_ece612c152a2` the author approved it and the App opened a pull request into a fixture branch of the private throwaway repository. These are one refusal and one approval on synthetic pages, not a rate. The post-fix run (`run_da85439dbfcc`, after R3 and A-1 to A-4) also reached the gate, and the author refused by plan, so no pull request was opened. No real website was scanned, and no pull request was merged.

## Checksum list

```text
ddb65db64411442906d368d26c53b709783975c05dae6f8d0a096663ff967747  final-runs-2026-12-18/typecheck.txt
96f1c1818e8a21f7a05ecbd2812ddbf6dcc01c11711a668a852b69a3b65be541  final-runs-2026-12-18/npm-test.txt
e7afab8f72ab645a86520c98701aeb4db2c7a9f4b3cb3cf1e66262ba5800605a  pf04-scripted-run-2026-12-18.raw-output.public.txt
45d61e0d67fc19221b471095e2de9ea58f6c91b9b82dffd5170d4a18a7a174dd  pf04-scripted-run-2026-12-18.environment.public.txt
66646b7b12f101e37451fda81ca86d5755bd35629e6daf15c86fe40221563090  pf04-scripted-run-2026-12-18.capture.ts
f91d692361d27f82bdca00d74b38b8da8ebec43c66d98fa37c537582b45b0eaa  pf04-scripted-run-2026-12-18.defs.generated.ts
46b7348efe954f50cc716a9817a63cc7162d8e20db7dea163b638bf0569a288d  pf04-scripted-run-2026-12-18.capture-output.txt
4ab4b11d60111b778878b81b341d4053e40a93e0e29e68af800354bccc745ed3  pf04-scripted-run-2026-12-18.sha256.public.txt
9988dfcf3e1126a5df892c2a42f08502c9cdf425e98a6c553be44d9aaa35f7b1  loop-fix-verification-2026-12-20/typecheck.txt
e2458782308e57e63763c5e1caf0e64c05a1bbc6e2db508a0a0ab5cba51b143b  loop-fix-verification-2026-12-20/npm-test.txt
3fef40d3c0221991d74e2b3ac7e46e80c0f3151d3bdabe562463cd778b9f279e  loop-fix-verification-2026-12-20/test-adapters-browser.txt
c6fd6488bae2fc7e59764a7951980d8e88ddd76292c4eb2626d5c722c2b08897  loop-fix-verification-2026-12-20/SHA256SUMS.txt
9e913e33db6220147474f69a6e44c87b31a63c3ca4869a83a7bae8b64dba0da6  gate-origin-fix-verification-2026-12-20/typecheck.txt
58613b16f1d0c8e9731d702b80a7b9bd7093790e517dab5cf9b1a4125f7c4867  gate-origin-fix-verification-2026-12-20/npm-test.txt
2302e63d571729231533f468d05a0d0586eafd529c60f030a908d5fb03d1c000  gate-origin-fix-verification-2026-12-20/docs-test.txt
ebe89aa47f98274ab9d2e3b507ed2aa415f68004479053247da672d34e915791  gate-origin-fix-verification-2026-12-20/test-adapters-browser.txt
80d99ecf131b9b97dd26246aa79ef42fb634f98a7edcdad4a3d92bacb4b5477d  gate-origin-fix-verification-2026-12-20/gate-browser-verbose.txt
e02e90c06a922824ab845d8f5e13a068f3e152f641f7d2a520c69daca748464a  gate-origin-fix-verification-2026-12-20/SHA256SUMS.txt
2f7b2da84ef819788f630355a82e46dda363bed446d2d1d105e2d2f2aa054bf8  cli-fix-verification-2026-12-20/typecheck.txt
431b7b7c6fb1149e79ada56fc2de5bd4991d58d78d3f9eed0959b8183b1d9e62  cli-fix-verification-2026-12-20/npm-test.txt
b1dfff47872d9743303572127e02e511ddba6cabdf0720960944d20766f5201c  cli-fix-verification-2026-12-20/docs-test.txt
a2edeaaf43ec31d4c047afaa688f7987cf014e0918c555c813c98c14b053d2c7  cli-fix-verification-2026-12-20/test-adapters-browser.txt
fcdfedf8d1a9bd5317e2e856006fbd0350a3867fb43f5ec4ba74ebdbfde8efa4  cli-fix-verification-2026-12-20/cli-tests-verbose.txt
b3170eabf13683f746551595166a4a795b58daeaf2a2ae2a96c5390539e80998  cli-fix-verification-2026-12-20/SHA256SUMS.txt
e5d25da25d78ba73d3c0d6880bfc6c5dc039afb7be0ab359721df1cc127afa81  final-verification-2026-12-20/README.md
993132b2a5f75df9bcbebe1cc8e6f69029beb8758cb548ea5be684b8dbe7db8d  final-verification-2026-12-20/environment.txt
a2e59693977aa06c339cd9cbd2dde61bfad70f0f3bbfd296b72df329007c82f1  final-verification-2026-12-20/typecheck.txt
8bf7b8a85afa3dbcf58c45701cc7950e1bfe53fad4e35c674364a12b09343f51  final-verification-2026-12-20/npm-test.txt
53e7b99e8a5a283bc63c14d5146310fb849b36ab6531fbb9b905dbe6ea56dd27  final-verification-2026-12-20/npm-test.json
8c9c1c6737f68408e7e1b5d6235ec5dc0104d9b8a9cde94814a9f531fc351dff  final-verification-2026-12-20/test-adapters.txt
885894629e1c7f3b56e2c554bb67c4ee8048205f2455a6d2d7977461c2b112ef  final-verification-2026-12-20/test-adapters.json
aaccce43089d3820e23b910641f55b7cb3658bb96a2fa4c633806a499e7996e0  final-verification-2026-12-20/test-adapters-browser.txt
a71778433b3a96f3551ee6ca541fb9088021bf6cb6e254ac9fe9537fd59a8297  final-verification-2026-12-20/test-adapters-browser.json
4d138ecd21c377b6a1196c0409df6efe89d59864009ba42f07bc949b2169b8a4  final-verification-2026-12-20/docs-test.txt
856f9099401344ac2c372a9b20e904823e6d26a16d641bc515ae0b2f8232ec8d  final-verification-2026-12-20/link-check.txt
8ab6238b13d8af1a1be3b809c78b4897c4854f51cf14e3ec6e62184ddc4a1ced  final-verification-2026-12-20/link-check.py
f6ca1b0bcd0e804aa4c5a8986d4250a7c3e31b6c42b0de680611ec5e5073098f  final-verification-2026-12-20/link-check-files.txt
d6f46c0ac47a9fc7ab1c1fd2a23480fc95d620844e07df0c8e8a6d4bb370f282  final-verification-2026-12-20/SHA256SUMS.txt
5b7b4fb7c0ebe6d0463194f52dd56abc8dd4e299adeb133e556a5a3b9fa6d943  final-runs-2026-12-20/typecheck.txt
bd18a43906657d7083204d8c5f8b5d3f78e8537fb116e0c4491db491e0025409  final-runs-2026-12-20/npm-test.txt
12f4db2bd11424466553320f975dc82b66a4cba3f55fb27faa5889fcbb3d806d  final-runs-2026-12-20/test-adapters-browser.txt
19a82bf30174d7378c753561ea5cce1dac2d64290815ebaff68abc5a73f9b09e  final-runs-2026-12-20/SHA256SUMS.txt
5b28fc7c16089e846b1382330b1a99aac7b2f3d41fb5313cd8553eeacbfbf1b3  clean-clone-2026-12-20/npm-ci.txt
b32eb5f179aab4bba944adf4de7bc716093a3ebeced668a60ca141624c301af3  clean-clone-2026-12-20/typecheck.txt
e6088807833fe956757e9e786d49f308caad5d3401b35693d09947565755017d  clean-clone-2026-12-20/npm-test.txt
8ab6966d3912a188681bbcf864442f9b554b5c3cf00f1ba379ca9b617c30096f  clean-clone-2026-12-20/test-adapters-browser.txt
e5986047c7ecb2eec4bed02c87dfe4690573f5899ae6f985c1eefeee11a3c15a  clean-clone-2026-12-20/SHA256SUMS.txt
```
