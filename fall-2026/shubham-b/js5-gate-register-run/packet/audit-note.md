# Audit note

## Predictions

My three predictions, committed before the review: [docs/js5/AUDIT_PREDICTIONS.md](../docs/js5/AUDIT_PREDICTIONS.md) (commit `97c2aa54`).

**Prediction provenance:** Predictions 1 and 2 were informed by issues Claude had previously raised during the gate implementation and documented in `packet/gates.md` (weaknesses 1 and 2, committed in course commit `b56fa193`). I therefore do not present these as issues I independently discovered. I recorded the predictions before the fresh reviewer was run, but the reviewer may also have encountered the same documented weaknesses. Prediction 3 reflects my concern that proposal approval should not be interpreted as a guarantee of individual job suitability.


## How this section was prepared

> **Prepared by Claude (Claude Code, Opus 5.5) on 2026-12-13, at Shubham Bagwe's request.** The finding titles, severities, confidence levels and "Evidence" lines below are copied from the reviewer's reply in [docs/js5/REVIEW_2026-12-13.md](../docs/js5/REVIEW_2026-12-13.md) by script, not retyped. "Reviewer's concern" is Claude's shortened restatement of the reviewer's own text, kept to its meaning; the review file is the authority. "Assignment requirement" quotes the assignment text where a line applies, and says so where none does. Every **My judgment** and **My reasoning** field is blank and is Shubham Bagwe's to fill. Claude has not judged any finding.

## Findings and my judgments

Judgment options: GENUINE / PARTLY GENUINE / FALSE POSITIVE.

### F1 — Commit provenance and the isolated-trigger note's timing

- **Finding (exact title):** Pre-registration and claim-graph provenance rest on commits the submitted repository doesn't contain, and the course history shows the isolated-trigger note committed after the run
- **Severity / reviewer confidence:** high / high
- **Reviewer's concern:** The packet, claims.json, REGISTER.md, eval_set.json and gate.py cite five commits (`c850ab8`, `f9ffec0`, `df8bde9`, `c6cf3cb`, `650d49a`) that don't exist in the course repository. In the course history, `docs/js5/ISOLATED_TRIGGER.md` was first added in `a508c5d1` at 21:40:38Z. That is 4 min 16 s after the isolated trigger (21:36:22Z), in the same commit as that run's results. `scripts/claim_graph.py` (`committed_before`) and the `trigger` command use repo-root-relative git paths that fail inside the course repository. So rerunning the claim graph from the submitted folder would leave C-07 and C-09 contradicted or unsupported, and `trigger` would refuse there. The reviewer concludes that artifact.md:52 and artifact.md:48 don't hold for the submitted folder. The reviewer also says what survives: in the course history, FAILURE_PREDICTION.md and APPROVAL.md were added in `60b636a8` (02:22:21Z), before the gate code, the eval and the trigger, so C-07's ordering holds but its stated hash doesn't. Only C-09's 15-second lead depends entirely on the unsubmitted repository.
- **Cited evidence (exact):** packet/claims.json:125-171; packet/claim-graph.md:3,71,75,89,93; packet/plan.md:17,25,32; packet/premortem.md:7,30; packet/brief.md:26; packet/gates.md:5; packet/data-boundary.md:35; data/js5/eval_set.json:2; src/job_search_agent/js5/gate.py:3; REGISTER.md:22,38,46 ("personal-repository commit `df8bde9`"); `git log --diff-filter=A -- docs/js5/ISOLATED_TRIGGER.md` → `a508c5d1 2026-12-13T16:40:38-05:00`.
- **Assignment requirement:** Step 3.1: "Before the run, write down **one failure you expect**". Grading: "the controlled failure: predicted first, triggered, caught by an independent check, recovered with review (12)". Step 3.3: "a link is a claim, so open each target and confirm it says what the link says." GitHub posting: "what you submit matches what is posted (3)". The no-personal-hashes rule the reviewer mentions is not an assignment requirement; it is my own submission rule.
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F2 — Owner ESCALATE, REFUSE or DEFER blocks nothing

- **Finding (exact title):** Owner ESCALATE, REFUSE or DEFER decisions block nothing
- **Severity / reviewer confidence:** medium / high
- **Reviewer's concern:** `blockers()` never reads decisions.jsonl. `status()` reads it only for APPROVE and REVOKE. After a human `decide escalate --key K`, `approve` still succeeds and an existing approval still reports VALID. So APPROVAL.md §2 item 11 and §3.4 are not implemented for human escalations. The gate's own escalations are only C5 "CONFLICTING", and those postings are excluded from the proposal. The `blockers` docstring claims items 3–12, but item 10 has no check. gates.md weakness 2 presents the gap only as a display issue.
- **Cited evidence (exact):** gate.py:441-481, 516-555; __main__.py:210-245 (decide writes the record and nothing consumes it).
- **Assignment requirement:** Step 1: "**Refusal, deferral, escalation.** The gate must be able to say no, not yet, and 'this needs someone else.'" Grading, the 14-point gate component: "refusal and deferral".
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F3 — The checker compares only title and location

