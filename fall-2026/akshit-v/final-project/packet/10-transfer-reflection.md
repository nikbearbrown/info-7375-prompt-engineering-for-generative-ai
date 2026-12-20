# 10 · Transfer reflection and the decision

> Claude Code wrote the headings and the questions in *italics* (2026-12-20). Every answer under a heading is
> written by Akshit Verma.

## 1. The decision, for my own use of this agent: ship, narrow, defer, or stop

*Which one, and for what use exactly? If narrow: narrowed to what?*

**Narrow.** I'd use SponsorScout for two things:

- The NETWORK list: recent H-1B filers, each with a dated, traceable evidence card.
- A first pass over job boards: collect and save the postings I then read myself.

I wouldn't act on an APPLY-TAILOR verdict without checking the posting by hand. Its precision has never been measured on data I didn't develop on, and one of the three APPLY verdicts it did give was wrong. Every APPLY-TAILOR is a lead to check, not an instruction, until a held-out run can judge the pass line.

**Narrow.** I'd use SponsorScout for two things:

- The NETWORK list: recent H-1B filers, each with a dated, traceable evidence card.
- A first pass over job boards: collect and save the postings I then read myself.

I wouldn't act on an APPLY-TAILOR verdict without checking the posting by hand. Its precision has never been measured on data I didn't develop on, and one of the three APPLY verdicts it did give was wrong. Every APPLY-TAILOR is a lead to check, not an instruction, until a held-out run can judge the pass line.

## 2. The reasons, from the record

*Which results in [07 · Evidence](07-evidence.md) <!-- says: "## Held-out results (30 companies, 679 postings)" --> and
[09 · Audit note](09-audit-note.md) <!-- says: "## 2. What the misses tell me" --> support your decision, and which
argue against it? Cite the numbers you rely on.*

**What supports narrowing rather than stopping:**

- **The evidence chain holds.** Replay recomputed all 153 verdicts and gave done. The controlled failure was caught before any verdict was built, and the edited file was named.
- **The run stayed inside its budget and permissions.** It used 1,478 of 1,500 requests and 26 of 120 LLM calls, with no permission-denied stop.
- **The code doesn't qualify postings it shouldn't on held-out data.** Of 679 held-out postings, the code qualified none, and I labeled 677 as not qualifying.
- **The NETWORK list rests on dated filings.** 28 of the 30 held-out companies got NETWORK, each backed by a Certified H-1B filing from July to September 2026.

**What argues against shipping:**

- 0 held-out APPLY-TAILOR, so the pass line ("at least 9 in 10 right") couldn't be judged at all.
- Company agreement of 29 of 30 is weak evidence. Always guessing NETWORK would score 27 of 30.
- 3 APPLY-TAILOR in all 153 companies. One sends Jack to Tel Aviv, and one rests on 80 Days history alone.
- Coverage is limited. 54 of 123 development companies have an approved board. The audit estimates 11 to 42 boards missed among the other 69 (5 of 14 checked, Wilson [0.163, 0.612]).
- The LLM safety net never fired. 17 second opinions, 0 disagreements, so it never showed it can catch anything on real data.
- The request budget is nearly full. 1,478 of 1,500 at about 150 companies means this design won't scale much without changing the budget.

**What supports narrowing rather than stopping:**

- **The evidence chain holds.** Replay recomputed all 153 verdicts and gave done. The controlled failure was caught before any verdict was built, and the edited file was named.
- **The run stayed inside its budget and permissions.** It used 1,478 of 1,500 requests and 26 of 120 LLM calls, with no permission-denied stop.
- **The code doesn't qualify postings it shouldn't on held-out data.** Of 679 held-out postings, the code qualified none, and I labeled 677 as not qualifying.
- **The NETWORK list rests on dated filings.** 28 of the 30 held-out companies got NETWORK, each backed by a Certified H-1B filing from July to September 2026.

**What argues against shipping:**

- 0 held-out APPLY-TAILOR, so the pass line ("at least 9 in 10 right") couldn't be judged at all.
- Company agreement of 29 of 30 is weak evidence. Always guessing NETWORK would score 27 of 30.
- 3 APPLY-TAILOR in all 153 companies. One sends Jack to Tel Aviv, and one rests on 80 Days history alone.
- Coverage is limited. 54 of 123 development companies have an approved board. The audit estimates 11 to 42 boards missed among the other 69 (5 of 14 checked, Wilson [0.163, 0.612]).
- The LLM safety net never fired. 17 second opinions, 0 disagreements, so it never showed it can catch anything on real data.
- The request budget is nearly full. 1,478 of 1,500 at about 150 companies means this design won't scale much without changing the budget.

