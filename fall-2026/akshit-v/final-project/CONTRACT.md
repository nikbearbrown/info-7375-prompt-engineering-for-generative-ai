# CONTRACT — SponsorScout v1

> **Who wrote what.** Every rule in this file is written by Akshit Verma. Claude Code added the headings, the questions in *italics*, and the boxes marked **[Claude Code] Facts** (on 2026-12-16). Those boxes hold measured facts with their sources and make no decisions. Code and tests are written **from** this contract, after it is signed. A rule changes only through a dated amendment at the end.

> I wrote this contract. On 2026-12-19 I asked Claude Code to review my draft; it flagged issues and recommended options, and I decided on each one and made the changes myself.

**Status:** NOT SIGNED.

---

## 1. Purpose

*In one or two sentences: who is SponsorScout for, and what does it decide for them? What does it not decide?*

SponsorScout is for international students looking for entry-level data jobs, who have a short visa clock and can only work for employers that sponsor. For each sponsor, it tells them whether to apply, network, check by hand, or skip, with the public record behind every answer. A strong sponsor with nothing open isn't dropped but goes on a networking list. It never applies, emails, or contacts anyone. Whether and how to act on a verdict, including approving each job board the resolver proposes, is the student's decision.

---

## 2. Inputs and what each one may be used to say

> **[Claude Code] Facts**
> - **Sponsor pool.** `mapped_student_employment_targets_v3.csv` (80 Days to Stay, MIT License) has 30,369 rows. Its columns include `company_name`, `website`, `Total Approvals`, `Total Denials`, `top_job_titles_sponsored`, `latest_funding_date`. Your Assignment 1 run-2 picked **123** of these rows; 16 had a board mapped at G1 on 2026-10-03.
> - **DOL LCA disclosure data (your D1).** The files are listed at dol.gov/agencies/eta/foreign-labor/performance (read 2026-12-16):
>   - `LCA_Disclosure_Data_FY2026_Q1…Q4.xlsx` (under `dol.gov/media/`);
>   - `LCA_Disclosure_Data_FY2025_Q1…Q4.xlsx` (under `/sites/dolgov/files/ETA/oflc/pdfs/`);
>   - the record layout, `LCA_Record_Layout_FY2026_Q4.pdf`.
>
>   The page says: *"Each data set is cumulative for the fiscal year, containing unique records identified by the applicable OFLC case number."* ~~So each fiscal year's Q4 file holds that whole year.~~ **Correction (2026-12-16, after measuring the downloaded files):** each Q4 file holds only July–September decisions (about 119,000 cases), not the whole year; see [data/PROVENANCE.md](data/PROVENANCE.md). The files also carry real people's contact names and emails. The page also says: *"A small percentage of determinations may be subject to change in subsequent quarterly releases"* and *"Any typographical errors or other data anomalies … may be due to internal data entry or other external customer errors."* No file sizes are shown.
> - **DOL blocks scripted downloads.** A script request to dol.gov got **HTTP 403 from Akamai** on 2026-12-16, even for headers only. So the code cannot fetch the files. Either you download them in a browser, or SponsorScout does not use DOL.
> - **SEC EDGAR (your D2).** The SEC's fair-access policy asks for a User-Agent with a name and contact email, and at most 10 requests per second. The contact goes in the env var `SEC_USER_AGENT` only.
> - **Job boards.** These are the public read-only APIs:
>   - Greenhouse: `boards-api.greenhouse.io/v1/boards/{slug}/jobs`; answers 404 if the board doesn't exist.
>   - Lever: `api.lever.co/v0/postings/{slug}`; gives no company name.
>   - Ashby: `api.ashbyhq.com/posting-api/job-board/{slug}`; gives no company name; the per-posting endpoint answers 401.
> - **Film results (2026-11-23).**
>   - 629 GETs: 38 proposed, 67 not found.
>   - At G1: 34 approved, 5 refused. Coverage went 16 → 50 of 123.
>   - Known failures:
>     - an unrelated company with the same name (refused at G1);
>     - Weight Watchers missed under its legal name (a false negative);
>     - five empty boards.

*For each input, what may SponsorScout say from it, and what may it never say from it? For example, does an LCA filing say the company "sponsors now"?*

