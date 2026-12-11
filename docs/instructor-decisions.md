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
