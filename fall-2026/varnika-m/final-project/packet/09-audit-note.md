# 09 — Audit note

*Section 1 was written by Claude Code and committed **before** the review ran (`3345fb40`); git shows the order.
Sections 2–6 were written after it, by Claude Code, except the lines marked as Varnika's. Varnika wrote no
predictions for this review. If she adds any later, they come after the critique and must say so.*

## 1. Predictions before the critique (Claude Code's, about 15:35)

The review is one read-only Claude call on a frozen copy of the commit that adds this section ([../review/](../review/)).
Before it runs, Claude Code predicts what it will find. Two of the predictions are **seams**: two files that each look
fine alone but disagree with each other.

- **P1 (seam): POLICY.md against the gate's own writes.** [../POLICY.md](../POLICY.md), copied from JS2, says that "every
  network request and file read or write goes through `agent/tools.py`". But `final/gate.py`, `final/propose.py` and
  `js5/` write decision files, apply-later lists and the gate log with ordinary Python. No code policy covers those
  writes. [03-action-surface-map.md](03-action-surface-map.md) admits this. The README's row "Tools + permission policy
  in code ... writes only new files in `jobs/`" does not say that it covers only the loop. Expected: **genuine**, a
  claim to narrow.
- **P2 (seam): CONTRACT.md against 05-gates.md on the live fetch.** [../CONTRACT.md](../CONTRACT.md) lists "one live
  fetch per step that needs fresh data (APPROVAL.md v1.2)" under "Unchanged from JS5". [05-gates.md](05-gates.md) G3
  says today's fetch ran without the per-fetch yes that v1.2 asks for. Expected: **genuine**. It is disclosed in 05 and
  SOURCES, but CONTRACT reads as if the rule held.
- **P3: the S1 redraw (eval/PLAN.md, Amendment 2).** The one S1 item was drawn after the other 16 labels existed. The
  reviewer may call this peeking. Expected: a **false positive** on the order, because the redraw used the fixed seed and
  the rule written before any label, so the labels that existed could not change which posting was drawn. Expected: **genuine** on the
  size: one S1 item, so the held-out H2 result rests on a single posting.

Not predicted on purpose: anything in the gate's A1a/A1b code. The tests cover it, but Claude Code also wrote those
tests, so it has no independent view of them.

## 2. The review

One read-only Claude review (`claude -p --safe-mode`, Read/Grep/Glob only) of a frozen copy of `3345fb40`, given the
folder's git log, 15:35:13–15:44:16 Eastern, 72 turns, USD 3.25 as the CLI reported it. It ran without Varnika's
memory or settings, so it knew only the snapshot and the prompt. It reported **10 findings**, saved unedited and
committed (`46dc78b4`) before anyone judged them: [../review/review-claude-2026-12-20.md](../review/review-claude-2026-12-20.md).
How it ran: [../review/HOW.md](../review/HOW.md).

## 3. Findings and judgments

All ten were judged **genuine** by Claude Code; none was a false positive. One part of finding 5 is not supported (the
redraw could not choose its item). **Varnika's judgment** (about 16:35 Eastern, in her words): "I read each finding and
Claude Code's supporting checks. I agree that all 10 findings are genuine, while noting that one part of finding 5 is
not supported." The evidence checks were Claude Code's; she recounted nothing herself. Table:
[../review/JUDGMENTS.md](../review/JUDGMENTS.md).

