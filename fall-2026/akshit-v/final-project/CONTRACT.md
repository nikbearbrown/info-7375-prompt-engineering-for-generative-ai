# CONTRACT — SponsorScout v1

> **Who wrote what.** Every rule in this file is written by Akshit Verma. Claude Code added the headings, the questions in *italics*, and the boxes marked **[Claude Code] Facts** (on 2026-12-16). Those boxes hold measured facts with their sources and make no decisions. Code and tests are written **from** this contract, after it is signed. A rule changes only through a dated amendment at the end.

> I wrote this contract. On 2026-12-19 I asked Claude Code to review my draft; it flagged issues and recommended options, and I decided on each one and made the changes myself.

**Status:** SIGNED by Akshit Verma on 2026-12-19 (see Signature).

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

**Terms**
- **R (recent filing):** an LCA case that meets all of these:
  - its `EMPLOYER_NAME` equals the 80 Days company name after cleaning punctuation and removing endings (Inc, LLC, Corp, Co, Ltd, LP, Holdings…) (G2, Q6);
  - its `VISA_CLASS` is H-1B (2026-12-19);
  - its status is Certified or Certified - Withdrawn (F2);
  - its decision date is within 3 months back from the newest decision date in the data (F1).
- **H (80 Days data history):** the company's `top_job_titles_sponsored` passes the title rule (G8).
- **B (board):** a job board I approved at G1.
- **Title rule:** the title contains "data" plus engineer, analyst or scientist, or is a Business Intelligence Engineer or Business Analyst title (G4). Titles with Senior, Staff, Lead, Principal, Manager or Director are excluded (G3).
- **Qualifying posting:** a posting that meets all of these:
  - it's on B and was saved in stage 1 of this run (§8);
  - it passes the title rule;
  - it states no years, or asks for a minimum of 2 years or fewer (G3);
  - its location doesn't match any entry on the excluded-location list in Jack's persona file (2026-12-19);
  - it isn't excluded by the sponsorship or citizenship rule (G6).
- **P:** at least one qualifying posting.

**Rules, checked in this order (the first that applies decides):**

| # | Situation | Verdict | From |
|---|---|---|---|
| 1 | A stage-1 fetch failed for this company's board, or the LLM's second opinion disagrees with the code on any posting | MANUAL-CHECK | Option B; F6 |
| 2 | P, and (R or H) | APPLY-TAILOR | Option B; F7; G1 (iii) |
| 3 | B has postings that would qualify except that every one is excluded by the sponsorship/citizenship rule (postings that fail the title, seniority, years or location rules are ignored) | SKIP | Q9; G5; 2026-12-19: "No, the unrelated ones shouldn't count" |
| 4 | No P, and R | NETWORK | Option B; section 1 |
| 5 | No P, and no R | MANUAL-CHECK | G1 (iii) |
| 6 | P, but neither R nor H | MANUAL-CHECK | OPEN-1, answered 2026-12-19: "APPLY-TAILOR"; changed by me on 2026-12-19, before signing, to MANUAL-CHECK |
| 7 | R, but no approved board at all (none found or all refused) | NETWORK | OPEN-2, answered 2026-12-19: "That's waht I want, it should be added in the network" |

Rules 1–5 and 7 stand as written (2026-12-19: "keep rules 1–7"). On 2026-12-19, before signing, I changed rule 6 from APPLY-TAILOR to MANUAL-CHECK. Now APPLY-TAILOR always needs a recent filing or 80 Days data history, which matches what the verdict means for Jack below.

| Verdict | What it means for Jack (in my words) |
|---|---|
| APPLY-TAILOR | A qualifying entry-level data job in an allowed location is open right now on a board I approved, and the employer has a recent H-1B filing or a sponsorship history in data roles. Jack should read the evidence card, tailor his résumé to that posting and apply himself. It doesn't promise sponsorship. |
| NETWORK | Nothing qualifying is open right now, but the employer filed for an H-1B recently. Jack should reach out to people who work there, such as alumni, and keep watching the board. SponsorScout never contacts anyone for him. |
| MANUAL-CHECK | SponsorScout couldn't decide safely. A fetch failed, or the LLM disagreed with the code, or there's no recent filing and no qualifying posting, or there's a qualifying posting but no recent filing and no data history. Jack should check the company's careers page himself before deciding. This is not a "no". |
| SKIP | Every relevant posting says the company won't sponsor or requires U.S. citizenship. Jack shouldn't spend time applying there for now. The next run can change this. |

