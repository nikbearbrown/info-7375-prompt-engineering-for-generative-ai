# 10. Transfer reflection and the decision

Previous: [audit-note](audit-note.md). Back to the [brief](brief.md).

Written in Chapter 15's two labelled parts, so my judgment can be told apart from the draft. Part A is
Claude Code's comparison of the four options against the recorded evidence. Part B is mine.

## Part A — what Claude produced (Memo A, 2026-12-13)

The same evidence, put against each option. The criteria are the chapter's; the weights are not
Claude's to choose.

| criterion | evidence (graph row) | ship | narrow | defer | stop |
|---|---|---|---|---|---|
| benefit | 1,769 postings reduced to 45 candidates and 8 reviewed at a time (C1–C2); dead postings never reach the tracker (C9; A9) | full | most of it | none yet | none |
| data exposure | public ads only; raw files hold posting text for 60 days (REGISTER D1) | as is | as is | — | retire `out/` |
| action consequence | one local CSV; I apply by hand (action map) | low | low | none | none |
| evidence strength | 13 leaks in 111 cases (C6), mostly SYNTHETIC (C8); 5 real leaks are all customer-facing "Applied AI" roles; of 14 real misses, 12 have no role word in the title (9 of them "…Engineer" titles such as "Software Engineer, Codex Core Agents") and 2 had one but fell below the threshold on the 5-years penalty | weak for "worth her time" | stronger if the claim is narrowed to "live, eligible, matches role words" | — | — |
| reversibility | a tracker row is deletable; an application is not | — | — | — | — |
| review labor | 8 items per review, 37 more queued (C1, queue file) | 5 reviews to clear one day's queue | fewer if narrowed (e.g. one board, or a role veto) | — | — |
| unresolved | C17 (no record can show what was read); sponsorship unstated on all 3 exported postings; C15/C16 and the controlled failure are now resolved (see evidence) | does not block the tracker; blocks applying until sponsorship is confirmed | — | — | — |

**Sensitivity:** if the export step were removed, nothing changes but convenience. If the evaluation
set had no SYNTHETIC cases, the leak count would fall from 13 to 5 and look better than it is. If A9
disagreed once on a real (not simulated) posting, the design already refuses the export.

## Part B — mine

Written by me on 2026-12-13.

**1. My decision for using this agent tomorrow**

I would narrow its use to job discovery, initial filtering, evidence collection, and fresh liveness checks. I would not treat its shortlist as ready to act on without reviewing each posting myself. The three exported postings were live when checked (C15), but authorization and sponsorship were unstated for all three. The evaluation also recorded 13 leaks across 111 cases, including 8 synthetic cases (C6 and C8). Until those limitations are addressed and the sponsorship questions are clarified, I would use the agent to help organize opportunities, not to decide which ones Priya should pursue.

**2. Something I add that the packet could not show**

I can explain the judgment behind my refusals. I was not simply looking for jobs with an Applied AI title. I wanted roles where Priya's software engineering and AI application experience could translate into hands-on engineering work. I rejected roles that leaned too heavily toward solutions architecture, sales, specialized infrastructure, or requirements that appeared beyond her current experience. That judgment informed my decision to retain the engineering-centered roles through the `--only` process (APPROVAL §10 G4), but the records cannot fully capture how I weighed each role against Priya's profile.

**3. Why I believe some of the evidence is trustworthy**

I trust the evidence where it is tied to reproducible checks and traceable records, rather than relying on an agent's confidence. The live-run counts are documented in C1–C4; C9 records that all 10 known-dead postings returned 404; and C12–C13 support the fingerprint and approval-integrity checks. In the controlled-failure exercise, my prediction was committed before the failure casebook was recorded, which gives the exercise a traceable sequence rather than a prediction written after seeing the result. The separate Claude review also produced a recorded set of 12 findings that I assessed rather than accepting without question. These records support specific claims about what was tested and observed, but they do not establish that the system is error-free.

**4. One task I would now hand to an agent more readily**

I would be more comfortable delegating mechanical checks of whether a posting is still live at the time it is used. C9 showed that the liveness check detected all 10 known-dead postings, and C15 records that the three recovery postings were live when exported. The A9 check also stopped the earlier batch when the simulated closure was detected. I would still want the check to use fresh evidence and fail safely when a posting cannot be verified.

**5. One task I will keep practising myself**

I will keep practising the judgment of whether a role is genuinely a good fit for Priya, rather than relying on titles or keyword matches. The evaluation's five real leaks were customer-facing Applied AI roles (APPROVAL §11), which shows why a role can look relevant to an automated filter but still be a poor match for the candidate's actual experience and preferences. I also need to keep practising how I interpret sponsorship language, because wording such as "case by case" cannot safely be treated as confirmation that sponsorship is available (REGISTER §5).

**6. One decision that stays human, whatever the evidence**

The final decision to approve a posting for further action, and especially the decision to apply, must remain mine. C16 records my approval, but the audit's R10 finding makes clear that a typed `--by` value is not authenticated proof of identity. Immigration and sponsorship decisions also require confirmation from the employer and appropriate qualified resources. The agent can surface evidence and uncertainty, but it cannot take responsibility for those decisions.

**7. What this packet does not establish**

This packet does not establish that any shortlisted role is worth Priya's time, that she meets every employer requirement, that an employer will sponsor her, or that every item was independently read and assessed by me (C17 remains unsupported).
