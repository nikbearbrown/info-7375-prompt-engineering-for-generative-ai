# Removed excerpts in git history: assessment and remediation plan

Written by Claude Code on 2026-12-19, at Aditya's request (decision 5). **Carried out on 2026-12-19** with Aditya's authorisation. The outcome, old-to-new hashes and limitations are in `evidence/history-remediation-record.md`. The text below is the plan as written before he approved it. This is not legal advice.

## What is in the history

The current files contain none of the removed excerpts. They remain in earlier commits of the public repo `AdityaHasija37/ProductLensAI` (public, 0 forks, 0 stars on 2026-12-19).

| Where | Commits | Content |
|---|---|---|
| `corpus/S01, S02, S03, S05, S06, S07, S08, S10/sources.json` | 5 commits: 49cbbf6, 6707d8b, ced3d5f, 6c78f26, 7015185 | The 18 removed excerpts, each 25 words or fewer, with URL and title |
| `corpus/REFERENCE-FACTS-DRAFT.md` | the same 5 commits | Paraphrased facts from removed sources; one S10 line is close to Baymard's wording |
| `corpus/REMOVED-SOURCES.md` | f5fb0a0 | Short quoted clauses from the terms pages of Baymard, FIDO, Microsoft, IIE and NAFSA (paraphrased in the current version) |

The course repository never received any of this. Its `final-project/` folder is untracked, has no corpus, and is copied at submission as files, not history. The build proposal names Baymard as a planned source but quotes none of its text.

## Assessment under the applicable terms

| Publisher | Terms (paraphrased) | Excerpts in history | Needs removal under Aditya's rule? |
|---|---|---|---|
| Baymard (8) | Citation only with approval; no automated extraction | S01-B1–B4, S08-B1–B3, S10-B1 | **Yes** |
| Microsoft (1) | Copying only with explicit permission; articles may only be linked | S02-M1 | **Yes** |
| FIDO Alliance (1) | No verbatim copying | S02-F1 | **Yes** |
| IIE (1) | No copying without written consent; no automated download | S05-I1 | **Yes** |
| NAFSA (1) | No copying without written consent | S05-N1 | **Yes** |
| Google blog, Champions 12.3, ITU, Spiegel/Northwestern, HEPI (5) | Permission unclear | S02-G1, S06-C1, S07-I1, S10-S1, S03-H1 | Not strictly; same operation, so recommended |
| MIT Sloan (1) | Not assessed (removed as a secondary citation) | S03-M1 | No |

**Conclusion.** Aditya's data boundary says to exclude sources whose terms prohibit quotation. It does not rely on fair use. Twelve excerpts from five publishers whose terms prohibit copying are still publicly reachable in history, and removing them from the current files does not change that. Under that rule, removal is warranted.

Practical risk is low: the excerpts are short and credited, the project is academic and non-commercial, and short attributed quotation may well be fair use in the US. But the rule Aditya chose is "terms first", not "probably fair use".

## What protects the signed contract and frozen split

The first commit with any removed excerpt is **49cbbf6**. Every gate commit comes before it:

| Commit | What it proves | Changed by a rewrite starting at 49cbbf6? |
|---|---|---|
| bc8232c | Held-out split frozen, 2026-12-15 | **No:** same hash, same content, same date |
| b18f001 | Pre-mortem and contract T01–T50 | **No** |
| a484362 | Aditya's gate sign-off, before implementation | **No** |

Git commit hashes depend only on a commit's own content and its ancestors. A rewrite of 49cbbf6 and later therefore cannot change these three commits. Their hashes, which `DECISIONS.md`, `CONTRACT.md` and the evidence files cite, stay valid and can be checked against GitHub.

## Remediation plan (for Aditya's decision)

1. **Preserve evidence first.**
   - Record the SHA-256 of every frozen file (`corpus/FREEZE.json` already does this for the corpus, the reference facts, the split, the plan, the pre-mortem and the contract).
   - Record the current old commit list.
   - Optionally make a local `git bundle` of the full original history, outside the repo and never pushed, with its SHA-256 recorded. It would prove what the original history contained. It also holds the removed excerpts, so it stays private and is deleted after grading.
2. **Rewrite only 49cbbf6 onward**, with git's built-in `filter-branch`, so no new tools are needed.
   - Replace each removed excerpt and each quoted terms clause, in the affected files only, with `[excerpt removed 2026-12-xx: publisher terms do not permit quotation]`.
   - Commit messages, authors and dates are kept.
3. **Verify before pushing.**
   - `git log -S` finds none of the removed strings.
   - bc8232c, b18f001 and a484362 still exist with identical hashes.
   - The rewritten tip's files are byte-identical to the current tip's (`git diff old new` is empty), because the current files are already clean.
   - The tests, the corpus verifier and `FREEZE.json` all still pass.
4. **Record the old-to-new commit map** in `DECISIONS.md`. Update documents that cite the rewritten hashes (49cbbf6, 6707d8b, ced3d5f, 6c78f26, 7015185, f5fb0a0 and later, including the freeze commit). The freeze itself is unaffected: `FREEZE.json` records content hashes, and step 3 proves the content is identical.
5. **Force-push `main`** with `--force-with-lease`, only after Aditya's explicit yes in chat. Re-create the freeze tag on the new commit.
6. **Ask GitHub Support to purge cached views** of the old commits. Old commits stay reachable by direct hash until GitHub removes them. This request comes from Aditya's account, so Aditya sends it.

**Timing.** Steps 1 to 5 take about 15 minutes. They can run before or after the live evaluation: commit hashes of evaluation results would change, but the result files themselves would not. Running it before the live runs keeps every cited hash final.

**Alternative:** ask Baymard, Microsoft, FIDO, IIE and NAFSA for retroactive permission. This is unlikely to arrive before the 2026-12-20 deadline.