**Every verdict shows its evidence:**
- the LCA case number, visa class, status and decision date;
- the 80 Days `top_job_titles_sponsored` entry that passes the title rule, whenever present;
- the board URL and the SHA-256 of the saved response;
- the posting title, its location, and the quote that passed or failed each rule, with any email address or phone number shown as [email removed] or [phone removed];
- for MANUAL-CHECK, the rule that sent it there and the LLM's disagreement if there was one;
- the Form D date and amount, or "funding: not checked", which only sets the order of the NETWORK list (G7).

Every verdict prints this line:

"A past filing shows this employer filed for a role on a given date; a live posting shows a job was open when fetched. Neither means it will sponsor or hire you now." (option 1, suggested by Claude Code, chosen by me)

---

## 4. The person and the persona

Jack Spencer is fictional. He's a pre-OPT MS student on F-1, graduating in December 2026, with no work experience listed, looking for entry-level data roles at employers that will sponsor an H-1B. SponsorScout reads these fields from his persona file:

- **Target roles:** the title rule in §3.1.
- **Seniority exclusions:** Senior, Staff, Lead, Principal, Manager, Director.
- **Experience limit:** a posting counts if it states no years, or asks for a minimum of 2 years or fewer.
- **`"needs_sponsorship": true`:** this field is added to the persona fixture. The code reads only this field to decide that the sponsorship and citizenship exclusion applies. It never interprets the free-text visa note.
- **Excluded locations:** the persona's list of non-U.S. locations (Bengaluru, London, Toronto and the others it names). A posting whose location matches any entry on the list, ignoring case, doesn't qualify. The location is shown on every evidence card.
- **Graduation date and OPT status:** used only at G0.

**Known limit:** the excluded-location list doesn't name every non-U.S. place, so a non-U.S. posting whose location isn't on the list can still qualify. This is one of my deliberate failure cases in `tests/CASES.md`.

**G0 runs before stage 1 and stops the run before anything is fetched if:**
- the persona file is missing or doesn't parse;
- `needs_sponsorship` is missing or isn't `true`;
- the excluded-location list is missing;
- his OPT end date is already in the past (the expired-OPT fixture must stop here);
- I refuse or defer at G0.

Stage 3 checks that the persona file's SHA-256 still matches the one approved at G0.

No real person's data is ever used as the persona.

---

## 5. Gates: what a person approves, refuses or defers

| Gate | Approver sees | Approve means | Refuse means | Defer means |
|---|---|---|---|---|
| G0 Persona | The persona file, its SHA-256, and Jack's timeline (graduation date, OPT status, `needs_sponsorship`, excluded locations) | The run starts with exactly that file | The run stops and nothing is fetched | The run doesn't start, and nothing is recorded as approved |
| G1 Board belongs to company | Company name, 80 Days website, proposed board URL, which ATS, the company name in the API response if there is one, the number of postings ("empty board" if zero), sample posting titles, whether the board came from an LLM alias, and the evidence SHA-256 | The board becomes an approved board (B) for this company | The board is never used for this company, and the company counts as having no board | The board isn't used this run and is shown again next run. The company counts as having no board this run, and its card says "board pending" |

**G1 is stage 2 of a run (§8).** It shows only responses saved in stage 1 and makes no network request. A board I haven't decided when I leave stage 2 counts as deferred.

**The G1 evidence SHA-256 covers the board URL together with the saved raw response.** In the film, every empty board had the same hash, so the gate couldn't prove which board I had opened. Including the URL in the hash fixes that.

**No verdict gate.** SponsorScout never acts on a verdict; Jack does. So the human gates sit where a wrong call would corrupt the evidence: the persona (G0) and the identity of each board (G1). Every board an LLM alias turns up still goes through G1 like any other. I make every gate decision myself in a real terminal. Claude never records one. No gate can be decided through the MCP server or in replay mode.

**No G1 decision from the film (23 Nov 2026) carries over.** Three reasons:
- 31 of its 44 decisions were recorded by Claude at my instruction;
- the film's resolver never checked for an interactive terminal;
- the empty boards shared one SHA-256.

All 44 of those boards are decided again at G1, by me, in a real terminal, during this run.

**An approval is invalid if any of these is true:**
- the SHA-256 I typed with the decision doesn't match the evidence SHA-256;
- the evidence file changed on disk after I decided;
- the decision wasn't made in an interactive terminal (stdin and stdout must both be a TTY);
- the decision refers to another run's evidence;
- the persona file changed after G0 was approved.

