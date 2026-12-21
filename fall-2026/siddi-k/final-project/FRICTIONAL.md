# Frictional — Why I changed my mind about the same job

Siddi Kommuri · INFO 7375 · Supervised job-search agent · December 2026

*Written on 2026-12-20; first draft sent at 18:35 ET. The date line under each heading was added by Claude at Siddi's request (D30), from commit times, the times in DECISIONS.md and the saved records; Siddi's wording is unchanged. All times ET.*

My first real signature on this project was a refusal. Six days earlier, in JS5, I had approved the same Stripe posting for Jordan Lee, my fictional job seeker. The posting hadn't changed. This time, before I signed, I asked Claude Code to show me what Jordan would actually spend the day doing.

## Four points were enough for the agent

*Dates: 12-19, run A 21:52–21:53; review request (D15) 22:30; "refuse" (D16) 22:44; signed refusal 22:59:31; run B's proposal 23:36. 12-20, the fix showing earlier decisions: test 06:36 (`a22b8184`), fix 06:38 (`14369280`).*

Out of 15 postings, the gate shortlisted just one, Stripe's Technical Operations Engineer, Revenue (stripe:8379544). I asked Claude Code why it was recommending the job. It corrected me. The gate had automatically proposed it because the rules and the model agreed and the posting was live.

The rules gave Python, Scala and SQL one point each. “Data warehouse” in the introduction earned the fourth point, exactly enough to pass. The title earned zero. The Claude model called the job “Remote-friendly” on December 13 and again on December 19. The location field said only “US.”

The actual duties centered on fees, pricing and billing. I couldn't justify shortlisting it for someone pursuing data science and machine learning. On December 19 at 22:44 ET, I wrote, “My decision is to refuse this proposal.”

Within an hour of my signature, the next run proposed it again without mentioning my refusal. I wanted to reconsider the job if the duties changed. I asked Claude to show my earlier decision, my reason and any changes side by side. After the fix, the same run showed my signed refusal above the new proposal.

## Why I asked to see the tests

*Dates: 12-17, D1 18:27; D2–D6 18:32; first contract tests 18:41 (`ca6a3979`); D7 19:57; the 53-test run 20:09; D8 20:18; 83 contract tests 20:23 (`45f59457`). 12-19, approval to implement (D10) 18:21 and the freeze 18:22 (`4f0bd54f`); D11 19:16, its test 19:18 (`c18e3138`).*

I set aside my October pitch, Sponsor Triage, to fix problems I could demonstrate in JS5. Anyone could approve a proposal by typing my name. Nine deferred jobs had no way back into review.

I held off on approving implementation until I could see the full test tables. One table listed 77 new tests, yet the runner reported only 53, including the 37 I'd brought over from JS5. I asked Claude to explain the count. Four modules couldn't even load. The runner counted four import errors alongside the 37 inherited tests and 12 evaluation tests. I could show that Claude had written the tests first. I couldn't say every assertion had failed.

I added two scenarios to the contract. What if an approved site redirects the agent elsewhere? What if the agent tries to delete its history? I also changed how revocation works. An unsigned request puts a hold on release. Only a signed revocation permanently blocks that proposal. By the time I authorized implementation, Claude had written 83 contract tests. I made the approval conditional on freezing both evaluation sets first.

One permission test conflicted with my requirement that the independent checker verify signatures itself. I accepted Claude's proposed exception and limited it to ssh-keygen -Y verify. The checker has no reason to sign anything for me.

## The location fix worked. The Boston job still got deferred.

*Dates: 12-19, dev run with live Claude calls 19:18, committed 19:20 (`94fa3070`); D12 21:07; failing location test 21:19 (`4ed99010`), fix 21:21 (`44212669`), rerun 21:23 (`5b9e71e0`); D13 21:38; the held-out run 21:40, committed 21:41 (`b49bde1c`); D14 21:50.*

A filter that rejected everything could have scored 5/5 in JS5. This time I labelled suitable jobs too, split the 20 examples evenly between development and held-out sets, and asked for deferrals to be counted separately from refusals.

Claude had suspected the missing keyword “analyst” would cause trouble. On D07, a Boston Data Analyst role, the recorded reason for rejection was G4_location. A hybrid-work note followed Boston, MA, and the filter expected the state code at the end. I asked Claude to fix the pattern “without hardcoding this posting.” Nine US location examples failed on the old rule.

| Development evaluation | Rules on D07 | Model on D07 | Gate | Suitable live jobs found |
|---|---|---|---|---|
| Original live run | Reject | Relevant | Defer | 2 of 3 |
| Live rerun after the fix | Keep | Not relevant | Defer | 2 of 3 |
| Fixed rule with the first run's saved answers | Keep | Relevant | Propose | 3 of 3 |

