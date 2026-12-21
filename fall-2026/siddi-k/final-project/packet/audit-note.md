# Audit note

Status, 2026-12-20 00:45 ET:
- Siddi's predictions are written (§1).
- The independent review is done (§2): 14 findings.
- Siddi has judged each finding (§3).
- How each is addressed, and the Gap Account, follow.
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
- **Its instructions:** [evidence/audit/reviewer-brief.txt](../evidence/audit/reviewer-brief.txt "expects: You are an independent reviewer"). They name no specific
  weakness and ask for evidence, file locations, reproduction steps and consequences, and no fixes.
- **Tool log:** 72 calls, all inside the export. One search pattern failed to parse
  ([evidence/audit/reviewer-tool-log.txt](../evidence/audit/reviewer-tool-log.txt "expects: Reviewer tool log (72 calls)")).
- **Findings:** 14 problems, ranked by severity:
  [evidence/audit/reviewer-findings.md](../evidence/audit/reviewer-findings.md "expects: the reviewer's findings, verbatim").
- **Status at the time of the independent review** (2026-12-20 00:52 ET, `673d3534`): nothing had been fixed yet,
  because Siddi judged each finding first (D20, D21). The fixes made afterwards, finding by finding, are in
  [§4](audit-note.md#4-how-each-finding-is-addressed-d22-status-at-2026-12-20-0728-et "expects: ## 4. How each finding is addressed (D22)").

## 3. Siddi's judgment of each finding (2026-12-20 03:59 ET, D21)

| # | Finding (the reviewer's title, shortened) | Siddi's judgment |
|---|---|---|
| 1 | The check just before release looks at liveness only, not whether the text changed | Genuine (high priority) |
| 2 | The posting URL is not covered by the signature | Genuine |
| 3 | A signed refusal is forgotten; the next run proposes the same posting | Genuine |
| 4 | A proposal's expiry is never enforced | Genuine |
| 5 | Not runnable from the folder alone; missing documentation | Genuine |
| 6 | The independent checker passes a revoked or held proposal | Genuine |
| 7 | Blocked releases and refused signatures are not logged | Genuine |
| 8 | A false "change" on reconsidered postings | Genuine |
| 9 | CONTRACT.md is out of date and contradicts itself | Genuine |
| 10 | The passphrase requirement cannot be verified | Partially genuine (see below) |
| 11 | A timestamp without a timezone crashes `check` and `release` | Genuine |
| 12 | The memory store can get stuck after a crash | Genuine |
| 13 | The held-out flag ignores code changes | Genuine |
| 14 | Privacy | False positive regarding personal data exposure |

Totals: 12 genuine, 1 partially genuine, 1 false positive.

**Finding 10, as Siddi asked ("Please distinguish the confirmed weakness from the untested assumption"):**
- **10a, confirmed by reading the code.** `js5/signing.py` `key_is_encrypted` returns `r.returncode != 0`, so any
  failure of `ssh-keygen -y -P ""` (a missing tool, an unreadable file, a format it cannot parse) is read as "has a
  passphrase". Siddi: genuine.
- **10b, untested assumption.** The reviewer wrote: "I think passing a `.pub` path while the key is loaded in
  ssh-agent would get past the check and sign without a prompt, but I could not confirm that without running it."
  Nobody has reproduced it. Siddi: "unverified until it is independently reproduced."

**Siddi's words, verbatim:**

> My assessment of the independent review
> 1. Release integrity â€” Genuine
>
> I predicted this issue before the review. The controlled failure demonstrated that the gate correctly rejected an old approval, but it also exposed another weakness. I approved the seeded requirement of 2+ years while the actual posting still required 4+ years. The release should have detected this difference. I consider this a high-priority finding.
>
> 2. Unsigned posting URL â€” Genuine
>
> I expect my approval to cover the exact information I reviewed. If someone can change the destination URL without invalidating my signature, the approval doesn't fully protect what I authorized.
>
> 3. Forgotten signed refusal â€” Genuine
>
> I was surprised that the same posting was proposed again just 38 minutes after I refused it. I don't want my refusal to permanently block future reconsideration, but the agent should remember my decision and explain what has changed before presenting it again.
>
> 4. Proposal expiry â€” Genuine
>
> I expect the displayed expiration to be enforced. Allowing an old proposal to receive a fresh approval defeats the purpose of having an evidence expiration period.
>
> 5. Reproducibility and missing documentation â€” Genuine
>
> I had already identified the JS3 dependency as a concern. Although the documentation was still under development during the review, the external dependency and commands that fail or check zero links are genuine issues that need to be addressed before submission.
>
> 6. Independent checker ignoring revocations â€” Genuine
>
> I expect the independent checker to consider whether an approval is still valid. Reporting a successful check after a revocation or hold could give me false confidence in the authorization.
>
> 7. Unlogged refusals â€” Genuine
>
> My original permission policy required unauthorized actions to be blocked and logged. I consider rejected signing and release attempts important audit events that should leave a permanent record.
>
> 8. False fingerprint changes â€” Genuine
>
> I previously identified this issue during the supervised run. Missing historical evidence should be represented as unavailable. Reporting it as changed can mislead me during reconsideration.
>
> 9. Outdated contract and documentation â€” Genuine
>
> I want the documentation to accurately distinguish the original pre-implementation tests from additional tests introduced during development. The historical evidence should remain intact while the current totals and documentation are updated.
>
> 10. Passphrase verification â€” Partially genuine
>
> I agree that treating every key-check failure as evidence of passphrase protection is unreliable. However, I consider the suspected SSH-agent behavior unverified until it is independently reproduced. Please distinguish the confirmed weakness from the untested assumption.
>
> 11. Timestamp without a timezone â€” Genuine
>
> Although the system prevents release, I expect malformed timestamps to produce a clear refusal with an explanation. A crash makes troubleshooting and auditing unnecessarily difficult.
>
> 12. Memory recovery after a crash â€” Genuine
>
> I hadn't considered what would happen if the process stopped between creating a snapshot and updating working memory. A single interruption potentially preventing all future updates is a legitimate reliability concern.
>
> 13. Held-out evaluation tracking â€” Genuine
>
> I previously raised this concern and requested Python source hashes before the held-out evaluation. That protected the integrity of this particular run, but the automated tracking mechanism still has a limitation.
>
> 14. Privacy â€” False positive regarding personal data exposure
>
> I don't consider identifying the course through the User-Agent a personal data violation. The reviewer found no remaining personal paths or account names in the exported project. However, I acknowledge that the private backups must remain outside the submission and that the reviewer's access to the account name through its working environment is a privacy consideration.

## 4. How each finding is addressed (D22): status at 2026-12-20 07:28 ET

Everything in §2 and the evaluation, controlled-failure and review evidence was produced **before** these fixes and is
kept unchanged. The fixes are verified **after**, by regression tests written first (each failing run is kept) and,
for finding 1, by re-running the controlled-failure release. Summaries:
[Priority 1](../evidence/implementation/29-regression-after-priority-1.txt "expects: What was verified AFTER the fixes"),
[Priority 2](../evidence/implementation/45-regression-after-priority-2.txt "expects: What was verified AFTER the fixes").

| # | Siddi's decision (D22) | Status |
|---|---|---|
| 1 | Fix | **Fixed** (`dd0ec056`). The release compares the text hash; the R3b release re-run is now refused |
| 2 | Fix | **Fixed** (`4706e226`). 17 signed fields instead of 8, in gate and checker; historical approvals kept, no longer count |
| 4 | Fix | **Fixed** (`db849603`). An expired proposal can't be signed, counted or released |
| 6 | Fix | **Fixed** (`231f54e7`). The checker enforces signed revokes and unsigned holds itself |
| 10a | Fix | **Fixed** (`678a8a2b`). Only ssh-keygen's "incorrect passphrase" answer proves protection |
| 5 | Fix | **Fixed** (`c52751e7`). JS3's collection copied in with provenance; links and claims fail when nothing is checked; README. A fresh export of the folder alone passes 162 tests and reproduces the dev replay |
| 3 | Fix | **Fixed** (`14369280`). `show` and `sign` list earlier signed decisions on a returning posting and what changed; no status changes. Run B now shows Siddi's refusal of `stripe:8379544` |
| 7 | Fix | **Fixed** (`4923eb23`). Refused `release` and `sign` attempts are logged with time and reason; key file name only |
| 8 | Fix | **Fixed** (`1eb5b076`). A field an earlier record lacks is "not recorded"; 8-field fingerprints are named as such |
| 2 follow-up | (found while fixing 8) | **Fixed** (`26ce3468`). A revoke made under the 8-field fingerprint stays permanent in the gate |
| 11 | Fix | **Fixed** (`e8eaf222`). A time without a timezone never counts, with a reason; no crash |
| 9 | Update | **Done** (`c0b7422d`). CONTRACT.md keeps its original text under a dated note and gains a generated inventory: 37 JS5 baseline, 83 contract tests before implementation, every later test with its first commit; a test fails if they disagree. SOURCES.md completed |
| 10b | Document, then Fix (D24) | **Reproduced, no longer unverified** (evidence 50), with a throwaway key and a throwaway ssh-agent: while the agent held a passphrase-protected key, `ssh-keygen -Y sign` signed with no passphrase typed, and so did `js5`'s signing from the private-key path. **Fixed after D24** (`c1deab2f`): signing now reaches no agent, so the key file's passphrase must be entered; a throwaway agent holding a throwaway key can no longer sign without it (evidence 58, 59). Tested with Git's OpenSSH and its agent. Windows' build is tested only for the environment it gets: its agent service is stopped on this machine and was not started |
| 12 | Fix if time permits | **Fixed** (`475eef89`, corrected `4fd9d7af`). An interrupted write is completed only with an identical snapshot, otherwise it stops with a reason; manual procedure in `js4/store.py`. Siddi, D24: "Identical means the same underlying content apart from the timestamp generated by the write itself. Any other difference should stop recovery and require investigation." Claude's first version also ignored the writer's name; it now stops on that too (evidence 60, 61) |
| 13 | Update | **Done** (`db6d1ffe`). Future final runs record the Python source hashes and flag a code change; the held-out set was not run and its log is unchanged |
| 14 | Document | **Documented** below. Backups stay outside the submission |

Full suite after Priority 1: 154 tests OK with Git's ssh-keygen and with Windows' (130 before). After Priority 2:
191 OK with both.

### Historical fingerprints: what changed for the records made before 2026-12-20

Finding 2's fix widened the signed fingerprint from 8 fields to 17 (adding the URL, the rules score, Claude's source,
the work-authorization wording, the liveness reason, the role, the gate status and reason, and the reconsideration
record). Every record signed before that keeps its 8-field fingerprint, unchanged
([evidence 44](../evidence/implementation/44-historical-fingerprints-now.txt "expects: signed under the 8-field fingerprint")):

