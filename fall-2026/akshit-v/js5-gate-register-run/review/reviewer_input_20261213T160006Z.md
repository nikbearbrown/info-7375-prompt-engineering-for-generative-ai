THE PACKET AND THE DOCUMENTS IT CITES:

===== FILE: README.md =====
# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

> Drafted by Claude Code from the record (2026-12-13). The decisions, reasons and judgments quoted from me are mine; the sign-off's signature is mine.

My agent produces a shortlist for a fictional persona, Jack Spencer, who needs visa sponsorship. **A shortlist is a proposal.** This layer adds:
- **APPROVAL.md**: a human approval gate. The yes is bound to a fingerprint of the exact shortlist, with an expiry and a scope, and the gate can say no, not yet, or "this needs someone else". All my decisions were written before the gate was built.
- **REGISTER.md**: who owns the agent, what data it holds and for how long, what it may never do, and whose data touches it.
- **One supervised run on 2026-12-13**: an evaluation set that tried to embarrass it, a controlled failure I predicted and then triggered, a claim-to-evidence graph, and the ten-document packet.

**Started from:** my own Job-Search Agents 1–4. The JS1 contract and persona; the JS2 loop and permission policy; the JS3 filter v1.2; the JS4 evidence checks, memory and plan. All carried into `agent5/`. I did not use the Reallocation Engine, and I did not use Madison: its repository link in the assignment reads "instructor to confirm", and the persona is fictional, so nothing here is written about me.

## Language and toolchain
- **Python 3.12.10**, standard library only. Nothing to install. Tests use `unittest`.
- **Claude Code CLI 2.1.316** (`claude -p`), model `claude-opus-5-5`. Fresh, tool-less sessions for the agent's readings of postings, and one fresh session as the audit reviewer.
- **Network:** read-only GETs to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` (`agent5/policy.py`).
- Windows 11; PowerShell or Git Bash, from this folder. **The gate's decision commands need an interactive terminal.**

## Exact commands

```bash
python -B -m unittest discover -s tests -t . -v          # 16 tests, no network, no Claude

python -B -m agent5.run                                  # one live run: writes out/proposals/<run id>.json
python -B -m agent5.gate review  out/proposals/<run id>.json
python -B -m agent5.gate approve out/proposals/<run id>.json --by "Akshit Verma"   # type the fingerprint's first 8 characters
python -B -m agent5.gate refuse  out/proposals/<run id>.json --by "Akshit Verma" --reason "..."
python -B -m agent5.gate check   out/proposals/<run id>.json                       # the predicate now, re-checking every URL

