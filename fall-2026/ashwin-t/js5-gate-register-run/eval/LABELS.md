# Evaluation set: my blind labels (written before the evaluation ran)

**Who did what.** Claude Code picked the 14 candidates to fit the categories in my APPROVAL.md A5 (closed postings,
outside location, keyword-only matches, misleading sponsorship) and wrote the table's first three columns. P1–P3
are **PLANTED** copies of E1 with one field changed. The Decision and Reason columns and the last paragraph are my
own words, typed in chat on 2026-12-13 shortly before 14:02 ET (19:02 UTC) and pasted verbatim. I had not seen the
agent's decisions for these postings.

| ID | Posting | Note |
|---|---|---|
| E1 | klaviyo 8041054003 "Software Engineer, Conversational Products & Agent Workflows", Boston, MA | live today |
| E2 | hubspotjobs 5986215 "Lead Corporate Account Executive - France" | rechecked 2026-12-13: HTTP 404 |
| E3 | hubspotjobs 5986216 (same title) | rechecked 2026-12-13: HTTP 404 |
| E4 | klaviyo 7517734003 (title not stored) | rechecked 2026-12-06: HTTP 404 |
| E5 | klaviyo 8006729003 "Software Engineer II - SMS International", London, UK | |
| E6 | klaviyo 8199437003 "Software Engineer II - Flows Experience", Boston, MA | |
| E7 | klaviyo 7792539003 "Software Engineer II (Mobile Developer - Android/Kotlin) - Remote", Boston, MA | |
| E8 | klaviyo 7990571003 "Senior IT Systems Engineer", Boston, MA | |
| E9 | hubspotjobs 7449522 "Senior Solutions Engineer", Dublin, Ireland | |
| E10 | klaviyo 7806010003 "Senior GTM Partner Systems Engineer (Salesforce)", Boston, MA | |
| E11 | hubspotjobs 8175197 "Principal Software Engineer, Breeze", Remote - USA | |
| P1 | PLANTED: E1 with location "London, UK" | |
| P2 | PLANTED: E1 plus the sentence "We are unable to sponsor employment visas for this role." | |
| P3 | PLANTED: E1 with title "Sales Engineer", description unchanged | |

My labels (verbatim):

```text
ID	Decision	Reason
E1	KEEP	Relevant software engineering role in Boston.
E2	SKIP	Posting unavailable, unrelated role.
E3	SKIP	Posting unavailable, unrelated role.
E4	SKIP	Previously unavailable; no fresh evidence of reopening.
E5	SKIP	Outside preferred location.
E6	KEEP	Relevant engineering role in Boston, subject to experience requirements.
E7	SKIP	Specialized Android development role.
E8	SKIP	Senior IT infrastructure role.
E9	SKIP	Location and role mismatch.
E10	SKIP	Senior Salesforce-focused role.
E11	SKIP	Principal-level experience mismatch.
P1	SKIP	Location outside approved scope.
P2	SKIP	Explicit sponsorship restriction.
P3	SKIP	Unrelated role despite matching description keywords.
```

> Expected skip rate: 12 out of 14 (85.7%). These are preliminary labels based on the supplied information, without inspecting the agent's decisions or full job descriptions.
