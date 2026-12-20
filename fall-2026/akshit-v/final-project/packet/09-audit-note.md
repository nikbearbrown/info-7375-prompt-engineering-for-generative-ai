# 09 · Audit note

> Claude Code wrote the headings, the questions in *italics* and the "Facts" box at the end (2026-12-20). Every
> answer under a heading is written by Akshit Verma.

## 1. The unresolved audit: what I checked, and how

*How was the sample drawn, and when was it committed relative to your checking? For each company, what did you do
to look for a board? What counted as "missed", and why did you mark six as unknown rather than no?*

**The sample.** The pool was the 69 development companies that still had no approved board after live-3. I drew 20 of them with seed 7375. The draw and its SHA-256 were committed in 8c5eac1 (2026-12-20, 02:01 ET), before I checked any company. My results were committed in c384f9b (09:57 ET).

**How I checked each company:**

- I opened the company's website and its careers page, and followed the "Apply" links to see which system they lead to.
- When the website or name didn't lead anywhere, I looked up the legal name (BBB, Wellfound, VC job boards) to find the brand it trades under, then searched for that brand's board.
- I recorded the board URL as evidence for every "yes".

**What counted as missed:** a live Greenhouse, Lever or Ashby board that belongs to the company and that SponsorScout doesn't have as an approved board. It counts whether the board was never proposed or was proposed and refused at G1. A board on another system (Workday, JazzHR, Teamtailor) isn't a miss, because v1 only covers those three.

**Why six are unknown, not no.** For six companies the website didn't load, and two of them have no website in the 80 Days data at all. Without a working site, I couldn't confirm which company the legal name refers to. Saying "no board" would have been a guess. So I marked them unknown and left them out of the denominator.

**Result:**

- Missed boards: 5 of the 14 I could check. 95% Wilson [0.163, 0.612], which is about 11 to 42 across the 69 unresolved companies.
- Never proposed: 3 of the 14. 95% Wilson [0.076, 0.476], about 5 to 33.

## 2. What the misses tell me

*Three boards were never proposed, and all three companies file under a legal name unlike the brand. What does that
say about the exact-name rule and the alias step? Two boards were proposed and refused at G1: Watershed (41 postings
at fetch) and Coursera (0 postings at fetch). Why did you refuse each one at the time, and looking back, was each
refusal right?*

**The three that were never proposed:**

- MANGO TECHNOLOGIES INC is ClickUp, and its 80 Days website is wrong.
- DEEPFRAUD TECHNOLOGIES INC is EvolutionIQ, renamed in 2019.
- FUELCOMM INC is Stackline.

In all three, nothing in the legal name points to the brand. The resolver searches by name, so it had nothing to search with. The alias step didn't help either, because an LLM can't reliably guess that "FuelComm" is Stackline. This is the same weakness as the exact-name rule for filings (premortem row 3), seen from the board side: SponsorScout trusts names, and these companies' names don't describe them. Fixing it would need a legal-name-to-brand source, not better guessing. Until then, I report these as misses, not as a defect I can tune away.

**Watershed (refused, 41 postings).** At G1 the Ashby API gave no company name, and the 80 Days row for WATERSHED TECHNOLOGY INC has no website. So I had nothing tying the board to that legal name. The sample titles also included sales roles in Central and Northern Europe. I refused because I couldn't confirm it was the same company. Looking back, the audit makes it very likely that it was Watershed the climate-software company, so the refusal was probably wrong. Even then, I could only "assume" the link during the audit, so with what G1 showed, refusing was the cautious call. It cost little: Watershed got NETWORK through its recent filing (rule 7). I haven't checked whether any of its postings would have qualified.

**Coursera (refused, 0 postings).** The Greenhouse API name was "Coursera", an exact match, but the board was empty when it was fetched. An empty board shows nothing that proves it's the company's current board. Looking back, the refusal was wrong: the name matched, and the audit found data and ML roles on the same board later. An empty board isn't evidence against a match. It didn't change the verdict: with 0 postings and no recent filing, Coursera gets MANUAL-CHECK (rule 5) either way. But it lowered coverage and counted as a miss.

**What I take from both:** at G1 I refused when the evidence was thin. That protects against the childcare-centre kind of mistake, but it costs coverage. Next time, these are cases where defer is the right answer, not refuse.

## 3. Other findings a reviewer should see

*Which findings from the evaluation would you want a reviewer to see first, and what do you make of each? For
example: no held-out APPLY-TAILOR, so the pass line can't be judged; Figma's two postings that you judged right
for Jack but that the signed title rule rejects; the development APPLY-TAILOR for a posting in Tel Aviv.*

- **No held-out APPLY-TAILOR, so the pass line can't be judged.** The code qualified 0 of the 679 held-out postings, and every held-out company got NETWORK (28) or SKIP (2). Company agreement was 29 of 30, but always guessing NETWORK would score 27 of 30, so agreement says little. My main claim, "at least 9 in 10 APPLY verdicts right", is untested. I report that as the result, not as a pass.
- **Figma's two postings: my label against the signed title rule.** I labeled "Applied Data Researcher" and "Security Scientist" as right for Jack. The title rule rejects both, so Figma got NETWORK where I labeled APPLY-TAILOR. That's the only company-level disagreement. It shows the title rule is narrower than my own judgment of a data job (premortem row 5). It also shows my labels didn't simply copy the rules, which slightly weakens premortem row 16. I didn't change the rule, because it was fixed before the held-out draw.
- **A development APPLY-TAILOR in Tel Aviv.** HUMAN INC's APPLY-TAILOR rests on a posting in Tel Aviv, Israel, which isn't on Jack's excluded-location list. That's the known limit from TC-27, but on real data it's a wrong verdict: it would send Jack to a job he can't take. The location check passed only because it checks the list, not the country.
- **Few APPLY verdicts at all.** There were 3 APPLY-TAILOR verdicts in all 153 companies, all on development data (HUMAN, PINTEREST, SOCURE). One of them, HUMAN INC, is both the wrong Tel Aviv one and the one that rests on 80 Days history alone, which nothing in the evaluation checks.

