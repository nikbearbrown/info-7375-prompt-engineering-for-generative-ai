# Job-Search Agent 5: the Gate, the Register, and the Supervised Run

**Student:** Shreyash Yadav (`shreyash-y`) · INFO 7375 Prompt Engineering & Agentic AI, Fall 2026 ·
Professor Nik Bear Brown · **Assignment:** JS5, Chapters 13–15. Due 2026-12-13, 23:59 ET.

**Starting point.** Shreyash's own JS4 agent (`js4-plan-evidence-memory` at
[`90b5991`](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/tree/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory)),
copied unchanged in `3a60d88`. JS4's own README, SOURCES and FRICTIONAL files are kept here as
[`JS4-README.md`](JS4-README.md), [`JS4-SOURCES.md`](JS4-SOURCES.md) and
[`JS4-FRICTIONAL.md`](JS4-FRICTIONAL.md). The persona is **Alex Morgan, who is fictional**.

**Who wrote what.**

- **Shreyash's own words and decisions**, each with the time it was given:
  - every decision the gate and the register enforce;
  - his 17 gate predictions;
  - his evaluation set, including his two cases;
  - his controlled-failure prediction;
  - the Day 4 LIVE go-ahead.

  All of these are in [`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md)
  (02:52 EST) and [`inputs/answers-round1b-2026-12-13.md`](inputs/answers-round1b-2026-12-13.md)
  (02:55 EST), committed before any JS5 code. His yes was typed in his own terminal. The rest of his
  words are in [FRICTIONAL.md](FRICTIONAL.md), the [audit note](packet/audit-note.md), the
  [transfer reflection](packet/transfer-reflection.md) and the sign-off below.
- **Claude Code** (the desktop app, `claude-opus-5-5`) wrote everything else: all code and tests, and
  the documents. Each document says which parts are its design.
- **A separate Claude session** reviewed the packet, read-only ([`review/`](review/)).

## Start here (about five minutes)

**What happened** (Claude Code's summary; every number is in the files linked below):

1. **The gate came first.** Before any code, Shreyash answered two rounds of questions: what a yes
   allows, who may give it, 17 predicted gate results, an evaluation set and a controlled-failure
   prediction.
   [APPROVAL.md](APPROVAL.md) was written next. Then came the tests, which failed because the code
   did not exist yet. Then came the code: 87 JS5 tests pass, plus JS4's 274. One test was added after the review (R6).
2. **Day 4, LIVE** (03:32 EST, GET only, Day 3 budgets).
   - Filter v1.1 evaluated 629 postings and kept 5.
   - The new stage checks skipped 2 and held 1, so 626 of 629 were skipped.
   - The proposal offered 2 Klaviyo postings.
3. **The first proposal expired unanswered** at 05:32 EST. The gate read that as DEFERRED. It was
   rebuilt at 19:41 EST, and Shreyash approved it in his terminal at 19:42:33 EST.
4. **One changed posting voided the yes.** A planted pay change in one page answer gave INVALID, and
   the gate named the changed fields.
5. **The controlled failure he predicted was triggered on purpose.** Two copies of the agent were started
   together on his yes. One wrote the 2 tracker rows; the other stopped, and an independent
   check confirmed it (8 of 8). The wrong version W3 on a scratch copy wrote 4 rows, and the check
   caught it.

**Check it yourself, offline** (from this folder, Python 3.14, no installs):

```bash
python3 -m unittest discover -s tests -t .
```
prints `Ran 362 tests` and `OK (expected failures=1)`. The expected failure is inherited from JS3.

```bash
python3 tools/check_single_use.py . d-20261214T004233Z-4c91d50b-3d72fa
```
prints `8 of 8 checks passed`: the yes was used once.

```bash
python3 -m js5 evalset
```
prints `before 2 of 8, after 8 of 8` for Shreyash's evaluation set, and both controls offered.

```bash
python3 tools/check_claims.py && python3 tools/check_links.py && python3 tools/validate_packet.py packet
```
checks the claim graph, every link in the JS5 documents, and the packet's structure.

`check_links.py` needs a git clone of the fork, because it finds the 13 links pinned to JS1–JS4 commits in
git's objects. From the Canvas zip, which has no git history, those 13 report as broken. Add `--github` to
open them through GitHub's API as well. The two race counts behind finding R6 are repeated by
`python3 tools/count_race_branches.py real 15` and `python3 tools/count_race_branches.py noread 15`, about 40
seconds each.

## What JS5 shows (the final report)

Each claim is a row in [CLAIMS.md](CLAIMS.md), with its evidence, its owner and what the evidence does
not reach.

- **G1.** Shreyash's yes was recorded by him, in his own terminal, for proposal `4c91d50b32ba` and
  nothing else.
- **G2.** The yes is bound to the exact proposal: one changed posting made it not count.
- **G3.** The yes was used once, although two copies of the agent were started on it together. In every
  observed race the gate's read of the ledger stopped the second copy. A separate test with the read
  switched off shows the atomic create alone allowing one write (finding R6).
- **G4.** The gate can refuse, defer and escalate, and each is shown.
- **G5.** On Day 4 the agent skipped at least half of what it evaluated: 626 of 629.
- **G6.** Shreyash's evaluation set fooled filter v1.1 alone, the JS4 agent's filter, on C7 and C8.
  JS4's claim checks were not run on it (finding R5). With the stage checks, all
  eight are skipped and both controls are still offered.
- **G7** (*partly supported*). Every source and file is labelled, and retention follows his 30/90-day
  rule. Gaps: folders without a date are never deleted, and pushed files stay in git history.
- **G8.** Only Shreyash can approve or resume, and the agent pauses itself on the four serious
  violations.
- **G9.** The controlled failure was predicted before the run and caught by an independent check.
  Shreyash reviewed the W3 recovery and judged it partial.
- **G10.** The two offered postings passed all five JS4 claims and the stage checks S1–S5.
- **G11** (**UNSUPPORTED**, kept as his estimate). Shreyash can review five postings in 15 minutes.
  Nobody measured it.

**Removed:** "The two offered postings are good jobs for Alex." It is an orphan with no evidence, and
the gate may not claim it ([CLAIMS.md](CLAIMS.md#removed-orphan-claims)).

## The deliverables

| Brief | Where |
|---|---|
| Part 1: the approval gate | [APPROVAL.md](APPROVAL.md) (before the code: `0e8e8f5`), [`js5/gate.py`](js5/gate.py), [`js5/state.py`](js5/state.py), [`js5/proposal.py`](js5/proposal.py), [`js5/stage.py`](js5/stage.py), tests [`tests/test_js5_*.py`](tests/) (before the code: `6dfa2a2`), the [evaluation set](evalset/) |
| Part 2: the register | [REGISTER.md](REGISTER.md), [`register.json`](register.json), [`js5/retention.py`](js5/retention.py) |
| Part 3: the controlled failure | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md), [`tools/check_single_use.py`](tools/check_single_use.py), [`evidence/js5/controlled-failure/`](evidence/js5/controlled-failure/) |
| Part 4: graph, packet, audit note | [CLAIMS.md](CLAIMS.md) and [`claims.json`](claims.json); the ten documents in [`packet/`](packet/); the [audit note](packet/audit-note.md) with the Gap Account |
| Part 5: the decision | [`packet/transfer-reflection.md`](packet/transfer-reflection.md) |
| Part 6: the sign-off | [below](#sign-off--job-search-agent-5) |
| Sources, frictions | [SOURCES.md](SOURCES.md); [FRICTIONAL.md](FRICTIONAL.md), Shreyash's entries only; [CLAUDE-CODE-LOG.md](CLAUDE-CODE-LOG.md), Claude Code's log |

## Language and toolchain

- Python 3.14.6 on macOS (APFS), standard library only, nothing to install. It is tested only on
  3.14. The code uses `datetime.fromisoformat` with `Z`, which needs Python 3.11 or later.
- `git` for the history.
- The offline commands make no network request. The LIVE commands make GET requests to three hosts
  only: `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`.
- The single-use ledger needs a local file system where `O_CREAT|O_EXCL` is atomic.

## Commands

| Command | What it does | Network |
|---|---|---|
| `python3 -m js4 run --run-id <id>` | one JS4 watch (Day 4 was `20261213-day4-LIVE`) | GET, 3 hosts |
| `python3 -m js5 propose --run <id>` | build and freeze the proposal, asking each kept posting's own page again | GET |
| `python3 -m js5 decide --proposal <fp12>` | **a person only**: refuses to run without an interactive terminal | none |
| `python3 -m js5 check --proposal <fp12> [--decision <id>]` | the gate's reading now, logged | none |
| `python3 -m js5 act --decision <id>` | the effect boundary: asks the own pages again, then writes the tracker at most once | GET |
| `python3 -m js5 pause` / `resume` / `revoke --decision <id>` / `close-contest --key <k>` | **a person only** | none |
| `python3 -m js5 contest --key <k> --what <t> --from <who>` | hold a contested posting | none |
| `python3 -m js5 evalset [--write]` | the evaluation set, before and after | none |
| `python3 -m js5 cleanup [--apply] [--transcripts <dir>]` | the retention plan (a dry run unless `--apply`) | none |
| `python3 -m js5 verify` / `status` | the gate's records | none |
| `python3 tools/demo_fingerprint.py <id>` | the PLANTED fingerprint demo (it writes an INVALID attempt to the run log) | GET |

## What ran (2026-12-13, EST)

| Time | What | Commit |
|---|---|---|
| 02:41 | JS4 folder copied unchanged | `3a60d88` |
| 02:46–02:55 | questions; Shreyash's answers, pasted (02:52) and chosen in a dialog (02:55) | `b58e76f`, `51cb9b7`, `a896665` |
| 02:58 | APPROVAL.md, before any gate code | `0e8e8f5` |
| 03:04 | tests, all failing on import | `6dfa2a2` |
| 03:31 | `js5/` written; 361 tests pass | `82be4f2` |
| 03:32:08–03:32:21 | **Day 4, LIVE**; proposal `f2b7cfd74a94` built at 03:32:59 | `4117aa6` |
| 05:32 | that proposal expired with no decision | n/a |
| before 19:39 | Shreyash's two `decide` attempts recorded nothing: a lower-case name, then a posting hash typed as the fingerprint ([attempts](evidence/js5/decide-attempts-2026-12-13.md)) | n/a |
| 19:40–19:41 | expiry read as DEFERRED; rebuilt as `4c91d50b32ba`; `decide` prompts made clearer | `ee30c9a` |
| 19:42:33 | **Shreyash: approve**, in his terminal | `4773d99` |
| 19:43–19:44 | W3 on a scratch copy (4 rows, caught); fingerprint demo (INVALID); **the race on the real yes** (2 rows, 8 of 8) | `26ee276` |
| 19:46 | Shreyash accepted the recovery | `e64637d` |
| 19:51–19:55 | REGISTER.md, the packet, the claim graph (orphan G12 found, then removed), README | `3e301de`, `4ce3384`, `9aba8fe` |
| 19:56 | **Shreyash's three predicted findings**, his push condition, Frictional entry 2, all before the review | `643f9d8` |
| 19:56–20:01 | **the read-only review**: 10 findings | `28f7070` |
| 20:00–20:03 | the pre-push scan met his condition, and he approved the push; the evidence for each finding located; the race-branch count (the read decided 15 of 15) | `28f7070` |
| 20:13 | **Shreyash's judgments** (9 genuine, 1 false positive), his W3 recovery review, **decision: narrow**, the transfer reflection, **sign-off: withheld for full operation** | `703203a` |
| 20:14–20:17 | revisions for his nine "revise" findings; the R6 test with the read off (the atomic create decided 15 of 15) | `353e8aa` |
| 20:18 | pushed; PR opened ([nikbearbrown/info-7375-prompt-engineering-for-generative-ai#81](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/pull/81)) | `d4b490b` |
| 20:21–20:22 | the Gap Account restated with his four conditions and shown to him in full; **he confirmed it**, and approved the final commit, push and zip | `77666ff`, `581809a` |
| 20:40–20:50 | a grading run by a helper agent on copies of `d356a39`: an estimated 92/100, with fixes ranked ([grade estimate](evidence/grade-estimate-2026-12-13.md)) | n/a |
| 20:56–20:58 | misquotes of Shreyash's words fixed (REGISTER.md E1, E3, E4, E5, A1, the round-1b list; CONTROLLED-FAILURE.md D); his four conditions saved; the race-count script; the review's exact command | the commit after `d356a39` |
| 21:00–21:41 | **Shreyash ran three checks himself** (362 OK, 8 of 8, 15 of 15) and sent his final words: what he checked, what is still missing, decision narrow, transfer reflection, Frictional entry 3 and **his signature on the submission, not on full operation** | `9bd0c97`, the final commit |
| 21:45–21:55 | the same helper agent re-graded `41f45ce`: an estimated 95/100 ([second grade estimate](evidence/grade-estimate-2-2026-12-13.md)) | n/a |
| 22:02–22:05 | Shreyash's last words: remove his past grade from the final version, his "How", his Gap Account, a Frictional line, his claim-edge judgment, tracker and inputs retention, and **his approval of the final commit, push and submission, not full operation**; then the final privacy scan and checks | `ccb8724` |
| 22:07–22:09 | after his JS4 grade, on his "Yes, move it": Claude Code's log moved out of FRICTIONAL.md into [CLAUDE-CODE-LOG.md](CLAUDE-CODE-LOG.md), unchanged, so FRICTIONAL.md holds only his four entries | the final commit |

## What Shreyash decided at the end

*Shreyash's words, copied unchanged from the inputs files named here.*

**Pushing.** Two answers:

- At 19:56 EST ([`inputs/answers-round2-2026-12-13.md`](inputs/answers-round2-2026-12-13.md)): *"I approve pushing the project to GitHub after checking that it contains no sensitive information, credentials or private data."*
- After the check ([`evidence/js5/pre-push-scan-2026-12-13.md`](evidence/js5/pre-push-scan-2026-12-13.md)), in [`inputs/answers-round3-2026-12-13.md`](inputs/answers-round3-2026-12-13.md): *"The pre-push scan meets my condition, so I approve pushing the project to GitHub."*

**Decision: Narrow** ([`inputs/answers-round4-2026-12-13.md`](inputs/answers-round4-2026-12-13.md), about 20:13 EST; the [transfer reflection](packet/transfer-reflection.md) has the reasons with the evidence):

> I would allow the agent to find, filter and prepare job proposals for my review. I would keep tracker writes disabled until the approval bypass is addressed and the atomic create is tested separately.
>
> The real run passed 8 out of 8 checks, but the review showed that some of our claims were stronger than the actual evidence. Applying, emailing and contacting recruiters will always stay outside the agent.

**At the end** (20:22 EST, [`inputs/answers-round5-2026-12-13.md`](inputs/answers-round5-2026-12-13.md)), after he confirmed the [Gap Account](packet/audit-note.md#6-gap-account):

> My final decision remains narrow. I approve submitting the assignment, but not enabling tracker writes until the approval bypass is fixed. The 362 test results and the 15/15 race results are good evidence, but they do not prove that the entire system is safe.

**His decision, restated at the end** (21:41 EST, [`inputs/answers-round6-2026-12-13.md`](inputs/answers-round6-2026-12-13.md), "3. Final decision — Narrow"):

> I approve using the agent to find, filter and prepare job postings. Tracker writes should remain disabled until the approval bypass is fixed. Applying and contacting recruiters stay with me.

**His final decision** (22:02 EST, [`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md)):