| Response | Findings |
|---|---|
| **revised code, tests first** (`2cd2610d` → `ba59064d`) | 3 (the trail binds each list's fields and bytes), 4 (flag v4.1, "Top Secret" alone), 5 (the report says when H2 cannot fail), 6 (SEEDED marker in every kept sandbox) |
| **corrected a claim** | 1 (the held-out set: eval/PLAN.md Amendment 3, claim C16), 2 (the terminal check is a speed bump against the agent too), 5 (H2 "pass"), 7 ("every step matched"), 8 ("supervised"), 10 (three small mismatches) |
| **acknowledged and recorded** | 9 (her macOS user name in one record: listed in [02-data-boundary.md](02-data-boundary.md); removal is her choice) |

**Prediction against finding:**
- **P1** (POLICY.md against the gate's writes): the reviewer confirmed it holds. Not in its numbered list; corrected
  anyway (the README's policy row now says "the loop's tools only").
- **P2** (CONTRACT.md against 05 G3 on the fetch): confirmed, and finding 8 is a second instance. Corrected in CONTRACT.
- **P3** (the S1 redraw): right that it was not peeking; wrong on the size. It is worse than predicted: H2 cannot fail
  at all (finding 5).
- **Not predicted:** findings 1, 2, 3, 4, 6, 7. Two of them (1 and 2) are about the two claims this project relied on
  most: a held-out set, and a gate the agent cannot pass. Claude Code had said, before the review, that it had no
  independent view of the gate's tests; finding 2 is outside the tests altogether.

## 4. Failed cases and corrections, from the whole run

Kept in [../FINDINGS.md](../FINDINGS.md) with what changed; none is erased.

- **F1–F2:** the JS5 "Active TS" miss was a mislabel; v4's new patterns changed 2 of 1,057 development postings.
- **F3, F5:** a key bug emptied S1, and the first explanation of it was wrong; a commit message says 16 for 10.
- **F4:** the one real error on the supplementary set: DevOps Engineer over-flagged (cautious direction; not fixed).
- **F6:** the trail audit cannot bind JS5's genuine decision either.
- **F7:** times written by hand were wrong more than once (and twice more during the judgments, corrected from the
  commits).
- **F8:** records named an absolute path on her machine.
- **F9:** on Python 3.12 every fetch would have raised an error; found by the clean-clone run, fixed test first.
- **F10:** the ten review findings above.
- **The controlled failure** ([../controlled-failure/README.md](../controlled-failure/README.md)): predicted, triggered,
  caught by the trail audit (T3), refused by the final gate (A1a, A1b). The review then showed the recovery is weaker
  than it claimed (finding 2).
- **Deliberate cases:** 3 of the 10 get through on purpose (D8 Toronto "CA", D9 an injection reaching review, D10 years
  in words) ([../eval/RESULTS.md](../eval/RESULTS.md)).

**After the fixes, the reviewed candidate is no longer the current one.** The review covered `3345fb40`. Everything
from `2cd2610d` on was checked only by the tests (166, on Python 3.9.6 and 3.12.14), the claims check (16 of 16) and
the link check.

## 5. Gap Account

For each gap: would a better prompt, a second run, a differently built reviewer, or more evidence close it?

### Contingent misses (a better review could close them)

*Drafted by Claude Code.*

| Gap | Why this review missed it | What would close it |
|---|---|---|
| Nothing was run: the regex, the tests and the scripts were read, not executed | the reviewer had Read/Grep/Glob only | a reviewer allowed to run `python3 -m unittest` and the scripts in a sandbox copy |
| The raw board bodies (`.gz`) were not read, so the re-check and the trail's raw hashes were not checked | the Read tool cannot decompress | a reviewer that can run `python3 -m final.trail --root …` or `check_run.py` |
| The fixes after `3345fb40` were not reviewed | the review ran once | a second review of the current commit |
| JS1–JS5 and the film notes were outside the snapshot, so "her earlier decisions" could not be checked | only `final-project/` was frozen | a snapshot of `fall-2026/varnika-m/` |

### Structural gaps (owing to what kind of reviewer it is)

*Drafted by Claude Code; Varnika's own words go below.*

- **Who acted.** The records the gate writes look the same whether Varnika typed at her terminal or code injected a
  terminal (finding 2). No reviewer of files, however careful, can tell them apart.
- **Same kind of judge.** The reviewer is a Claude model reviewing work that a Claude model built and a Claude model
  labeled. Errors they share (for example, how a "What We Value" section reads) look like agreement.
- **Fit for a person.** Whether any posting suits a real candidate. The persona is fictional, and the reviewer cannot
  ask him.
- **Permission.** Whether the boards allow storing whole responses in a public repository is a legal and policy
  judgment that the files do not settle ([02-data-boundary.md](02-data-boundary.md)).

**Would a second review close these?** No. A second read-only review of the same files sees the same records. What
would help: someone watching Varnika decide at her terminal; a person labeling a held-out set of postings first seen
after v4; a reply from the boards about their terms.

*Varnika, in her own words.* *Written by Varnika in chat on 2026-12-20, about 16:50 Eastern; entered by Claude Code word for word.*

> A reviewer reading my files cannot know who really made a decision at the gate, because the records can look the
> same even if code acted through the terminal. They also cannot know whether a job truly suits a real person, because
> the candidate in this project is fictional and the labels came from a model. Only a real person can make those
> decisions and confirm whether the system's suggestions are useful.

## 6. Sign-off

*Drafted by Claude Code from the record. The "Checked by Varnika" line, the decision to withhold and the reason are
Varnika's, written in chat on 2026-12-20 at about 16:50 Eastern and entered word for word. **Withheld.***

```text
Sign-off — Final project (job-search agent), 2026-12-20

Checked by Claude Code (not by Varnika), and how:
  - The tests: 166 pass on Python 3.9.6 and 3.12.14, from a fresh clone of 58974e6f (STRANGER-RUN.md, run 7).
  - Every main number in the packet: python3 -m final.claims recomputes 16 claims from the saved records; 16 of 16.
  - Today's fetch: check_run.py recounts it from the raw bodies; SUPPORTED, 8 of 8 checks.
  - The gate refuses a forged decision file (A1a), an edited one (A1a), a shell without a terminal (A1b), another
    name, a replay, an expired proposal: tests in tests/test_final.py, and the controlled failure (SEEDED).
  - The trail audit fails a forged list (T3), a list whose posting changed on the board (T5), and a list edited after
    a genuine apply (T4, T6): tests in tests/test_final.py and tests/test_review_fixes.py.
  - The evaluation: pass lines written before tuning (eval/PLAN.md); results in eval/RESULTS.md, with the judge's labels
    shown as model output.
  - One read-only Claude review; 10 findings, each checked against the cited lines (review/JUDGMENTS.md).

Checked by Varnika, and how:
  - The review's 10 findings: I read each finding with Claude Code's supporting check. I agreed that all 10 were
    genuine, while noting that one part of finding 5 was not supported.

Cleared by:
  - Today's scope (local commits, close JS5's gaps, a live run today, no stranger): Varnika, in Claude Code's dialog.
  - Everything else today: "please do everything on your own" (Varnika, about 14:54). No per-step approvals.
  - The live fetch of 15:04: nobody. It ran without the per-fetch yes APPROVAL.md v1.2 asks for.
  - The shortlist gate (proposal b34b48a4…): nobody yet. Pending; expires 2026-12-21 15:04 Eastern.
  - The review findings: Varnika, about 16:35, after reading each finding and Claude Code's checks: all 10 genuine,
    one part of finding 5 not supported (review/JUDGMENTS.md).

Not checked:
  1. Whether any shortlisted posting suits a real candidate: the persona is fictional; the labels are a model's.
  2. The held-out set as truly unseen data: 9 of its 11 postings were fetched before v4 was written.
  3. H1 on the held-out set (no item of those kinds was drawn), and H2 (it cannot fail with 1 FIT).
  4. Who types at the gate: the terminal check does not stop code running as the same user.
  5. The fixes made after the review (2cd2610d on): not reviewed again.
  6. A live fetch on Python 3.12, and any machine other than Varnika's Mac.
  7. The boards' permission to store and publish whole responses: unknown.
  8. Today's code, contract and documents by Varnika: she has not reviewed them.

Not claiming:
  - That the agent finds good jobs, or works for a real candidate, another board or another day.
  - That the gate proves who decided.
  - That 0 errors in 11 held-out items means a low error rate.
  - That a model's labels or a model's review equal a person's.

Signed or withheld: WITHHELD — Varnika M — 2026-12-20
```

**Why, in Varnika's own words:**

> I am withholding my sign-off because I have not independently reviewed the updated code and documents. The tests and
> claims check passed, but the fixes after the review were not independently reviewed. I also cannot confirm who
> really made a gate decision or whether the shortlisted jobs would suit a real candidate. I do not want to claim that
> everything is verified when these limitations remain.
