# FRICTIONAL: SponsorScout

> **About the Trace lines:** each section ends with a Trace line listing the commits (times in U.S. Eastern) and
> files that show what the section says. Claude Code compiled them from the git log and the run files at my request.

I set out to build SponsorScout: an agent that tells an international student, my fictional persona Jack Spencer, whether to apply to, network with, check by hand, or skip each visa-sponsoring employer, with the public record behind every answer. The hardest part wasn't the code. It was keeping the decisions mine while working fast with Claude Code: writing rules before seeing options, making gate decisions in my own terminal, and labeling the held-out set before seeing any verdict. Most of the friction below happened where those intentions met a two-day deadline.

## 1. Starting point: the film feedback and the plan

- **The film's feedback set the targets.** Report coverage (16 → 50 of 123) as observed coverage, not correctness. Check APPLY precision on held-out examples. Sample the unresolved employers. Show one verdict's dated filing, board URL and legal-entity match.
- **One reference sheet.** Claude Code put the requirements, decisions and remaining work into a reference PDF on 2026-12-19. It made clear that the contract from §3.1 on, the tests, premortem, code, evaluation and packet were all still to do, due 2026-12-20.
- **The JS4 lesson.** The TA deducted for approving Claude's sections as drafted, so I set rules for who writes what. Keeping them under time pressure was a running source of friction.

**Trace:** the reference PDF isn't in the repo. The first commit is e37ef25 (12-16 09:32).

## 2. Decisions D1–D8

- **What I decided.** DOL LCA data (D1). SEC EDGAR with my email only in SEC_USER_AGENT (D2). A held-out set drawn before tuning (D3). A read-only MCP server (D5). Ethan for the stranger run (D6). The demo in my voice (D7).
- **D4, suggested by Claude Code, chosen by me** (the LLM only for alias suggestions and a second opinion that never decides), because an LLM's output must never be evidence for a verdict on its own. It should only propose names or disagree, and the code and my G1 decisions decide.
- **D8, suggested by Claude Code, chosen by me** (the plan), because it put the contract and tests before any code, and it fit what could be done by the deadline.
- **Accepted with one word.** I accepted both D4 and D8 by saying "Start", and the reviewer cited both.

**Trace:** e37ef25; DECISIONS.md D4 and D8.

## 3. Getting the DOL data

- **Downloaded by hand.** DOL blocks scripts (HTTP 403 from Akamai), so I downloaded the FY2026 and FY2025 Q4 files in a browser.
- **The files didn't match the page.** The page calls each file "cumulative for the fiscal year". After measuring, each Q4 file holds only July–September decisions (about 119,000 cases). I corrected the contract.
- **Personal data.** The files carry real people's names and emails, so the extract keeps only 11 columns and is scanned for email and phone patterns.
- **The match count changed with the rules.** My 2026-12-16 measurement found 66 of the 123 matching a July–September 2026 filing, before the H-1B-only filter existed. That figure is only in the reference PDF, not in the repo. Under the final rules, the live-3 cards show 65 with a recent filing and 58 without. Because the window is 3 months back from the newest decision, the FY2025 file ended up deciding nothing.

**Trace:** d20afc6 (12-16 10:47), PROVENANCE and the "cumulative" correction; data/PROVENANCE.md; tests/test_lca.py; TC-50 (masking).

## 4. Contract §1–2: purpose and what each input may say

- **May say and never say.** For each source I wrote what it may and may never be used to say. For example, an LCA filing shows a company filed for one role on a date, not that it "sponsors now".
- **A correction to my own §2.5.** I deleted two sentences after a fact check showed they were wrong. The five wrong boards were caught by Claude Code acting as operator, not by an LLM inside SponsorScout.

**Trace:** 4e1e189, §1–2 (12-16 10:23); 5a5ea0b, the §2.5 deletion (12-17 11:49).

## 5. Contract §3: the verdict rules