> My decision remains narrow. I approve the final commit, GitHub push and assignment submission after the final checks and privacy scan. I do not approve full operation of the agent.

## Sign-off — Job-Search Agent 5

*Shreyash's words, copied unchanged from [`inputs/answers-round4-2026-12-13.md`](inputs/answers-round4-2026-12-13.md) (pasted at about 20:13 EST on 2026-12-13, after he judged the review's ten findings).*

**Checked:** Single use in the real run, duplicate detection in W3, recovery results and the pre-push privacy scan.

**How:** I reviewed the reported results from the real run, the controlled failure, the independent checks and the separate read-only review.

**Not checked:**
- Whether the atomic create alone prevents double use.
- Whether the gate can prevent a decision record created outside the terminal.
- Whether cleanup covers every stored file.
- Whether sponsorship is supported by enough independent evidence.
- Whether the gate remains safe when the proposal's stage checks are changed.

**Not claiming:** I am not claiming that the agent is fully secure, that all failures are covered or that passing eight checks proves the entire system is safe.

**Cleared by:** I approved the Day 4 LIVE run, the original two-posting proposal and the GitHub push. The independent reviewer checked the evidence but did not approve the agent on my behalf.

**Sign-off:** Withheld for full operation until the required fixes and additional tests are completed. I approve only the narrowed use.