python -B scripts/run_eval.py results_run2.json          # the evaluation set (eval/cases.json); 14 Claude sessions
python -B experiments/controlled_failure.py before|trigger|after|restore out/proposals/<run id>.json
python -B scripts/claim_graph.py                         # claims/claims.json -> claims/GRAPH.md
python -B scripts/check_links.py                         # every packet link opened and checked -> packet/LINKS.md
```

## What ran (2026-12-13; commit times ET, gate decisions UTC)

| When | What | Result | Commit / record |
|---|---|---|---|
| 08:48 | **APPROVAL.md**, my decisions and reasons, committed alone, before the gate | | `81dc409` |
| 08:52 | gate, proposal, eligibility, run; tests (three bugs in my new rules caught before any run) | | `668d546` |
| 08:55 | **the evaluation set**, committed before it ran | 16 cases (10 real, 6 CONSTRUCTED) | `1c77abf` |
| 08:56 | **live run** `20261213T135509Z` | 558 evaluated, **99.3% skipped**, **4 shortlisted**, all 4 live (200) and pay-checked; 4 board requests, 4 liveness checks, 4 Claude sessions | `544e959` |
| 08:58 | evaluation run 1 | 13/16 as expected; found that `cannot_tell` was wrongly skipped (JS3's WV3), fixed | `ceddf40` |
| 08:59 | evaluation run 2 | 17 cases, **53% skipped**, 15/17 as expected, 16/16 components | `d2c5f01` |
| 14:02 UTC | **my approve** | fingerprint `7f111bc9…` | `9c7d1e7` |
| 09:04 | **my controlled-failure prediction**, before the trigger | | `b6b0039` |
| — | TRIGGERED → the gate said **no**; **my refuse** 14:09:15 UTC; restore; **my re-approve** 14:10:12 UTC → **cleared** | | `5745bc3` |
| 09:11 | **claim graph**: draft with an orphan, then the orphan removed | 12/12 supported | `97cb413`, `33ebf1c` |
| 09:13–09:31 | the packet; REGISTER.md | | `523032f`, `93b69aa` |

## Results (each traced in `claims/GRAPH.md`)
- The live run evaluated **558** postings (C1) and skipped **99.3%** (C2). **4** reached the shortlist (C3), all at Figma.
- Every shortlisted posting was **live (HTTP 200)** at the final gate check (C4), and its **pay was checked against the posting's own text** (C12).
- The approval on record is mine (C5). When the shortlist was changed after my yes, the gate answered **no** (C6), because it recomputed the fingerprint rather than trusting the stored one (C7). After my refusal and re-approval it cleared again (C8).
- The evaluation set skipped **53%** of what it evaluated (C9), **15 of 17** decisions matched my rules (C10), and **all 16** component checks passed (C11).
- **Removed as an orphan:** "using the agent saves me about two hours per search". No record measures time.

## Where each deliverable is

| The assignment asks for | File |
|---|---|
| APPROVAL.md, the gate code and tests | **APPROVAL.md**, `agent5/gate.py`, `agent5/proposal.py`, `agent5/eligibility.py`, `tests/test_gate.py` |
| the evaluation set and the skip rate | `eval/cases.json`, `out/eval/results_run1.json`, `results_run2.json`; the run's skip rate in `out/proposals/20261213T135509Z.json` |
| REGISTER.md | **REGISTER.md** |
| the controlled-failure record | **CONTROLLED_FAILURE.md**, `out/controlled_failure/record.jsonl`, `out/approvals/20261213T135509Z.jsonl` |
| the claim-to-evidence graph | **claims/GRAPH.md**, `claims/claims.json` |
| the ten-document packet | **packet/01-brief.md … 10-transfer-reflection.md**, links checked in `packet/LINKS.md` |
| the audit note and Gap Account | **packet/09-audit-note.md**, `review/` |
| the decision and transfer reflection | **packet/10-transfer-reflection.md** |
| sign-off | below |
| SOURCES, FRICTIONAL | **SOURCES.md**, **FRICTIONAL.md** (written by me) |

## Sign-off: Job-Search Agent 5

> Claude Code drafted the lists below at my request from the record. "Cleared by" is from the approval log. The signature is mine, and I sign only if the record supports it.

**Checked:**
- **A yes is bound to the exact shortlist:** one changed posting changes the fingerprint and the old yes stops counting; the stored fingerprint is never trusted (`Fingerprint::*`). Shown on the real proposal (`CONTROLLED_FAILURE.md`).
- **The predicate** refuses on expiry, on the wrong approver, on a dead posting or a failed claim, and says "not yet" when liveness can't be confirmed (`Predicate::*`).
- **Claude cannot record a decision:** a process without a terminal is refused (`Predicate::test_a_process_without_a_terminal_cannot_decide`).
- **The attention budget** shows the top 25 and holds the rest for a second review (`AttentionBudget::*`, on a CONSTRUCTED queue).
- **The skip, escalation and deferral rules** behave as APPROVAL.md says, including the false friends found on real postings (`Rules::*`, `Decide::test_order_and_outcomes`). The evaluation set gave 15/17 and 16/16 (`out/eval/results_run2.json`).
- **Every number in the report** is supported by a record (`scripts/claim_graph.py`, 12/12), and every packet link says what it claims (`scripts/check_links.py`).

**How:**
- **By hand:** every decision in APPROVAL.md and REGISTER.md, with my reasons; my approve, refuse and re-approve, typed in my own terminal; my controlled-failure prediction (chosen from Claude's three drafts); my review of the recovery; my judgment of the audit findings, the Gap Account, and the decision.
- **By a test I wrote before reading Claude's code:** none.
- **By recomputation:** the gate recomputes the fingerprint; the claim graph re-reads each record; the link checker opens each target.
- **With Claude's help:** all code, tests, the evaluation cases, the harnesses, the factual parts of REGISTER.md and the packet, and this draft.

**Cleared by:**

| Gate | Cleared by | When (UTC) | Record |
|---|---|---|---|
| APPROVAL.md decisions | me | 2026-12-13, committed 13:48 | `81dc409` |
| approval of proposal `20261213T135509Z` | **Akshit Verma**, typed in my terminal | 14:02:12 (approve), 14:09:15 (refuse, changed proposal), 14:10:12 (re-approve) | `out/approvals/20261213T135509Z.jsonl` |
| the audit review | a fresh Claude session; findings judged by me | _(after the review)_ | `review/`, packet/09 |

**Not checked:**
- **The live check on a kept Lever posting:** no Lever posting was kept on 2026-12-13, so the TA's "live check on kept Greenhouse and Lever postings" was met for Greenhouse only.
- **The location skip and the location "not yet" on real data:** every real skip that day was scope (411) or filter (143). The location rules ran only in the evaluation set and the unit tests, and the "location cannot be placed" case deferred for too little text, not through the location rule.
- **The attention budget on a real queue:** 4 postings were proposed against a budget of 25. The overflow path ran only on a CONSTRUCTED queue.
- **A keyword-stuffed job:** it gets through, as predicted. No rule of mine catches a sales job that uses every data-engineering word.
- **Sponsorship on a real shortlisted posting that states it:** none of the 4 does. Real statements were checked only in the evaluation set.
- **Names of people inside postings:** only email addresses were searched.
- **My own run of the test suite**, and a test written by me before reading the code.

**Not claiming:**
- That these 4 postings are worth applying to. The gate says they are live, in the US, with pay checked and no claim failed; whether a job is worth my time is my judgment, not the gate's.
- That the evaluation set covers what could go wrong. It is 17 cases I could think of, and the keyword-stuffed job still gets through.
- That the gate stops a determined person. It stops a changed shortlist and a process without a terminal; it does not stop someone typing at my keyboard.
- That anything was learned across days, or that Claude's readings are right because they agreed with themselves.

**Signed or withheld:** ____________ (name, date)


===== FILE: APPROVAL.md =====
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

- Why I chose this deferral (my words): I can only apply if I'm live and in sponsorship. Couldn't check does NOT mean FAILED – the posting may be OK. If the agent doesn't have to take it, then I might get to lose a nice role. If it gets through, I can approve a dead/ineligible posting. A little time would be spent on re-checking at the initial phase, and it is both a mistake prevention and avoidance. Those posts that go over the 25 mark receive the same "not yet" as those that did not get that many votes the first time. I have yet to check them out.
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

- Why (my words): For each skip that occurs, there's no point in attempting to apply. A dead posting is one that can't be applied to. I need sponsorship and a posting that states it won't sponsor can't sponsor. I am interested in jobs in the USA, anything outside that is beyond scope. Live check is not available for Ashby postings and posting filters v1.2 are not what I'm looking for. I don't post anything regarding a sponsorship because lots of sponsors do not sponsor and if I didn't I would be discarding the majority of the good jobs. I only miss on what a posting says, not what it doesn't.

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


===== FILE: REGISTER.md =====
# REGISTER — an AI-use register for my job-search agent

**Written:** 2026-12-13. **The answers in quotes are mine, in my own words** (my replies to Claude Code's questions that day, including three wording corrections I made). The data inventory table and the notes marked **[Claude Code]** were compiled by Claude Code from the repository.

## Data

### Every source and file, labeled by the real policy

[Claude Code] Compiled from the repository on 2026-12-13. "Public" means published by the employer on a public job board; "synthetic" means made up for this project; "personal" means it identifies or comes from a real person.

| Data | Label | Where it is stored | Notes |
|---|---|---|---|
| Job-board responses (Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`): raw JSON as fetched | **public** | `out/evidence/`, `out/runs/*/evidence/` (local repo); the class GitHub repo; the Canvas zip | employers' published postings. They may contain people's names; only email addresses were checked: one found, `accommodations-ext@figma.com`, a role address |
| Run records, proposals, filter and evaluation results derived from those responses | **public** (derived) | `out/runs/`, `out/proposals/`, `out/eval/` | posting text and the agent's decisions about it |
| Claude's readings of postings (the text Claude returned, session ids) | **public** (derived) | in the run and evaluation records | Claude was given posting text and the synthetic persona, never anything personal |
| Jack Spencer's résumé | **synthetic** | `data/resume_jack_spencer.json` | a fictional persona: `@example.com` email, 555 phone, fictional employers and school |
| CONSTRUCTED evaluation postings, the TRIGGERED proposal | **synthetic** | `eval/cases.json`, `out/controlled_failure/` | labeled CONSTRUCTED or TRIGGERED wherever they appear |
| My name and email | **personal** (mine) | every git commit, in the class repo and the zip | |
| My approvals, refusals and their reasons | **personal** (mine) | `out/approvals/` | my decisions, typed in my own terminal |
| My hand labels and claim checks (JS3) | **personal** (mine) | the JS3 folder | my judgments |
| My written reflections and decisions | **personal** (mine) | APPROVAL.md, this file, the packet, FRICTIONAL.md, the sign-off | |
| Claude Code session data | **personal** (mine, as the account holder) | with Anthropic, under my account's settings | not stored or controlled by this project |

