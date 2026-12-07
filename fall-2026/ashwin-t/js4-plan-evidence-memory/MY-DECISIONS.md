# My decisions, in my own words: Ashwin Thankachan

Claude Code wrote only the questions in this file (2026-12-01; on 2026-12-06, before Ashwin answered Part A, it added A7 and updated A6's date, `8ca54f30` and `26face7d`, and later added the B3 question, `65c09358`). Every answer is mine, typed by me. Short answers
are fine. Each part is committed **before** the event it is about, and the commit order is the evidence.
Answer in plain sentences; don't paste AI text here.

---

## Part A: the plan, before the first live run (PLAN.md gate)

*Commit before running `python3 -m agent4 run`.*

**Answered by Ashwin in chat on 2026-12-06** and pasted here unchanged by Claude Code. Before writing them, Ashwin had Claude Code's factual context for each question (`review/2026-12-06-context-for-part-A.md`). Claude Code declined to draft the answers.

A1. In one or two sentences: what is one run of my agent for, and what does it never do?

> I want each run to show relevant jobs for Supriya, what changed since the previous observation, and the evidence behind those results. The agent can collect and report information, but saving memory needs my approval, and it must never apply, email, message or log in.

A2. Budgets: the plan allows 12 requests and 120 seconds per run. Why are those enough, or too few, for two boards
plus rechecks? Who may change them, and what would make me change them?

> I would keep the 12-request and 120-second limits because they cover the two boards, the planned checks and bounded retries without letting the run continue indefinitely. I accept that only two postings get individual liveness checks; everything else must say “observed-only.” Any budget change needs a recorded reason.

A3. Stop or continue: name one situation where the agent must stop and propose nothing, and one where it
continues but marks a claim as unknown. Why is each the right call?

> I would stop without an approvable proposal if configuration, state or notes are invalid, or if the after-render audit fails. Missing pay, unclear sponsorship or an unverified liveness claim should stay unknown without stopping the whole report. For a failed board, I would preserve its previous records and allow a checked update for the healthy board, as explained in A7.

A4. The counterexample that changed the plan: which one do I choose (R1 report pay, R6 replay backwards, or R7
truncated list), and what exactly would have gone wrong without the change?

> I choose R1 as the counterexample because checking a claim before rendering does not catch a mistake introduced while writing the report. The change is to audit the actual rendered report before approval, so a source value of $150,000 cannot become $160,000 and still appear verified.

A5. The review: for at least three of R1–R11, say in my own words why I accept or reject it. Is there any I
would have argued with?

> I accept the proposed changes for R1–R11 because each addresses a specific gap in the report checks, shared notes, locking, evidence, replay order or approval process. R6 still needs implementation and testing. The existing tests were written and run by Claude; I am accepting the design changes here, not claiming I personally performed those tests.

*Added 2026-12-06 (about 21:55 ET), after the live run and after Claude Code's end-to-end check pointed out that A5 asks for at least three criticisms with reasons; written by Ashwin in chat and pasted unchanged. The answer above is kept as committed in `5a97c11d`.*

> * R1 — accept: Checking claims before rendering misses errors introduced in the report itself. The final displayed amounts need checking before approval.
> * R6 — accept: Comparing older responses against newer memory could reverse the meaning of new and missing postings. Seeded observations must run oldest to newest, separately from live memory.
> * R11 — accept: Undefined filter inputs and approval records leave important behavior unclear. Pinning the filter and binding approval to exact hashes makes the run reproducible and prevents approval from applying to changed files.

A6. Two days: it is now 2026-12-06, the extended deadline day, so only one live day is possible. What do I use as the
second observation, and how is it labeled so nobody mistakes it for a live change? (PLAN §7 allows a seeded
second run.)

> I choose the saved November 9 responses as the first observation and the later live snapshot as the second, replayed in a separate seeded memory. This covers both boards and keeps source dates in chronological order. The report must clearly say SEEDED, and the replay must not change live memory.

A7. If one board fails during a real run (timeout, error, truncated list) and the other board is fine: should the
run still save memory for the healthy board, keeping the failed board's old records unchanged and reporting the
failure, or should it save nothing at all? PLAN v2 §5 currently says save nothing. In JS2 the TA took a point off
because no real run could ever save state. What do I decide, and why?

> I choose to allow the healthy board’s update after my approval while keeping the failed board’s previous records unchanged. Otherwise, one repeatedly failing board could prevent memory from advancing, as happened in JS2. The report and memory must show each board’s own last successful observation time, and the run must remain labeled partial.

---

## Part B: my own premortem, before a second trigger

*Commit before the trigger runs. The first premortem (PREMORTEM.md P1–P4) was written by Claude Code, so it
does not count as mine.*

B1. Which failure do I want to trigger? Pick one:

- (a) two seen-state proposals made from the same memory revision, using today's real run;
- (b) the two-watcher race again, on today's live responses;
- (c) something else I name.

B2. Before it runs: what exactly do I predict will happen (which writes succeed, which are rejected, which
revision the file ends at), and what will my design **not** catch?

**Answered by Ashwin in chat on 2026-12-06**, after the first live run and before any second trigger existed, and
pasted here unchanged by Claude Code (B1 and B2 together, as he sent them). This is his second version. His first
version and Claude Code's rubric feedback on it, which named gaps but drafted no wording, are in
`review/2026-12-06-part-B-first-draft-and-feedback.md`.

> B1. I choose the two-watcher race using the December 6 saved live responses. Start with empty notes at revision 0 in a separate directory labeled SEEDED. Leave my live memory unchanged. This repeats the earlier race mechanism on newer data; it is not a new failure mechanism.
>
> B2.
>
> 1. With the protected version, I expect one watcher to commit first. The other should receive either stale-write rejection or lock-busy, depending on timing. After rereading and rebasing, it should commit successfully. Neither update should be lost.
> 2. The protected notes should finish at revision 2 with both boards’ updates. In the deliberately wrong version, with both watchers writing from the same starting snapshot, I predict both writes will report success but the final notes will retain only one board’s update. I do not predict which board wins.
> 3. I will check the worker logs for starting revisions, commit results, stale-write or lock-busy events, and the rebase. I will compare the final notes with both expected board updates. The protected prediction fails if either update is missing or the final revision is not 2. The wrong-version prediction fails if both updates survive.
> 4. Even if the protection works, it cannot establish that the postings are accurate. Bad source data, a shared parsing bug or an incorrect claim can still enter a valid update. The two watchers use common code, so they are not independent checks of truth.

B3. After the trigger (`premortem/trigger-2026-12-06-ashwin/`, run by me, commit `6f5f5ee0`): for each
prediction in B2, did it hold or not, and what did the design do and not do? Point to the file or log line.

**Answered by Ashwin in chat on 2026-12-06**, after the trigger, and pasted here unchanged by Claude Code. Claude
Code then checked each factual statement against the trigger files and found no mismatch.

> 1. The protected-write prediction held. Klaviyo committed revision 1. HubSpot was rejected as stale, reread the notes, rebased once and committed revision 2. The worker logs under `premortem/trigger-2026-12-06-ashwin/design/` record that sequence. No lock-busy event occurred, so this run demonstrated the stale-write path only.
> 2. Both final-state predictions held. The protected `design/shared/notes.json` ended at revision 2 with 131 Klaviyo postings and 63 HubSpot postings. The deliberately wrong `wrong-version/shared/notes.json` ended at revision 1 with only HubSpot’s 63 postings. Both wrong-version workers reported success, but Klaviyo’s update was lost.
> 3. Neither failure condition occurred for the protected version. Both updates survived and the final revision was 2. The wrong-version logs show both workers overwriting from revision 0 to 1, which explains why successful exit codes alone were not enough.
> 4. The design prevented a lost update in this seeded race. It did not prove that the posting data or claims were correct, that the watchers were independent, or that every possible race is handled. This run did not exercise lock-busy or crash recovery. The evidence supports the shared-notes revision protection for this scenario; it does not establish current job availability.

---

## Part C: hand checks, after the live run

*Write the "expected" column before opening the source.*

C1. Pick two shortlisted postings from the run's `report.md`. For each one, open its job page in a browser and
compare the pay and location with the report. Write what I found.

C2. Pick one posting the report says is gone (an HTTP 404 recheck). Open its URL. What did I see?

**Answered by Ashwin in chat on 2026-12-06** (C1 and C2 together, from his own browser checks at the time he states),
pasted here unchanged by Claude Code. Claude Code gave him only the run's saved values and the URLs from the raw data
beforehand; it did not open these pages and cannot verify what he saw.

> Date/time checked: December 6, 2026, 8:03 p.m. EST (December 7, 2026, 01:03 UTC).
> C1. Two posting checks
> Only one posting passed the shortlist filter. I checked that posting and a non-shortlisted HubSpot posting as a comparison.
> Klaviyo 8041054003 — shortlisted
> The posting and embedded application form loaded.
>
> * Title: Software Engineer, Conversational Products & Agent Workflows.
> * Location: Boston, MA. The application asks about coming into the Boston office five times per week.
> * Pay: $116,000–$174,000 USD, labeled “Base Pay Range For US Locations.” No Boston-specific range is separately stated. The posting does not explicitly say annual or per year for base pay. “Annual” refers to the cash bonus plan; “years” refers to required experience.
> * Sponsorship: The application form asks whether the applicant currently has legal work authorization and needs immigration sponsorship now or in the future. Its footnote includes F-1 Form I-983 and F-1 I-20 endorsements in its definition of sponsorship. These questions do not establish whether Klaviyo offers sponsorship for this role.
>
> The title, location and pay match the saved report. The base-pay unit remains unstated. The agent reported no sponsorship wording found, but the application form contains related questions. That shows a coverage limit: the saved result does not describe all wording on the full application page.
> HubSpot 5986119 — non-shortlisted comparison
> The URL loaded a HubSpot error page saying “Not found” and “The page you are looking for does not exist.”
> I could not confirm the title, location, pay or sponsorship wording from that page. The saved individual API recheck returned HTTP 200, but my browser check showed an unavailable job page. These are different endpoints and observations. The API result alone does not establish that the public job page is usable.
> C2. Remembered posting now absent — Klaviyo 7517734003
> The API URL displayed:
> `{"status":404,"error":"Job not found"}`
> This agrees with the saved 404 recheck. It establishes that the checked endpoint did not return the posting at that time. It does not explain why the posting disappeared or prove that the position was filled.

---

## Part D: which checks count as independent (evidence matrix)

For each claim, answer yes or no, and why: does the check fail differently from whatever produced the claim?

**Answered by Ashwin in chat on 2026-12-06**, after the live run and the three planted-error demos, and pasted here
unchanged by Claude Code. Before writing, Ashwin had `EVIDENCE.md` §1 (mechanisms and results, no independence
judgments). The check for each claim: still live = separate per-job request; new = set recomputation from the memory
snapshot; location and remote = raw location field read without the producer's parser; sponsorship = quote found in
the raw text; pay = amounts, unit and currency checked against the range's own sentence in the raw text.

**D1.**

| Claim | Does the check fail differently? | Why |
|---|---|---|
| Still live | Yes, within limits. | A separate per-job request checks whether the posting is still listed instead of trusting the earlier collection. Both requests still depend on the same provider, so this does not prove the employer is actively hiring. |
| New | Yes, for new-to-memory. | Recomputing the difference from the saved memory snapshot can catch the producer marking an existing ID as new. It does not prove when the job was published, and incorrect IDs or an incomplete baseline can affect both. |
| Location | Yes, for field accuracy. | The checker reads the raw location field without the producer’s parser, so it can catch a normalization or reporting mistake. It cannot establish whether the employer’s location information is accurate. |
| Remote | Yes for checking the field; no for proving eligibility. | Reading the raw location can catch a report that changes the source wording. “Remote” alone does not establish that Supriya can work from Boston or anywhere in the US. |
| Sponsorship wording | Yes for quote presence; no for its meaning. | Finding the quote in the raw text can catch an invented quote. It does not establish that the quote supports a sponsorship conclusion. Missing wording stays insufficient. |
| Pay | Yes, within the checker’s limits. | A separate reader compares the displayed amounts, unit and currency with the source sentence. The final demo caught all seven planted errors. That does not make the check complete: nearby wording can still mislead it, and information in another sentence can cause a false alarm. |

*Question D2: why does deciding which check counts as independent stay with me and not with Claude?*

**D2.** Deciding which check counts as independent stays with me because different code does not automatically mean different failure modes. I need to consider what each check actually establishes, what it shares with the producer and what remains unchecked. Claude can explain the mechanism and run tests, but I am responsible for the evidence I accept and the claims I sign off on.

## Part E: the two watchers

E1. Are my two watchers independent? Same code, different boards: what does that make them, and what can't they
catch together?

**Answered by Ashwin in chat on 2026-12-06**, pasted here unchanged by Claude Code.

> The two watchers are not independent checks of truth. They collect different boards, but both use the same collection code, Greenhouse parser and provider API. Neither checks the other’s data, so a shared parser bug or provider problem could affect both.
>
> They run as threads during normal collection and separate processes in the race. That changes how they execute, not whether their evidence is independent.
>
> In the protected race, both updates survived at revision 2 after HubSpot’s stale write was rejected and rebased. In the wrong version, both workers reported success but Klaviyo’s update was lost. This demonstrates the update protection for that scenario; it does not prove the posting information is accurate.

## Part F: Frictional

Add dated entries to `FRICTIONAL.md` in my own words: what I tried, what surprised me, what I accepted, changed
or rejected from Claude, and what is still unresolved. Link commits or files.

**Done 2026-12-06:** my entry "December 6, 2026 — Checks, failures and changes" is in `FRICTIONAL.md`.

## Part G: sign-off

Filled in `SIGNOFF.md` last, after I run the tests myself.

**Done 2026-12-06:** `SIGNOFF.md`, after my own test run (`evidence/tests-run-by-ashwin-2026-12-06/`).
