# CONTRACT — SponsorScout v1

> **Who wrote what.** Every rule in this file is written by Akshit Verma. Claude Code added the headings, the questions in *italics*, and the boxes marked **[Claude Code] Facts** (on 2026-12-16). Those boxes hold measured facts with their sources and make no decisions. Code and tests are written **from** this contract, after it is signed. A rule changes only through a dated amendment at the end.

**Status:** NOT SIGNED. (Replace this line with your signature and date when you are done.)

---

## 1. Purpose

*In one or two sentences: who is SponsorScout for, and what does it decide for them? What does it not decide?*

>

---

## 2. Inputs and what each one may be used to say

> **[Claude Code] Facts**
> - **Sponsor pool.** `mapped_student_employment_targets_v3.csv` (80 Days to Stay, MIT License) has 30,369 rows. Its columns include `company_name`, `website`, `Total Approvals`, `Total Denials`, `top_job_titles_sponsored`, `latest_funding_date`. Your Assignment 1 run-2 picked **123** of these rows; 16 had a board mapped at G1 on 2026-10-03.
> - **DOL LCA disclosure data (your D1).** The files are listed at dol.gov/agencies/eta/foreign-labor/performance (read 2026-12-16):
>   - `LCA_Disclosure_Data_FY2026_Q1…Q4.xlsx` (under `dol.gov/media/`);
>   - `LCA_Disclosure_Data_FY2025_Q1…Q4.xlsx` (under `/sites/dolgov/files/ETA/oflc/pdfs/`);
>   - the record layout, `LCA_Record_Layout_FY2026_Q4.pdf`.
>
>   The page says: *"Each data set is cumulative for the fiscal year, containing unique records identified by the applicable OFLC case number."* So each fiscal year's Q4 file holds that whole year. The page also says: *"A small percentage of determinations may be subject to change in subsequent quarterly releases"* and *"Any typographical errors or other data anomalies … may be due to internal data entry or other external customer errors."* No file sizes are shown.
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

| Input | It may be used to say | It may never be used to say |
|---|---|---|
| 80 Days CSV row | | |
| DOL LCA case record | | |
| SEC Form D filing | | |
| Live ATS posting | | |
| LLM output | | |

---

## 3. The verdicts

*What are the verdicts? The prototype had APPLY-TAILOR / NETWORK / MANUAL-CHECK / SKIP. Keep, rename or change them. For each one, what must be true for SponsorScout to give it? Write each rule tightly enough that a test can check it.*

*The questions you need to answer:*
- *A **dated employer filing**: which LCA case statuses count (Certified only? Certified-Withdrawn?), and how recent must the decision date be?*
- *A **legal-entity match**: when is an LCA `EMPLOYER_NAME` the same company as the 80 Days row? Exact after normalising? A known alias? Same FEIN? What about subsidiaries?*
- *A **live posting**: what makes it count? Entry-level? Which roles? Who decides that, code or the LLM? What evidence must be shown?*
- *What if the signals disagree? For example, a live posting that says "no sponsorship".*

| Verdict | What it means for Jack | Rule (all conditions) |
|---|---|---|
| | | |
| | | |
| | | |
| | | |

*Every verdict must carry wording that reminds the reader: "a live posting and an earlier filing are different signals; neither promises present sponsorship or hiring". Write the exact wording SponsorScout must print:*

>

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