**Name:** Shreyash Yadav

**Date:** December 13, 2026

*Claude Code's note, not part of his sign-off:* one item on his "Not checked" list, *"Whether the atomic
create alone prevents double use"*, gained a test after he wrote it, at his request (R6). On fixture data the
atomic create alone let exactly one copy write in 15 of 15 races
([`tests/test_js5_review_fixes.py`](tests/test_js5_review_fixes.py),
[count](evidence/js5/race-noread-count-2026-12-13.txt)). It has not been run on the real records. His words
above are unchanged.

### Final sign-off, 21:41 EST

*Shreyash's words, copied unchanged from [`inputs/answers-round6-2026-12-13.md`](inputs/answers-round6-2026-12-13.md). He sent them after he ran three checks himself
([`evidence/js5/commands-run-by-shreyash-2026-12-13.md`](evidence/js5/commands-run-by-shreyash-2026-12-13.md)):
362 tests OK, the single-use check 8 of 8, and 15 of 15 fixture races with the read off.*

**What I checked**

I checked the three results: 362 tests completed with one expected failure, the single-use check passed 8/8, and the atomic create stopped duplicate use in 15/15 fixture races.

**What is still missing**

The approval bypass is still not fixed. The agent trusts earlier checks, and some stored files are not covered by the cleanup process. Passing tests does not mean the entire system is safe.

