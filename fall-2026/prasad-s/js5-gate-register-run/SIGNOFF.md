# SIGNOFF.md: JS5 sign-off and driver's seat

**Author:** Prasad Shinde
**Signed off:** 2026-12-10, against this folder at 3a41e3ae, the last commit before this file.

## 1. What I checked

- The gate's answers, shown live in the supervised run of 2026-12-07, each step's expected result committed before it ran (tests/expected/supervised_run_2026-12-07.md, §9): P3's twelve constructed postings deferred whole over the cap of ten and split 10 + 2; part 1 approved with its pay quote read, part 2 refused on a persona fact no later reading could supply; a one-letter tamper refused on the fingerprint row, the receipt naming the field and both values (demonstration 1); P1, JS3's shortlist, refused on expiry, labels and state; a run started with --approve approvals.tsv refused before any fetch or write; the MCP server asked to approve answered that score_posting is its only tool; header text forged inside posting text stayed inside its JSON-quoted fields and did not move the clock; a well-formed hand-typed approval line, with a hand-made copy, counted; and in demonstration 2, a posting changed under the same id produced no new proposal, and the old yes was refused on the state row.
- The controlled failure and its recovery. With part 1's approved copy deleted in a throwaway copy, the check refused on the fingerprint row, naming the missing copy; the copy was restored from git and verified by shasum, its hash equal to its name, and the check passed again, approvals.tsv differing by exactly the one refused line (tests/expected/supervised_run_2026-12-07.md §8, §9).
- The evaluation run of 2026-12-06: 8 of 13 skipped, 2 of 2 must-keep controls kept, every prediction matched on the first word, 13 of 13 — with the audit's F2 caveat that five of the thirteen entries are constructed and a rule fixed in advance set the false-friend count, so the per-kind rates say more than the total (eval/results/eval_2026-12-06T212430Z.md; tests/expected/eval_set.md §6). The set was checked against the sealed list before the run; the intersection was 0.
- Run 3, live on 2026-12-06: finished — with failures naming only the board that fails on purpose; 91 new, 92 gone, state version 4 written, and proposals/proposal-v4.md written empty because the filter kept 0 of 91. No approval was run on it (tests/expected/run3_2026-12-06.md §6).
- The review's F7, both ways. A constructed proposal clocked to 2030 was approvable on 2026-12-08; after build 5 closed the expiry window's start, the re-check on 2026-12-09 refused the same bytes — identical SHA-256 — as not yet in their window (review/audit_checks_2026-12-08.txt; review/audit_checks_2026-12-09.txt).
- The claims graph and the links. tools/check_claims.py checks every CLAIMS.md row against its record and every link in packet/, README.md and CLAIMS.md for existence; ten of the 106 links were sampled and read for meaning, the reading credited in review/links_sample_2026-12-09.txt. REGISTER.md's two real-domain addresses were read on 2026-12-09 and their kinds recorded (REGISTER.md v1.3).
- The full test suite passes after every build, run by me each time: 654 after the gate's builds, 672 after the harness, 691 after the claims checker, 693 after build 5 (review/tests_2026-12-09.txt).
- The tests by name: gate_cases C1, C4, C11, C13, C15, C16, D8, D11, E1, F1, F5 and F6 among its 57 cases; harness_cases H1–H18; claims_cases K1–K19 — one test per case, each suite run by me after its build.

## 2. How I checked it

- By prediction first. The evaluation set's verdicts and the supervised run's expected results were committed before either ran, so a wrong expectation would have shown as a mismatch, not been edited to fit. Run 3 is the exception, and its record is labeled reconstructed (§4 below).
- By throwaway copies. The tamper, the --approve attempt, the hand-typed line, demonstration 2 and the controlled failure ran in copies of this folder, so the real approvals.tsv holds only the six lines of 2026-12-07 and a hand-typed line never entered it.
- By checks outside the thing checked. The controlled failure was caught by the approval command's own check, independent of the cause; the recovery was verified by shasum, outside the gate entirely. The claims checker reads the records, not the claims' own counting. The audit's checks A, B and C were run as commands, and their output saved, before F5, F7 and F13 were ruled.
- By reading the pointers. Each document's changelog says what Claude drafted; I checked the audit note's §4 and §5 row by row against the files they cite before committing them.

## Cleared by

- Approvals: P3 part 1 and P4, approved by me through the approval command (approvals.tsv lines 2 and 5).
- Deferral: P3 whole, deferred by the gate over the cap of ten (line 1), then split by the proposal tool.
- Refusals: part 2 refused by me, on a persona fact (lines 3 and 4); P1 refused by the gate, on expiry, labels and state (line 6).
- Never exercised in JS5: no write approval (--approve) was given outside attempt 3's refused run, and no escalation reached a person.