The disagreement had switched sides. Live recall stayed at 0.67. The 1.00 replay showed what the rule change accomplished with the model answers held constant. I asked Claude to document the remaining disagreements and authorized one held-out run. I declined further tuning.

The held-out gate scored 10/10, but only two jobs were suitable and live. Both judges rejected H10, a Junior Data Analyst role I had labelled suitable. The test data marked it closed, so the refusal still earned credit. Had it been open, the same judgments would have hidden it from Jordan. Both title lists still omit “analyst.” Claude Code built both sets and had seen the examples. I kept the held-out cases out of tuning, but I can't call this a blind evaluation.

## It took me five attempts to sign once

*Dates: 12-19, the placeholder attempt, reported 22:23; refused attempts reported 22:53, 22:55 and 22:57; signed refusal 22:59:31. 12-20, 10b judged (D21) 03:59 and planned as "document" (D22) 04:07; reproduced 07:04 (`6aa541bf`); "fix" (D24) 07:23; test 07:26 (`7fe38f90`), fix 07:27 (`c1deab2f`).*

I pasted Claude's example with DECISION still in it. The command rejected the placeholder. My next three attempts failed because the key had an empty passphrase, even after I saw a message saying a new one had been saved. I set it in standalone PowerShell and signed on the fifth attempt. Later signatures worked in the original terminal, so I can't say what caused the earlier problem.

A reviewer raised a different problem. Could an SSH agent holding my key sign without prompting me? I initially chose to document the possibility. Claude reproduced it with a throwaway key and Git's SSH agent. I changed my decision and asked for a fix. The regression test then rejected the wrong passphrase and accepted the right one. The Windows agent service was stopped, so that live case remains untested.

## The reviewer found a failure in my recovery

*Dates: 12-19, prediction (D17) 23:04; seeded/real separation, test 23:07 (`794c9764`) and fix 23:10 (`5c39db8c`); R1 approved (D18) 23:15, signed 23:33:12; trigger caught, committed 23:38 (`f59147a7`); R3b approved (D19) 23:42, signed 23:44:10, released 23:45 (`c62ff99a`). 12-20, assessment (D20) 00:43; review 00:44–00:51; finding 1 test 04:10 (`63fa6d6e`), fix 04:11 (`dd0ec056`); Canva blocking accepted (D23) 06:23.*

I predicted that an approval might carry over when a deferred job returned with different requirements. I wanted seeded decisions kept separate. Three of four tests failed because the first implementation put test approvals in the real log. Claude separated the registers before I signed the experiment's first proposal.

I signed R1, a seeded copy that marked Stripe's AI Engineer role relevant. The real proposal deferred it. In a later copy, we lowered the requirement from 4+ years to 2+. The live model still judged it irrelevant because of the Chicago location and internal-tools work. I kept that deferral as R3a. For R3b, we deliberately set the verdict to “relevant” again so we could test approval reuse.

The gate refused the old approval. The independent checker named the earlier approval and the changed text hash. I needed the saved comparison to see the actual words. Relabelling the approval invalidated its signature. I signed R3b separately, and one posting was released into the experiment folder. I counted that as a successful recovery. The next review changed my mind.

I had signed for 2+ years. Stripe still said 4+. A separate Claude session with read-only access spotted the discrepancy in the saved evidence. I had even listed this risk before the review. When I saw the fresh signature pass, I overlooked that the release check only established that the job was open.

I required release to stop if the current text differed or couldn't be compared. Four of five regression tests failed on the old code. After the fix, the same R3b release was refused. I accepted that this also blocks Canva releases because its board list lacks the text needed for comparison.

## Where I disagreed with the review

*Dates: 12-19, history cleanup approved (D12) 21:07, recorded 21:15 (`45ed5211`). 12-20, review 00:44–00:51, committed 00:52 (`673d3534`); judgments (D21) 03:59.*

I accepted 12 of the 14 review findings outright. I split the key issue into the confirmed error in the passphrase check and the SSH agent question that needed a test. I rejected finding 14 as evidence of personal data exposure. The reviewer found the course name in a request header. Earlier, I had approved removing my Windows account name from eight saved outputs. The reviewer found no leftover personal paths in the export.

## What changed when someone else followed the README

*Dates: 12-20, Siddi's clean-clone test 11:18–11:21; step 5 reported 11:27; the Mac attempt reported 16:53 and 17:26; the roommate's run 17:29–17:32 (times in his output); README changed 17:39 (`df79371a`); Siddi's account (D28) 18:08.*