An invalid approval counts as no approval.

**Not checked by code: who is at the keyboard.** Every decision must be mine, made by me at that terminal. Code can only check that the terminal is interactive, not that I'm the one typing, so this rule rests on my word. It's listed under "not checked" in my sign-off.

---

## 6. Tools and permissions (to be enforced in code)

**Each stage has its own allow-list, enforced in code:**

| Stage | Network (HTTP GET only) | LLM | Gates |
|---|---|---|---|
| G0 | none | none | G0 |
| 1 Fetch | `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` | `claude -p` for alias suggestions | none |
| 2 Decide | none | none | G1 |
| 3 Verdict | `efts.sec.gov`; `www.sec.gov`, only for paths under `/Archives/edgar/` | `claude -p` for second opinions | none |
| Replay | none | none | none |

- **Never reached:**
  - **`dol.gov`.** I download the DOL files myself in a browser.
  - **Any host, path, method, LLM call or gate a stage's allow-list doesn't name.** It's refused in code before it happens, logged, and stops that stage (§8).
- **`claude -p`** always runs with no tools.
- **The MCP server** runs locally over stdio, reads only `out/runs/`, and has no network access.
- **EDGAR use:**
  - Form D is looked up only in stage 3, and only for companies whose verdict is NETWORK, since funding only orders that list.
  - If `SEC_USER_AGENT` isn't set, SponsorScout makes no SEC request at all, and each NETWORK card shows "funding: not checked". The verdicts are identical with or without it.
- **Rate limits:** at most 10 requests per second across both SEC hosts. At least one second between requests to the same job-board host.
- **Writes:** SponsorScout and its scripts write only under `out/`. `data/raw/` is read-only. The held-out list, my labels and the audit list are copied into `eval/` and committed by me.
- **Credentials:** SponsorScout never logs in, never stores cookies and uses no credentials. The only secret is my contact in `SEC_USER_AGENT`. It never appears in code, logs, output, commits or the zip.
- **Never:** apply to a job, fill in or submit a form, send an email or message, or contact anyone.

### Personal data

- **LCA extract:** it keeps only `CASE_NUMBER`, `CASE_STATUS`, `DECISION_DATE`, `VISA_CLASS`, `EMPLOYER_NAME`, `JOB_TITLE`, `SOC_TITLE`, `WAGE_RATE_OF_PAY_FROM`, `WAGE_UNIT_OF_PAY`, `WORKSITE_CITY` and `WORKSITE_STATE`. Every person's name, email, phone number and address is dropped.
- **Raw board and SEC responses:** saved byte for byte, exactly as the companies and the SEC published them. They have to stay unchanged, because G1 approvals and replay are bound to their SHA-256. They're public postings and public filings.
- **SponsorScout's own outputs:** extracts, evidence cards, run logs, LLM inputs and outputs, and MCP responses never repeat a contact detail.
  - Any email address or phone number taken from a posting is replaced with [email removed] or [phone removed].
  - The posting text sent to the LLM is the saved posting with this masking applied, so the LLM never sees or repeats a contact detail.
  - A scan of these outputs fails the build if any email or phone pattern gets through.

### The MCP server (my D5)

The MCP server is read-only. It's built after the core is evaluated, and it gives an MCP client a way to read finished runs.

| Tool | What it returns |
|---|---|
| `list_runs` | Run IDs, dates and stop reasons from `out/runs/` |
| `list_verdicts(run_id)` | Each company's verdict for that run |
| `get_evidence_card(run_id, company)` | The saved evidence card for one company |
| `get_run_log(run_id)` | The saved run log |

**It never:**
- decides or records a gate;
- starts a run or a replay;
- fetches anything from the network;
- calls the LLM;
- writes, changes or deletes a file;
- reads outside `out/runs/`;
- returns raw board responses.

A test checks that it exposes no tool beyond these four, and that every response equals the saved file it came from.

### Memory and state

These persist between runs:
- **in `out/state/`:** my G1 decisions (each with the board URL, evidence SHA-256, decision, time, and the TTY check result), the list of deferred boards, and the run logs;
- **committed in `eval/`:** the held-out list, my held-out labels and the audit list, each with its SHA-256.

**Each run's folder, `out/runs/<run-id>/`, holds everything that run used and made:**
- the raw board and SEC responses with their SHA-256s;
- the 80 Days rows and LCA extract rows for the run's companies;
- the masked LLM inputs and the LLM outputs;
- the verdicts, the evidence cards and the run log.