- **What I wrote.** The verdict names, exact name matching, the title rule, the experience limit (2 years or fewer) and the no-sponsorship exclusion came from my interview answers.
- **Suggested by Claude Code, chosen by me:**
  - The 3-month window, because each Q4 file holds one quarter of decisions, so "recent" should mean the newest quarter in the data, not a date counted from my own clock.
  - Option B, "because 80 Days history also has a good track of companies that provides sponsorship for students."
  - The no-match rule (iii), "because the count for the number of sponsors go down and hence it won't be able to track the companies with precision."
  - Form D's role (ordering the NETWORK list only), "because it would never change a verdict."
  - The warning line, because it names both signals, a past filing and a live posting, and says in one sentence what neither of them means.
- **§3.1 was assembled by Claude Code from my answers, for me to check.** I answered the two open cases and kept rules 1–7.
- **Rule 6.** I changed it from APPLY-TAILOR to MANUAL-CHECK, because my own meaning of APPLY-TAILOR required a filing or history.
- **Added on 2026-12-19.** Location exclusion, and H-1B-only filings.

**Trace:**

- 65747cc: window, statuses, titles, years.
- 506aded: G1 (iii).
- dc2469f.
- cb108d7: §3.1 assembled by Claude Code for my check.
- d705e59 and b94bfd2: my answers, rules 1–7 kept.
- 048d1da: rule 6.
- f7ded44: a Claude sentence removed.
- Tests: test_rules.py, test_verdicts.py; TC-19 to TC-21, TC-24, TC-26, TC-28 to TC-30.

## 6. Contract §4–5: persona and gates

- **The persona field.** The persona needed a `needs_sponsorship: true` field, so the code never interprets free text.
- **No film decisions carried over.** 31 of the film's 44 G1 decisions were recorded by Claude at my instruction, so all 44 boards had to be decided again.
- **The evidence hash.** The G1 hash covers the board URL plus the response, because the film's empty boards all shared one SHA-256.
- **Who's at the keyboard.** I had to admit that code can check that the terminal is interactive, but not that I'm the one typing.

**Trace:** a48f886, §3.1–10 (12-19 21:09); d024a48, the contract signed (21:22); test_gates.py; TC-39, TC-43.

## 7. Contract §6–8: permissions, LLM jobs, budget and stages

- **Allow-lists.** Each stage has its own allow-list. Form D needed www.sec.gov/Archives/edgar/ as well as efts.sec.gov.
- **Budgets that couldn't work.** My first budgets didn't fit together. It became one second-opinion call per company, alias calls batched about 10 companies per call, 120 LLM calls and 90 minutes.
- **Three stages.** I split the run into stages so G1 waiting time doesn't count against the budget, and so I could label from saved responses before verdicts existed.
- **Replay** was added so a stranger can rebuild verdicts without the network, the LLM or gates.
- **Raw responses vs. the personal-data rule.** Raw responses stay byte for byte, so the personal-data rule was narrowed to SponsorScout's own outputs.

**Trace:** a48f886; sponsorscout/policy.py:14 (/Archives/edgar/); test_policy.py, test_budget.py, test_replay.py; TC-58.

## 8. Contract §9–10: evaluation and out of scope

- **The pass line** stayed at 9 in 10 APPLY verdicts right, with "cannot judge" below 10. Coverage is reported separately.
- **The held-out set:** 30 companies, seed 7375, filtered to companies with a recent H-1B filing. Because of that filter, rules 5 and 6 are tested only on development data.
- **The audit pool** is the companies still without a board after this run.

**Trace:** a48f886; 26fda5e; CONTRACT §9–10.

## 9. Test cases

- **The count.** 63 cases, 14 of them deliberate failures (TC-24, 26, 27, 29, 30, 31, 33, 39, 43, 50, 58, 60, 61, 63).
- **What they cover:** "4-year program", New London vs London, the equal-opportunity "citizenship" line, "Visa sponsorship is available", a hallucinated quote, prompt injection, a non-TTY approval, the childcare board, a recruiter's email, tampered evidence, MCP path traversal.
- **Two known limits recorded as tests:** a non-U.S. place missing from the location list (TC-27, Paris, France) and a legal name with an extra word (TC-61).
- **TC-63 came late.** Its first examples were already caught. The ones that really slipped through were "5-plus years", "Experience: 5yrs" and "a decade of experience".

**Trace:**