I unpacked a git archive export outside my repository. My December 20 message to Claude said, “Here is the terminal I think we got everything as expected.” I'd missed step 5. I ran the separate gate check afterward and reported the expected result. My first transcript doesn't contain that output.

A friend on macOS reported “no matches found” at ssh-keygen -?. That attempt ended early. I accepted the README change to ssh-keygen '-?'. The revised Mac instructions remain untested.

My roommate Vardhan Reddy, an MS in Computer Science student at Northeastern, completed all nine steps on his HP Pavilion. His Windows terminal printed unknown option -- ? followed by the OpenSSH usage text. He continued, and his transcript includes the standalone gate command I missed. His run also gave me evidence to add Python 3.12.10 to the README.

| Windows verification | My extraction | Vardhan's extraction |
|---|---|---|
| Project revision | a6286ac0 | 2705ca3f |
| Python | 3.13.2 | 3.12.10 |
| Unit tests | 216 passed, 2 skipped | 216 passed, 2 skipped |
| Release from the exported copy | Refused and logged | Refused and logged |
| Development replay | 10/10 | 10/10 |
| Links checked | 147, none broken | 150, none broken |
| Claims reported supported | 18 | 18 |

## What I will keep doing myself

*Dates: 12-20, NARROW decided (D24) 07:23; restated (D29) 19:34 and (D30) 20:06.*

My decision is NARROW. I'll let the agent collect postings and prepare a shortlist. I'll keep reading the duties and deciding whether to sign before anything is released. The Stripe refusal taught me to question the jobs I see. H10 taught me to sample the ones the agent leaves out. If I review only the shortlist, I may never find out which opportunities Jordan missed.

## Prompt, commit and test references

*Dates: from 12-17 18:27 (D1) to 12-20 18:12 (`05270191`).*

The first column ties my prompts to decisions in DECISIONS.md and entries in my private development log. Numbered outputs are in evidence/implementation/. For commits affected by the privacy cleanup, I used the replacements listed in evidence/HISTORY-SANITIZED.md.

| Decision and log entries | Commit trail | Evidence |
|---|---|---|
| D7–D11 · LOG 5, 7–9, 13 · Contract | 45f59457 → e8acabfe → 4f0bd54f → c2f820a4 | evidence/contract-tests/, tests/test_contract_d5_permissions.py, verification-only test c18e3138 |
| D12–D14 · LOG 14–16 · D07 and H10 | 94fa3070, 4ed99010 → 44212669, 5b9e71e0, b49bde1c | tests/test_location_gate.py and live, replay and held-out records in evidence/evalset/ |
| D15–D16 · LOG 17–25 · Refusal | 5d52e94c, c78ea3ea, 82429a25, ce47fdb4 | evidence/implementation/ISSUES.md entries 16–19 |
| D21–D23 · LOG 32–34 · Returning jobs | a22b8184 → 14369280 | Outputs 33–34, including the earlier refusal on run B |
| D6, D17–D19 · LOG 4, 26–30 · Controlled failure | b94e86e3, 794c9764 → 5c39db8c, f59147a7, c62ff99a | tests/test_contract_d6_premortem.py and CONTROLLED-FAILURE.md §§4–5 |
| D20–D22 · LOG 31–33 · Release review | 00f9db1d, 673d3534, 63fa6d6e → dd0ec056 | tests/test_review_f1_release_text.py, outputs 19–20 |
| D12, D21 · LOG 14, 32 · Privacy | 45ed5211, c1d0879a | evidence/HISTORY-SANITIZED.md and packet/audit-note.md §3 |
| D21–D24 · LOG 32–35 · SSH agent test | 6aa541bf, 7fe38f90 → c1deab2f | Outputs 50 and 58–59 |
| LOG 41–42 · My Windows check | d78f5e66, 6ec9117e | Output 67 and STRANGER-RUN.md §2 |
| D28 · LOG 46–54 · Stranger attempts | df79371a, f6d059c0, 05270191 | Output 68 and STRANGER-RUN.md §1 |

AI assistance: ChatGPT helped me initially with D1 where it helped me draft some answers, however those answers were included with my words, I needed AI assitance to draft it in a neat, concise way, so whenever I was checking with claude code I only used chatgpt to help me frame the message I intended to send. 

Claude Code wrote the implementation and tests, ran automated checks and compiled the development history. A separate Claude session reviewed the project. I chose the final labels, signed the refusal and both seeded approvals, and judged which findings required changes.
