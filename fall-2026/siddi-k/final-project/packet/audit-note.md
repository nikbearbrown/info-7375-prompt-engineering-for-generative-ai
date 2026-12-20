# Audit note

Status, 2026-12-20 00:45 ET:
- Siddi's predictions are written (§1).
- The independent review is done (§2): 14 findings.
- Siddi's judgment of each finding (§3) and the Gap Account follow.
- The failed-cases section below was written earlier.

## 1. Siddi's predictions, written before the reviewer looked (2026-12-20 00:43 ET, D20, verbatim)

> 2. My predictions before the independent review
> I expect the reviewer to identify the following potential weaknesses:
>
> * Approval and release integrity: The agent rechecks liveness before release, but I'm unsure whether it also detects changes to posting requirements made after approval.
> * Seeded evidence: A seeded release could be mistaken for a real release if someone removes it from its original folder.
> * Shared judgment errors: Both judges can make the same mistake because they rely on overlapping keywords and persona information, as demonstrated by H10.
> * Reconsideration accuracy: Missing historical fingerprints and incomplete fresh evaluations could produce misleading explanations about what changed.
> * Reproducibility: The external JS3 dependency could prevent someone from running the project independently from a fresh clone.
> * Permission enforcement: I expect the reviewer may find an action that bypasses the permission policy despite the existing tests.

Siddi's instructions for the review (same message, verbatim):

> 3. Independent review instructions
> Please save my predictions before starting the review. I want a fresh session to examine the implementation independently, without being shown my predictions or being guided toward specific findings.
> Ask the reviewer to support each finding with concrete evidence, including file locations, reproducible steps and potential consequences wherever possible.
> Don't implement any fixes yet. Show me the complete findings first so I can individually judge whether each one is genuine or a false positive and decide how to address it.

## 2. The review

- **Who and when:** a separate Claude Code process (model `claude-opus-5-5`, read-only tools Glob, Grep and Read, no
  project or user settings, no MCP servers) reviewed an export of commit `c62ff99a` between 00:44:45 and 00:51:44 ET on
  2026-12-20.
- **Independence:** `c62ff99a` is the commit before Siddi's predictions were saved (`00f9db1d`), and
  `packet/audit-note.md` was removed from the export. The export contained no prediction text; Claude searched it before
  starting.
- **Its instructions:** [evidence/audit/reviewer-brief.txt](../evidence/audit/reviewer-brief.txt). They name no specific
  weakness and ask for evidence, file locations, reproduction steps and consequences, and no fixes.
- **Tool log:** 72 calls, all inside the export. One search pattern failed to parse
  ([evidence/audit/reviewer-tool-log.txt](../evidence/audit/reviewer-tool-log.txt)).
- **Findings:** 14 problems, ranked by severity:
  [evidence/audit/reviewer-findings.md](../evidence/audit/reviewer-findings.md "expects: the reviewer's final answer, verbatim, with 14 numbered findings").
- **Not yet done:** nothing has been fixed. Siddi judges each finding first (D20).

## 3. Siddi's judgment of each finding

*Waiting for the findings.*

## Failed cases and limitations from the evaluation

### H10: both judges agreed, and both were wrong (Siddi, D14: a genuine limitation)

- **What happened:** in the single held-out run, "Junior Data Analyst" (H10) was labelled **keep** by Siddi.
  - The rules filter rejected it (`below_threshold`).
  - Claude's judgment said not relevant: "matches none of the target title keywords (ML, data engineer, data
    scientist, AI)".
  - The gate refused it because its liveness fixture is `gone`, so the score counted the outcome as right.
- **Why it matters:** the gate defers a posting only when the two judges disagree. When both are wrong the same way,
  nothing reaches a person. Had H10 been open, a suitable posting would have been refused unseen.
- **Siddi, D14:** "What concerns me most is H10. Both your judgment and the rules filter disagreed with my label,
  and the closed status prevented that mistake from affecting the final score. This shows that agreement between
  two judges doesn't necessarily mean they're correct."
- **Likely shared cause:** "analyst" is in neither the persona's `target_title_keywords` nor the filter's
  `role_words`. See `eval/README.md`, "Unresolved limitations" 1.
- **Not changed:** no tuning and no second held-out run (D13, D14).

### Unexpected behaviour in the supervised run (Siddi, D15: preserve it; the proposal is not modified)

Run `2026-12-20T02-52-00Z`, proposal fingerprint `7174258a…`. Details are in
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md) entry 15. None of the three changed a gate
decision.

1. **A false "change" in reconsideration.**
   - For 7 postings that JS5 deferred on 2026-12-13, the agent lists `content_sha256: None -> <hash>` as new evidence.
   - JS5's proposal never recorded that hash. The 12-13 texts, recomputed from the saved collection, are
     byte-identical to today's.
   - `reconsider.carry_forward` treats a field missing from the old record as a change. For a JS5 posting that both
     fresh judges accepted, this would bypass reading 6 ("no new evidence → stays deferred").
2. **"Not found in the fresh run" is wrong for 2 postings.**
   - `stripe:8464634` and `notion:a44f0b68…` are on the 2026-12-20 list with unchanged text. The fresh run evaluates
     only new and day-1 postings, so it made no evidence for them.
   - They stay deferred with 12-13 evidence. The reason text misstates why.
