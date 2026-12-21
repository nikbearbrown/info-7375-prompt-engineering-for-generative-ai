# Git history remediation: record (carried out 2026-12-19)

Carried out by Claude Code on 2026-12-19 (ET). Aditya authorised it in chat for this one remediation on `AdityaHasija37/ProductLensAI` only. The plan it followed is `evidence/history-remediation-plan.md`. The mistake that made it necessary is described, unchanged, in `evidence/process-mistake-automated-fetching.md`. This cleanup does not hide that the mistake happened.

## Why the history was rewritten

Twelve excerpts from five publishers whose terms prohibit copying were committed to the public repo on 2026-12-17 and were still reachable in its history after being removed from the current files:
- Baymard: S01-B1–B4, S08-B1–B3, S10-B1;
- Microsoft: S02-M1;
- FIDO Alliance: S02-F1;
- IIE: S05-I1;
- NAFSA: S05-N1.

The removal log committed on 2026-12-19 also quoted clauses from those publishers' terms pages. Aditya's data boundary excludes sources whose terms prohibit quotation, and he wanted these permission issues resolved before any final evaluation evidence was generated.

## What was changed, and what was not

- **Replaced:** each of the 12 excerpts, in `corpus/S01, S02, S05, S08, S10/sources.json`, with `[excerpt removed 2026-12-19: publisher terms do not permit quotation; see evidence/history-remediation-record.md]`.
- **Replaced:** the 5 rows of `corpus/REMOVED-SOURCES.md` that quoted those publishers' terms, with the paraphrased rows already in the current file.
- **Nothing else changed.** Each rewritten commit differs from its original by exactly those lines: 12 lines in 5 files for the five corpus commits, 5 lines in 1 file for f5fb0a0, and nothing for the last two. Commit messages, authors and dates are identical.
- **Kept in history:**
  - Excerpts from the five publishers whose permission was only *unclear* (Google blog, Champions 12.3, ITU, Spiegel/Northwestern, HEPI) and the MIT Sloan secondary citation. Their terms do not prohibit quotation, so they were not part of the authorised scope.
  - Paraphrased facts and figures from removed sources in the old reference-facts draft. These are facts, not quotation.
  - Mentions of Baymard by name.
- **The current files are unchanged.** The rewritten tip's tree is identical to the tip before the rewrite (same tree hash). The frozen corpus, reference facts, thresholds, split, pre-mortem predictions and signed contract are byte-for-byte the same.
- **Method:** `git filter-branch --tree-filter` over `a484362..main` only, using a filter that replaced the exact strings and logged each replacement. Only `main` and the tag `corpus-freeze-2026-12-19` were touched. No other branch or repository was rewritten; the repo has only `main`.

## Commits whose hashes are preserved

| Commit | What it proves | After the rewrite |
|---|---|---|
| `bc8232c` | Held-out split frozen, 2026-12-15 | Same hash, still an ancestor of `main` |
| `b18f001` | Pre-mortem and contract T01–T50 | Same hash, still an ancestor of `main` |
| `a484362` | Aditya's gate sign-off, before implementation | Same hash, still an ancestor of `main` |

The rewrite started after a484362, and a commit's hash depends only on its own content and its ancestors, so these three could not change.

## Old to new commit hashes

| Old commit | New commit | Subject |
|---|---|---|
| `49cbbf63c38a6780bc390ac281b62c2acbfff0ff` | `77e491b42222ac01a332f903b1ef7d2caf7c0d38` | feat: ProductLens AI core, contract tests T01-T50, corpus, evaluation harness |
| `6707d8b7baadab0c6eccc8da2db9e1d99023ec79` | `fb7b63bf8324c0978d58993d75ed1e78b80442f0` | docs(readme): real README for the built system, with what ran and what did not |
| `ced3d5f30cc578cd54d18bf3723789ce4e991fad` | `8d2226d3304722e40fcda4cd3555d85857f2ae83` | fix(eval): refuse to score an empty or partial grading sheet; regression tests |
| `6c78f26361fb656e133af284b3ffdef55b112f8a` | `8070a3cb9d1cdf1820e7e612b2709269ba40dda6` | feat: source caveats reach agents, evaluator, baseline, Gate 1 and exports; README test counts |
| `70151854b2af2dabba366270e29cbbdce9b85c72` | `cbe6ccf4d31096b0c933ccadd2aa09e34b414bc7` | docs(evidence): pre-freeze checks (frozen files unchanged; caveats reach A and C) |
| `f5fb0a095ad1348772e527e73db72195e1c4059b` | `6fef3a3d0d2ac4bd49e8f2831fa73214d65f6265` | corpus: terms review, 18 sources replaced, caveats, reference facts for approval |
| `2913ebf12f8e5be11cbda47d4151bc4ed6e16da6` | `2771a2dcd07408c68c73a74fd50656229a2c77b2` | corpus: freeze approved corpus and reference facts (2026-12-20T03:44:32Z) |
| `7504a575ef713b55445a953bf698eeee59217afc` | `098132321f3a381aa342f930449bbd43ea91bd91` | docs: record corpus freeze commit 2913ebf |

The last commit's message still names 2913ebf. Changing it would have meant rewriting again, so this table maps it instead.

**Freeze:** the corpus freeze commit is now `2771a2dcd07408c68c73a74fd50656229a2c77b2`. Its files are identical to 2913ebf's. The tag `corpus-freeze-2026-12-19` was re-created on it, and `corpus/FREEZE.json` (unchanged content hashes, `frozen_at` 2026-12-20T03:44:32Z) still matches.

## Verification (run by Claude Code)

- **Removed strings gone:** none of the 17 removed strings (12 excerpts, 5 terms clauses) appears in any of the 14 commits reachable from `main` or the tag, in this clone or in a fresh clone from GitHub.
- **Tip unchanged:** the rewritten tip's tree hash equals the old tip's.
- **Gate commits:** bc8232c, b18f001 and a484362 have the same hashes and are ancestors of `main`.
- **Local clone:** the backup ref `refs/original` was deleted, the reflog expired and garbage collected. The old commits are no longer in this clone.
- **Push:** force-pushed with a lease on the expected old tip (`7504a57`). The remote now shows only `main` = `0981323` and the new tag.
- **Checks after the cleanup:** corpus verifier, 67 tests, 12 mutation checks, and a fresh-clone mock run with export verification. Results are in `evidence/corpus-freeze-checks-2026-12-19.md`.

## Limitations

- **GitHub still serves old commits by direct hash.** On 2026-12-19, after the push, `gh api repos/AdityaHasija37/ProductLensAI/commits/7015185…` still returned the old commit. No branch or tag reaches it, but anyone with the old hash (or an old link) can open it until GitHub removes unreachable objects. GitHub's documented route for this is a request to GitHub Support from the repository owner. **Aditya has to send it**, because it comes from his account.
- **Forks:** 0 on 2026-12-19, so none needed cleaning.
- **Pull requests:** none, so no PR refs hold the old commits.
- **Clones and caches outside this machine:** anyone who cloned or fetched the repo between 2026-12-17 and 2026-12-19 keeps the old history in their copy, and this cannot be undone remotely. No other clone exists on this machine. GitHub's own caches and any third-party mirrors or archives are outside our control.
- **Course repository:** it never received the corpus. Its `final-project/` folder is untracked and is copied at submission as files.