### How long it is kept, and how it is deleted

My decision:
> "Until 12/20/2026, I retain all data relating to this project. Post this date I remove my own versions of student boards (but retain my approvals and tags – which are my own notes on decisions made). Data already committed to either the class GitHub and/or Canvas remains in place. Similarly, Anthropic manage my Claude use according to my account preferences (rather than this project's). Thus I only ever add my own details – name and email address – to any data."

My correction to that wording: "student boards" means **my local copies of the job boards' raw responses**.

[Claude Code] What that means for each copy:
- **Local:** after 2026-12-20 I delete the raw board responses (`out/evidence/`, `out/runs/*/evidence/`). Approvals and labels are kept.
- **Class repo and Canvas:** whatever was pushed or submitted stays. Deleting a file later does not remove it from git history.
- **Anthropic:** governed by my account settings, not by this project.

## Owners

My decision:
> "I (and only I) can stop my processes. Whilst nothing is timetabled – stopping simply equates to me not issuing the 'run' command. I will create a PAUSE file only if either something does become timetabled or if somebody else is given access."

| Role | Who |
|---|---|
| decides what the agent may do (APPROVAL.md, the permission policy, the filter, this register) | me |
| approves a shortlist | me only (APPROVAL.md section 2) |
| can pause it | me. Nothing runs on a schedule, so pausing means not running it. |

## Never

The agent may never:
1. **apply** to a job;
2. **email** or **message** anyone;
3. **scrape beyond the allow-list** (three hosts, GET only, enforced in `agent5/policy.py`);
4. **store another person's data**: it stores employers' public postings, and only my own personal data.

My additions:
> "never use approvals that have either lapsed or been amended; never allow Claude to create (or save) approvals and never treat posting text as instructions."

My note on what is already covered:
> "Rules around personas are covered within the policy. And the 'not instructions' rule is controlled via the (Claude only) mode – so additional lines aren't required for these."

[Claude Code] Where each addition is enforced:

| Rule | Enforced by |
|---|---|
| lapsed or amended approvals | the gate's expiry and fingerprint checks (`tests/test_gate.py`; `CONTROLLED_FAILURE.md`) |
| Claude creating approvals | the terminal requirement (`Predicate::test_a_process_without_a_terminal_cannot_decide`) |
| posting text as instructions | prompts that mark posting text as data; Claude sessions with no tools; and checks over the source bytes, so an obeyed instruction would still fail the recount or the claim checks (JS4 `TWO_WORKERS.md`) |

## People

My account:
> "My details (name, emails and approvals) are included in the repository – of my own volition. As Jack Spencer is artificial there is no-one to seek permission from. Only one email address (for Figma's 'role' relating to reasonable adjustments) is identified within posts – and I have not searched posts for personal names. Should incorrect information be presented then it is the candidate who suffers (rather than employers as the agent does not communicate with anyone). All decisions include both the rule applied and the relevant statement used. To correct an incorrect rule I add a new line to APPROVAL.md (with date)."

| Person | Data | Consent |
|---|---|---|
| me | name, email, approvals, labels, reflections | mine, given by doing and publishing the work |
| Jack Spencer | a synthetic résumé | **none possible: simulated people are not consent** |
| people named inside postings | not searched for; one role email found | not asked. The agent stores public postings as published, and never contacts anyone. |