## 3. What I would change in a v2, and how I would test it first

*Which rule or step would you change (for example the title rule, the location list, legal-name matching, or how
G1 treats empty boards)? On which data would you test the change before trusting it, so the held-out set stays
untouched?*

**What I'd change:**

- **Location:** replace the exclusion list with a U.S.-only check. A posting qualifies only if its location is in the U.S. or is U.S. remote. This fixes the Tel Aviv case at its cause instead of adding Israel to a list.
- **Legal-name matching:** add a source that links legal names to brands, so ClickUp, EvolutionIQ and Stackline get proposed at all.
- **G1:** defer, don't refuse, when a board's name matches but it's empty, or when nothing ties it to the company (Coursera, Watershed).
- **The title rule:** I'd look again at "Applied Data Researcher" and "Security Scientist", but I wouldn't widen the rule just to match my two Figma labels.

**How I'd test it first, with the 30 held-out companies untouched:**

- **Fixtures:** TC-27 and a new Tel Aviv case must give "doesn't qualify".
- **The 123 development companies:** the three never-proposed brands from the audit are known answers, so the new matching must find them without finding wrong ones.
- **The audit's 14 checked companies:** the new matching is scored against the boards I found by hand.

Only then would I draw a new held-out set with a new seed, excluding both the 123 and the current 30. I'd make sure it's large enough, or filtered toward companies with open data postings, to give at least 10 APPLY verdicts. That's the only way the pass line can finally be judged.

**What I'd change:**

- **Location:** replace the exclusion list with a U.S.-only check. A posting qualifies only if its location is in the U.S. or is U.S. remote. This fixes the Tel Aviv case at its cause instead of adding Israel to a list.
- **Legal-name matching:** add a source that links legal names to brands, so ClickUp, EvolutionIQ and Stackline get proposed at all.
- **G1:** defer, don't refuse, when a board's name matches but it's empty, or when nothing ties it to the company (Coursera, Watershed).
- **The title rule:** I'd look again at "Applied Data Researcher" and "Security Scientist", but I wouldn't widen the rule just to match my two Figma labels.

**How I'd test it first, with the 30 held-out companies untouched:**

- **Fixtures:** TC-27 and a new Tel Aviv case must give "doesn't qualify".
- **The 123 development companies:** the three never-proposed brands from the audit are known answers, so the new matching must find them without finding wrong ones.
- **The audit's 14 checked companies:** the new matching is scored against the boards I found by hand.

Only then would I draw a new held-out set with a new seed, excluding both the 123 and the current 30. I'd make sure it's large enough, or filtered toward companies with open data postings, to give at least 10 APPLY verdicts. That's the only way the pass line can finally be judged.

## 4. One task I will hand to an agent more readily after this work

*What, and what in this project makes you trust an agent with it?*

**Collecting public records with a fingerprint on everything.** That means fetching board responses and filings, saving them byte for byte with their SHA-256, and rebuilding results from what was saved. I trust an agent with this now because the work checks itself:

- every file is hashed when it's fetched;
- replay recomputes every verdict from the saved files;
- when I edited one saved file on purpose, the run stopped and named the file before anything was built.

The agent can do the fetching, because it never has to be trusted about what it fetched.

**Collecting public records with a fingerprint on everything.** That means fetching board responses and filings, saving them byte for byte with their SHA-256, and rebuilding results from what was saved. I trust an agent with this now because the work checks itself:

- every file is hashed when it's fetched;
- replay recomputes every verdict from the saved files;
- when I edited one saved file on purpose, the run stopped and named the file before anything was built.

The agent can do the fetching, because it never has to be trusted about what it fetched.

## 5. One task I will keep practicing myself

*What, and why shouldn't an agent do it for you?*

**Judging the agent's work by hand:** writing the rules and the labels, and doing audits like the unresolved-company check.

My hand audit found ClickUp behind MANGO TECHNOLOGIES INC and Stackline behind FUELCOMM INC. Neither SponsorScout's name search nor its LLM alias step could make those connections. I found them by following apply links and looking up who a legal name belongs to, which is the kind of digging an agent skipped.

If an agent writes the rules and then also judges whether its answers were right, the evaluation only measures how well the agent agrees with itself. The rules, the labels and the audit are where an outside view comes into the project. If I hand them over too, nobody is checking the agent at all.
