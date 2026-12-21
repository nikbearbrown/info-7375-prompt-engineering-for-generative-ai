# Brief

Drafted by Claude Code on 2026-12-17 from the record, after the build. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

Chapter 15 puts the brief among the six documents written before Claude executes anything. This one was written after every run. It draws on these earlier records:

| What | When (EST) | Where |
|---|---|---|
| The October pitch | first committed on 2026-10-14 (`8e244c3c`), unchanged since | [final-project-film/PROJECT-BRIEF.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/8e244c3c/fall-2026/suketh-p/final-project-film/PROJECT-BRIEF.md) |
| Claude Code's design, never approved by the student as a whole | first written by 11:58 on 2026-12-12 | [design/DESIGN.md](../design/DESIGN.md) |
| Claude Code's build plans | Phase 1 at 12:07 on 2026-12-13; Phase 2 drafted from 14:42 to 15:03 that day | [Phase 1](../design/plans/2026-12-13-phase-1-foundation.md), [Phase 2](../design/plans/2026-12-13-phase-2-agent.md) |
| Capture request C1 | committed at 13:20 on 2026-12-13, before the capture ran at 13:37 | [approvals/REQUEST-C1.md](../approvals/REQUEST-C1.md) |
| The student's contract | committed at 14:04 on 2026-12-13 (`bdaab510`) | [CONTRACT.md](../CONTRACT.md) |
| The student's premortem | received at 13:21 on 2026-12-13, committed at 15:28 (`5eb5ed34`) | [pre-mortem.md](pre-mortem.md) |

The design's and the plans' times come from [design/README.md](../design/README.md): git dates the copies 2026-12-15, and the earlier times come from Claude Code's notes and the files' change times.

Some code came first. At 12:07 EST on 2026-12-13, Claude Code took a message from the student as the go-ahead to build the parts that did not depend on open questions ([design/README.md](../design/README.md)). Before the contract, the capture's network policy was committed at 12:24 (`9d30f689`) and the model transport at 12:50 (`9a889cb4`). The loop's parts began at 15:46 (`6e9f6d10`, the action menu), after the contract and the premortem.

## The need

In the pitch's §7, which the pitch says comes from the student's own answers:

> I want to know whether a role deserves my time before I tailor an application, and I am on F-1, so I must check both role eligibility and sponsorship evidence.

The pitch's §1, which it says Claude Code drafted from the student's Assignment 3 record, describes the system: "An agent that reads new-grad ML job postings for an F-1 student, quotes the exact sentence behind every requirement that could rule them out, compares it with the applicant's documented background, and stops for my approval before anything reaches my shortlist."

The student confirmed that these lines still state the need on 2026-12-18, with the rest of this page.

### What changed since October