At the start of every stage, each stored G1 decision is re-hashed against its evidence file, and any mismatch voids it (§5). The LLM keeps no memory between calls. The folder of the final evaluation run is committed, so replay can rebuild it.

---

## 7. The LLM's jobs (my D4)

| Job | What it returns | The check that does not trust it |
|---|---|---|
| Brand-alias suggestions (D4a), stage 1 | Up to 5 candidate brand names or slugs for each company with no board found under its own name. Companies are sent in batches of about 10 per call. | The resolver tries each one against the real board API. A board found that way goes to G1 with its saved raw response, labeled "from LLM alias", and I decide. An alias is never evidence for a verdict. |
| Second opinion on postings (D4b), stage 3 | One call per company, covering all of its postings that pass the title and seniority rules. For each posting: qualifies yes or no, a one-line reason, and the exact words from the posting it relied on. | The code rule decides. The SHA-256 of each posting text sent to the LLM must match the masked text built from the saved posting. If the LLM's yes or no differs from the code's on any posting, that's a disagreement, and the company goes to MANUAL-CHECK (rule 1). |

**For a second-opinion call, these also count as a disagreement:**
- the cited words don't appear exactly in the masked posting text;
- a posting that was sent is missing from the answer;
- the output doesn't parse;
- the call times out (120 seconds).

**The LLM never:**
- decides a verdict;
- approves or refuses a gate;
- writes files;
- reaches the network;
- sees any LCA data or any unmasked contact detail.

Replay uses the saved LLM outputs and makes no LLM call.

---

## 8. Budget and stop conditions

### Run stages

A run has three stages, each with its own command. G0 comes first.

1. **Fetch.**
   - Runs the canary, resolves the boards (including alias suggestions), and fetches every proposed board's postings.
   - Saves each raw response with its SHA-256.
   - Touches no gate.
2. **Decide.**
   - G1 runs in my real terminal, using only the responses saved in stage 1.
   - It makes no network request and no LLM call.
   - Each decision is bound to the board URL plus that saved response, and boards I don't decide stay pending.
3. **Verdict.**
   - Reads only the saved stage-1 responses, my G1 decisions and the run's LCA and 80 Days rows, and makes no board request.
   - Runs the second-opinion LLM calls and the Form D lookups for NETWORK companies.
   - Builds the verdicts and evidence cards.

**For the held-out set, the order is:**
1. stage 1 on the 30;
2. stage 2, my G1 decisions;
3. I label the postings from those same saved responses and commit the labels with their SHA-256;
4. only then, stage 3.

My labels and SponsorScout's verdicts judge exactly the same postings, and the labels provably come first.

**Replay mode** rebuilds every verdict from a committed run's saved evidence, with no network, no LLM and no gates. It reruns stage 3's rules on the saved responses, the saved LLM outputs, the saved Form D responses and my committed G1 decisions. Any mismatch in a SHA-256 or a verdict is a failure. Replay is what the stranger runs. It's also what lets an independent reviewer trace each signal without a live run or making G1 decisions they can't legitimately make.

### Budget

These limits cover stages 1 and 3 combined, counting only machine time:
- at most 1,500 HTTP requests;
- at most 120 LLM calls;
- at most 90 minutes.

Time spent in G0 or stage 2 waiting for me doesn't count, because waiting for me isn't the machine working. A full run covers about 150 companies (the 123 plus the 30 held-out), with about 20–40 minutes of LLM time and about 10 minutes of HTTP.

### Canary

At the start of stage 1, SponsorScout fetches:
- one known-good board each on Greenhouse, Lever and Ashby, fixed in `config/canary.json`;
- one slug that must return 404.

The canary passes if:
- each known board returns HTTP 200 with the expected JSON structure (Greenhouse: a `jobs` list; Lever: a list; Ashby: a `jobs` list), even if the list is empty;
- the fake slug returns 404.

If it fails, the API has changed, and stage 1 stops before any company is processed.

### Stop reasons

Each stage stops for exactly one of these reasons, and the run log records it.

**G0:**
- **g0-stopped:** I refused or deferred, or a G0 check failed.

**Stage 1:**
- **done:** every company was resolved and every proposed board's response was saved;
- **budget-requests, budget-llm or budget-time:** a limit was reached;
- **upstream-errors:** 5 errors in a row (5xx, 429 or timeout) from one host, after one back-off and retry each;
- **canary-failed:** the canary check failed;
- **permission-denied:** something tried to do what stage 1's allow-list doesn't name.

