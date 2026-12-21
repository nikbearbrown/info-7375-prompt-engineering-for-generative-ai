# label_final_cases.md — expected results, written before the build

**Author:** Prasad Shinde · **Written:** 2026-12-13, before the labeling build.
Each case states what the tool must do. The build is checked against this file; a case that behaves otherwise is a failed case, not a reason to edit this file after the fact.

Added 2026-12-13: the case list came from Claude's pointers of 2026-12-13; the expected results and their wording are mine.

## L1 — final mode shows the posting and nothing about it
`show N` in final mode prints exactly four things: the posting's board key and id, its cleaned title, its location, and its text. It prints no verdict, no score, no filter condition, no URL, no date, and no group. The labeler sees the posting the way a reader would, with nothing that hints at how the rules or the judge treated it.

## L2 — a changed sealed file stops final mode
If the sealed file's SHA-256 does not match the hash recorded in vault/final_heldout_ids.sha256, final mode refuses to run. It shows no posting. A set that isn't the sealed set is never labeled as if it were.

## L3 — overlapping sets still refuse
The existing guard is unchanged: if any two of the three set files share an id, the tool refuses. Final mode adds a set; it does not weaken the separation between sets.

## L4 — checking a good labels file reveals nothing
`check` on a complete, valid labels file prints "ok" and positions only — no ids, no titles, no verdicts. Confirming the labels are well-formed must not leak what they say.

## L5 — checking a bad labels file names positions, not contents
`check` refuses, naming positions only, each of: a missing row, a duplicate id, an id that is not in the set, and a verdict word outside FILTER.md §5's list. The refusal says where the problem is, never what the row contains.

## L6 — JS3 mode is untouched
JS3 mode behaves exactly as before this build, and every existing label_view test passes unchanged. The final's mode is an addition, not a modification of what JS3 relied on.

## S1 — seal verification says ok, or names one file
`seal_draw.py verify` re-derives the three set files from the seed. If all three match, it prints "ok". If one byte differs in a file, it prints only that file's name. It never prints ids, in either outcome.

## S2 — verification writes nothing
`verify` is read-only: the folder's file list and every file's hash are identical before and after it runs. Checking the seal cannot disturb the seal.