The README's section "What changed since the October pitch" has the full list ([README.md](../README.md)). In short, with the bar, which that list does not name:
- **Alex.** The pitch already planned "a fictional profile". On 2026-12-13 the student asked for a made-up background in place of details from their résumé ([design/DESIGN.md](../design/DESIGN.md), section 5.2). Their Frictional entry 1 says: "I asked for a fictional background for Alex." ([FRICTIONAL.md](../FRICTIONAL.md)). The file is [persona/alex_background.json](../persona/alex_background.json). Two values in it, the degree and the location, are the student's own, kept only in a common form, because the student's rules are written around them (the file's `sources`).
- **Claude chooses, code decides.** The student chose "Option 2: Claude chooses" on 2026-12-12 ([design/DESIGN.md](../design/DESIGN.md), section 4).
- **Boards.** The pitch named Greenhouse, Lever and Ashby. The build reads Greenhouse and Ashby only (`ALLOWED_HOSTS` in [fineprint/policy.py](../fineprint/policy.py)). Nine boards were captured once, on 2026-12-13.
- **Labels.** The pitch planned "a hand-labelled evaluation set of real public postings", and the November film's appendix, section 8, had the controlled failure "caught by an independent check, the student's hand label". Instead, at the student's request, a GPT-based desktop workspace assistant filled all 60 labels and the controlled failure's label CF1, which the student submitted ([SOURCES.md](../SOURCES.md), section 4). Agreement therefore shows how far Fine Print matches those assisted labels, not how far it matches the student's reading or any person's ([eval/LIMITS.md](../eval/LIMITS.md), point 7).
- **The bar.** The November film's bar, 27 of 30 held-out decisions, became rule 10: rows labelled needs a person are left out, and 90% of the rest must agree, rounded up ([CONTRACT.md](../CONTRACT.md)).
- **The controlled failure** is planted on a SYNTHETIC posting, as the premortem's point 2 sets out ([pre-mortem.md](pre-mortem.md)).
- **The gate** accepts a decision only when it names the SHA-256 of the page it applies to (rule 11). That ties the decision to the page's bytes, not to what the student read. At the one gate session, the student chose the 14 verdicts before the pages existed ([gates.md](gates.md)).

## Who owns it

- **The owner is the student**, Suketh Reddy Produtoor. The need is theirs (the pitch's §7). So are the rules ([CONTRACT.md](../CONTRACT.md)), every live approval and every gate verdict ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). The 60 labels were committed as the file the student gave in the chat (`8d8d0366`, 10:07 EST on 2026-12-14). A GPT-based desktop workspace assistant filled them at the student's request ([SOURCES.md](../SOURCES.md), section 4).
- **The gate accepts one approver**, the student: rule 11 says "I’m the sole approver.", and [fineprint/gate.py](../fineprint/gate.py) refuses any other name (`SOLE_APPROVER`).
- **Consent.** The student chose this project on 2026-12-12; [design/DESIGN.md](../design/DESIGN.md), section 1, names the choice "Fine Print, finished". Each live step ran only after a reply from the student approving it, recorded word for word in [approvals/APPROVALS.md](../approvals/APPROVALS.md): the capture (C1), five model runs (D1, D1's rerun, D2, D3 and H1) and two open-status checks (L1 and L2). That file says: "An approval covers what it names and nothing more." Claude Code ran each of those steps on the student's machine, after the approval was committed ([action-surface-map.md](action-surface-map.md)).
- **Who built it.** Claude Code wrote the prompt, most documents, and all the code except the student's tests. What the student wrote and decided is listed in [SOURCES.md](../SOURCES.md), section 2. The design's plan for the split is [design/DESIGN.md](../design/DESIGN.md), section 5.12, "Who writes what". The record departs from that plan: an assistant filled the labels ([SOURCES.md](../SOURCES.md), section 4), and Claude Code assembled [STRANGER-RUN.md](../STRANGER-RUN.md).

## Who is affected

| Who | How | Their consent or say, as recorded |
|---|---|---|
| Alex Morgan | Every posting is compared with Alex's background | Fictional: both persona files say `"fictional": true` |
| In real use, a job seeker like the student | The outcome decides which postings they spend time on. The November film's appendix, section 8: an unsupported clearance "wastes an application", and a false exclusion "loses a real opening" ([final-project-film-2/APPENDIX.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159c/fall-2026/suketh-p/final-project-film-2/APPENDIX.md), at commit `74da159c`) | The student is the only job seeker here |
| The nine employers | 3,566 of their public postings were captured. Claude read the 60 sampled ones, and quotes from them are in the run records and the gate's pages | Public postings only. No consent beyond publication is recorded. The student's review of the boards' terms came on 2026-12-17, after every capture ([data-boundary.md](data-boundary.md)) |
| Greenhouse and Ashby | 19 read-only requests: 9 on 2026-12-13, 5 on 2026-12-15 and 5 on 2026-12-17 | None recorded |
| A classmate | The stranger run: a session on 2026-12-15 that the student scheduled for 1 p.m. ET. What they ran and saw is unconfirmed. The walkthrough once credited to them came from the student's GPT-based desktop workspace assistant ([STRANGER-RUN.md](../STRANGER-RUN.md)) | Recorded only as "a classmate". The student has no record of their permission to publish a direct quote, so none is published ([data-boundary.md](data-boundary.md)) |
| Anthropic | Fine Print made 121 calls through the student's Claude Code login. The first failed at sign-in, with no model output ([approvals/APPROVALS.md](../approvals/APPROVALS.md), D1). Claude Code's own sign-in checks are listed in [action-surface-map.md](action-surface-map.md) | Under the student's account. Its terms were not checked here |

**How a result could be contested.** Each result keeps its quotes, and the posting it rests on is saved, as the board returned it, in the evidence bundle, which the student keeps ([data-boundary.md](data-boundary.md), row 1). So the student, or anyone given the bundle, can check a result against the text it rests on. On 2026-12-17 the student set the way to contest one: bring a posting ID or URL and the wording at issue, on the project's pull request or through the course channel. The student sets the result aside, checks it against the captured posting and the contract, and records the ruling in a dated audit entry ([data-boundary.md](data-boundary.md), "Whose data, consent, and contesting a result", in the student's words).

## What success looks like

**The bar is the student's rule 10** ([CONTRACT.md](../CONTRACT.md)), in their words:

> Exclude rows I label needs a person from the accuracy denominator and report how many I excluded. Require at least 90% agreement on the remaining rows, rounding the required count up. That means 27 of 30, or 26 of 28. If I say worth a look and Fine Print says needs a person, count it as a miss. An accepted misquote, any unsupported clearance, more than one false exclusion or any deliberate failure that goes uncaught fails the run.

Rule 10 grew from the bar set for the November film: at least 27 of 30 held-out decisions matching the student's labels, and every deliberate failure caught (the film's appendix, section 8, [final-project-film-2/APPENDIX.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159c/fall-2026/suketh-p/final-project-film-2/APPENDIX.md), at commit `74da159c`).

Two more conditions come from the contract: nothing is shortlisted without the student's approval, given for one review page named by its SHA-256 (rule 11), and Fine Print never does what rule 12 forbids.

**What the held-out run showed** ([eval/REPORT.md](../eval/REPORT.md); the commands and results are in [evidence.md](evidence.md)):
- **FAIL by rule 10, on agreement alone.** 17 of 19 scored rows agree, and 18 were needed. Both misses went to a person.
- **The other four lines pass.** The recheck found all 57 accepted quotes in the saved postings. There was no unsupported clearance and no false exclusion, and all 6 planted faults were caught. The real readings of those six postings handled 3 of the patterns, missed 1, and for 2 it is not known ([DELIBERATE.md](../runs/2026-12-14-deliberate-1/DELIBERATE.md)).
- **What that can and cannot show** is in [eval/LIMITS.md](../eval/LIMITS.md), also Claude Code's draft, corrected as the student asked on 2026-12-17 and confirmed by them on 2026-12-18. For example, "no wrong exclusion" rests on 2 postings.

**The gate ran** on 2026-12-17. The student's 14 verdicts were received by 12:01:50 EST, before the four pages were made at 12:10:00, and the student ran the four decisions from 12:11:29 to 12:12:12: 9 shortlisted, 4 refused and 1 deferred ([shortlist/shortlist.json](../shortlist/shortlist.json); the approvals are in [gates.md](gates.md)). Later that day, on the student's word received by 12:49:52 EST, a dated audit correction withdrew L01 from the working shortlist, leaving 8. The gate's own records still show 9 ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L2, "Audit correction"; [shortlist/README.md](../shortlist/README.md)).

## What it is not for

- **Applying, emailing, messaging or logging in.** The pitch's §5 says "it will never apply, email, message or log in", and rule 12 forbids each.
- **Advice on work authorization or visas.** The pitch's §5: "no legal advice, no visa predictions".
- **Claims beyond the sample**, such as other boards or other applicants ([eval/LIMITS.md](../eval/LIMITS.md), points 4 and 5). The 60 postings come from five boards, mostly OpenAI's (point 4), and every one passed the filter's role and level rules ([eval/SAMPLE.md](../eval/SAMPLE.md)).
- **Reading sites other than the two public job-board APIs.** [design/DESIGN.md](../design/DESIGN.md), section 3: "no LinkedIn, no scraping of HTML pages".
- **Training or fine-tuning a model** (the same section).

## Decision scope

- **Fine Print decides** one outcome per posting: worth a look, ruled out or needs a person. Code decides it, by the student's rules 2 to 9 (`decide.decide` in [fineprint/decide.py](../fineprint/decide.py)). Claude only proposes actions from a fixed menu: record, abstain, lookup, escalate or finish. Rule 12: "Only code can mark a requirement as met against Alex’s documented facts."
- **The student decides** at the gate: approve, refuse or defer each posting that is not ruled out. Nothing reaches the shortlist without their approval, and each decision must name the SHA-256 of the page it applies to. The page must also be at most 24 hours old, the posting's open-status check at most 6 hours old, and each sponsorship unknown acknowledged ([gates.md](gates.md)).
- **Outside Fine Print**, whether to apply is the student's decision alone. Fine Print has no way to apply ([action-surface-map.md](action-surface-map.md)).

## What would make it inappropriate

This list is Claude Code's reading of the record. The student confirmed it on 2026-12-18, with the rest of this page.
- **Using it for a real person.** It compares postings with one fictional background. A real person's data would need their consent, their own documented facts and a new data boundary (the course brief's privacy rule, set out in [data-boundary.md](data-boundary.md)).
- **Treating an outcome as advice** on work authorization or visas.
- **Removing the gate**, or adding any path that applies, sends or publishes.
- **Discarding postings on its "ruled out" without review.** The held-out run failed agreement, and "no wrong exclusion" rests on 2 postings ([eval/LIMITS.md](../eval/LIMITS.md), point 1).
- **Reading or republishing postings against a board's terms.** The student reviewed the terms only after every capture. Their decision on what leaves the public release was carried out for the release commit on 2026-12-17, and they chose a forward-only release, so the commits already published still hold the full posting text ([data-boundary.md](data-boundary.md)).
- **Quoting its results as general accuracy** beyond these 60 postings, this applicant and these rules ([eval/LIMITS.md](../eval/LIMITS.md)).