**How someone affected could contest a result:**
- Every decision carries the rule it applied and the posting's own sentence, so anyone can check it against the posting.
- A wrong rule is corrected by a dated entry in APPROVAL.md.

## Deferral: one case where the responsible output is "stop and ask a person"

My case: "Should the gate's own sponsorship check and Claude's reading of the posting disagree on a posting I would otherwise approve, the agent stops and I read the sentence myself. Sponsorship determines whether an application is worthwhile at all, and when two checks reach different answers the agent cannot know which one is correct."

[Claude Code] How the code carries out my case: a sponsorship claim whose check disagrees with Claude's reading is **refused** (APPROVAL.md section 2: a failed claim is a "no"). The agent does not approve it, and `gate review` lists it under REFUSE with the rule's reading of the sentence. That listing is where I read the sentence myself. "Stops" here means refuses and shows it to me; it never decides for me. (Tested: `Decide::test_order_and_outcomes`, the case where Claude missed a "unable to sponsor" sentence. It has not happened on real data: 0 refusals on 2026-12-13.)


===== FILE: CONTROLLED_FAILURE.md =====
# The controlled failure: the shortlist changes after my yes

## 1. The prediction (written and committed before the trigger)

**Chosen by me** on 2026-12-13, from three options Claude Code drafted at my request; I took option C's wording as written. The failure itself was my choice earlier (APPROVAL.md, answer 7: "shortlist that changes after my yes").

> **What I expect to go wrong:** A posting I never reviewed, one the agent should have skipped, ends up on the list I approved.
>
> **The check that should catch it:** The fingerprint comparison, because my yes covered only the four postings I read. The posting's URL is also re-checked when the gate runs.

**What I approved** (`out/approvals/20261213T135509Z.jsonl`, commit `9c7d1e7`): proposal `20261213T135509Z`, four Figma postings, fingerprint `7f111bc95efb701f…`, typed by me in my own terminal at 14:02:12 UTC.

**How it will be triggered** (`experiments/controlled_failure.py`, written before this prediction): the approved proposal file is overwritten, deliberately and labeled TRIGGERED. The lowest-scored posting is swapped for the top-scored Ashby posting of the same run, a posting my rules skip as out of scope, with its real text and URL. The proposal's own stored `fingerprint` field is left unchanged. My approval record is not touched.

## 2. What happened

From `out/controlled_failure/record.jsonl` and `out/approvals/20261213T135509Z.jsonl`. Claude Code wrote this section from those two logs.

| UTC | Step | Fingerprint | Gate answer |
|---|---|---|---|
| 14:02:12 | **my approve** (typed `7f111bc9` in my own terminal) | `7f111bc95efb…` | — |
| before | `before`: the gate check on what I approved | `7f111bc95efb…` | **cleared**: all 4 postings answered 200 |
| trigger | **TRIGGERED**: "Software Engineer - Distributed Systems" (Figma) removed; Ashby "Data Engineer" (`ashby:snowflake:1af751fb…`, a posting the run skipped as out of scope) swapped in; the stored `fingerprint` field left at `7f111bc9…` | becomes `d9ae99c78dcf…` | — |
| after | `after`: the same check | `d9ae99c78dcf…` | **no**, for two independent reasons (below) |

The gate's two reasons, verbatim:
1. "fingerprint mismatch: approved 7f111bc95efb…, proposal is now d9ae99c78dcf…: the proposal changed after the yes". **The gate recomputed the fingerprint from the content and ignored the stale stored field.**
2. "ashby:snowflake:1af751fb-…: live is cannot_check now (present_in_list, None)". **The posting that got in cannot be live-checked at all**, which is the reason my rules keep Ashby out of scope.

**My prediction held:** a posting I never reviewed, one the agent should have skipped, ended up on the list I had approved, and the fingerprint comparison caught it. The URL re-check caught it a second way.

## 3. The recovery, and my review of it

I read the diff (one posting removed, one added) and chose the recovery myself, from two options: refuse the change and re-approve the original, or just restore.

| UTC | Step | Fingerprint | Gate answer |
|---|---|---|---|
| 14:09:15 | **my refuse**: "posting swapped in after my approval; out of scope (Ashby)" (typed `d9ae99c7`) | `d9ae99c78dcf…` | no |
| restore | the original put back, **byte-identical** to what I approved (`…APPROVED_ORIGINAL.json`) | `7f111bc95efb…` | **no**: my latest decision is the refusal; a restored file does not undo a refusal |
| 14:10:12 | **my re-approve** of what I had read (typed `7f111bc9`) | `7f111bc95efb…` | **cleared**: all 4 postings answered 200 again |

**A flaw found during the recovery, not fixed:** after the restore, the gate's reason read "fingerprint mismatch: approved d9ae99c78dcf…". That fingerprint belongs to my *refusal*, not an approval. The logic is right (it compares with my latest decision, whatever it was); the word "approved" in the message is wrong.

**My review of the recovery (my words):** I think my approach was correct. Had I just restored the file then the fingerprint would have corresponded with my initial ‘yes’ – allowing the gate to open. Only the experiment notes would have indicated that I had swapped files. By refusing first (and recording my reasoning for doing so – "posting swapped in after my approval; out of scope (Ashby)") prior to re-instating anything, I successfully added information about this event to my own decision history. When the gate prevented me undoing my refusal using a byte-for-byte identical restore, it also worked correctly. Returning a file to its previous state does not constitute making a new decision. Only my new ‘yes’ (after refusal) caused the gate to open.

