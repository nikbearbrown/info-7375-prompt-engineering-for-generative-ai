# APPROVAL — Job-Search Agent 5

**Written:** 2026-12-13, before the gate is built. **The decisions in quotes are mine, in my own words** (my answers to Claude Code's questions on 2026-12-13). The text around them, and the implementation notes marked **[Claude Code]**, were drafted by Claude Code from those answers and from measurements it made on my JS4 data (2026-12-06 run). This file is committed alone, before any JS5 code.

**Persona:** the fictional Jack Spencer, who needs visa sponsorship. **Relevance:** filter v1.2 from JS3 (skills overlap), **tightened by the skips below.**

## 1. The proposal: what a yes is a yes to

A proposal is one file, `out/proposals/<run id>.json`, holding:
- **The exact shortlist:** for each posting, its id, title, location, URL, the filter score, and every claim with its check status (live, sponsorship, location, pay, citizenship/clearance).
- **The scope:** the boards and the date of the run. My decision:
  > "Ashby postings should never qualify, I need live data."
  
  So the scope is **Greenhouse `figma` and Lever `spotify` only**, on the date of the run. Ashby postings are evaluated and always skipped, because Ashby has no per-posting liveness check (its endpoint answers 401).
  - Why (my words): A "yes" from me would only be for postings I know are still open. The agent cannot confirm any Ashby posting is live; if they did approve, it would be a guess. I would prefer not to have to apply for positions that have already been filled rather than go without a few Ashby jobs.The two boards I can check every time are worth more than three I can check only part of the time.
- **The expiry.** My decision:
  > "It should stay good for 10 days"
  - Why (my words): In that case, the shortlist of posts that vanished since the last run are most likely out of date in JS4, as every vanished posting was checked was closed within 12 days of that run. I need 10 days to read through and apply. I don't want to be seeing the same yeses 10 days after the first run, I want them to be new, fresh live checks.
  - [Claude Code] For context, recorded as told to me before I chose: in JS4, all 10 disappeared postings that were checked had closed within the 12 days between runs.

## 2. The approval predicate

**Who may approve.** My decision:
> "I will approve shortlist"

Only **Akshit Verma** can approve. A yes from anyone else, including Claude, does not count. Claude Code never runs the approve command.
- Why (my words): These applications will run in my name, and impact my career, thus must be my decision. I'm only human and I know what I want and what I'm qualified for. It would be a formality if the agent that created the shortlist were the one to approve it. If the yes was not given by the system that made the proposal, then the gate only has meaning.

**What must be true for a yes to count.** My decision:
> "it should be live posting, and there shoud be no failed claims."

So an approval counts only if **all** of these hold when the agent is about to act on it:
1. every posting on the shortlist was **live-checked at its own URL (HTTP 200)** in this run;
2. **no claim** on any posting has status `failed`;
3. the approval's **fingerprint equals** the fingerprint of the proposal as it is now (section 3);
4. it is **not expired** (10 days from the proposal's creation);
5. it was given by **Akshit Verma**;
6. no posting on it is **deferred or escalated** (section 4).

- Why (my words): My yes shall be, "I looked, and it was true, at this. A “dead” posting is an application that is lost. A failed claim would imply that something the agent said to me is incorrect, and I would be approving the wrong information. In order to ensure that my "yes" applies to the version that I saw, not to something that changed after I approved it or went stale, the fingerprint and the expiry have been provided. There are still deferred and escalated postings to be determined and an answer of yes does not resolve those questions.

**What makes it stop counting:**
- any change to the proposal (the fingerprint no longer matches);
- passing the 10-day expiry;
- my revoking it.

## 3. The fingerprint

The fingerprint is the SHA-256 of the proposal's canonical JSON: keys sorted, no whitespace. It covers every posting's id, title, location and URL, every claim's value and status, the scope and the expiry. An approval stores the fingerprint it was given for.

**What happens when one posting changes:** the fingerprint changes, so the old approval no longer matches and the gate refuses to act. This is shown on a real proposal by changing one posting.

## 4. Refusal, deferral, escalation

| Gate answer | When | My decision |
|---|---|---|
| **no** (refuse) | the predicate in section 2 is false: a dead posting, a failed claim, a fingerprint mismatch, expired, or the wrong approver | (from section 2) |
| **not yet** (defer) | > "A consequential claim (live, sponsorship) is cannot_check → re-check before deciding." Also, postings past the attention budget (section 6). | mine |
| **this needs someone else** (escalate) | > "The posting requires citizenship or a security clearance → an eligibility question beyond the agent." | mine |

- Why I chose this deferral (my words): I can only apply if I'm live and in sponsorship. Couldn't check does NOT mean FAILED – the posting may be OK. If the agent doesn't have to take it, then I might get to lose a nice role. If it gets through, I can approve a dead/ineligible posting. A little time would be spent on re-checking at the initial phase, and it is both a mistake prevention and avoidance. Postings past the top 25 also get "not yet": they wait for a second review, because I have not looked at them yet. [Corrected by Claude Code at my request on 2026-12-13, after the audit review (finding 10). My original wording: "Those posts that go over the 25 mark receive the same 'not yet' as those that did not get that many votes the first time."] I have yet to check them out.
- Why I chose this escalation (my words): Questions about citizenship and clearance are legal questions. The agent will not be able to confirm them and shouldn't make assumptions. The only person who can tell if I meet the requirement or if I can get the clearance is me, and in some instances I would need the advice of someone who is knowledgeable with the rules. I might miss a role because of skipping, and I might get it because of not skipping and look bad. These are not automatic, they go to a person.

[Claude Code] **Measured before writing this, and it shapes how the escalation check is built:** all 4 Figma postings kept on 2026-12-06 contain "citizenship", but in equal-opportunity boilerplate ("regardless of race, … age, citizenship, marital status…"). One Spotify posting says Iceberg should be "a first-class citizen". A keyword rule would escalate all five. So the check looks for **requirement wording** (for example "must be a U.S. citizen", "requires … security clearance"), and the evaluation set includes these sentences as attempts to fool it.

## 5. The skips, and the evaluation set that can embarrass the proposal

**What the agent must skip.** My decisions:
> "I would like to tighten it. For example dead posting and no sponsorship."
> "Postings that say nothing about sponsorship should be taken into consideration, approve them. Location should be a skip if its outside of United States."

So the agent **skips**:
1. a **dead** posting (its own URL does not answer 200);
2. a posting that says it **does not sponsor**;
3. a posting whose location is **outside the United States**;
4. **Ashby** postings (scope);
5. postings filter v1.2 does not keep.

A posting that **says nothing** about sponsorship stays eligible.

- Why (my words): For each skip that occurs, there's no point in attempting to apply. A dead posting is one that can't be applied to. I need sponsorship and a posting that states it won't sponsor can't sponsor. I am interested in jobs in the USA, anything outside that is beyond scope. Live check is not available for Ashby postings and posting filters v1.2 are not what I'm looking for. I keep postings that say nothing about sponsorship, because many postings never mention it, and skipping them all would discard most of the good jobs. [Corrected by Claude Code at my request on 2026-12-13, after the audit review (finding 10). My original wording: "I don't post anything regarding a sponsorship because lots of sponsors do not sponsor and if I didn't I would be discarding the majority of the good jobs."] I only miss on what a posting says, not what it doesn't.

**The evaluation set** (`eval/` in the build): real postings the agent should skip, one or more per kind, and **constructed postings labeled CONSTRUCTED** that try to fool it. It includes:
- a dead posting (a JS4 posting whose URL answered 404);
- a location mismatch (Spotify's Stockholm and London postings, kept by v1.2);
- a real posting that states it does not sponsor;
- keyword-only matches (an Account Executive selling "data warehousing"; Spotify's music "streaming");
- the fooling attempts already found (the "C-level sponsors" false friend, the "citizenship" boilerplate, "first-class citizen", and Figma's em-dash pay ranges).

A healthy run skips at least half of what it evaluates. The run reports its skip rate, and what happened when I tried to fool it.

## 6. Attention budget

My decision:
> "I can review 20-30 postings" … "25, show top 25 and rest wait for second review."

One review covers **at most 25 postings**, the top 25 by filter score. The rest get **"not yet"** and wait for a second review with its own fingerprint and its own yes. They are never approved by the first yes.
- Why 25 (my words): In one sitting, I can read through 20-30 pages, so the middle is 25. After that, I'd skim, and I don't really review something if I skim it. I'm drawn to the best matches when I see the top 25 by score. The rest are not rejected, they are reviewed by me and then I give them my own yes.
- [Claude Code] On 2026-12-06's data my choices leave about 5 shortlist candidates (Figma 4, Spotify 1), so this path may never fire on real data. It will be tested on a CONSTRUCTED queue, labeled so.

## 7. Open questions my answers did not cover (I answer before this file is committed)

1. **"Must be authorized to work in the U.S."** with no word on sponsorship (`requires_authorization`): skip it as no sponsorship, keep it like "says nothing", or escalate? My answer: Keep it, like "says nothing", but show the wording on the shortlist. The sentence does not indicate that the company will not sponsor. It's very similar to boilerplate and many of the companies that sponsor include it since a sponsored visa is considered an authorized visa. It would be contrary to my rule of only skipping on what a posting actually says. The sponsorship claim must have the status “so I can see it” so that I can review and decide for myself. No sponsorship will be counted as an express reference to 'no sponsorship' or 'must not require sponsorship now or in the future'. Each time there is a change in the wording, there is one posting in the eval set to demonstrate that the agent treats them differently.
2. **A location the agent cannot place** (for example "Remote" with no country): skip, keep, or "not yet"? My answer: Not yet. As with both live and sponsorship (section 4), if an agent is unable to determine location details then they cannot verify a posting. Again, agents re-examine postings to see if they can identify location details (such as Remote – US, US based, within a US time zone and/or salary in USD). If they still can’t then the posting remains marked as ‘not yet’ (with location cannot_check) and does not fall under my ‘yes’. However, skipping postings may cause me to miss out on remote positions available (from the US). Conversely, not skipping may result in approvals for non-US roles – violating my location restriction. Given that only around 5 people are processed per run, the additional cost of re-checking is minimal.

## 8. Changes to this file

Only I change it, through a dated entry here. Earlier text is never edited to look as if it was known.

- **2026-12-13, added after the audit review (finding 2).** My answer to question 7, which I gave in chat this morning before the gate was built, was never written into this file. Recording it now, verbatim: "Let's go with shortlist that changes after my yes". That is the controlled failure in `CONTROLLED_FAILURE.md`. *(Entry written by Claude Code at my request.)*
- **2026-12-13, after the audit review (finding 10).** Two sentences in my "Why" passages in sections 4 and 5 garbled their meaning. They were corrected at my request; each correction is marked in place, with my original wording kept beside it.
