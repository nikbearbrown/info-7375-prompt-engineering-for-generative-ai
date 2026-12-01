# Sign-off — Job-Search Agent 4

## Checked

- Whether the checks could actually fail. The first version of the plan
  compared postings that had just been fetched twice. That gave the
  "still live" check little chance of finding anything. The revised
  check compared remembered postings with a later fetch. The
  before-and-after logs show the evidence tests caught three
  deliberately wrong implementations. The full suite recorded 82 passing
  tests. (PLAN.md §10, logs 04-07 and 37)
- Whether a wrong number and a misleading word got caught. For the pay
  test, a constructed summary gave $99,000-$84,000 for a posting that
  said $59,000-$84,000. The check flagged $99,000 and supported the
  correct range. The 318 copied ranges were controls. In the
  work-authorization run I ran, all 14 calls completed. The judge
  returned four hard requirements, five false friends, and five unclear
  cases. "Visa" the card network was one of the false friends.
  (EVIDENCE.md, logs 07 and 39)
- Whether a stale write could wipe out a note. The two-process exercise
  recorded 36 silent losses and two loud failures in 40 trials with the
  naive store. The versioned store caught 40 of 40 conflicts, with a
  logged rejection and a re-applied write each time. The regular Worker
  A/B run also recorded a rejected write that was re-applied. (PREMORTEM.md,
  NOTES-INDEPENDENCE.md §3, logs 24 and 26)
- Whether a remembered posting was still live. The Nov. 30 run marked 88
  postings from the Nov. 21 collection as gone: 20 GitLab, 60 Stripe, and
  eight Palantir. Two were confirmed at the single-job endpoint. The run
  three hours later marked one gone, two added, and 1,314 refreshed.
  (MEMORY.md §§4-5, logs 20-21 and 28-30)
- What the posting boundary did on a live call. I ran the five defended
  cases. The inserted text stayed data in all five, and the recorded
  INJ-5 request matched what the boundary code built. (NOTES-INDEPENDENCE.md
  §4, log 41)
- Where my worksheet and Worker B agreed. The worksheet entries were
  committed at 16:33:52Z and 16:35:44Z, before the Worker B calls began
  at 16:40:05Z. The two sets of verdicts agreed on 6 of 7, and both
  pointed to Stripe's two-year minimum on H07. The write-up lists H02 as
  known prior exposure and H04, H06, and H07 as uncertain for the earlier
  JS3 model verdicts. The count was 3 of 3 on postings with no earlier
  JS3 verdict. I used a template from my own earlier JS3 work for the
  worksheet's structure, not its content -- every verdict and reason is
  my own judgment. The 3 of 3 with no prior Claude verdict to see is the
  closest thing to a clean comparison in this set. (NOTES-INDEPENDENCE.md
  §5, commits ea98622, cf6399a, 0be4def, and d3d78e9)
- What changed outside JS4. The before-and-after records for the sibling
  agents were byte-identical. The budget test also checked that PLAN.md
  and the code both used 14 after the budget change. (logs 02 and 32,
  tests/test_budgets.py, ff7fb8c)

## How

I specified the five evidence claims, the planted pay error, the race
exercise, the stale-posting case, and the requirement to commit the
premortem before building the trigger. I also specified the INJ-5
boundary test, the strict location standard, the budget change, and what
went into the blank worksheet. Claude Code wrote the tests and harnesses
and chose the deliberately wrong implementations. For those results, I'm
relying on the logs and committed outputs.

I personally ran the three live commands in logs 39-41. Claude Code ran
both collections, the endpoint confirmations, the 160-process exercise,
and the offline tests. I used the JS3 labeling rule and worksheet
template for structure, wrote all seven verdicts and reasons myself with
no AI drafting, and recorded them before the Worker B calls. I disclosed
what I knew about earlier exposure to JS3's prior verdicts.

## Not checked

- I left the undefended prompt out of the live run. There was one try
  per case on the five constructed, defended requests.
- I didn't confirm all 88 removals individually. Two were checked at the
  single-job endpoint, and the one removal from the second run was left
  unconfirmed.
- I didn't test whether the pay check could spot a parser error shared
  by both sides. The same parser reads the summary and the posting.
- I didn't test a separate evidence category for ATS location metadata.
  The strict text check found the ATS location in 0 of 244 GitLab
  postings, so I expected an insufficient result for claims based on
  that field.