| Record | Signed (UTC) | Under the 17-field code |
|---|---|---|
| Siddi's real refusal of run A (`7174258a…`) | 2026-12-20 03:59:31 | still a refusal; `check` finds no approval for run A |
| Seeded R1 approval (`be2f44fe…`) | 2026-12-20 04:33:12 | no longer counts |
| Seeded R3b approval (`91c49247…`) | 2026-12-20 04:44:10 | no longer counts |

- For each one, the stored fingerprint equals the 8-field fingerprint of the snapshot kept beside it, so the evidence
  it covered has not changed. What changed is the list of signed fields.
- The gate and the checker now say exactly that: "signed under the 8-field fingerprint used before 2026-12-20 … the
  evidence it covered is unchanged, but it did not cover the URL or the other displayed fields". Before finding 8's
  fix, the gate said "its evidence changed after it was built", which was wrong.
- A fresh signed approval would be needed for either seeded proposal to count again; none was made.
- Run A's and run B's stored `fingerprint` fields are 8-field fingerprints too. `show` prints them as stored.
- A revoke made under the 8-field fingerprint still counts in the gate (the follow-up above). No revoke exists in
  either register.

### Where the gate and the independent checker differ

The checker (`check/fingerprint_check.py`) is meant to be independent, so it keeps its own copy of the rules and
imports nothing from the agent. These differences were each checked by running both on the same synthetic records
(06:53 ET, 2026-12-20):

