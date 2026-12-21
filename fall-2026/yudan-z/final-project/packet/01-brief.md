# 01 · Brief

Yudan Zhou (@yudanzhou) · INFO 7375 Final Project · 2026-12-19

## The need

A master's student on an F-1 visa looking for an entry-level data job reads hundreds of postings a week. Most of them are wrong for her:
- wrong country;
- wrong level;
- citizenship required;
- a bachelor's-only internship;
- applications already closed.

The agent reads four public job boards, removes what its rules say is wrong (the rules can be wrong; `EVAL-FINAL.md`), and puts at most ten postings in front of a person. **That person decides. The agent never applies, emails, messages or logs in.**

The person in this project is **Mira**, a fictional persona (`persona/resume.json`): MS Information Systems, graduating May 2027, F-1, needs sponsorship.

## Who owns it, who is affected

- **Owner and only approver:** me (Yudan). I own the rules, the labels, the budget and every decision.
- **Affected:** the job seeker who acts on the shortlist (here, the fictional Mira), and the four companies whose public boards are read.
  - Recruiters are never contacted.
  - Nobody's personal data is processed; postings are public company documents.

## What success looks like

- Every proposed posting passes rules I can recompute by hand.
- No posting I rejected reaches me twice. A rejected posting is remembered (R-MEMORY), and only a v5 proposal, which applies that memory, can be approved.
- Nothing is approved unless the approval was typed with my passphrase. The record carries a proof that a hand-written record cannot have. The gate cannot check that I *read* what is fingerprinted; that is on me (`09-audit-note.md`).
- The evaluation can say no:
  - known failures are kept;
  - held-out labels are reported separately;
  - limits are stated (`EVAL-FINAL.md`).

## What it is not for

- It is not a ranking of how good a job is.
- It does not judge whether Mira is *qualified*.
- It does not give immigration advice: authorisation wording is escalated, never decided.

## What would make it inappropriate

- Using it for real applications without reading each posting. The keyword sentences on the review sheet can miss the deciding sentence. My own review missed one in JS5.
- Pointing it at boards whose terms forbid automated reading, or at anything behind a login.
- Letting an agent hold the passphrase.
- Treating "proposable" as "eligible".

## Changed since the October pitch

- The October pitch promised a job-search agent that also *drafts* application material.
- I narrowed it: the system now stops at an approved shortlist, and it drafts nothing.
- The reason is my JS5 decision "narrow": the shortlist itself was not yet trustworthy enough to build on (`history/js5/DECISION.md`).

## Links

- [the fictional persona](../persona/resume.json) — "FICTIONAL PERSONA"
- [the plan and contract written before the code](../FINAL-PLAN.md#1-what-the-final-project-adds-to-js5-and-why) — "Deadline rule (R-DEADLINE)"
- [my JS5 decision to narrow](../history/js5/DECISION.md) — "narrow"
- [the data boundary](02-data-boundary.md#sources-and-files) — "public"
- [the gates](05-gates.md#the-gate) — "passphrase"