## 3. What I did not check

- A real run's shortlist through the gate. Run 3's proposal was empty and P1 was refused as expired, so no live shortlist was ever approved, deferred or refused on its merits; every approval on record is of a constructed or seeded proposal.
- The attention cap against an honest review. The one timed review covered ten near-identical constructed postings in 55 seconds; whether ten unlike postings can be read carefully in one sitting is untested (CLAIMS.md C17, unsupported).
- List-only on a live posting. It was exercised once, on demonstration 2's seeded Ashby posting, never on a posting a live run shortlisted.
- An escalation reaching a person, or a contest. No proposal ever carried another person's email address, so REGISTER.md §5's stop-and-ask and §4's contest route rest on the design and the answer key, not on a case.
- The meaning of the other 96 links. Ten were sampled and read; the rest are checked for existence only.
- That the repository on GitHub matches this folder. Nothing has been pushed since 2026-12-04; the merge, the push and confirming every checkpoint hash on GitHub are Friday's work, after this sign-off (the audit's F13).

## 4. What I am not claiming

- I am not claiming the gate approved a real run's shortlist in JS5. It never did.
- I am not claiming every run was predicted first. Run 3 ran before its prediction existed; its expectations were reconstructed afterwards and are labeled so, and the orphan claim was removed in CLAIMS.md C18.
- I am not claiming the evaluation measured the filter. It confirmed limits already known — E11's "prefers" miss, E04's wrong keep — on a set partly constructed for the purpose.
- I am not claiming the approval record is tamper-proof. A hand-typed line with a hand-made copy passes; integrity rests on convention, and APPROVAL.md §7 says so.
- I am not claiming the review was independent. The reviewer drafted much of the work it reviewed; the audit note's §6 accounts for what that costs.
- I am not claiming the cap of ten postings is the right size, or that quotes shown for reading are clean — they keep their HTML entities, observed and not fixed.

## 5. The driver's seat

| Decision or piece of work | Who decided | Who drafted or built it | Who checked it, and how |
|---|---|---|---|
| APPROVAL.md v1–v2.6 and its review (G1–G18) | Me — including the 48-hour expiry and the cap of ten, accepted as proposed | v1 drafted by Claude (Claude.ai) in my main chat from the layout, prompts, facts and framings the review chat supplied; later versions drafted in both chats at my request | Me: I verified the review's findings against the files before ruling on them; the §9 record shows the corrections where a draft claimed more than the file held |
| REGISTER.md v1–v1.3 | Me — the labels, retention, owners, people and the deferral case | Drafted by Claude (Claude.ai) in my main chat from the review chat's layout and prompts | Me: I read the two real-domain addresses myself (v1.3) and set the staging scan rule |
| The gate (builds 1 and 2) and gate_cases.md | Me — the ten rulings of 2026-12-05 and the nine cell corrections recorded in gate_cases.md's v1.1 changelog | Built by Claude Code; the answer key's Expected cells filled by Claude (Claude.ai) in my main chat and corrected by me | Me: I ran the suite after each build; the supervised run then showed the answers live |
| The evaluation set and harness (build 3) | Me — the constructed variants, the false-friend rule kept, E03 named least sure | Built by Claude Code; the verdicts presented to me as a worksheet by Claude (Claude.ai) in my main chat, kept as presented | The run's own report against the predictions committed before it |
| Run 3 | Me | Run by me on my laptop | Its results against the run report; its expectations reconstructed afterwards and labeled, the one prediction not written first |
| The supervised run (2026-12-07) | Me — the order, and part 2 refused rather than deferred | The predictions file drafted by Claude (Claude.ai) in the review chat, with §1.4, §1.6 and §5 drafted in my main chat at my request, mine by ratification at the commit | Me: I ran every step, typed every approval and refusal, and logged §9 against the predictions |
| The claims checker (build 4) and CLAIMS.md | Me | Built by Claude Code; the rows drafted by Claude (Claude.ai) in the review chat and my main chat at my request | The checker itself, run by me; ten links sampled and read for meaning, the reading credited in the sample file |
| The audit note (§1–§7) | Me — the rulings on F1–F14 | §1's predictions and §3's rulings drafted by Claude (Claude.ai) in my main chat at my request; §4 and §5 assembled in the review chat; §6 and §7 drafted in my main chat | Me: I read every row of §4 and §5 against its pointer before committing; §6 states what the review could not reach |
| Build 5, the expiry window | Me | Built by Claude Code | Me: the re-check refused the same bytes check B had shown approvable |
| README.md, SOURCES.md, the transfer reflection and this sign-off | Me — including the decision to narrow | Drafted by Claude (Claude.ai) from the record at my request | Me: I checked what each cites exists and says what it is cited for |

**Signed:** Prasad Shinde, 2026-12-10.