| Rule | Gate (`js5/gate.py`, used by `check` and `release`) | Checker |
|---|---|---|
| Time rules: proposal expiry (24 h), approval age (24 h), signed in the future, a time without a timezone | enforced: the approval does not count | **not enforced**: "this check reports what was approved, not how long ago". An approval failing any of these passes the checker |
| Which revoke applies to a proposal | one naming this run with the current or the 8-field fingerprint | one naming this run with the current fingerprint **or the proposal's creation time**. A signed revoke with another fingerprint stops the checker, not the gate: the checker is stricter |
| Boards in scope | compared with `config/sources.json` | not read |
| Allowed approver | the `approvers` list in `config/gate.json`, never an agent name, and a verifying signature | a verifying signature for the record's approver in `config/allowed_signers` (the same single principal today) |
| The boards just before release (liveness and text hash) | rechecked by `release` | not fetched: the checker compares hashes already in the files |
| Earlier runs | `show` and `sign` list earlier signed decisions, which count for nothing | lists earlier approvals from other runs as a reuse risk and names the changed fields |

Neither one alone is complete. The gate decides; the checker is a second reading of what was signed, and it can pass
an approval the gate refuses on time grounds. Siddi, D23: "I also want the historical fingerprint incompatibility and
the differences between the gate and checker documented clearly." 