- I didn't have independent labels for the 14 work-authorization calls.
  The prompt already included an example of one of the false friends,
  and two of the extracts were whole sections.
- I didn't repeat the comparison with another persona, another set of
  boards, or more collection windows.

## Not claiming

The 6/7 is the agreement on these seven postings. Worker B only saw jobs
that Worker A passed, and my worksheet used a template for structure
only, with the content entirely my own. I can't use that number as
independent human validation or as an accuracy estimate for the whole
collection.

The 0/5 result is for the defended requests we actually sent. The
stale-write result is for the races we actually ran. And the 88 removals
show how a remembered live status can go stale between collections. A
fresh check can still miss things.

Signed or withheld: Om Raut, 2026-11-30

## Driver's seat

| Task | Where I had help | What I did | Why I kept that decision | Evidence |
|---|---|---|---|---|
| Overnight spec | Claude Code built Steps 1-5 and logged its decisions. | I wrote the steps, constraints, and five deliverables. | I wanted the scope and stopping points written down before anything ran unattended. | FRICTIONAL.md, STATUS.md, logs 02 and 32 |
| Plan and self-review | Claude Code drafted and reviewed the plan, then fixed three issues before implementation. | I required the plan and self-review before code. | The first live check shows why I wanted that review. It could pass without telling me whether an old posting was still live. | 0b3dcf6, 5098b65, PLAN.md §10 |
| Tool Evidence Matrix | Claude Code implemented the checks, wrote the wrong stubs, and ran the tests. | I specified the five claims and asked for a planted pay error. | I wanted to see what happened when the summary was actually wrong. | c7afb09, bee0865, logs 04-07 and 11 |
| Work authorization | Claude Code wrote the prompt and harness and reconciled the counts against the output. | I ran the 14 calls and asked for the three-category breakdown. | A word like "Visa" can mean something completely different in a job posting, and I wanted that to show up in the results. | ffefa68, ba24759, log 39 |
| Versioned memory | Claude Code implemented the store and ran the stale-write tests. | I specified the race exercise. | I wanted to know whether two workers could quietly overwrite each other's notes. | 8b0db1f, b70cebc, 75bd744, logs 12-21 and 28-30 |
| Remembered postings | Claude Code found the 88 changes and ran the endpoint confirmations. | I specified the case where a posting remembered as live disappeared from a later fetch. | A job that was live last week can be gone today. I wanted the agent to check again before carrying that status forward. | MEMORY.md §4, logs 20-21 |
| Premortem | Claude Code wrote and committed the prediction before building and running the exercise. | I required the prediction to be committed first and specified two workers sharing one notes file. | I wanted to be able to go back and see what we expected before we knew the answer. | 92553dc, 3d1af66, logs 24 and 26 |
| Posting boundary | Claude Code found the weakness offline, implemented the JS4 defense, and verified the live request. | I chose to put the fix in JS4, leave JS3 closed, and require a string-level check. | I wanted to see what text actually went into the live request. | 27f7b3c, c055f62, logs 33-36 and 41 |
| Live injection check | Claude Code built the constructed cases and the harness. | I ran the five defended calls and left the unsanitized version out of the live run. | I wanted the live run to answer what happened with the defense in place. | e43ed42, c055f62, b28c777, FRICTIONAL.md entry 11 |
| Worker B comparison | Claude Code made the blank worksheet and compared the results. | I used the JS3 rule, recorded the seven entries before the calls, disclosed prior exposure, and ran Worker B. | I wanted to use the same rule across both audits and be clear about what I'd seen going in. | e7a28ac, ea98622, cf6399a, 0be4def, d3d78e9 |
| Location evidence | Claude Code ran the text check and reported 0 of 244 for GitLab. | I kept the requirement for location evidence in the posting text. | If someone asks where a claim came from, I want to point to the line the check used. | 7f62fc5, EVIDENCE.md check 3 |
| Judgment budget | Claude Code updated the plan and code together and flagged that the plan had no written reopening rule. | I chose 14 and wrote the reason for the change. | I wanted the cap in the plan to match the one the code actually enforces. | ff7fb8c, FRICTIONAL.md entry 10 |
| This sign-off | I worked from the evidence scaffold and had a claude.ai chat help draft and polish this sign-off's wording. | The final review and signature are mine. | The signature is my call. | This document |