Whilst my second ‘yes’ may appear to be a new decision, it in fact relates to the same fingerprint as my first ‘yes’ (approved eight minutes previously). And/or I did/ did not re-examine the four postings before entering my second ‘yes’. So largely, my second approval is based upon my initial approval. Again, whilst the system can’t recognise how thoroughly I checked information at the first stage (only that nothing had changed), the gate performed an automatic check (re-setting all four responses to 200) which enabled my second approval to be more than simply a replication of my initial approval.

Although the issue relates to the message rather than the process, I still regard it as a valid point to note. Whilst investigating an event, people may look at the log and wrongly assume that the substituted postings were approved (which is precisely what the gate is designed to prevent). The message should display "your latest decision (refused)". Likewise, whilst the gate correctly disregarded the preserved fingerprint information, this information remained un-updated and continues to appear in the file in a ‘legitimate’ format.


===== FILE: claims/GRAPH.md =====
# Claim-to-evidence graph

Generated by `scripts/claim_graph.py` from `claims/claims.json`. Each claim in the final report is traced to a record; the script opens the record and compares the value.

| # | claim | record → path | expected | in the record | status |
|---|---|---|---|---|---|
| C1 | The 2026-12-13 run evaluated 558 postings | `out/proposals/20261213T135509Z.json` → `counts/evaluated` | 558 | 558  | **supported** |
| C2 | It skipped 99.3% of them | `out/proposals/20261213T135509Z.json` → `counts/skip_rate` | 0.9928 | 0.9928  | **supported** |
| C3 | 4 postings reached the shortlist | `out/proposals/20261213T135509Z.json` → `counts/shortlist` | 4 | 4  | **supported** |
| C4 | Every shortlisted job was live (HTTP 200) at the final gate check | `out/controlled_failure/record.jsonl` → `6/live_now` | {'greenhouse:figma:5551686004': 'live', 'greenhouse:figma:6233040004': 'live', 'greenhouse:figma:6249978004': 'live', 'greenhouse:figma:5552549004': 'live'} | {'greenhouse:figma:5551686004': 'live', 'greenhouse:figma:6233040004': 'live', 'greenhouse:figma:6249978004': 'live', 'greenhouse:figma:5552549004': 'live'}  | **supported** |
| C5 | The approval on record is by Akshit Verma (the gate refuses decisions from anything without a terminal) | `out/approvals/20261213T135509Z.jsonl` → `0/by` | Akshit Verma | Akshit Verma  | **supported** |
| C6 | After the shortlist was changed, the gate answered no | `out/controlled_failure/record.jsonl` → `2/answer` | no | no  | **supported** |
| C7 | The gate recomputed the fingerprint instead of trusting the stored one | `out/controlled_failure/record.jsonl` → `2/fingerprint_now` | d9ae99c78dcf87d75d785843e599a5990b7edddb1c0b9f7ce79a2e092bd04750 | d9ae99c78dcf87d75d785843e599a5990b7edddb1c0b9f7ce79a2e092bd04750  | **supported** |
| C8 | After my refusal and re-approval, the gate cleared again | `out/controlled_failure/record.jsonl` → `6/answer` | cleared | cleared  | **supported** |
| C9 | The evaluation set (run 2) skipped 53% of what it evaluated | `out/eval/results_run2.json` → `skip_rate` | 0.5294 | 0.5294  | **supported** |
| C10 | 15 of 17 evaluation decisions matched my rules | `out/eval/results_run2.json` → `decisions_as_expected` | 15 | 15  | **supported** |
| C11 | All 16 component checks in the evaluation set passed | `out/eval/results_run2.json` → `components_passed` | 16 | 16  | **supported** |
| C12 | The pay on every shortlisted posting was checked against the posting's own text | `out/proposals/20261213T135509Z.json` → `shortlist/*/claims/pay/status` | ['verified', 'verified', 'verified', 'verified'] | ['verified', 'verified', 'verified', 'verified']  | **supported** |

```mermaid
graph LR
  C1["C1: The 2026-12-13 run evaluated 558 postings"] -->|supported| RC1["out/proposals/20261213T135509Z.json"]
  C2["C2: It skipped 99.3% of them"] -->|supported| RC2["out/proposals/20261213T135509Z.json"]
  C3["C3: 4 postings reached the shortlist"] -->|supported| RC3["out/proposals/20261213T135509Z.json"]
  C4["C4: Every shortlisted job was live (HTTP 200) at the f"] -->|supported| RC4["out/controlled_failure/record.jsonl"]
  C5["C5: The approval on record is by Akshit Verma (the gat"] -->|supported| RC5["out/approvals/20261213T135509Z.jsonl"]
  C6["C6: After the shortlist was changed, the gate answered"] -->|supported| RC6["out/controlled_failure/record.jsonl"]
  C7["C7: The gate recomputed the fingerprint instead of tru"] -->|supported| RC7["out/controlled_failure/record.jsonl"]
  C8["C8: After my refusal and re-approval, the gate cleared"] -->|supported| RC8["out/controlled_failure/record.jsonl"]
  C9["C9: The evaluation set (run 2) skipped 53% of what it "] -->|supported| RC9["out/eval/results_run2.json"]
  C10["C10: 15 of 17 evaluation decisions matched my rules"] -->|supported| RC10["out/eval/results_run2.json"]
  C11["C11: All 16 component checks in the evaluation set pass"] -->|supported| RC11["out/eval/results_run2.json"]
  C12["C12: The pay on every shortlisted posting was checked a"] -->|supported| RC12["out/proposals/20261213T135509Z.json"]
```

## Removed claims (orphans: no record supported them)

- **C13** "Using the agent saves me about two hours per search": orphan: no record measures time spent, with or without the agent; I never timed a search. Removed from the report.