**Stage 2:**
- **done:** every proposed board was decided;
- **stopped-by-me:** I left the gate. Undecided boards stay pending.

**Stage 3:**
- **done:** every company in the run has a verdict;
- **budget-requests, budget-llm or budget-time:** a limit was reached;
- **upstream-errors:** 5 errors in a row from an SEC host, after one back-off and retry each;
- **permission-denied:** something tried to do what stage 3's allow-list doesn't name;
- **evidence-mismatch:** a saved response or the persona file no longer matches its recorded SHA-256;
- **labels-missing:** this is a held-out run and the committed labels or their SHA-256 aren't there.

**Replay:**
- **done:** every SHA-256 and every verdict matches;
- **replay-mismatch:** any SHA-256 or verdict differs.

On any stop other than done, the companies already finished keep their verdicts. The ones not reached are listed as "not reached", with the stop reason, and are never given a verdict. A stop is never "the model said it was done."

---

## 9. What "working" means: evaluation and pass lines

**Pass line:** I keep "at least 9 in 10 APPLY verdicts right" on the held-out set.
- **"Right"** means the posting behind the APPLY-TAILOR verdict meets all of these, judged against my hand labels:
  - it's real;
  - it's on the company's own board;
  - it passes the title, seniority, years and location rules;
  - it has no sponsorship or citizenship exclusion.
- **Too few APPLY verdicts:** if the held-out set gives fewer than 10, the result is "cannot judge", never a pass.
- **What I report:** the count, the proportion, and a 95% Wilson interval.

**Two more measures. Neither replaces the pass line:**
- **Company-level agreement:** my labels against SponsorScout's verdicts across all held-out companies and all four verdicts, as a confusion table.
- **Posting-level agreement:** my qualifies-yes/no label for each held-out posting against the code's decision, with a 95% Wilson interval. There are many more postings than companies, so this measure has enough data even when the pass line gets "cannot judge".

**Coverage** is reported separately, as observed coverage. It's how many of the 123 companies have an approved board (16 → 50 in the film; this run's number is reported as measured) and how many got each verdict. Coverage says how much SponsorScout could look at. It says nothing about whether its verdicts are right.

**SponsorScout does not work if any of these happen:**
- APPLY precision on the held-out set is below 9 in 10;
- any verdict's evidence can't be traced to its dated filing, board URL and SHA-256;
- replay of the committed evaluation run gives any SHA-256 or verdict mismatch;
- any APPLY-TAILOR comes from a board I didn't approve at G1;
- any APPLY-TAILOR has a location on the persona's excluded-location list;
- any person's name, email or phone number appears in LCA-derived data or in SponsorScout's own outputs (extracts, evidence cards, run logs, LLM inputs and outputs, MCP responses). Raw board and SEC responses are saved exactly as published and aren't covered by this rule;
- the controlled failure isn't caught by its independent check.

**The MCP server** is built after this evaluation and isn't part of the pass line. Its own tests (§6) must pass before it ships.

### Held-out set (drawn before any tuning)

