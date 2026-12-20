# 1. Brief

OPT Countdown v1.0 · Saloni M · INFO 7375 Fall 2026 · 2026-12-20 · next: [data-boundary](data-boundary.md)

## The need

A student on post-completion F-1 OPT may be unemployed for at most 90 days in total. Every
day spent on a posting that is closed, that refuses sponsorship, or that cannot hire in time is a day
off that clock. The research per posting is currently done by hand: is it still open, does it say it
won't sponsor, has this employer sponsored H-1B before, and can it hire before my days run out?

Employer lookups (USCIS Data Hub, MyVisaJobs and similar) answer a question about the **company**.
They do not read the **posting**. My October run showed the gap: EverQuote has 56 H-1B approvals at
100%, yet its Data Scientist posting said "not eligible for immigration sponsorship" (checked
2026-10-21; [prior brief](../evidence/prior/film-2-PROJECT-BRIEF-2026-11-23.md)).

## What it does

For a student's OPT dates and a list of Greenhouse postings, the agent answers **apply**, **network
first**, **skip** or **blocked** for each one, with the evidence and a source label on every value. A
person approves, refuses or defers that report at a gate bound to the exact text they saw. Only after
approval does it write a shortlist file. Rules: [CONTRACT.md](../CONTRACT.md).

## Who owns it, who is affected

| role | who |
|---|---|
| owner, approver, and the only person who edits `config/` | Saloni M (me) |
| the student it screens for | Ananya Rao, a **fictional** persona (`config/persona.json`) |
| affected if it were used for real | an OPT student acting on a wrong answer; employers named from public records |
| escalation for immigration questions | the school's DSO (designated school official), never this tool |

## What success looks like

On the 20 held-out postings, run once after the rules are frozen: **zero unsafe answers** (no posting
I labelled closed or refusing sponsorship gets apply or network first) **and** agreement with my labels
on "still open" and on "refuses sponsorship" in at least 18 of 20 each. Result:
[evidence §4](evidence.md#4-held-out-evaluation).

## What it is not for

- Not immigration advice. Cap-gap, STEM extension and unemployment-day counting stay with the DSO.
- Not evidence that it helps anyone get hired. It measures screening accuracy only.
- Not an applier: it never submits, emails, messages, or logs in ([action-surface map](action-surface-map.md)).

## When it would be inappropriate

- When a student's real data would have to go into the repository: the persona must stay fictional.
- For employers outside Massachusetts or not on Greenhouse: the H-1B extract and the tool do not cover them, so most answers would be **blocked**.
- When the hiring-lag guesses decide the answer: those answers are marked **FRAGILE**. A person must not read them as findings.
- Once the H-1B extract is stale: it is historical, and a company's policy can change faster than its filings.

## Changed since the October pitch

- **Language:** Node 20 to **Python 3.13** (standard library). Reason: the final system must run
  from a fresh clone of the course repo without the Reallocation Engine. The v0.2 Node code depended on
  the engine's scorer and data. My JS1–JS5 work was in Python, and it already had a tested hash-bound gate.
- **Scorer:** the engine's shared scorer is replaced by explicit rules (C2: R1–R10, plus R4b in v1.2), each with one reason code.
- **New:** the experience rule (closes B6), the ±15-day flip flag, the loop budget, the in-code permission
  policy, the hash-bound gate, and the independent check.
- **Evaluation set:** 40 postings (20 dev, 20 held-out) were chosen mechanically on 2026-12-20, not the 40 I
  planned to pick by hand in November. See [plan](plan.md).
