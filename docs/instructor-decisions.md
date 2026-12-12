# Instructor decisions before syllabus distribution

The supplied source has these unresolved items. They are preserved rather than silently rewritten:

1. Late penalty: the Grading Policies section says 10% per day; Due Dates and Late Work says 5% per day. Choose one and reconcile the provisions about prior communication, solution publication, and extensions.
2. Relative grading: the instructor has confirmed the [assignment-level Relative Quartile component](../prerequisites/relative-quartile.md) at 20 points out of 100 and provided the [AI policy](../prerequisites/ai-policy.md). The new rubric uses continuous bands 16–20, 10–15, 5–9, and 0–4 rather than literally multiplying the older five-point table. The source also defines course-level quartiles for students scoring at least 80%; clarify whether that separate rule still applies. Before grading, publish tie handling, small-group boundaries/rounding, comparison-group membership, and treatment of late work and resubmissions. These details were not supplied in the policy transcript.
3. Below-80 rule: the table starts at C+ for 78–79, while a separate sentence says students below 80 cannot earn higher than B-. Clarify whether B- is intended to have a range; none is listed.
4. Second required theory book: title and citation are absent. This repo provides the Python lab companion, but it does not invent the missing theory-book citation.
5. Bibliography: the first text has an ISBN placeholder. Supply a verified citation and distribution link.
6. Assignment structure confirmed: every 10 days, 100 points = 60 implementation + 10 Frictional + 10 GitHub version posting + 20 Relative Quartile. Existing exercises/quizzes are ungraded Assessments; explainers/Progress Reels are optional within comparative quality. Canvas must publish the schedule anchor, exact deadlines, assignment count/final cutoff, and covered Assessments for each cycle. No calendar dates or per-cycle scope have been invented.

Instructional adaptation already requested: Claude-only model use, Python-only implementations, from-scratch mechanisms in place of framework-dependent builds, and an explicit distinction between toy parameter training and Claude inference. The original broad AI-tool examples are superseded for this course's practical stack.


## 2026-11-16 exam-practice update

Nik requested five 10-point cases, each with five specific guiding questions, and ten 5-point multiple-answer items (50/50 total). Local current guides and standalone Claude Project practice prompt implement this. Historical practice papers/keys remain unchanged. The compact term list prioritizes prompting, agents, loops, generation and tools and says the inventory is still being narrowed; exact final topic coverage and exam duration are not inferred from this update. One synthetic full sample passed independent assistant-agent blind review (50/50 statement agreement and five case diagnoses/checks aligned). No live Claude test or general reliability guarantee is claimed.

## 2026-12-10 Course Blueprint pilot (draft only: `course.draft.json`)

Claude drafted the labs and assignments in `course.draft.json` without stopping, at Nik's request. Nothing here changes the published briefs or the syllabus. These need a decision:

1. **Check-level points.** Each Job-Search Agent brief gives points per part (for example 12 for "the loop"). The draft keeps every part total and splits each across three or four checks a TA can verify. The split is Claude's proposal.
2. **Language.** The five Job-Search Agent briefs say "Use any programming language you like." The instructional adaptation above says "Python-only implementations", and the syllabus-derived hand-in text said "the Python implementation". The draft says "your implementation" until this is settled.
3. **File name.** The syllabus says `LastName_FirstName_INFO7375_Assignment_#.zip`; the briefs say `LastName_FirstName_INFO7375_JS1.zip` and so on. The draft follows the briefs.
4. **Defaults to confirm.** Nothing is handed in at the end of an in-class lab. Generated slides show "INFO 7375 · Prompt Engineering for Generative AI" with no university name. The final-project summary was drafted from its page.
5. **Still open from the briefs.** Job-Search Agent 5 names the personal-brand tool Madison with "[Madison repository link: instructor to confirm]".
6. **Policies and term dates.** `syllabus-policies.md` holds headings only; the instructor writes each section. No term file was made, because the class meeting days and term dates are not in the repository.

## 2026-12-11 Spring 2027 schedule (draft: `terms/spring-2027/term.json`)

