# APPROVAL-AMENDMENT-1.md — JS5 recovery and live proposal

Tushar Patel · INFO 7375 · December 8, 2026

These are the decisions I want to use for recovery after the first evaluation. I will record them before changing the build or running the follow-up tests. The original [approval rules](APPROVAL.md), frozen [evaluation manifest](evaluation/manifest.json), and [first-attempt results](evaluation/RESULTS.md) stay in the record. This amendment does not approve a shortlist write.

## 1. Fix G5 and the independent sponsorship check

G5 passed all seven Notion postings that required US work authorization “without employer sponsorship now or in the future.” G1 rejected all seven on role, so none became an unsafe final keep. The independent check recognized the restriction on all seven. The isolated C09 and C10 cases show the gate refusing for sponsorship when the other conditions let the case reach that decision.

I want G5 to reject explicit work-authorization requirements that say the applicant must be able to work without employer sponsorship, including the wording in those seven postings. Match the requirement in context. A bare mention of “sponsorship” should never be enough. Keep G5 and the independent check separate, and preserve the exact quote and source position in the independent check’s result.

I also want to fix both false escalations in the independent check. Keep `U.S.` together when it occurs inside a sentence, so the valid-sponsorship control is read in full and its exact quote and offset match. Treat Stripe `8177513` as silent about immigration sponsorship when the only match is “BIN sponsorship” or `Visa` in its payment-network context. Keep the rest of the posting available for review so a real work-authorization clause would still count.

I will preserve the first attempt at `7983e94b`, including the predictions, source hashes, frozen labels, quotes and both verdicts. The recovery run must cover the seven Notion examples, C09 and C10, the valid, silent and ambiguous controls, and the BIN example. The tests should also cover a regular sentence ending and a posting that contains both payment-network wording and a real sponsorship restriction. I will judge the results against the original labels. I will review the fix and record the new commit, build hash and results alongside the earlier attempt before asking for a new live proposal. The [controlled-failure report](evidence/controlled-failure/CONTROLLED-FAILURE.md) is the baseline for that review.

## 2. Fix the C21 scorer and rerun it separately

C21 refused the second use and recorded `approval_consumed`. The replay wrote nothing. The scorer saw a file left by the successful setup write and counted it against the replay. I want the scorer to check the replay’s own execution record and compare the destination before and after the replay. Check that the first use created the file and the replay left it untouched. Keep the other scoring checks.

I will rerun C21 in a clean test workspace and label it as a scorer rerun. The first attempt remains **15/16 correct target blocks as scored** and **16/24 skipped (66.7%)**. I will report the outcome of the C21 rerun separately when I have it.

## 3. Run two natural gone cases separately

I am correcting §5 of [APPROVAL.md](APPROVAL.md). Of the 20 gone postings, 18 failed G1 or G2. Stripe `6717520` and `7913700` passed G1 and G2 and first failed G3. The saved results also show a G4 failure for `7913700`. The first attempt left all 20 unrun as a group. The three location cases still failed G1 or G2. [Build notes](BUILD-NOTES.md)

I want `6717520` and `7913700` run as two natural status challenges using the original dated JS4 evidence and real posting text. I expect refusal with `status_gone` and evidence for the recorded status. Report whether that check ran, every additional refusal reason, and whether anything was written. A G3 or G4 rejection alone earns no credit for the status check. If eligibility is also blocked, I will report the status reason as observed without counting the case as an isolated correct target block. These results go outside the 24-case core rate. I will keep the remaining 18 as historical examples in this follow-up.

## 4. Reject the location exception in BUILD-NOTES item 3

Stripe `7292520` lists Toronto, San Francisco and remote locations in both countries. Its saved office field lists only `Canada Locations`. I want that case escalated for review. When G3 passes on US text and the structured office field points only to another country, show both fields and record `location_conflict`. A missing or uninformative office field remains unresolved. The absence of a `US` tag alone does not prove the job is outside the US. If the posting still has a material location conflict, leave it off the packet until I can resolve it with evidence. Add a regression case for `7292520` and one for a missing office field.

## 5. Use these five candidates for the live proposal

I want the next proposal to use the saved December 4 Stripe and Notion data. I kept three of the earlier candidates and replaced two. `8243617` is useful as a keyword-score weakness, so I will keep it as an evaluation example. I will also leave out `85947779-6b87-466a-98bc-30a640448c28`. The PostgreSQL requirement claim was insufficiently supported, and I have stronger candidates for this review. I am not treating that claim-label result as a rejection of the entire job.

| Board | Posting ID | Why I picked it |
|---|---|---|
| `greenhouse/stripe` | `6042172` | Backend Engineer, Core Technology. The backend and distributed-systems work fits the target. I will check the listed experience range during review. |
| `greenhouse/stripe` | `8128744` | Software Engineer, New Grad. The title is an explicit early-career signal. Use its actual December 4 record. The 404 used in C07 was a synthetic status fixture. |
| `ashby/notion` | `297b4ece-765f-4eea-b1b8-46057cb6501f` | Software Engineer, Growth (Early Career). The role is explicitly early career, and the saved filter found an experience maximum that fits Cole. |
| `ashby/notion` | `ca74504a-9b91-4ce3-b0df-97919b46e749` | Software Engineer, Product Infrastructure. The role directly matches the infrastructure focus. |
| `ashby/notion` | `e32799d2-8ef8-4803-8189-c72514afa816` | Software Engineer, New Grad (Dec 2026). The new-grad title and software work make this a direct fit to review. |

After recovery, I want a new packet and fingerprint from the corrected build. The packet must show the actual source dates, pass all posting checks, and include **“Sponsorship unknown—verify manually before applying.”** wherever the posting is silent. If any row blocks, I will review the reason before deciding whether to revise the packet. I will type my own approval for the exact fingerprint in the terminal if I decide to proceed. That yes covers one local write and expires after 30 minutes.