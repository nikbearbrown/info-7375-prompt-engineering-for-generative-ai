# Technical Operations Engineer, Revenue (`stripe:8379544`): the detail Siddi asked for in D15

Prepared by Claude on 2026-12-19 at about 22:35 ET, from the run's own files. **No recommendation is made.** The posting is
on the proposal because the gate proposes when both judges say it fits and it is live. Claude's judgment is one of
those two judges.

- **Source:** `data/collections/2026-12-20T02-52-00Z` (Greenhouse, stripe), shown with the agent's own text
  preparation (`js5/proposal.py` `readable_text`).
- **Location field:** "US" (`remote`: none).
- **Board's `updated_at`:** 2026-12-15.
- **Live:** HTTP 200 on 2026-12-20T02:53:26Z.
- **Same as 12-13:** the text is byte-identical to the 2026-12-13 collection.

## Responsibilities (verbatim)

- Collaborate across the company, including engineering, product, accounting, finance, sales, operations, to calculate the Stripe fees for the customers, often the largest, most complex, and strategic deals.
- Become a domain expert on Stripe's business economics, and consult others (e.g. sales and products) on questions like user billing capabilities and pricing structure support.
- Introduce data and process efficiencies (such as setting up relevant metrics) to meet the scale and speed of Stripe.
- Identify and automate operational processes to increase operational efficiency.
- Scale our User Billing operation by driving the design, documentation, and training of operational processes and domain knowledge.

Lead-in (verbatim): "Every record in our data warehouse is vitally important for the businesses that use Stripe, so we're looking for people with a strong background in business and analytics to help us scale while maintaining correct and complete data."

## Minimum requirements (verbatim), against Jordan's profile (`data/persona_resume.json`)

| Minimum requirement | What Jordan's profile says |
|---|---|
| 2+ years of experience in a Data Analyst, Financial Analyst, Operations Engineering, or Data Engineering Role, with a focus on writing complex SQL to query relational databases | `years_experience`: 2. `sql` is a skill. The profile doesn't say what kind of role the 2 years were in |
| A strong business and technical background with an interest in growth, product, data, and scaling challenges | Technical: B.S. Computer Engineering. Business background: not stated |
| An inquisitive nature in diving into data inconsistencies to pinpoint issues, and resolve deep rooted data quality issues | Not stated (`dbt` and `bigquery` are skills, but data-quality work isn't mentioned) |
| Knowledge of a scientific computing language (such as Scala or Python) and SQL | Yes: `python`, `scala`, `sql` are all skills |
| Strong analytical skills to investigate, prioritize, and identify the root cause of non-trivial issues | Not stated |
| Experience managing communications and workflows with technical and non-technical teams across internal and external stakeholders (including external vendors) | Not stated |
| Comfortable operating independently and thriving in a fast-paced, results-focused environment, with an ability to establish priorities and reliably execute against time-sensitive deadlines | Not stated |
| Experience managing multiple, concurrent work streams, keeping them on track, defining metrics, and reporting on them crisply | Not stated |
| Preferred: a background in payments and financial technology | Not stated |

**Jordan's other fields, against the posting:**
- **Target titles:** "machine learning", "ml", "data engineer", "data engineering", "data platform", "data scientist",
  "ai". None is in the title. The text names "Data Engineering" only as one acceptable *past* role.
- **Skills the posting doesn't mention:** spark, airflow, kafka, dbt, bigquery, gcp, docker, kubernetes, tableau. Of
  Jordan's 12 skills, the posting uses python, scala and sql.
- **Place:** the posting says only "US". It names no city and doesn't say remote or hybrid. Jordan has `remote_ok:
  true` and preferred cities SF, Mountain View, Seattle, New York and Boston.
- **Degree:** the posting states no degree requirement. Jordan has a bachelor's.
- **ML or data-science work:** none of the five responsibilities mentions modelling, machine learning or data
  science. They describe fee calculation, pricing and billing consultation, metrics, automating operational processes,
  and documentation and training for billing operations.

## Why each judge said it fits

### Rules filter v1.3: keep, score 4, exactly the keep line (4)

- **R1, role word in the title:** 0. "Technical Operations Engineer, Revenue" contains none of the seven role words.
- **R2, skills:** 3, one point each for python, scala and sql. All three come from two minimum-requirement lines:
  "Knowledge of a scientific computing language (such as Scala or Python) and SQL" and the 2+ years line.
- **R3, topic:** 1, for "data warehouse" in the lead-in.
- **Gates:** no title exclusion, no seniority word, years required 2 (cap not exceeded), location US. All passed.

### Claude (`claude-sonnet-5-5`, fresh call, `runs/2026-12-20T02-52-00Z/js5/claude/judge-stripe-8379544.json`): relevant

> "Remote-friendly US role matching 2 years experience; requires SQL and Python/Scala (candidate skills) and mentions data engineering roles. Title is ops-focused, not ML, but content is data-heavy billing/data quality work."

- **Cited profile fields:** skills, years_experience, remote_ok, target_title_keywords.
- **"Remote-friendly" is not in the posting.** The text contains neither "remote" nor "hybrid", and the location field
  is "US" with `remote` empty. Claude's 2026-12-13 answer about the same text also said "Remote-friendly US location
  fits remote_ok".

## History

- **2026-12-13:** JS5's supervised run proposed the same posting (rules keep, score 4; Claude relevant; live). It is
  in JS5's released shortlist files (`../js5-gate-register-run/runs/2026-12-13T11-29-30Z/js5/released-*.json`).
- **Since then:** its text hasn't changed.

## Relation to H10 (D14)

Both judges agree here, which is the case where the gate defers nothing. Siddi, D14: "agreement between two judges
doesn't necessarily mean they're correct."