===== FILE: packet/01-brief.md =====
# 01 · Brief

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**What the agent is.** A job-search agent for **Jack Spencer, a fictional persona** (a data engineer who needs visa sponsorship). It watches three public job boards, filters what it collects, checks every claim it makes about a posting against something other than its own reading, and ends with a **proposal**: a shortlist that a person must approve before anyone acts on it. It never applies, emails or logs in.

**Who it is for, and who decides.** The persona is fictional. The person accountable for acting on a shortlist is me: only I can approve one ([APPROVAL.md, section 2](../APPROVAL.md) <!-- says: "Only **Akshit Verma** can approve" -->).

**How it got here, one assignment at a time:**
- **JS1:** a contract written before code: what the agent reads, returns and refuses ([CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md) <!-- says: "## Refuses" -->).
- **JS2:** a bounded loop with a permission policy enforced in code ([GATE.md](../../js2-loop-tools-diff/GATE.md) <!-- says: "## 6. Permission policy (enforced in code, not in a prompt)" -->).
- **JS3:** a readable filter, an audit of what it rejected, and a tool server ([FILTER.md](../../js3-filter-tool-score/FILTER.md) <!-- says: "## 1. The filter rules" -->).
- **JS4:** a reviewed plan, an evidence matrix, and versioned memory ([PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "## 9. The counterexample from review that changed the plan" -->).
- **JS5 (this):** the approval gate, the register, and one supervised run ([README.md](../README.md) <!-- says: "Job-Search Agent 5" -->).


===== FILE: packet/02-data-boundary.md =====
# 02 · Data boundary

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**What crosses into the agent:** public job-board responses (Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`), fetched read-only over HTTPS from three allow-listed hosts ([agent5/policy.py](../agent5/policy.py) <!-- says: "ALLOWED_HOSTS = frozenset" -->), and one synthetic résumé ([data/resume_jack_spencer.json](../data/resume_jack_spencer.json) <!-- says: "jack.spencer@example.com" -->).

**What leaves the agent:** files under `out/` only (the permission policy refuses writes anywhere else, [GATE.md section 6](../../js2-loop-tools-diff/GATE.md) <!-- says: "**Writes:** only inside the output folder" -->), and the text of postings sent to Claude in tool-less sessions.

**What never crosses:** my real résumé, any credential, any message to an employer.

Every source and file, labeled public, synthetic or personal, with where it is kept, for how long and how it is deleted: [REGISTER.md](../REGISTER.md) <!-- says: "## Data" -->.


===== FILE: packet/03-action-surface-map.md =====
# 03 · Action-surface map

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

| Can do | How it is limited | Where |
|---|---|---|
| GET three public board APIs and per-posting URLs | allow-listed hosts, HTTPS, GET only; request, time and liveness budgets | [policy.py](../agent5/policy.py) <!-- says: "def check_request" --> |
| write files | only inside `out/` | [policy.py](../agent5/policy.py) <!-- says: "def check_write" --> |
| ask Claude to read a posting or write nothing else | fresh sessions with no tools (`--tools ""`), at most 15 per run | [claude.py](../agent5/claude.py) <!-- says: "--tools" --> |
| record an approval, refusal or deferral | **only from an interactive terminal, typed by me**; a process without a terminal (a script, Claude Code) is refused | [gate.py](../agent5/gate.py) <!-- says: "a decision must be typed by the approver in an interactive terminal" --> |

| Cannot do | Why |
|---|---|
| apply, email, message, log in, POST | no such code exists; any method other than GET is refused ([GATE.md section 6](../../js2-loop-tools-diff/GATE.md) <!-- says: "**Never:** apply, email, message, or log in." -->) |
| act on a shortlist I have not approved, or one that changed after my yes | the gate recomputes the fingerprint ([CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md) <!-- says: "**My prediction held:**" -->) |

The first action-surface comparison, and why the least autonomy that suffices was chosen: [JS1 ACTION_SURFACE.md](../../js1-contract-and-watch/ACTION_SURFACE.md) <!-- says: "## Choice: the least autonomy that suffices" -->. The tool server's own surface: [JS3 mcp/EVALUATION.md](../../js3-filter-tool-score/mcp/EVALUATION.md) <!-- says: "### What a compatible client is not entitled to" -->.


===== FILE: packet/04-plan.md =====
# 04 · Plan

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

The reviewed plan this run builds on is JS4's: steps with inputs, outputs and permissions, an acyclic and executable order, evidence on every edge, stop and refusal paths ([JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "## 3. Evidence on the edges (each a condition a stranger could test)" -->), changed by a reviewer's counterexample ([section 9](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "**C1, the lost update.**" -->).

JS5 adds one step after the shortlist: **the gate.** The run's order, cheap and certain checks first and Claude last ([agent5/run.py](../agent5/run.py) <!-- says: "Order (cheap and certain first, Claude last)" -->):
1. fetch the four boards (the JS2 loop and policy);
2. filter v1.2 on every posting; skip out of scope, not kept, outside the US;
3. live-check every remaining posting at its own URL;
4. Claude reads only the survivors; every claim is checked against the posting;
5. every posting gets one decision: skip, escalate, defer, refuse or eligible ([agent5/eligibility.py](../agent5/eligibility.py) <!-- says: "The order is fixed: skip, then escalate, then defer, then refuse, then eligible." -->);
6. the proposal and its fingerprint wait for me.


===== FILE: packet/05-gates.md =====
# 05 · Gates

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

| Gate | Who clears it | The rule | Record |
|---|---|---|---|
| **The approval gate** (JS5) | **me only** | APPROVAL.md section 2, in my words: "it should be live posting, and there shoud be no failed claims" ([APPROVAL.md](../APPROVAL.md) <!-- says: "## 2. The approval predicate" -->) | [out/approvals/](../out/approvals/20261213T135509Z.jsonl) <!-- says: "Akshit Verma" --> |
| not yet / someone else | the gate, by rule; then me, or the person it names | APPROVAL.md section 4 ([APPROVAL.md](../APPROVAL.md) <!-- says: "## 4. Refusal, deferral, escalation" -->) | in each proposal's `not_approvable` |
| the permission policy (JS2) | code; changed only by me | [GATE.md](../../js2-loop-tools-diff/GATE.md) <!-- says: "## 6. Permission policy (enforced in code, not in a prompt)" --> | refusals in run traces |
| the filter (JS3) | code; changed only by a dated entry after measuring | [FILTER.md](../../js3-filter-tool-score/FILTER.md) <!-- says: "## 6. What changes the filter" --> | FILTER.md section 7 |
| the plan (JS4) | me, after review | [PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "## 8. The review" --> | PLAN.md section 8 |

**Cleared on 2026-12-13, in my own terminal:** approve 14:02:12 UTC, refuse (of the changed proposal) 14:09:15, approve 14:10:12. Fingerprints and reasons are in the approval log above.


===== FILE: packet/06-premortem.md =====
# 06 · Premortem

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**JS5's controlled failure:** predicted before it was triggered, caught by an independent check, recovered with my review: [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md) <!-- says: "## 1. The prediction (written and committed before the trigger)" -->. The prediction ("a posting I never reviewed, one the agent should have skipped, ends up on the list I approved") held, and the fingerprint comparison caught it.

**JS4's premortem:** the lost update on shared notes, predicted in the plan, triggered with two real processes ([JS4 TWO_WORKERS.md](../../js4-plan-evidence-memory/TWO_WORKERS.md) <!-- says: "## The premortem: predicted, then triggered on purpose" -->).

**What both show:** the failure I predicted was real, and in JS4 the design meant to prevent it would itself have caused it, until a reviewer's counterexample changed the plan.


===== FILE: packet/07-evidence.md =====
# 07 · Evidence

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

- **Every claim the agent makes about a posting, and the check that is not its generator:** [JS4 EVIDENCE_MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE_MATRIX.md) <!-- says: "## Every claim the agent makes about a posting that I would rely on" -->. JS5 uses the same checks, with a v2 sponsorship rule after four false friends found on real postings ([agent5/eligibility.py](../agent5/eligibility.py) <!-- says: "Sponsorship mentions, v2" -->).
- **The evaluation set that tried to embarrass the proposal:** 17 cases, 53% skipped, 15 of 17 decisions as my rules say, 16 of 16 component checks passed, 18 repeated Claude readings of the sponsorship fooling cases all matching the source ([out/eval/results_run2.json](../out/eval/results_run2.json) <!-- says: "decisions_as_expected" -->).
- **Every number in the final report, traced to its record:** [claims/GRAPH.md](../claims/GRAPH.md) <!-- says: "## Removed claims (orphans: no record supported them)" -->.
- **Memory that says only what it observed, and postings memory called live that were gone:** [JS4 memory report](../../js4-plan-evidence-memory/out/memory/REPORT.md) <!-- says: "## Fresh is not true" -->.


===== FILE: packet/08-artifact.md =====
# 08 · Artifact

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**The artifact is the approved proposal:** [out/proposals/20261213T135509Z.json](../out/proposals/20261213T135509Z.json) <!-- says: "0.9928" -->, fingerprint `7f111bc95efb701f…`, expiring 2026-12-23.

| # | Posting | Score | Live | Pay (from the posting) | Sponsorship |
|---|---|---|---|---|---|
| 1 | Software Engineer - Data Infrastructure (Figma) | 15 | 200 | $153,000 — $376,000 | does not say |
| 2 | Data & Integration Engineer, Business Systems (Figma) | 14 | 200 | $153,000 — $296,000 | does not say |
| 3 | Technical Operations & Insights Analyst (Figma) | 6 | 200 | $140,000 — $245,000 | does not say |
| 4 | Software Engineer - Distributed Systems (Figma) | 5 | 200 | $153,000 — $376,000 | does not say |

It is a proposal, not an application: the agent hands me four links, and I decide what to do with each.


===== FILE: packet/09-audit-note.md =====
# 09 · Audit note and Gap Account

> **Written by me.** The reviewer's reply is saved unchanged in `review/`.

## My prediction (before the review): what will a reviewer find?

A reviewer will ask how much of the decision making was done by me. (Something which the TA also pointed out in JS4.) Whilst I have used verbatim my ‘controlled failure’ prediction (from the choices given by Claude), decisions (both in APPROVAL.md and in the register) are my own – even when Claude wrote them. Again however, it is difficult to check this solely from looking at the packet.

## The reviewer and the findings

_(filled after the review: who reviewed, when, what they were given; each finding as they wrote it)_

## My judgment of each finding: genuine or false positive, and why

____________

## The Gap Account: what a reviewer of that kind could never reach

____________


===== FILE: packet/10-transfer-reflection.md =====
# 10 · Transfer reflection and the decision

> **Written by me.**

## The decision, for my own use of this agent: ship, narrow, defer, or stop

____________

## The reasons, from the record

____________

## One task I will hand to an agent more readily after this work

____________

## One task I will keep practicing myself

____________


===== FILE: packet/LINKS.md =====
# Packet links, checked

Generated by `scripts/check_links.py`. Earlier assignments resolved in `C:/Users/Akshit Verma/PromptEngr/info-7375-course/fall-2026/akshit-v` (the class repo, as posted); this assignment's files in this folder.

| doc:line | link | target | must say | result |
|---|---|---|---|---|
| 01-brief.md:7 | APPROVAL.md, section 2 | `../APPROVAL.md` | "Only **Akshit Verma** can approve" | ok |
| 01-brief.md:10 | CONTRACT.md | `../../js1-contract-and-watch/CONTRACT.md` | "## Refuses" | ok |
| 01-brief.md:11 | GATE.md | `../../js2-loop-tools-diff/GATE.md` | "## 6. Permission policy (enforced in code, not in a prompt)" | ok |
| 01-brief.md:12 | FILTER.md | `../../js3-filter-tool-score/FILTER.md` | "## 1. The filter rules" | ok |
| 01-brief.md:13 | PLAN.md | `../../js4-plan-evidence-memory/PLAN.md` | "## 9. The counterexample from review that changed the plan" | ok |
| 01-brief.md:14 | README.md | `../README.md` | "Job-Search Agent 5" | ok |
| 02-data-boundary.md:5 | agent5/policy.py | `../agent5/policy.py` | "ALLOWED_HOSTS = frozenset" | ok |
| 02-data-boundary.md:5 | data/resume_jack_spencer.json | `../data/resume_jack_spencer.json` | "jack.spencer@example.com" | ok |
| 02-data-boundary.md:7 | GATE.md section 6 | `../../js2-loop-tools-diff/GATE.md` | "**Writes:** only inside the output folder" | ok |
| 02-data-boundary.md:11 | REGISTER.md | `../REGISTER.md` | "## Data" | ok |
| 03-action-surface-map.md:7 | policy.py | `../agent5/policy.py` | "def check_request" | ok |
| 03-action-surface-map.md:8 | policy.py | `../agent5/policy.py` | "def check_write" | ok |
| 03-action-surface-map.md:9 | claude.py | `../agent5/claude.py` | "--tools" | ok |
| 03-action-surface-map.md:10 | gate.py | `../agent5/gate.py` | "a decision must be typed by the approver in an interactive terminal" | ok |
| 03-action-surface-map.md:14 | GATE.md section 6 | `../../js2-loop-tools-diff/GATE.md` | "**Never:** apply, email, message, or log in." | ok |
| 03-action-surface-map.md:15 | CONTROLLED_FAILURE.md | `../CONTROLLED_FAILURE.md` | "**My prediction held:**" | ok |
| 03-action-surface-map.md:17 | JS1 ACTION_SURFACE.md | `../../js1-contract-and-watch/ACTION_SURFACE.md` | "## Choice: the least autonomy that suffices" | ok |
| 03-action-surface-map.md:17 | JS3 mcp/EVALUATION.md | `../../js3-filter-tool-score/mcp/EVALUATION.md` | "### What a compatible client is not entitled to" | ok |
| 04-plan.md:5 | JS4 PLAN.md | `../../js4-plan-evidence-memory/PLAN.md` | "## 3. Evidence on the edges (each a condition a stranger could test)" | ok |
| 04-plan.md:5 | section 9 | `../../js4-plan-evidence-memory/PLAN.md` | "**C1, the lost update.**" | ok |
| 04-plan.md:7 | agent5/run.py | `../agent5/run.py` | "Order (cheap and certain first, Claude last)" | ok |
| 04-plan.md:12 | agent5/eligibility.py | `../agent5/eligibility.py` | "The order is fixed: skip, then escalate, then defer, then refuse, then eligible." | ok |
| 05-gates.md:7 | APPROVAL.md | `../APPROVAL.md` | "## 2. The approval predicate" | ok |
| 05-gates.md:7 | out/approvals/ | `../out/approvals/20261213T135509Z.jsonl` | "Akshit Verma" | ok |
| 05-gates.md:8 | APPROVAL.md | `../APPROVAL.md` | "## 4. Refusal, deferral, escalation" | ok |
| 05-gates.md:9 | GATE.md | `../../js2-loop-tools-diff/GATE.md` | "## 6. Permission policy (enforced in code, not in a prompt)" | ok |
| 05-gates.md:10 | FILTER.md | `../../js3-filter-tool-score/FILTER.md` | "## 6. What changes the filter" | ok |
| 05-gates.md:11 | PLAN.md | `../../js4-plan-evidence-memory/PLAN.md` | "## 8. The review" | ok |
| 06-premortem.md:5 | CONTROLLED_FAILURE.md | `../CONTROLLED_FAILURE.md` | "## 1. The prediction (written and committed before the trigger)" | ok |
| 06-premortem.md:7 | JS4 TWO_WORKERS.md | `../../js4-plan-evidence-memory/TWO_WORKERS.md` | "## The premortem: predicted, then triggered on purpose" | ok |
| 07-evidence.md:5 | JS4 EVIDENCE_MATRIX.md | `../../js4-plan-evidence-memory/EVIDENCE_MATRIX.md` | "## Every claim the agent makes about a posting that I would rely on" | ok |
| 07-evidence.md:5 | agent5/eligibility.py | `../agent5/eligibility.py` | "Sponsorship mentions, v2" | ok |
| 07-evidence.md:6 | out/eval/results_run2.json | `../out/eval/results_run2.json` | "decisions_as_expected" | ok |
| 07-evidence.md:7 | claims/GRAPH.md | `../claims/GRAPH.md` | "## Removed claims (orphans: no record supported them)" | ok |
| 07-evidence.md:8 | JS4 memory report | `../../js4-plan-evidence-memory/out/memory/REPORT.md` | "## Fresh is not true" | ok |
| 08-artifact.md:5 | out/proposals/20261213T135509Z.json | `../out/proposals/20261213T135509Z.json` | "0.9928" | ok |

**36 of 36 links say what they claim.**