### Privacy (finding 14) and what else was found

- **Siddi, D21:** "I don't consider identifying the course through the User-Agent a personal data violation. ... I
  acknowledge that the private backups must remain outside the submission and that the reviewer's access to the
  account name through its working environment is a privacy consideration."
- **The backups:** the unredacted bundle from the history cleanup and `refs/original/refs/heads/siddi-k/final-project`
  are on Siddi's machine only. The bundle is under `learning-artifacts/`, which the repository's `.gitignore`
  excludes. `refs/original/` is not sent by an ordinary branch push; a `--mirror` push would send it. Neither is in
  this folder or the zip.
- **The reviewer's environment:** the reviewer's own search patterns contained the account name, taken from the path
  of the folder it ran in. It is redacted in the saved tool log (calls 34 and 40).
- **Found and fixed since the review:**
  - Refusal messages and the refusal log could carry a folder path with the account name, because Git's ssh-keygen
    prints paths with doubled backslashes (`38e7d525`).
  - The independent checker printed absolute paths, which the demo would show (`505ee22d`).
  - Saved terminal output is redacted to `<USER>`. ssh-keygen also prints its temporary file's path, in the 8.3
    short form, while signing; that appears only on the screen.

### Limitations accepted or still open after Priority 2

- **Canva (SmartRecruiters) postings are always blocked at release.** Their board list carries no posting text, so
  fix 1 cannot compare it with the approved text, and the release is refused. Siddi, D23: "I accept blocking Canva
  releases when the posting text cannot be verified."
- **Still open:** the "not found in the fresh run" wording is wrong for postings that are still listed (ISSUES 15); a
  released seeded file has no top-level seeded label; the gate's refusal does not name an earlier approval (the
  checker and, since fix 3, `show` do).