### 2.1 The 80 Days to Stay CSV row
- **May say:** It lets SponsorScout say the company has sponsored H-1B workers before: how many approvals and denials it had, which job titles it sponsored most (which answers "has it sponsored data roles?"), and a website to start the board search from.
- **Never:** It must never be used to claim the company is sponsoring now, has an opening today, will sponsor this student, or sponsors entry-level roles. Past counts describe history, and an approval rate is not anyone's personal odds. The website is also only a lead: it doesn't prove which job board belongs to the company.

### 2.2 A DOL LCA case record
- **May say:** It lets SponsorScout say that on the decision date, this legal entity filed for a specific job title, at a stated wage and worksite, and got that case status.
- **Never:** It must never be used to claim the company "sponsors now" or will hire this student. A March 2026 LCA shows the company was filing for that one role in March. It doesn't show that the role is open today, that it was entry-level, or that it led to an approved H-1B. Many LCAs are for extensions or transfers of people already employed, and a certified LCA is only an early step, not a visa approval. The legal name may also differ from the brand name, so matching it to a company needs checking.

### 2.3 An SEC Form D filing
- **May say:** It lets SponsorScout say the company reported raising money, on a given date and for a given amount. This answers the "raised money recently?" check.
- **Never:** It must never be used to claim the company is hiring, sponsors visas, is financially healthy, or will spend the money on new staff. Funding is a signal, not a job or a sponsorship. A filing under a similar name also isn't proof it's the same company.

### 2.4 A live Greenhouse, Lever, or Ashby posting fetched today
- **May say:** It lets SponsorScout say an entry-level data job was open on that board when it was fetched, with its title and location. This answers the "is a job open today?" check.
- **Never:** It must never be used to claim the job sponsors visas, will still be open tomorrow, or belongs to the right company unless the student approved that board. The film shows five boards belonging to other companies, like a childcare center. The opposite also holds: no posting or no board found doesn't mean the company isn't hiring. The film had five approved but empty boards and 67 companies with no board under the names tried, which leads to "check by hand," not "skip."

### 2.5 Anything the LLM says
- **May say:** Its output can be used as a proposal. Suggested aliases are names worth trying when searching for boards, and a classification is a hint about whether a posting looks like an entry-level data role.
- **Never:** It must never be used as evidence for a verdict on its own. An LLM alias doesn't prove a board belongs to a company, a label doesn't prove a role is entry-level, and the LLM can't establish sponsorship or funding. Every verdict has to trace back to the public record, and the student approves or refuses each board based on the saved raw response.
- *Edit (2026-12-17):* two sentences of my original answer were deleted at my request. A fact check against the film's `review.md` and `decisions.json` showed both were wrong: the five wrong boards were picked out by Claude Code acting as operator, not by an LLM job inside SponsorScout, and Weight Watchers' "name-mismatch" came from the resolver's code name check, not the LLM. Nothing was added.

---

## 3. The verdicts

*What are the verdicts? The prototype had APPLY-TAILOR / NETWORK / MANUAL-CHECK / SKIP. Keep, rename or change them. For each one, what must be true for SponsorScout to give it? Write each rule tightly enough that a test can check it.*

*The questions you need to answer:*
- *A **dated employer filing**: which LCA case statuses count (Certified only? Certified-Withdrawn?), and how recent must the decision date be?*
- *A **legal-entity match**: when is an LCA `EMPLOYER_NAME` the same company as the 80 Days row? Exact after normalising? A known alias? Same FEIN? What about subsidiaries?*
- *A **live posting**: what makes it count? Entry-level? Which roles? Who decides that, code or the LLM? What evidence must be shown?*
- *What if the signals disagree? For example, a live posting that says "no sponsorship".*

**My answers (interview round 2, 2026-12-16, verbatim):**
- **Verdict names:** "Keep the same": APPLY-TAILOR / NETWORK / MANUAL-CHECK / SKIP.
- **Filing statuses:** "Take all 4 statuses, and lets keep within some number of months". (Both parts are settled in the follow-up answers below.)
- **Same company:** "Only an exact match after cleaning punctuation and "Inc/LLC"".
- **Which postings count:** "Job titles like Data Engineer, Junior Data Analyst, Data Integration Engineer, Business Engineer, Data Scientist, Data Adminsitrator, Database Analyst. Entry level should count like 0-2 yrs of work experience. The code rule should decide".
- **Signals that disagree:** "In that case, go with the posting. If it says "we do not sponsor" or "must be a US citizen" then its not a valid posting for the candidate looking for sponsored jobs".