- 3ec4323: 62 cases (12-19 21:22), before the code at 21:47.
- 2cbcd07: TC-63 (22:23).
- ca54521: TC-21 and TC-27.
- 4644bde → e2346dd: the totals.
- File: tests/CASES.md.

## 10. The premortem

- **20 failures,** each with a "Covered by" column, so the ones nothing covers fed "What I could not catch".
- **The first version described things that weren't true yet:**
  - worksite on the card;
  - the prompt quoting the rules "word for word";
  - check_links.py existing;
  - cutting Form D saving time.
- **The prediction had to be exact.** "Nothing is written" was wrong, because the stop reason is written to the run log.
- **The order.** The premortem was committed after the code but before any live run. The contract and the cases came before the code.

**Trace:** e92206c; 442053a, the premortem (12-19 22:17); packet/06-premortem.md.

## 11. The build

- **What Claude Code built:** the three stages, the canary, per-stage permission policy, masking, the evidence cards, replay, the approvals command and the read-only MCP server.
- **The tests:** 97 tests from my cases, and a mutation check that catches 29 of 29 removed rules.
- **What I changed after reading:** worksite city and state on the card, check_links.py brought over from JS5, and crash logging added after live-1.

**Trace:** 653fbd9, code and tests (12-19 21:47); 40e6a55 (.gitattributes); 7a4dc59 (crash logging); tests/*.py; scripts/mutation_check.py; scripts/check_links.py (from JS5, see SOURCES).

## 12. Drawing the held-out set

- **The draw:** seed 7375, committed before any tuning.
- **The order on Sunday:** TC-63 written and passing, then the draw, then the live runs.

**Trace:** 9da0422 → 6821174 → 26fda5e, the draw committed (12-19 22:49); eval/heldout_companies.json and .sha256.

## 13. The live runs

- **live-1** ended in stage 1 with no stop reason. I never found the cause.
- **live-2's fix** addressed a different crash. Neither live-1 nor live-2 was committed.
- **live-3** is the run everything rests on: G0 approved at 04:33:26 UTC, then stages 1 to 3.
- **Final budget:** 1,478 of 1,500 requests, 26 of 120 LLM calls, 916 seconds of machine time. The request budget was nearly used up.

**Trace:** 7a4dc59 (12-19 23:28); 73cdf16, stages 1–2 (12-20 00:50); 8321b64, stage 3 (09:19); run_log.jsonl line 1; budget.json.

## 14. G1 in my terminal

- **The numbers:** 84 boards decided (85 records, one board twice), 69 approved and 15 refused, in about 20 minutes with no deferrals.
- **Against my own premortem,** which said sessions of about 20 boards and defer when unsure.
- **Full hashes or prefixes.** 81 records hold the full 64-character SHA-256. 4 used a 12-character prefix, all of them approvals at the start of the sitting (05:30–05:33 UTC):
  - FIGMA INC (held-out, 152 postings);
  - CELLANOME INC (7 postings);
  - KIKOFF INC (36 postings);
  - MULLIGAN FUNDING LLC (5 postings).

  All four are NETWORK under rule 4.
- **Watershed and Coursera were probably wrong refusals.** I refused when the evidence was thin instead of deferring.

**Trace:** 73cdf16; out/state/g1_decisions.jsonl; sponsorscout/gates.py:13 (PREFIX_LEN = 12).

## 15. Labeling 679 postings

- **The work:** two passes in Excel, by title first, then reading each "check" posting against four conditions.
- **The bias risk.** The bulk "no" with title filters was fast, but it mirrors the code's title rule.
- **Claude Code refused to count the "yes" postings** for me before I labeled, because the number would anchor my labels.
- **Committed first.** The labels were committed before stage 3 ran on the held-out set.

**Trace:** 3fd2c51, the worksheet (12-20 00:59); f22950b, the labels (09:06:17); eval/heldout_labels.json and .sha256; scripts/build_labels.py.

## 16. Stage 3: verdicts and the LLM

- **The numbers:** 17 second opinions and 0 disagreements. The safety net never fired on real data.
- **Held-out:** 28 NETWORK and 2 SKIP. 3 of the 28 NETWORK companies rest only on Certified - Withdrawn filings.
- **Development:** 3 APPLY-TAILOR (HUMAN, PINTEREST, SOCURE). HUMAN's points to Tel Aviv and rests on 80 Days history alone.

**Trace:**

- 8321b64.
- Prompts: sponsorscout/llm.py:96 (ALIAS_SYSTEM), llm.py:122 (SECOND_SYSTEM).
- Files: out/runs/live-3/llm/; cards/human-inc.json.
- Tests: TC-05, TC-31 to TC-33; test_llm.py.

## 17. The controlled failure

- **The switch.** No development company qualified, so I used Extend (held-out) after the labels were committed.
- **The prediction matched.** Stage 3 stopped with evidence-mismatch, named the file, and wrote no verdict or card. Approvals went 84 → 83 → 84 valid. The rerun gave SKIP, and replay gave done.
- **Smaller friction.**
  - The `ΓÇª` came from PowerShell's console code page.
  - My first write-up credited me with the scan and two commits Claude Code made.

**Trace:** e52dcf0 (12-20 09:14); 51cadf2 and 372d774 (headings); 3146d2c (my answers); out/checks/cf-1, cf-2 and cf-3; run_log line 1482 (14:12:50Z); experiments/CONTROLLED_FAILURE.md.

## 18. Evaluation

- **Pass line: cannot judge.** 0 held-out APPLY-TAILOR out of 679 postings.
- **Company agreement** of 29 of 30, with always-NETWORK scoring 27 of 30.
- **Figma is the only disagreement:** two postings I labeled right for Jack that the title rule rejects.
- **"Right" defined two ways.** The report's "right" was looser than the contract's, and it was corrected after the review.

**Trace:** 8c5eac1 (evaluate.py); 5a04a3a (CANNOT JUDGE); d635c82 (30 of 32); 0253e1f ("right", baseline); out/eval/live-3/report.md; test_evaluate.py.

## 19. The unresolved audit

- **The sample:** 20 drawn and committed before checking, 14 checked, 6 unknown (websites didn't load).
- **Missed boards:** 5 of 14 (Wilson [0.163, 0.612], about 11 to 42 of 69).
- **Never proposed (3):** ClickUp, EvolutionIQ and Stackline, behind legal names.
- **Refused at G1 (2):** Watershed and Coursera.
- **Other hiring systems:** at least 3 of the 14 use systems outside v1.

**Trace:** 8c5eac1, the draw (02:01) → c384f9b, the results (09:57); a4487a1 (cross-check); eval/audit.csv, eval/audit_companies.sha256.

## 20. The fresh review

- **My prediction came first.** It was committed before the review ran. The reviewer was a fresh `claude -p` session with no tools, given only the documents.
- **5 predicted, 10 found.**
  - Hit: 1.
  - Half-hits: 2.
  - Never raised: the controlled-failure company change, and rule 7.
  - What I didn't foresee: Tel Aviv, recruiter contacts in committed raw files, the missing stranger run and demo, and authorship.
- **Rule 7: the code doesn't follow the contract's order.** I predicted rule 7 could never fire, because by the contract's order a company with a recent filing and no approved board matches rule 4 first. The code checks "no approved board" first and returns rule 7. Rule 4 is reached only when a board was approved. So 41 cards (26 development, 15 held-out) say "rule 7" where the contract's order would say "rule 4". The verdict is NETWORK either way.
- **Why I don't change the code.** Changing the order now would alter 41 committed cards after my labels were committed, and replay would no longer match. It's the same reason I gave for the prefix amendment.
- **No longer in the packet.** The review and my prediction were later removed from the packet and live only in git history.

**Trace:** 741e5f8, the reviewer script, committed before the prediction; 9479fcb, the prediction (10:53); 27d643f, the review saved (10:57); aed41e5, removed. The rule-order difference is between CONTRACT.md:122 and sponsorscout/verdict.py:63–66.

## 21. The audit note and the judgment table

- **All 10 findings judged.** Most were genuine. 09 and 10 being "missing" was a false positive, because the review script withheld them on purpose.
- **Removed later.** The table and §4 were later removed from 09, and survive only in git history.

**Trace:** a78db98 (table); 1cb2aec (row 8); 4aa85be (§4 removed); fixes in 76594e2, 0253e1f, e6625a8, a274033.

## 22. The amendments

- **Three amendments on 2026-12-20:** who makes commits, the 12-character SHA prefix at G1, and G0 ending with done.
- **The prefix amendment was wrong.** It said a code change requiring all 64 characters "would void all 84 live-3 decisions". Claude Code gave me that figure, and when I checked it against the decisions file, it didn't hold: 81 were typed in full and only 4 as a prefix.
- **What a code change would really do.** It would void those 4 approvals, including held-out Figma. They would most likely stay NETWORK, under rule 7 instead of rule 4, but I haven't rerun it to confirm. Figma's 152 postings would drop off an approved board, so the evaluated run would change after my labels were committed, and replay would no longer match.
- **The correction.** I added a second dated amendment that corrects the first without editing it, so the record shows both. I still amend rather than change the code, now for this reason, and the prefix rule stays as stated.

**Trace:** a28e28d; the correcting amendment; CONTRACT.md, Amendments.

## 23. Transfer reflection and the decision

- **Narrow.** I'd use SponsorScout for the NETWORK list and as a first pass over boards, and never act on APPLY-TAILOR without reading the posting.
- **v2:** a U.S.-only location check, a source linking legal names to brands, defer for thin G1 evidence, and a new held-out set large enough to judge the pass line.
- **Hand to an agent:** fingerprinted collection of public records.
- **Keep myself:** writing the rules and labels, and the hand audit.

**Trace:** a678de1, c3c60d9, fdbf40e; packet/10-transfer-reflection.md.

## 24. The sign-off

- **What I ran myself:** replay, the tests, the mutation check, the evaluation rebuild, the controlled failure, the label-order check and the email search.
- **What I took on trust:** who's at the keyboard, the commit times, the LLM path on live data, the TTY refusal on live data, the zip, live-1's cause, providers' terms, and the code line by line.
- **Signed** for the narrowed use only.

**Trace:** fd3b7cb, cc391b2; SIGNOFF.md.

## 25. README, sources, stranger run and demo

- **README:** fresh-clone commands, each with its result.
- **The stranger run and demo** were still to do at the time of review. The README's fresh-clone results were produced by Claude Code on my machine.

**Trace:** 1a3bc83 (README drafted by Claude Code); 76594e2; README.md.

## What I learned

A number I was given turned out wrong when I checked it against the records: "all 84" prefix decisions. So I've learned to check a figure against the file before I sign anything that rests on it. I also learned that a gate only protects as much as the attention I bring to it. The hashes caught an edited file every time, but nothing caught me refusing Watershed and Coursera in a 20-minute sitting.

## Known limits

- APPLY-TAILOR precision is unmeasured. The held-out set gave 0.
- Location uses an exclusion list, so non-U.S. places not on it slip through: Tel Aviv on real data, Paris in TC-27.
- Exact legal-name matching misses brands whose legal names say nothing about them, for both filings and boards.
- Coverage is limited. 54 of 123 development companies have an approved board, with an estimated 11 to 42 missed among the other 69. Only Greenhouse, Lever and Ashby are covered.
- G1 depends on my judgment, made in one fast sitting. The TTY check can't prove who typed, and 4 approvals rest on a 12-character prefix.
- "Labels came first" rests on commit times that Claude Code made in my identity.
- The LLM safety net never fired on live data, and the TTY refusal was tested only with fixtures.
- The request budget was nearly used up at about 150 companies (1,478 of 1,500).
- The code checks rule 7 before rule 4. For a company with a recent filing and no approved board, the code reports rule 7 where the contract's order says rule 4: 41 cards, 26 development and 15 held-out. The verdict is NETWORK either way, and the code stays as it is so the committed run still replays.
- Everything is one morning's snapshot (2026-12-20). Postings may have closed since.
- No result says any employer will sponsor or hire Jack.
- Not yet done or checked at the time of this draft: the stranger run, the demo, the zip search, each provider's terms of service, and live-1's crash cause.