Built from the registrar's 2026–2027 calendar (classes Jan 13 to Apr 25; no classes Jan 18, Feb 15, Apr 19; spring break Mar 8–14) and the spring listing (CRN 35517, Mondays and Wednesdays 2:50–4:30 pm). These need a decision:

1. **Fifteen weeks, 24 class days.** The holidays fall on Mondays, so the term has 24 meetings, not 30. The draft gives each calendar week one course week. Weeks 1, 2, 6 and 15 each get one combined session (lecture and lab together), and weeks 13 and 14 share the week of April 12. Merging or cutting a week is the alternative.
2. **Due dates.** The schedule page computes each graded due date as the lab day plus ten days: Feb 6, Feb 27, Mar 27, Apr 17 and May 1. Job-Search Agent 5 then falls in finals week (Apr 26 to May 2). The five briefs still carry fall dates, and the final project's spring date is not set.
3. **Course title.** The spring listing says "ST: Prompt Engr & Agentic AI"; the course files say "Prompt Engineering for Generative AI".

## 2026-12-11 Policy drafts (`syllabus-policies.md`)

Every `[NEEDS HUMAN INPUT]` marker stays, so gate C5 still waits on you. Under each one sits a collapsed draft copied unchanged from `docs/original-syllabus.txt`, with its line numbers, so you can edit instead of write. Two things to settle while you do:

1. **Late work.** The fall syllabus says 5% per day under "Due Dates and Late Work Policy" (line 206) and 10% per day under "Grading Policies" (line 167). The draft quotes the 5% block and flags the conflict.
2. **Attendance.** The registrar lists CRN 35517 as Traditional (in person) in Boston, so the on-ground attendance wording in the draft applies.

## 2026-12-11 Lab rehearsal (`course.draft.json`)

Claude ran all 15 labs offline against the case files, the lesson programs and the engine at `522711d`. These are agent runs, not dry runs: no `lab.dry_run` was written, and every step that needs a Claude session, a student's judgement or you in a role was left for a person. Every number that could be recomputed matched after the fixes.

**Fixed, to make the text match the files:** the persona's skill list (labs 1 and 3: MSSQL, Fluent Bit and Jenkins were missing); lab 3 now creates its run folder before listing it; lab 4's edge case removes the résumé fields (emptying them passes the check); lab 5's allow-list has six hosts, not three; lab 6's `review()` adds "out of scope" rather than returning it; lab 11's word count splits on whitespace (194); lab 15's packet files must use the table's names. Every lab's tools line now gives the two commands that fetch the engine at `522711d`, which no page gave before. Lab 1 step 5 shows how to call a lesson function from the course root, and the host fallback gives the path from the course root.

**For you:**

1. **The run record's "why" lines don't add up to its scores.** `fixtures/job-search-agent/airbnb-second-run-2026-09-16.json` is a byte-for-byte copy of the engine's own example record. It lists the title's +3.0 twice and leaves out the +0.5 skill line, so 7818982's lines sum to 8.5 while its score is 6.0. The script reproduces every recorded score. A student who checks a score by hand in labs 2, 6, 7, 9 or 11 will find this. Use it as a planted lesson, or note it in the fixture README.
2. **Labs 11 and 12 read lab 3's state file.** A student who missed lab 3 has to rerun its command first.
3. **Lab 6 assumes Claude picks the hard location mode.** Other one-line changes also skip 6448191.
4. **Lab 8:** the lesson server has no lookup hook, so a subclass must override `handle()`; the step reads as if a smaller change would do.
5. **Lab 12 says "two copies" of the state file.** One shared copy shows the lost update; one copy each does not. Say which.
6. **Lab 3's gate** does not cover the engine script or its default scheme.
7. **Lab 4 step 4** gives no file names for the three edge-case inputs.
8. **`learning-artifacts/` is git-ignored** in this repository, so lab work there is never committed here. Students commit it to their own repositories, if that is the intent.
9. **Fall dates in the briefs.** The five Job-Search Agent briefs still carry fall dates and the `fall-2026/` GitHub folder. Fall's Agent 5 is due Dec 13, so they were left alone; change them in place after fall grading.
