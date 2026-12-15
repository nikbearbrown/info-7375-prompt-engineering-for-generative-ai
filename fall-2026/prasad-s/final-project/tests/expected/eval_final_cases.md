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

## Amendment — 2026-12-14, before Build 3 starts
Decided from Claude Code's Build 3 plan, which named eight points the cases above didn't cover. Committed before the build, not after.

- E3 gains a group: postings where the rules cannot tell because a field is missing go to the judge with the kept postings. They were not rejected, so they never enter the random draw.
- E3, risky cases: "exactly one condition" counts failed conditions only; a missing field is not a failure. More than 5 risky cases: the 5 lowest by the seeded rank.
- E4 and E9, "committed" is checked through git — tracked and unchanged — not mere existence. prep_chat additionally refuses unless eval/final/rules.tsv, eval/final/judge_set.tsv and eval/judge_prompt_v2.txt are committed and unchanged, so git history proves the judge set and prompt were fixed before the first chat.
- E10: an unclear verdict counts as not kept — a fit marked unclear counts as missed, a non-fit marked unclear does not count as kept, only "worth" is kept. The report prints per arm "fits marked unclear: n", separating missed-because-rejected from missed-because-unsure.
- E9: revealed labels go to vault/final_labels.tsv, the name the committed hash file already carries, so shasum -a 256 -c final_labels.sha256 inside vault/ verifies without me.
- E4: a missing field in the judge's block shows (missing), as label_view showed me. The judge sees what I saw.
- E11 changes: Plain rebuild works from the final folder alone, reading only files inside the final folder, saved checker results and revealed labels, checking the report byte for byte. rebuild --from-corpus additionally recomputes the rules and re-checks every reply when the sibling corpus folders exist. Each mode prints which mode ran. Trade-off accepted: plain mode trusts the checker results saved with each reply, so a stranger holding only the zip can still recompute.
- E7: save_reply records the abstention itself when the retry fails; no separate command.
- E5: save_reply takes a required --chat argument, saved as my own statement of how the chat was run. The tool does not stamp "fresh Incognito chat" by itself; it cannot know, and the record should not claim what the code can't back up.
- The committed eval/judge_prompt_v2.txt is the prompt to use. Its SKILLS line was tightened on purpose before FINAL-CP12, after checking against FILTER.md §5.
- Tests: the full suite passes outside a git repo; git-check tests make their own temporary repo and skip with a stated reason if git is missing. Every E test checks one case that works and one that must refuse or catch a problem.

## Amendment — 2026-12-15 (checker fix and one-time re-check, D6)
E6: under judge-v2 only, a RESUME_FIELD citation passes if it is one résumé entry, or entries joined by " | " where every piece is exactly an entry. Anything not on the résumé still fails. max_years_required and judge-v1 are unchanged; POSTING_FIELD citations are still checked exactly.
One-time re-check: one command, run once, only after the build is committed. It re-checks the 17 saved first replies byte for byte and writes new create-only records beside the originals, never touching them. A reply valid on re-check counts as attempt 1 valid. A reply still invalid gets its normal one retry (E7).
E9, E10, E11: re-check records are inputs; they must be committed before the reveal, and the report marks verdicts that came from a re-check.