- **Finding (exact title):** Re-verification detects only title and location changes; the spec and G7 promise more
- **Severity / reviewer confidence:** medium / high
- **Reviewer's concern:** `scripts/js3_liveness.py` compares only `title` and `location`. APPROVAL.md §3.4 and T9 also list compensation, work arrangement and authorization evidence. A pay change, or new "we do not sponsor" text, gives `changed_fields: []` and the approval stays VALID. Test T9 uses a hand-made verification record, so the checker's change detection is never exercised, and no test feeds the checker a changed field. gates.md G7 says any material change means a new fingerprint.
- **Cited evidence (exact):** scripts/js3_liveness.py:116-124; APPROVAL.md:148, 299; tests/js5/test_gate.py:257-274, 443-476.
- **Assignment requirement:** Step 1: "Bind the approval to a fingerprint of the exact proposal, so a changed shortlist cannot ride on an old yes. Show what happens when one posting changes."
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F4 — The approval surface is overclaimed

- **Finding (exact title):** The approval surface is overclaimed against APPROVAL.md §2.3
- **Severity / reviewer confidence:** medium / high
- **Reviewer's concern:** action-surface-map.md:29 and gates.md:25 say that only the owner at a real terminal can create an APPROVE record. `status()` accepts any decisions.jsonl line with `decision: APPROVE, actor: human`. There is no signature, so anything with write access could append one with a valid hash link. The project's own tests create APPROVE records without a terminal by monkeypatching. T1 shows only that pytest's stdin is not a TTY. The statement that a non-interactive shell is refused is the substance of C-12, which the owner removed for having no record, yet the prose still makes it.
- **Cited evidence (exact):** packet/action-surface-map.md:29; packet/gates.md:25, 34; gate.py:526-529; tests/js5/test_gate.py:150-163.
- **Assignment requirement:** Step 3.2: "Mark every claim with no record as unsupported, and show one orphan claim you removed." Honesty rule: "Past tense only for what you ran and can show." The reviewer also cites APPROVAL.md:91, which is this project's own spec, not the assignment.
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F5 — REGISTER.md is stale

- **Finding (exact title):** REGISTER.md is stale and contradicted by the committed records
- **Severity / reviewer confidence:** medium / high
- **Reviewer's concern:**
  - (a) REGISTER says decisions.jsonl did not exist and no live approval had happened, but line 1 of decisions.jsonl is a human APPROVE at 21:23:08Z.
  - (b) It says everything in data/js5 except eval_set.json is untracked, but runs, proposals, verifications, eval, failure, decisions.jsonl and tests/pytest.xml are tracked.
  - (c) It says about 22 MB (`du` shows 33M) and "five commits ahead" (`git status` shows ahead 14).
  - (d) "1,215 tests in 31.57 seconds" and "28 passed" have no record behind them; pytest.xml records 1,223 tests in 31.48 s.
  - (e) It gives file counts for data/watch and data/live, and lists files that aren't in the course folder.
- **Cited evidence (exact):** REGISTER.md:21-30, 38-40, 46, 71; data/js5/decisions.jsonl:1; `git ls-files data/js5`; `du -sh data/js5` → 33M.
- **Assignment requirement:** Step 2: "**Data:** each source and file, labeled public, synthetic, or personal by the real policy, plus where it is stored, how long it is kept, and how it is deleted." Grading: "the register: data, owners, never-list, people and consent, a deferral case (10)".
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F6 — The seeded failure proposals carry live-fetch provenance and no seeded label