- **Every finding is now fixed or documented** (table). 10b was fixed after D24.

## Gap Account

What a reviewer of that kind could never reach. Siddi, 2026-12-20 07:23 ET ([DECISIONS.md D24](../DECISIONS.md "expects: ## D24 · 2026-12-20, 07:23 ET"), item 3, pasted, verbatim):

> The independent reviewer identified several weaknesses that I overlooked, including the difference between verifying an approval and verifying whether the current posting still matches that approval.
> However, the reviewer was limited to static inspection. It couldn't execute the system, observe live API behavior, reproduce signing issues or experience the difficulties I encountered while using PowerShell.
> Finding 10b demonstrates this limitation particularly well. The reviewer suspected that SSH-agent could allow signing without entering a passphrase, but confirming that required a separate experiment.
> The reviewer also couldn't determine whether Jordan's career preferences accurately represented a real job seeker's priorities. Those judgments require human context and accountability.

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
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md "expects: ## 15 · 21:52–21:54 ET · supervised run and its proposal") entry 15. None of the three changed a gate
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
- Detail: [evidence/supervised-run/stripe-8379544-detail.md](../evidence/supervised-run/stripe-8379544-detail.md "expects: Technical Operations Engineer, Revenue").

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
  - Output: [evidence/implementation/17-seeded-separation-test-before-change.txt](../evidence/implementation/17-seeded-separation-test-before-change.txt "expects: run BEFORE the change").
    Commit `794c9764`.
- **The fix**, commit `5c39db8c`:
  - A proposal with a `_seeded_change` label records into `evidence/controlled-failure/approvals/` and releases under
    `evidence/controlled-failure/<run>/`.
  - The gate reads only the register of the proposal's kind.
  - 4 of 4 then passed and the full suite had 130 tests OK:
    [evidence/implementation/18-seeded-separation-after.txt](../evidence/implementation/18-seeded-separation-after.txt "expects: Seeded-separation change (D17): after").
  - Recorded in [ISSUES.md](../evidence/implementation/ISSUES.md "expects: ## 20 · 23:05–23:15 ET · seeded evidence kept separate") entry 20.
- **Siddi, D18:** "I'm satisfied with the separation of seeded and real approval records. Please preserve the original
  failing test and the subsequent fix as evidence in the audit note and FRICTIONAL.md."

### Controlled failure: what the checker cannot show, and a relevance judgment that didn't move (D19)

Full record: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md "expects: ## 4. What happened") §4 and
[evidence/controlled-failure/](../evidence/controlled-failure/).

- **The checker names a changed hash, not the changed words.**
  - When Siddi's R1 approval was offered for R3b, the independent checker reported "CAUGHT: reuse risk". It named the
    posting, the earlier approval and `content_sha256: 'fe20e472…' -> '3ec2370e…'`.
  - It cannot say what the text change was ("4+ years" → "2+ years"). A person sees that only by comparing the saved
    texts ([R3-text-change.diff](../evidence/controlled-failure/R3-text-change.diff "expects: 2+ years of experience")).
  - It also lists `liveness_checked_at` as a change, which the gate does not count as new evidence on its own
    (reading 6).
  - Siddi, D19: "Please also document the checker's limitation of identifying changed hashes without explaining the
    actual textual differences".
- **The relevance judgment didn't change with the requirement.**
  - On the changed text, a live Claude judgment (the agent's judge_v1, `claude-sonnet-5-5`) was still `not_relevant`.
  - Its reasons moved from the years to "Location is Chicago, not in preferred_cities ... Role is an internal-tools/LLM
    agent engineering job for solutions architects" ([R3-claude-judge-stripe-8144196.json](../evidence/controlled-failure/R3-claude-judge-stripe-8144196.json "expects: not_relevant")).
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
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md "expects: before any implementation").

Next: [transfer-reflection.md](transfer-reflection.md "expects: # transfer-reflection").