**My follow-up answers (2026-12-17, verbatim):**
- **Window:** a filing counts only if its decision date is within 3 months back from the newest decision date in the data (option (a), suggested by Claude Code, chosen by me).
- **Statuses (amends "all 4" above):** "Leave Denied and Withdrawn, only take the other two statuses (Certified and Certified-Withdrawn)".
- **No exact name match:** "Company should get manual-check".
- **Titles:** "Any title containing them and relevant titles should be considered".
- **Years:** "If a posting says nothing about years - It still counts. 2-4 years counts as well".
- **The LLM on postings:** "It should also give a second opinion on postings, where it never decides, but a disagreement with the code sends the company to MANUAL-CHECK".
- **Another qualifying posting:** "If same company has another qualifying posting then it can be APPLY-TAILOR." On the exclusion phrases: "Phrases like an equal-opportunity line mentioning "citizenship" can be a false alarm."
- **Verdict scheme:** Option B (suggested by Claude Code, chosen by me) "because 80 Days history also has a good track of companies that provides sponsorship for students."
- **No exact name match vs Option B (G1):** option (iii) (suggested by Claude Code, chosen by me). A company with no match, a qualifying posting and 80 Days data history gets APPLY-TAILOR. A company with no match and no qualifying posting gets MANUAL-CHECK, never NETWORK or SKIP. "I would go with (iii) because the count for the number of sponsors go down and hence it won't be able to track the companies with precision."
- **Name endings (G2):** "the broader list with Corp, Co, Ltd, LP, Holdings and so on".
- **Title rule (G4):** "Title count should be by a word rule. Data + Engineer/Analyst/Scientist. Some exceptions that should be acceptable should be with words containing like Business Intelligence Engineer/ Business Analyst. Plain Data Anlyst does count. Ignore business engineer, I meant Business Intelligence Engineer."
- **Exclusion wording (G6):** "Yes": reuse the JS5 rule. A posting is excluded only when its wording denies sponsorship or *requires* U.S. citizenship; an equal-opportunity line that lists citizenship never excludes.
- **Experience and seniority (G3, amends my first G3 answer):** "(a) Keep Jack as he is". Jack is a pre-OPT MS student with no work experience listed. Titles with Senior, Staff, Lead, Principal, Manager or Director are excluded, as in his persona file. A posting counts if it states no years, or if the minimum years it asks for is 2 or fewer ("2-4" counts; "3+" does not).
- **Every posting excluded (G5):** "If every posting a company says "no sponsorship" then it could be skipped." Confirmed "Yes": SKIP, even if the company has a recent filing.
- **Funding (G7):** suggested by Claude Code, chosen by me: a Form D filing only sets the order of the NETWORK list and is shown on the evidence card with its date and amount; it never changes a verdict. "Go with the suggested one, because it would never change a verdict. I believe this is aligned with the project as well, so I would like to go with this option".
- **80 Days data history (G8):** "Yes": the company's `top_job_titles_sponsored` must match the same title rule as postings.

### 3.1 The verdict rules, assembled from my answers above

> **[Claude Code]** This section puts the answers above together into one rule set and invents no rule. Each line names the answer it comes from. Cells marked **OPEN** are cases my answers don't cover yet.

**Terms**
- **R (recent filing):** an LCA case whose `EMPLOYER_NAME` equals the 80 Days company name after cleaning punctuation and removing endings (Inc, LLC, Corp, Co, Ltd, LP, Holdings…) (G2, Q6); with status Certified or Certified - Withdrawn (F2); and a decision date within 3 months back from the newest decision date in the data (F1).
- **H (80 Days data history):** the company's `top_job_titles_sponsored` passes the title rule (G8).
- **B (board):** a job board I approved at G1.
- **Title rule:** the title contains "data" plus engineer, analyst or scientist, or is a Business Intelligence Engineer or Business Analyst title (G4). Titles with Senior, Staff, Lead, Principal, Manager or Director are excluded (G3).
- **Qualifying posting:** on B and fetched this run; passes the title rule; states no years, or asks for a minimum of 2 years or fewer (G3); and is not excluded by the sponsorship or citizenship rule (G6).
- **P:** at least one qualifying posting.