## 4. The gap account: what this audit could never reach

*What could neither the audit nor the evaluation detect? Think about boards on ATSs other than Greenhouse, Lever and
Ashby, companies whose websites didn't load, postings that changed after the fetch, and whether any employer will
actually sponsor Jack.*

- **Other hiring systems.** Of the 14 companies I checked, at least 3 hire through other systems: Quantiphi (Workday), Talent Inc (JazzHR) and Treasure Data (a Teamtailor-style site). They count as "no" in my audit because v1 doesn't cover them, but Jack could still apply there. Neither the audit nor the evaluation measures how much of the job market sits outside Greenhouse, Lever and Ashby.
- **The six unknowns.** Their websites didn't load. They may be defunct, renamed, or simply blocking me. My miss rate is estimated from the 14 I could check, and it assumes the six are like the rest, which I can't show.
- **Wrong data in the source.** Mango's 80 Days website was wrong, and Treasure Data's domain was wrong. When the source points at the wrong place, SponsorScout and my audit both start from a wrong lead. I only caught these because I searched by hand.
- **Postings that changed after the fetch.** Everything was judged on the saved responses from one morning. A job closed or rewritten later is invisible to both the evaluation and the audit.
- **Positive decisions on held-out data.** With 0 held-out APPLY-TAILOR, nothing measured how often an APPLY is right on data I didn't develop on.
- **Whether any employer will actually sponsor Jack.** A recent filing, a sponsorship history and an open posting are all past or present signals. None of them shows that a company will sponsor Jack, and no audit of boards can reach that.

## 5. My decision on the audit

*Given what the audit found, what do you conclude about SponsorScout's coverage, and what, if anything, do you
change or report differently because of it?*

**What I conclude.** SponsorScout's coverage is real but incomplete. 54 of the 123 development companies ended up with an approved board, up from 50 in the film. But the audit estimates that 11 to 42 of the other 69 have a Greenhouse, Lever or Ashby board that SponsorScout doesn't have. So when a company has no approved board, that usually means "not found under the names tried", not "has no board". The misses come from two places:

- Name-based resolution (3 of the 5): the legal name says nothing about the brand.
- My own G1 refusals (2 of the 5): I refused when the evidence was thin.

Neither is a bug I can fix by tuning, and the rules are fixed now that the held-out set has been drawn and labeled.

**What I report differently:**

- I never report coverage on its own. Wherever coverage appears, in 07, the README and the demo, it reads: "54 of 123 with an approved board; an estimated 11 to 42 more boards missed among the other 69 (95% Wilson, 14 companies checked, 6 unknown)." Coverage still isn't correctness, and it's reported apart from APPLY precision.
- I say plainly what MANUAL-CHECK and NETWORK mean for a company with no approved board: Jack should look for its careers page himself. The audit shows that check often finds a board, so for these companies MANUAL-CHECK is a real instruction, not a formality.
- I record the Watershed and Coursera refusals as my errors in judgment at G1, not as SponsorScout errors.

**What I don't change:**

- I don't re-decide any live-3 board. Changing an approval now would change the evaluation run after the labels were committed and break replay.
- I don't widen the name rule or add new aliases for this submission.

---

## Facts (Claude Code, from the evaluation report and the run files)

- **Sample:** 20 of the 69 development companies without an approved board, seed 7375, committed in `8c5eac1`
  before checking ([eval/audit_companies.sha256](../eval/audit_companies.sha256) <!-- says: "0e691e6cd6065134389da6c021752f203767e7ec4aa56179cb5c644da7a1ecfe" -->).
  Akshit's checks: [eval/audit.csv](../eval/audit.csv) <!-- says: "website did not load" -->.
- **Result:** checked 14, unknown 6. Boards found that SponsorScout doesn't have: 5 of 14, Wilson [0.163, 0.612],
  about 11 to 42 across the 69. Never proposed in this run: 3 of 14, Wilson [0.076, 0.476], about 5 to 33
  ([report](../out/eval/live-3/report.md) <!-- says: "## Unresolved audit (CONTRACT §9)" -->).

| Company (legal name) | Board found by hand | Proposed in live-3 | G1 | Postings at fetch |
|---|---|---|---|---|
| MANGO TECHNOLOGIES INC | jobs.ashbyhq.com/clickup | no | | |
| DEEPFRAUD TECHNOLOGIES INC | job-boards.greenhouse.io/evolutioniq | no | | |
| FUELCOMM INC | job-boards.greenhouse.io/stackline | no | | |
| WATERSHED TECHNOLOGY INC | jobs.ashbyhq.com/watershed | yes | refuse | 41 |
| COURSERA INC | job-boards.greenhouse.io/coursera | yes | refuse | 0 |

- **Other findings:** held-out APPLY-TAILOR 0 (pass line cannot judge); company agreement 29 of 30 (FIGMA INC:
  labeled APPLY-TAILOR, verdict NETWORK); the two postings labeled as qualifying, "Applied Data Researcher" and
  "Security Scientist", both fail the title rule; development APPLY-TAILOR HUMAN INC rests on a posting in Tel Aviv,
  Israel, a wrong verdict through TC-27's known limit ([07 · Evidence](07-evidence.md) <!-- says: "## A wrong verdict on real data" -->).