- **Finding (exact title):** The controlled-failure proposals carry false provenance and aren't labelled as seeded
- **Severity / reviewer confidence:** medium / high
- **Reviewer's concern:** `plant_fixture` copies fetch.json, changing only the `raw` paths, and then edits the raw bodies. Each failure proposal's fingerprinted `content.fetch` therefore asserts a live fetch (status 200, complete, the original fetched time and sha256) for bytes it never parsed. The reviewer recomputed the hashes. In the isolated run, none of the four boards matches. Stripe and Figma were emptied but still say complete/200, fetched 19 minutes before the plant. In run 1, the Ramp hash doesn't match. The isolated run's review page has no "seeded" or "fixture" label; only record.json's `plant` block and the folder name say so.
- **Cited evidence (exact):** data/js5/failure/*/fixture/fetch.json vs sha256 of the fixture raw files; P-20261213T213622Z.md lines 1-12.
- **Assignment requirement:** Honesty rule: "Label every simulation and seeded run."
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F7 — Recovery falls short of the pre-registered completion criteria

- **Finding (exact title):** The controlled-failure recovery doesn't reach the pre-registered completion criteria (disclosed, but the gap is real)
- **Severity / reviewer confidence:** low / high
- **Reviewer's concern:** In the pre-registered run, the gate allowed approval. Only the later isolated run was blocked. Both recoveries are a single `decide refuse --key` line, which (per F2) affects no gate. No corrected proposal was generated after the review: the only later proposal (21:17:31Z) predates both refusals. Steps 12 and 13 were not shown, so FAILURE_PREDICTION.md §7's completion criterion ("A corrected proposal has a new fingerprint and the old approval cannot be reused") is not met. The reviewer notes that premortem.md discloses this as "partly" and "not run".
- **Cited evidence (exact):** data/js5/failure/2026-12-13T04-33-19Z/record.json (`gate_blockers: []`); decisions.jsonl:2-3; FAILURE_PREDICTION.md:73-80.
- **Assignment requirement:** Step 3.1: "Then **trigger it on purpose** and show the check catching it and your reviewed recovery. Described-only earns nothing: the failure must be triggered and observed." Grading: "recovered with review".
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F8 — The 60% skip rate and the C-06 wording

- **Finding (exact title):** The 60% eval skip rate meets the target by chance, and the claim text generalizes
- **Severity / reviewer confidence:** low / high
- **Reviewer's concern:** C-06 says 2 false positives remain (the C4 hard negatives), but there are three C4 hard negatives. §5.3 escaped only because it was delisted; without that, the rate would be the predicted 40%, below the 50% target. evidence.md:29 discloses this, but the claim node doesn't. §5.2 was skipped by the v0.3 filter, not by the gate's C3 rule. No live or eval record ever exercised the gate's C3/C5 REFUSE or ESCALATE paths, and there is no unit test for C3 contradicted → REFUSE.
- **Cited evidence (exact):** data/js5/eval/2026-12-13T04-32-58Z/result.json rows §5.2 and §5.3; packet/claims.json:105-122; tests/js5/test_gate.py (no C3 case).
- **Assignment requirement:** Step 1: "A healthy run skips **at least half** of what it evaluates; report your skip rate and what you found when you tried to fool your own agent."
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F9 — Unbacked or loosely backed statements

- **Finding (exact title):** Unbacked or loosely backed statements in the packet
- **Severity / reviewer confidence:** low / medium
- **Reviewer's concern:**
  - (a) evidence.md:7 says every number is a claim, but several numbers are untagged ("5 min 37 s", two plan.md times, the "15 seconds" lead).
  - (b) plan.md:13 says every supervised-run command was run by Shubham Bagwe in his own terminal, but the eval, propose and trigger records carry no actor or tty and ran 10–11 s apart, so nothing on file supports or refutes it.
  - (c) C-11's 1,223 tests are mostly tests not in this folder, and the JUnit file has 37 js5 tests against 40 now.
  - (d) action-surface-map.md:15 omits that `trigger` also writes `data/js5/verifications/`.
  - (e) gates.md lists G3, which "is not a gate", under "cleared by code".
- **Cited evidence (exact):** as cited; `grep -o 'classname="tests\.[a-z0-9_]*' data/js5/tests/pytest.xml | sort | uniq -c`.
- **Assignment requirement:** Honesty rule: "Past tense only for what you ran and can show." Step 3.2: "trace each to the record that supports it. Mark every claim with no record as unsupported".
- **My judgment:** ____________
- **My reasoning and the evidence I checked:**



### F10 — Smaller code and spec mismatches

- **Finding (exact title):** Smaller code and spec mismatches
- **Severity / reviewer confidence:** low / high
- **Reviewer's concern:**
  - (a) `cmd_approve` takes the time before the prompt, so recorded times are pre-input, and blockers aren't rechecked after the owner types.
  - (b) `status()` checks `actor == "human"` but not `approver == OWNER`.
  - (c) A per-posting `revoke --key` revokes the whole approval.
  - (d) Code cites "§9", which APPROVAL.md doesn't have.
  - (e) APPROVAL.md and FAILURE_PREDICTION.md still say the gate and `--proposal` don't exist, and nothing in the packet marks them as frozen pre-registration documents.
  - (f) The eval's expected SKIPs rest on JS3 hand verdicts that are absent from this folder and not linked. The reviewer confirmed they exist in `../js3-filter-tool-score/` and match.
- **Cited evidence (exact):** The finding has no separate Evidence line. Its inline citations are: `__main__.py:161`; `gate.py:527-529`; `gate.py:533-536`; `gate.py:387`; `__main__.py:213`; `APPROVAL.md:9, 321-322`; `FAILURE_PREDICTION.md:5, 31, 84`; `brief.md:26`; `docs/js3/audit/WORKSHEET.md`; `experiments/js3/audit/hand_verdicts.json`.
- **Assignment requirement:** For (a)–(c), Step 1: "**The approval predicate.** What must be true for an approval to count, who is allowed to give it, and what makes it stop counting." For (f), Step 3.3: "Reuse earlier assignments' work and link between them". For (d) and (e), no specific assignment line applies; they concern the project's own documents.
- **My judgment:** ____________ (I may judge (a)–(f) separately)
- **My reasoning and the evidence I checked:**



## Predictions compared with the findings

My predictions are in [docs/js5/AUDIT_PREDICTIONS.md](../docs/js5/AUDIT_PREDICTIONS.md) and are not changed here. Provenance, as recorded above:

- Predictions 1 and 2 were informed by issues Claude had already raised and documented as weaknesses 1 and 2 in [packet/gates.md](gates.md) (course commit `b56fa193`, 22:13:46Z). They are not independent discoveries.
- The reviewer was told not to open `docs/js5/AUDIT_PREDICTIONS.md` or this file. It was, however, directed to the packet documents, and `packet/gates.md` was among them. The reviewer cites `gates.md:31` (weakness 2) in F2.
- The review prompt told the reviewer that `packet/audit-note.md` holds my predictions. In its "What I could not check" section (limitation 6), the reviewer reports that a grep printed one truncated line of this file, line 7, which it says it disregarded. Line 7 is the "Prediction provenance" paragraph above, which names gates.md weaknesses 1 and 2. How much of that line the reviewer saw is not recorded.
- Prediction 3 was my broader concern that approval does not guarantee job suitability.

The "Candidate overlap" column was filled by Claude from the text of the findings alone. It is a pointer for me to check, not a match decision. The last two columns are mine.

| Prediction | Candidate overlap (Claude's pointer) | Matched? (yes / partly / no) | My notes |
|---|---|---|---|
| P1: the original controlled failure did not block approval | F7 cites run 1's `gate_blockers: []` and `checker_outcome: "ok"`. | | |
| P2: per-posting refusals may not be visible in status | F2 cites gates.md weakness 2, but frames the gap as functional (decisions block nothing), not only as visibility. | | |
| P3: approval does not establish that every proposed job is suitable | No finding raises suitability directly. F8 touches the C4 hard negatives in the eval. F3's last line says the authorization-evidence change is the one that counts for Kiran (C5). "Checked and fine" confirms the C4/C5 labels match the JSON. | | |

Findings with no candidate prediction (Claude's pointer, for me to confirm): F1, F3, F4, F5, F6, F9, F10.

**What the comparison shows (mine):**



## Gap Account

The reviewer's complete "What I could not check" section, copied exactly, one limitation per block. The four fields under each are mine to fill. Claude has not filled them and has not marked any limitation resolved.

### Limitation 1

> Anything in the owner's personal repository: whether `c850ab8` and `f9ffec0` exist with the stated timestamps, and whether the 15 s lead is real. Committer dates are self-asserted in any case.

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**

### Limitation 2

> Who actually typed eval/propose/trigger, and whether the APPROVE was entered interactively with the fingerprint prefix (no record captures the typed prefix).

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**

### Limitation 3

> Live board state now: whether the approved postings are still listed, whether the planted posting is truly gone, and whether the hard negatives' texts are unchanged.

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**

### Limitation 4

> The full 1,223-test suite (not in this folder, and I was asked to run only tests/js5). I also did not run `claim_graph.py`, `trigger` or `eval`, because they write files or use the network. The F1 conclusions about their behaviour here come from reading the code plus read-only `git` commands that reproduce their exact git calls.

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**

### Limitation 5

> Whether the course repo copy has been pushed and matches Canvas.

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**

### Limitation 6

> A grep for commit hashes printed one truncated line of packet/audit-note.md (line 7). I disregarded it and did not otherwise open that file or docs/js5/AUDIT_PREDICTIONS.md.

- **What the reviewer could not establish:**
- **Whether I have other evidence that addresses it:**
- **What remains uncertain:**
- **Can it realistically be closed before submission?**


### Gaps a reviewer of this kind could never reach (mine)

The assignment asks what a reviewer **of that kind** could never reach. Anything I add beyond the reviewer's list goes here.
