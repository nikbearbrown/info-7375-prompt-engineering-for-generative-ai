# eval_final_cases.md — expected results, written before the build

**Author:** Prasad Shinde · **Written:** 2026-12-14, before the evaluation build.
Added 2026-12-14: the case list came from Claude's pointers of 2026-12-14; the expected results and decisions are mine.
Each case states what the evaluation must do. The build is checked against this file; a case that behaves otherwise is a failed case, not a reason to edit this file after the fact.

## E1 — seal checks first
The evaluation refuses to run unless vault/final_heldout_ids.tsv matches its committed hash and vault/final_labels.sha256 exists. No arm runs against an unverified set or uncommitted labels.

## E2 — the rules arm
The rules arm judges exactly the 20 sealed postings with FILTER v2's conditions: C1 title, C2 location, C3 skills at threshold 0, C4 years. There is no liveness check: the labels judge fit, not whether a posting is still open, and these postings were saved in October and November. It writes one row per posting — the position, the rules' verdict, and the condition(s) that failed. It never reads the labels.

## E3 — the judge set
The judge set is every posting the rules kept, plus up to 5 risky cases (rejected on exactly one condition), plus up to 15 random rejected postings, or all of them if fewer exist. The risky cases are taken first; the random draw comes from the rejected postings that remain, so no posting is counted twice. The seed is 35c8b2b0, the first 8 characters of FINAL-CP12, the commit that froze the judge — a commit made before the draw, so the seed cannot have been picked to steer the result.

## E4 — preparing judge chats
prep_chat.py --set final works only for postings in the judge set, and only after the labels' hash is committed. It copies the v2 prompt with the posting to the clipboard; on screen it shows only a position number, never the id or the text.

## E5 — saving replies
save_reply.py --set final saves each reply byte for byte under eval/judge_replies/, with the model name, prompt version and time. It refuses to overwrite. What the judge said is kept exactly as it said it.

## E6 — checking replies
For judge-v2, the reply checker also accepts cannot_tell and max_years_required. v1's checking is unchanged, and all existing tests still pass.

## E7 — an invalid reply
If a judge reply fails the checker, there is one retry in a new fresh chat, recorded as a retry. If it fails again, the judge abstains on that posting: it is reported as invalid, and the full verdict falls back to the rules' verdict. No third attempt, and no silent repair of a reply.

## E8 — the full verdict
Where the judge gave a valid reply, the full verdict is its mapped verdict: relevant to worth, not_relevant to not_worth, cannot_tell to unclear. Otherwise — not judged, or invalid after the retry — the full verdict is the rules' verdict, mapped the same way.

## E9 — the reveal
The reveal refuses unless the labels file hashes to vault/final_labels.sha256. It refuses unless the rules arm's output and a reply (or a recorded abstention) for every posting in the judge set already exist. Only then does it copy the labels into the repo and write the report. Labels enter the repo last, after everything they will be compared against is already committed.

## E10 — the report
For the rules arm and the full system: fits missed out of all fits, and non-fits kept out of all non-fits, with every denominator shown. An unclear label counts in "out of 20" but never as a fit or a miss. If there are no fits, the report says "the pool shows none." Each row shows the position, the id, my label, the rules' verdict and failed conditions, the judge's verdict (or "not judged" or "invalid"), and the full verdict. Ids only, no titles.

## E11 — recomputing
One command rebuilds the report from the committed files — rules output, judge replies, revealed labels — and the result is byte-identical. Anyone can recompute the numbers; nobody has to trust them.