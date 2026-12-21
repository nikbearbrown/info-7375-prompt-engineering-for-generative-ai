# History cleanup: the computer's account name removed from saved test output

**What:** this computer's Windows account name, and its short Windows form, appeared in 8 saved test-output files,
inside the file paths of Python tracebacks. Each occurrence was replaced with `<USER>`, the convention the JS5
folder already uses, so a path now reads `C:\Users\<USER>\...`. 210 replacements. Nothing else in any file
changed.

**Why:** Siddi asked for it in D11 ("I want all personal Windows paths and account names removed before
publication ... I prefer sanitizing the local branch history while preserving a private backup") and approved
the proposal in D12 ("Yes, I approve the history cleanup as proposed"). Nothing had been pushed, so no one else
had the old commits.

**When:** 2026-12-19, 21:07–21:14 ET, before any later commit. Claude ran it.

**How:**
1. A private backup was made first: a git bundle of every commit after `fa20c708`, checked with
   `git bundle verify` ("is okay"). It is in `learning-artifacts/final-project-log/`, which git ignores, and is
   never committed or pushed. git's own copy of the old branch, `refs/original/`, is also kept on this computer.
2. Each of the 8 file versions was cleaned by replacing bytes, without decoding (one file is in a Windows code
   page, not UTF-8), and stored in git first.
3. `git filter-branch --index-filter ... -- fa20c708..siddi-k/final-project` swapped those 8 file versions in each
   commit. It changed no other file and kept every message, author, committer and date.

## The 8 files

| file | old version (blob) | cleaned version (blob) |
|---|---|---|
| `evidence/contract-tests/2026-12-17-before-implementation.txt` | `b9196e11ae26` | `70cca90fc3f3` |
| `evidence/contract-tests/2026-12-17-d7-before-implementation.txt` | `0f351656946a` | `4f34f0c0c0cb` |
| `evidence/contract-tests/2026-12-17-d8-before-implementation.txt` | `c80c25d830d6` | `876930e25d86` |
| `evidence/implementation/00-before-implementation.txt` | `37c37e094076` | `ae48ed283239` |
| `evidence/implementation/01-permissions.txt` | `2bf541e48c1c` | `91823781afc5` |
| `evidence/implementation/02-signed-approvals.txt` | `b2ff172ec408` | `f84a2e5b9605` |
| `evidence/implementation/03-reconsider.txt` | `c9e79fd569b5` | `905e95e0fcba` |
| `evidence/implementation/04-independent-check.txt` | `01ead466c826` | `72b24780151b` |

## Checks

### Commit by commit, old against new

The `files cleaned` column counts the files that differ from the old commit. The files stay in later commits, so
the count only grows.

```text
commits: old 25, new 25
files that differ in any commit: 8
  fall-2026/siddi-k/final-project/evidence/contract-tests/2026-12-17-before-implementation.txt
  fall-2026/siddi-k/final-project/evidence/contract-tests/2026-12-17-d7-before-implementation.txt
  fall-2026/siddi-k/final-project/evidence/contract-tests/2026-12-17-d8-before-implementation.txt
  fall-2026/siddi-k/final-project/evidence/implementation/00-before-implementation.txt
  fall-2026/siddi-k/final-project/evidence/implementation/01-permissions.txt
  fall-2026/siddi-k/final-project/evidence/implementation/02-signed-approvals.txt
  fall-2026/siddi-k/final-project/evidence/implementation/03-reconsider.txt
  fall-2026/siddi-k/final-project/evidence/implementation/04-independent-check.txt
file versions still containing the name or short form, in all 25 new commits: 0

| # | old | new | date | subject | files cleaned |
|---|---|---|---|---|---|
| 1 | ad56ef0f | ad56ef0f | 2026-12-17 18:34:43 | chore(fall-2026/siddi-k): final project, JS5 baseline copied unchanged | 0 |
| 2 | 6f5813b5 | 6f5813b5 | 2026-12-17 18:34:44 | docs(fall-2026/siddi-k): final project, Siddi's decisions D1-D6 (contract and premortem) | 0 |
| 3 | 9e69b677 | ca6a3979 | 2026-12-17 18:41:58 | test(fall-2026/siddi-k): final project contract tests from D3-D6, before implementation | 1 |
| 4 | 7ce51ae4 | d280ba4e | 2026-12-17 20:09:50 | docs(fall-2026/siddi-k): final project, Siddi's review answers D7 and SOURCES.md | 1 |
| 5 | 22092a94 | c9174508 | 2026-12-17 20:09:50 | data(fall-2026/siddi-k): final project, 20 unlabelled evaluation postings | 1 |
| 6 | 3a2ade2d | f8368cf1 | 2026-12-17 20:09:51 | test(fall-2026/siddi-k): final project, revoke and evaluation-set contract tests, before implementation | 2 |
| 7 | 472075ee | a8b95576 | 2026-12-17 20:10:04 | chore(fall-2026/siddi-k): final project, keep eval/ byte-for-byte | 2 |
| 8 | 8a1a7bff | 2b1be13f | 2026-12-17 20:12:24 | docs(fall-2026/siddi-k): final project, D7 provenance in Siddi's words | 2 |
| 9 | a40d3f12 | 7f1dd03c | 2026-12-17 20:23:07 | docs(fall-2026/siddi-k): final project, Siddi's D8 and the held-out limitation | 2 |
| 10 | fa488b39 | 71f24b58 | 2026-12-17 20:23:07 | data(fall-2026/siddi-k): final project, label sheets no longer show liveness | 2 |
| 11 | 19ca80db | 45f59457 | 2026-12-17 20:23:07 | test(fall-2026/siddi-k): final project, D8 scenarios as contract tests, before implementation | 3 |
| 12 | 9b540fc8 | 266bb40e | 2026-12-19 18:18:27 | data(fall-2026/siddi-k): final project, Siddi's development-set labels | 3 |
| 13 | 1fb67fcd | e8acabfe | 2026-12-19 18:22:19 | data(fall-2026/siddi-k): final project, Siddi's held-out labels and final approval (D10) | 3 |
| 14 | b010a97e | 4f0bd54f | 2026-12-19 18:22:36 | data(fall-2026/siddi-k): final project, freeze both evaluation sets | 3 |
| 15 | 9dbf646b | c2f820a4 | 2026-12-19 18:24:43 | feat(fall-2026/siddi-k): final project, permissions that log every refusal and protect history | 5 |
| 16 | cb774536 | 5fa5bc02 | 2026-12-19 18:28:19 | feat(fall-2026/siddi-k): final project, signed approvals with holds and permanent revokes | 6 |
| 17 | 7b0335f8 | 2cc2326d | 2026-12-19 18:29:49 | feat(fall-2026/siddi-k): final project, deferred postings reconsidered in a fresh run | 7 |
| 18 | c558fa1f | 8c571098 | 2026-12-19 18:32:29 | feat(fall-2026/siddi-k): final project, independent check verifies signatures and names reused approvals | 8 |
| 19 | b7ee49d3 | 94805637 | 2026-12-19 18:33:14 | test(fall-2026/siddi-k): final project, resolve D5/D6 conflict so the check may start ssh-keygen | 8 |
| 20 | ee10cb53 | 4a245127 | 2026-12-19 18:35:28 | feat(fall-2026/siddi-k): final project, evaluation scoring with a guarded held-out set | 8 |
| 21 | 36d1fe78 | 97d53df9 | 2026-12-19 18:38:18 | feat(fall-2026/siddi-k): final project, command line for signed decisions, holds, reconsideration and evaluation | 8 |
| 22 | 258ac80a | 9e8974cd | 2026-12-19 18:39:35 | test(fall-2026/siddi-k): final project, full suite also passes with Windows' built-in OpenSSH | 8 |
| 23 | ac95436d | 75367cea | 2026-12-19 18:52:01 | chore(fall-2026/siddi-k): final project, Siddi's approval public key in allowed_signers | 8 |
| 24 | bedb80b7 | c18e3138 | 2026-12-19 19:18:40 | test(fall-2026/siddi-k): final project, Siddi's D11 and a test that the check only verifies signatures | 8 |
| 25 | 136b8c5e | 94fa3070 | 2026-12-19 19:20:21 | data(fall-2026/siddi-k): final project, development-set evaluation with live Claude calls (before tuning) | 8 |

RESULT: PASS
```

### Frozen evaluation sets

```text
files in eval/FROZEN.json: 6
files whose SHA-256 differs from eval/FROZEN.json: none
```

`git diff` of `eval/` between the old and the new branch tip shows nothing.

### Full test suite

`python -m unittest discover -s tests`, 2026-12-19 21:14:39 EST: **121 tests, OK.** The output is in
`evidence/implementation/10-after-history-cleanup.txt`.

## Old hashes in other texts

Texts written before the cleanup quote old commit hashes. They are **not** edited, so the evidence stays as it was
written. Those texts include `evidence/implementation/ISSUES.md`, some commit messages and `eval/FROZEN.json`'s
`commit_with_labels` (`1fb67fcd`, now `e8acabfe`). Use the table above to follow any of them. The first two
commits, `ad56ef0f` and `6f5813b5`, came before the first affected file and kept their hashes.