**Final Frictional entry and sign-off**

I expected the reviewer to confirm my predictions, but it found problems I had missed. I learned that passing tests is not enough if the claims are stronger than the evidence. I accept the documented limitations and approve the assignment submission, but not full operation of the agent.

Signed: Shreyash Yadav  
Date: December 13, 2026

**How** (added at 22:02 EST, [`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md)):

I made the predictions and approval decisions before the code was written. Claude Code wrote the code, tests and documents. I ran the three final checks myself and reviewed the reported results and limitations before making my final decision.

*Claude Code's notes, not his words:*

- His round-4 sign-off above says *"the original two-posting proposal"*. The record shows his yes is
  for proposal `4c91d50b32ba`, rebuilt at 19:41 EST after the first proposal, `f2b7cfd74a94`, expired
  unanswered. He did not change those words.
- The grading run asked for the sign-off's "How" to say which parts were done with Claude's help. He
  added it at 22:02 EST, above.

## Earlier work

| Assignment | Folder, pinned to its final commit |
|---|---|
| JS1: contract and watch | [`js1-contract-and-watch` @ `bb193d9`](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/tree/bb193d9e4fb2959a45164558a2b375a363888027/fall-2026/shreyash-y/js1-contract-and-watch) |
| JS2: loop, tools, diff | [`js2-loop-tools-diff` @ `177d5a8`](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/tree/177d5a8616304efabb44efaaf3ec76cbfbabdcc6/fall-2026/shreyash-y/js2-loop-tools-diff) |
| JS3: filter, tool, score | [`js3-filter-tool-score` @ `4e40a2b`](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/tree/4e40a2b09a5076a5ea287e99f08ee3352b996f81/fall-2026/shreyash-y/js3-filter-tool-score) |
| JS4: plan, evidence, memory | [`js4-plan-evidence-memory` @ `90b5991`](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/tree/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory) |