- **Pool:** the 30,369-row 80 Days CSV, minus the 123 companies from Assignment 1.
- **Filter:**
  - `top_job_titles_sponsored` passes the §3.1 title rule;
  - `website` isn't empty;
  - the company has at least one H-1B filing with status Certified or Certified - Withdrawn in the FY2026 Q4 file.

  The filing condition makes it likely that held-out companies are active sponsors. APPLY-TAILOR is rare (the film's prototype gave 2 out of 123), and the pass line needs 10 to be judged.
- **Size:** 30, the top of D3.
- **Seed:** 7375.
- **How it's drawn:** a script draws the set, and the list and its SHA-256 are committed before any rule is tuned.
- **Labeling (following the held-out order in §8):**
  1. Stage 1 runs on the 30.
  2. I make their G1 decisions in stage 2.
  3. From those same saved responses, I label every held-out company by hand: the verdict it should get, and for each posting whether it qualifies.
  4. I commit the labels with their SHA-256.
  5. Only then does stage 3 run.

  No rule changes after the labels are committed.
- **Development data only:** the 123 companies and the fixtures in `tests/CASES.md`. They're never used to report the pass line.

### What the sample can and cannot show

- **Rules 5 and 6 aren't tested on held-out data.** Every held-out company has a recent filing, so rules 5 and 6 (no filing) are tested only on the development set and fixtures.
- **It's one snapshot.** The held-out results come from one run's saved responses on one day. Postings open and close, so they show how SponsorScout did on that day's boards, not on every day's.
- **The intervals are wide.** With 30 companies, the company-level intervals are wide, and a pass shows only that the rules worked on this sample.
- **Some non-U.S. postings can slip through.** The excluded-location list is incomplete, so a non-U.S. posting whose location isn't on the list can pass, and the held-out set may not contain one.
- **No measure says whether an employer will actually sponsor Jack.**

### Unresolved audit sample

- **Pool:** the companies among the 123 that are still without an approved board after this run, including after the alias step. It isn't the film's fixed list of 67, because the audit has to estimate what this SponsorScout misses.
- **Sample:** 20 drawn at random with seed 7375, or all of them if fewer than 20 remain. The list and its SHA-256 are committed before I start checking.
- **Check:** for each one, I search for the company's careers page by hand and record whether it has a Greenhouse, Lever or Ashby board SponsorScout missed, with the URL as evidence.
- **Report:** missed boards out of the number checked, a 95% Wilson interval, and that interval scaled to the full unresolved pool as the estimated number of missed boards.

---

## 10. Out of scope

SponsorScout v1 won't do any of these, even if asked:

- apply to a job, or fill in or submit any form;
- contact anyone, by email, LinkedIn or any other channel;
- log in to any site;
- scrape LinkedIn, Indeed, Glassdoor or any site whose terms forbid it;
- download DOL files by script;
- write or tailor résumés or cover letters (APPLY-TAILOR tells Jack to tailor; he does it);
- judge Jack's chances, give approval odds, or predict whether an employer will sponsor in the future;
- give legal, visa or immigration advice;
- check job sites other than the Greenhouse, Lever and Ashby public APIs;
- rank by location or salary, or filter by salary (the only location filter is the persona's non-U.S. exclusion list);
- count E-3, H-1B1 or any filing other than H-1B as a recent filing;
- edit or redact a saved raw board or SEC response;
- use any real person's data, résumé or contacts;
- let the MCP server or replay mode decide a gate, fetch from the network, call the LLM or write anything outside `out/`.

---

## Signature

Signed by : Akshit Verma on 12/19/2026

>

## Amendments (dated)

2026-12-19: Stage 2 can also end with permission-denied. This happens when a decision is attempted outside an interactive terminal, and then no decision is recorded (TC-39).

- **2026-12-20 (§6, and every place in §8 and §9 that says I commit the labels):** Claude Code makes every commit in this repository in my git identity, at my request, including the held-out list, my labels and the audit list. I still make the labels myself, save the CSVs, and ask for each commit. This doesn't change the order things happened in. But "the labels came first" now rests on commit times, which can be set by hand, rather than on proof, so 07 says "by commit time".

- **2026-12-20 (§5):** A G1 decision matches its evidence if what I type is at least the first 12 characters of the evidence SHA-256. That still ties my decision to the evidence shown on screen. The decision record stores the full SHA-256, so any later change to the evidence still voids the approval. I accept that this is weaker than typing all 64 characters. I'm amending the contract rather than the code, because changing the code now would void all 84 live-3 decisions.

- **2026-12-20 (§8):** G0 can also end with `done`, meaning I approved the persona and the run continues to stage 1. It's the first line of live-3's run log, at 2026-12-20T04:33:26Z.

- **2026-12-20 (§5, correcting the §5 amendment above):** My earlier §5 amendment says that changing the code to require all 64 characters "would void all 84 live-3 decisions". That's wrong. Claude Code gave me that figure, and when I checked it against out/state/g1_decisions.jsonl, it didn't hold. The file has 85 live-3 records for 84 boards, one board decided twice. 81 were typed as the full 64-character SHA-256. Only 4 were typed as a 12-character prefix, all of them approvals made at the start of the sitting (05:30–05:33 UTC): FIGMA INC (held-out), CELLANOME INC, KIKOFF INC and MULLIGAN FUNDING LLC. A code change would void those 4 approvals, not all 84. They would most likely stay NETWORK, under rule 7 instead of rule 4, but I haven't rerun it to confirm. Figma's 152 postings would also drop off an approved board. Figma is held-out and my only held-out disagreement, so the evaluated run would change after my labels were committed, and replay of the committed run would no longer match. I still amend rather than change the code, now for this reason. The prefix rule stays as the earlier amendment states it: a typed prefix of at least 12 characters counts as a match.
