# A grade estimate of commit d356a39, by a Claude Code helper agent (2026-12-13)

Shreyash asked Claude Code to "grade it" after the final commit. As for JS4, Claude Code launched a helper
agent (a subagent, `claude-opus-5-5`) to grade the folder as the TA would. It was given the JS5 brief and
rubric, and earlier feedback on his work for calibration (details redacted, see below). It worked on
`git archive` copies in the session's scratchpad and left the repository unchanged. It ran for about 604 s,
finishing at about 20:50 EST. **This is an estimate by Claude, not the TA's grade.** The report is copied
below unedited, except for three redactions. What was done about it is in [CLAUDE-CODE-LOG.md](../CLAUDE-CODE-LOG.md), Claude Code's log, which was Part 2 of FRICTIONAL.md until it
was moved out.

**Redacted on 2026-12-13 at about 22:02 EST, at Shreyash's request** ([`inputs/answers-round7-2026-12-13.md`](../inputs/answers-round7-2026-12-13.md)): a past grade and a past
deduction, in two places in the report and one in this header. The unredacted text is still in this branch's git history
(commit `d3c13b9`). He chose not to have the history rewritten.

---

## JS5 grade estimate: 92/100 (strict). Likely range 90–96.

A TA who takes off 0.5 per issue [redacted at Shreyash's request: a past grade] would probably give about 95–96. The repository is unchanged: `git status` shows 0 changes and HEAD is still d356a396. All runs were on copies in `/private/tmp/claude-501/s/100927471960/scratchpad/grade-js5/`.

**Offline checks on a `git archive` copy of d356a396** (outputs in `/private/tmp/claude-501/s/100927471960/scratchpad/grade-js5/checks-output.txt`):
- **Unit tests:** `Ran 362 tests … OK (expected failures=1)`. The result is the same on Python 3.14.6, 3.11.15 and 3.13.14.
- **`check_single_use.py`:** `8 of 8 checks passed`.
- **`check_claims.py`:** `11 claims, 1 removed, 0 problem(s)`.
- **`validate_packet.py`:** `structurally_complete: true`.
- **`check_links.py`:** `247 links opened, 73 … confirmed, 0 broken`. With `--github` it gives `248 opened, 74 confirmed, 0 broken`.
- **`js5 evalset`:** `before 2 of 8, after 8 of 8`, and both controls offered.
- **`js5 verify`:** `no problems found`.

### 1. Score table

| Component | Score | Evidence | What would earn the missing points |
|---|---|---|---|
| **Part 1 (14)** | **13.5** | **1.1 (3/3):** `APPROVAL.md` was committed at 02:58:25 (`0e8e8f5`), after his answers (02:52 and 02:55), before the tests (03:04:53, `6dfa2a2`) and before the code (03:31:49, `82be4f2`). It has scope, expiry, a 13-condition predicate and "only Shreyash". The tests did not change between `6dfa2a2` and `82be4f2` (empty diff). **1.2 (4/4):** `evidence/js5/fingerprint-demo-2026-12-13.json` is labelled PLANTED and shows INVALID: `4c91d50b32ba` became `0b512a95f586`, with the fields named and the yes unused. **1.3 (3/3):** refuse demo (REFUSED and self-pause, labelled PLANTED, scratch copy); the real expiry DEFERRED (`case14…txt`: built 08:32:59Z, checked 00:40:55Z); E5 escalate (PLANTED). **1.4 (3.5/4):** eight cases cover all the required kinds. Skip rates are 2/8 before and 8/8 after, and 626/629 live (I recounted: 629 = 290 A + 339 B; 624 v1.1 skips + 2 stage skips; 1 held; 2 offered). The attention budget of 5 in 15 minutes is marked UNSUPPORTED. | The "before" pass ran filter v1.1 alone; JS4's claim checks were NOT RUN on the set (R5). The S1–S5 rules were written while looking at the same eight postings, and half of them are planted. To earn it: run the full JS4 pipeline on C1–C8, or state outright that the set did not test the whole agent. |
| **Part 2 (10)** | **9** | **2.1 (2.5/3):** a full table with public, synthetic and personal labels, storage, retention and deletion. Gaps are stated, not hidden: the tracker and `inputs/` have no retention; `evidence/` (including `w3-copy/` with personal logs), `review/`, `data/` and `gate/proposals` are not covered by cleanup. **2.2 (2/2):** owner, pause (only him, plus self-pause on four violations), and a never-list. **2.3 (2.5/3):** Alex is not counted as consent; employers were "not asked"; but the contest route is "Not set up yet" and is `null` in `register.json`. **2.4 (2/2):** E5 escalate shown (PLANTED). | Shreyash names a real contest route. Retention is decided for the tracker and `inputs/`. REGISTER.md's quotes of his E1, E4 and E5 answers are made verbatim (they are currently paraphrased inside quotation marks; see fix 2). |
| **Part 3 (12)** | **11.5** | **3.1 (2.5/3):** his prediction (D) was committed in `51cb9b7` at 02:52. The independent checker `tools/check_single_use.py` was committed in `4773d99` at 19:43:41, before the race at 00:44:05Z (19:44:05). But CONTROLLED-FAILURE.md part 1 shows his prediction in a blockquote that is **not verbatim**: sentences 2 and 3 are condensed. The idea is also Claude's suggestion 3 in the questions file. **3.2 (4/4):** two processes started at a barrier on his real yes, plus W3 on a scratch copy; raw outputs and the audit log are in the folder. **3.3 (3/3):** W3 was caught at 5/8; the real run passed 8/8; the R9 limit is disclosed. **3.4 (2/2):** the W3 recovery passed 6/8 afterwards. Shreyash reviewed it twice: a one-click "Accept", then in his own words, "a partial recovery, not a complete one". | Replace the part-1 blockquote with his exact words. |
| **Part 4 (12)** | **10** | **4.1 (3.5/4):** G1–G11 each have evidence, owner and residual gap. G11 is marked UNSUPPORTED and G7 partly supported. Orphan G12 was found by the v1 check and removed with a reason. But CLAIMS.md says whether each edge is real "is for Shreyash to judge (see the audit note)", and no such judgment exists. **4.2 (3.5/4):** all ten documents exist and link to work pinned at JS1, JS2 and JS4 commits; I spot-checked CONTRACT §3 and PLAN §3–7 and §10, and they match. Only 74 of 248 links are content-confirmed; the rest are existence or anchor checks only. From the Canvas zip (no git), `check_links.py` reports **13 broken**, because the pinned commits are not ancestors of d356a396 (they do exist on the fork). **4.3 (3/4):** his three predictions were committed in `643f9d8` at 19:56:39, and the review started at 00:56:48Z, 9 seconds later. His R1–R10 judgments are verbatim (9 genuine, 1 false positive). The review JSON is real (`permission_denials: []`, model `claude-opus-5-5`; the .md matches the JSON result). **But the Gap Account was drafted by Claude Code. His part is one sentence of confirmation.** The "four conditions" he set are not saved in `inputs/`. His R2 "defend" cites no passage, although Claude Code had found part of R2 (the push condition against the "personal" labels) to be real. | His own Gap Account sentences (the brief says "write"). One line from him on the claim edges. A README note that `check_links` needs a clone that contains the JS1–JS4 commits. |
| **Part 5 (6)** | **6** | His own words (round 4), verbatim. The decision is Narrow, with reasons tied to the evidence: R1 bypass, R6 atomic create, and claims that overreached. Handed off: "collecting job postings and organizing evidence". Kept practising: "check that evidence and identify claims that are not supported". | Risk of −0.5: there is no comparison of ship, defer and stop, and no review date or change trigger (Chapter 15 asks for these; the rubric does not). |
| **Part 6 (6)** | **5** | The README sign-off is verbatim from round 4 (I diffed it). **6.1 (2/3):** five real "Not checked" items, but **"Checked" names no tests**. "How" says only "I reviewed the reported results" and does not say which parts were Claude's help. The template asks "by which of my own tests (name them)". **6.2 (3/3):** "Cleared by" is present; the sign-off is withheld for full operation and only the narrowed use is approved, which the record supports. A nit: he wrote "the original two-posting proposal", but the record shows his yes is for the rebuilt `4c91d50b32ba`; the original `f2b7cfd74a94` expired unanswered. | Name his tests in his own words: test_b01–b17 (his predictions), `test_js5_evalset`, `check_single_use.py`. Say which parts were with Claude's help. Correct the proposal ID. |
| **Frictional (10)** | **9** | Scored against `prerequisites/frictional.md`'s five rows. His two entries (02:52 and 19:56) are verbatim, and entry 2 has real friction and uncertainty. **Most of the file is again Claude Code's log (Part 2),** [redacted at Shreyash's request: a past deduction]. His entries link no commits or tests. His own struggles (the lower-case name, the posting hash typed as the fingerprint) appear only in Claude's log. Entry 2's "all eight independent checks passed" was wrong for W3; Claude Code's note flags this, and he admits it in R3. | A dated entry 3 in his words: the decide attempts, the R3 mix-up, what he accepted or defended from the review, with commits `ee30c9a`, `703203a`, `353e8aa` and `tests/test_js5_review_fixes.py`. |
| **GitHub posting (10)** | **10** | PR #81 is OPEN; its `headRefOid` is d356a396, the same as the fork branch head and local HEAD. All 656 changed files are under the folder. The zip matches `git archive d356a396` of the folder (`diff -r` clean, 656 files). Folder and zip names follow the brief. I found no caches, credentials, résumé or real contacts (my own scan; the only addresses are employers' public ones and example.com). | Canvas must name d356a39 plus the folder URL. I could not verify this. |
| **Relative Quartile (20)** | **18** | Top band: a real LIVE run, a real yes in his terminal, a real race, a checker that does not share the gate's code, a read-only review that found 10 defects, a new test (R6) prompted by the review, and candid gaps with a withheld sign-off. It runs on 3.11, 3.13 and 3.14. | Held back by how little of the prose is visibly his: every document and the Gap Account are Claude's prose; his part is short answers. Other drags: the misquotes, `check_links` failing from the zip, and the 15-race counts having no recorded command. |
| **Total** | **92/100** | Implementation 55/60, Frictional 9, GitHub 10, Relative Quartile 18. | |

### 2. Fixable before 23:59, ranked

Any edit means a new commit, push, re-zip and a new hash in Canvas. Per his notes, the TA wants one Canvas comment naming one commit. Batch every fix into a single final commit, and do not re-run any gate command.

1. **Sign-off "Checked/How"** (about +1). *Needs Shreyash's own words.* He adds the test names and says which parts were Claude's help. He also corrects "original two-posting proposal" to `4c91d50b32ba`. Save it as `inputs/answers-round6-…md` and update the README.
2. **Misquotes of his words** (removes an honesty risk, about +0.5–1). *Claude Code could fix it.* Paste the verbatim text from `inputs/answers-round1` into REGISTER.md (E1 in section 1; E4 in section 3; E5 in section 4; E3 in section 2, minor) and the CONTROLLED-FAILURE.md part 1 blockquote.
3. **Gap Account in his words** (about +0.5–1). *Needs Shreyash's own words.* Three to five sentences on what only he can reach (whether the jobs suit Alex, real names with course staff, the stakes), placed above Claude's draft.
4. **FRICTIONAL entry 3** (about +0.5–1). *Needs Shreyash's own words*, with commit and test links as in the table row.
5. **Claim-edge judgment** (about +0.5). *Needs Shreyash's own words:* one line saying he checked G1–G11 and any edge he rejects.
6. **Contest route** (about +0.5). *Needs Shreyash's decision.* Safer to state it in REGISTER.md only: changing `register.json` changes the register hash and would need the suite, `js5 verify` and `check_single_use.py` re-run.
7. **README usability note** (Relative Quartile). *Claude Code could fix it.* Say that `check_links.py` needs a clone with the JS1–JS4 commits (from the zip it shows 13 broken links), and record the command behind the two 15-race count files.

### 3. Not checked

- **Canvas:** I could not see the comment (URL, hash, run instructions) or which file was uploaded.
- **Who recorded the yes:** that Shreyash himself typed it. The only evidence is Claude Code's copy of his terminal tabs plus the hash-chained record; R1 means the gate cannot tell a direct library call apart.
- **The LIVE run:** not re-run, per your limits. I relied on the saved run files.
- **The reviewer's restrictions:** the exact `claude -p` command and tool limits are not in the repository; I saw only `permission_denials: []`.
- **The 15-race counts:** not reproduced; no command is recorded.
- **Course materials:** I read Chapter 15's packet, Gap Account, sign-off and decision sections, and Chapter 14's contest-route guidance. I did not read the rest of Chapters 13–15, `grading.md`, or the lab.

All point values are my estimate of a strict TA. The +points per fix are guesses.