3. **A dependency outside the project folder.** The day-1 collection is read from JS3's folder (`js4/memory.py`
   `DAY1_DIR`). A copy of the final-project folder alone would not run.

### Found while reviewing the proposed posting (D15)

- **Claude's justification states a fact that isn't in the posting.** It says "Remote-friendly US role" for
  `stripe:8379544`, and it said the same on 2026-12-13. The posting text contains neither "remote" nor "hybrid", and
  its location field is only "US".
- **The rules filter kept the posting at exactly its keep line:** score 4 of 4, with 0 for the title.
- Detail: [evidence/supervised-run/stripe-8379544-detail.md](../evidence/supervised-run/stripe-8379544-detail.md).

### Usability: a placeholder run as written (D15)

- **What happened:** Claude gave Siddi a sign command with the placeholders `DECISION` and `"YOUR REASON"` in a
  runnable code block. Siddi ran it as written.
- **Result:** the command refused correctly (argparse, exit 2, "invalid choice: 'DECISION'"), and nothing was
  recorded.
- **Siddi, D15:** "The refusal worked correctly, but the instructions could be clearer for someone running the
  project for the first time."
- **What follows:** the README and the stranger run must show the exact allowed values and say which parts to
  replace.

### Seeded and real approvals shared one log: the failing test and the fix (D17, D18)

- **What Siddi asked, D17:** "Keep all seeded evidence separate from the real proposals and approval records. ... No
  seeded approval should authorize a real release."
- **What the code did:** `sign` and `hold` appended every record, seeded or real, to
  `evidence/approvals/approvals.jsonl`, and `release` wrote into `runs/<run>/js5/`. Seeded records were only marked
  `seeded: true`. The gate already refused a seeded approval for a real proposal (D4 tests), but nothing kept the two
  apart on disk.
- **The failing test, kept:** `tests/test_seeded_separation.py`, run before the change.
  - 3 of 4 failed, including "AssertionError: True is not false : a seeded record reached the real approval log".
  - Output: [evidence/implementation/17-seeded-separation-test-before-change.txt](../evidence/implementation/17-seeded-separation-test-before-change.txt).
    Commit `794c9764`.
- **The fix**, commit `5c39db8c`:
  - A proposal with a `_seeded_change` label records into `evidence/controlled-failure/approvals/` and releases under
    `evidence/controlled-failure/<run>/`.
  - The gate reads only the register of the proposal's kind.
  - 4 of 4 then passed and the full suite had 130 tests OK:
    [evidence/implementation/18-seeded-separation-after.txt](../evidence/implementation/18-seeded-separation-after.txt).
  - Recorded in [ISSUES.md](../evidence/implementation/ISSUES.md) entry 20.
- **Siddi, D18:** "I'm satisfied with the separation of seeded and real approval records. Please preserve the original
  failing test and the subsequent fix as evidence in the audit note and FRICTIONAL.md."

### Controlled failure: what the checker cannot show, and a relevance judgment that didn't move (D19)

Full record: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) §4 and
[evidence/controlled-failure/](../evidence/controlled-failure/).

- **The checker names a changed hash, not the changed words.**
  - When Siddi's R1 approval was offered for R3b, the independent checker reported "CAUGHT: reuse risk". It named the
    posting, the earlier approval and `content_sha256: 'fe20e472…' -> '3ec2370e…'`.
  - It cannot say what the text change was ("4+ years" → "2+ years"). A person sees that only by comparing the saved
    texts ([R3-text-change.diff](../evidence/controlled-failure/R3-text-change.diff)).
  - It also lists `liveness_checked_at` as a change, which the gate does not count as new evidence on its own
    (reading 6).
  - Siddi, D19: "Please also document the checker's limitation of identifying changed hashes without explaining the
    actual textual differences".
- **The relevance judgment didn't change with the requirement.**
  - On the changed text, a live Claude judgment (the agent's judge_v1, `claude-sonnet-5-5`) was still `not_relevant`.
  - Its reasons moved from the years to "Location is Chicago, not in preferred_cities ... Role is an internal-tools/LLM
    agent engineering job for solutions architects" ([R3-claude-judge-stripe-8144196.json](../evidence/controlled-failure/R3-claude-judge-stripe-8144196.json)).
  - The procedure had assumed the change would shortlist the posting; with the real judges it stayed deferred.
  - Siddi, D19: "What surprised me was that reducing the experience requirement from four years to two didn't change
    your relevance judgment. This shows that experience alone wasn't the deciding factor. The location and nature of
    the responsibilities still influenced your decision."
- **R3a is the actual judgment; R3b is a seeded scenario.**
  - `R3a-proposal.json` is the modified posting as the agent's judges actually judged it: deferred.
  - `R3b-proposal.json` seeds Claude's verdict `relevant`, only so the reuse test has a shortlist. Siddi approved it
    "strictly to demonstrate recovery through a fresh signature" (D19).

### Also recorded in `eval/README.md`

- **D07:** the location defect, fixed with a regression test (filter v1.3).
- **D07 again:** after the fix, Claude's verdict changed between two live runs. Live recall is 0.67; the replay
  gives 1.00.
- **D05 and D10:** one judge was wrong each time and the gate deferred correctly. Left as they are.
- **The held-out score:** 10 of 10 with only 2 suitable live postings is too small a sample to show reliability.

The evaluation results are in [evidence/evalset/](../evidence/evalset/). The issue log is
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md).