**Rules, checked in this order (the first that applies decides):**

| # | Situation | Verdict | From |
|---|---|---|---|
| 1 | A fetch failed for this company's board, or the LLM's second opinion disagrees with the code on any posting | MANUAL-CHECK | Option B; F6 |
| 2 | P, and (R or H) | APPLY-TAILOR | Option B; F7; G1 (iii) |
| 3 | B has postings that would qualify except that every one is excluded by the sponsorship/citizenship rule (postings that fail the title rule are ignored) | SKIP | Q9; G5; 2026-12-19: "No, the unrelated ones shouldn't count" |
| 4 | No P, and R | NETWORK | Option B; section 1 |
| 5 | No P, and no R | MANUAL-CHECK | G1 (iii) |
| 6 | P, but neither R nor H | APPLY-TAILOR | OPEN-1, answered 2026-12-19: "APPLY-TAILOR" |
| 7 | R, but no approved board at all (none found or all refused) | NETWORK | OPEN-2, answered 2026-12-19: "That's waht I want, it should be added in the network" |

Rules 1–7 above stand as written. (2026-12-19: "keep rules 1–7". My earlier draft of this column described a different rule set, so it was not used.)

Rule 6 kept knowingly (2026-12-19: "keep rule 6 as is"): with rule 6, the 80 Days data history (H) no longer changes any verdict. A qualifying posting always gives APPLY-TAILOR, and with no posting only R decides.

| Verdict | What it means for Jack (in my words) |
|---|---|
| APPLY-TAILOR | |
| NETWORK | |
| MANUAL-CHECK | |
| SKIP | |

*Every verdict shows its evidence: the LCA case number, status and decision date; the board URL and the SHA-256 of the saved response; the posting title and the quote that passed or failed each rule; and the Form D date and amount, which only sets the order of the NETWORK list (G7).*

*Every verdict must carry wording that reminds the reader: "a live posting and an earlier filing are different signals; neither promises present sponsorship or hiring". Write the exact wording SponsorScout must print:*

"A past filing shows this employer filed for a role on a given date; a live posting shows a job was open when fetched. Neither means it will sponsor or hire you now." (option 1, suggested by Claude Code, chosen by me)

---

## 4. The person and the persona

*Jack Spencer is fictional. What about him does SponsorScout use (OPT dates? degree? roles?), and what stops it at G0?*

>

---

## 5. Gates: what a person approves, refuses or defers

*For each gate, what does the approver see? What happens on approve, refuse and defer? What can never be approved without a person? (Starting points from your earlier work: G0 persona timeline, G1 board belongs to company, a verdict gate.)*

| Gate | Approver sees | Approve means | Refuse means | Defer means |
|---|---|---|---|---|
| | | | | |

*What makes an approval invalid? For example, the evidence changed after you saw it.*

>

---

## 6. Tools and permissions (to be enforced in code)

*Which hosts may SponsorScout reach, with which methods? Where may it write? What may it never do (send messages, apply, log in)?*

>

---

## 7. The LLM's jobs (your D4)

*What may the LLM do? What may it never do? What independent check catches it when it's wrong?*

| Job | What it returns | The check that does not trust it |
|---|---|---|
| | | |

---

## 8. Budget and stop conditions

*What are the budgets (requests, LLM calls, time)? What are the ways a run stops? A stop is never "the model said it was done".*

>

---

## 9. What "working" means: evaluation and pass lines

*Your pass line (2026-11-23): "at least 9 in 10 apply verdicts right" on a held-out set. Keep it or amend it here. Also answer these:*
- *How is coverage reported, apart from precision?*
- *How do you estimate the boards missed among the unresolved companies?*
- *What would make you say SponsorScout does **not** work?*

>

### Held-out set (drawn before any tuning)

*Which pool are they drawn from? (Not the 123.) What filter? How many? (D3: 25–30.) Which random seed? Pick a number. Who labels them, and before what?*

>

### Unresolved audit sample

*How many of the 67 not-found companies will you check by hand? How do you choose them?*

>

---

## 10. Out of scope

*What will SponsorScout v1 not do, even if asked?*

>

---

## Signature

*Write "I wrote the rules above and SponsorScout must meet them," your name and the date.*

>

## Amendments (dated)

_(none yet)_
