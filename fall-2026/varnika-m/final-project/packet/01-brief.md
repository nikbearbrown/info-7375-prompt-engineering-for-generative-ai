# 01 — Brief

*Drafted by Claude Code on 2026-12-20 from Varnika's JS1–JS5 choices and her four scope choices of today. Varnika
delegated the rest of the build ("please do everything on your own"). Every decision below says whose it is.*

## The need

A person looking for a junior backend or platform job reads about 1,000 public postings a day on three boards. Most do
not fit: wrong country, too senior, not engineering, or needing a clearance. The need is a **first filter** that puts
at most 10 postings in front of that person per sitting, says why each one is there, and writes nothing until the person
approves it at a gate they can see. (Claude Code's wording of the need Varnika set out in JS1 and kept through JS5.)

## Who owns it, who is affected

| Role | Who | Evidence |
|---|---|---|
| Owner and only approver | **Varnika M** | [APPROVAL.md](../APPROVAL.md) section 2; [CONTRACT.md](../CONTRACT.md) section 1 |
| The candidate the list is for | **Aarav Patel, fictional** ([persona](../persona/aarav-patel.resume.example.json)). In a real use, a real candidate, who would have to consent | [02-data-boundary.md](02-data-boundary.md) |
| Employers whose postings are read | Anthropic (Greenhouse), Palantir (Lever), Linear (Ashby). Read only, never contacted | [03-action-surface-map.md](03-action-surface-map.md) |
| Board operators | Greenhouse, Lever, Ashby: 4 GET requests per fetch | [../jobs/runs/2026-12-20T200432Z.json](../jobs/runs/2026-12-20T200432Z.json) |

## What success looks like (an observable state)

1. `approved/apply-later-<RUN>.json` exists and holds **only** postings that Varnika approved at her own terminal through
   `final.gate decide`, applied through `final.gate apply` at her terminal, each re-checked on the board **after** her
   decision; and `python3 -m final.trail` passes T1–T6 for it.
2. Nothing was sent anywhere except the GET requests and the Claude calls listed in [07-evidence.md](07-evidence.md).
3. The evaluation lines of [../eval/PLAN.md](../eval/PLAN.md) section 3 pass, or the packet says which did not.

**State today:** (1) is **not reached**. Proposal `b34b48a4…` waits for Varnika's decision; no list was written
([../claims-check.json](../claims-check.json), C12). (2) holds as far as the trace shows. (3): H1 on the held-out set was
**not tested** (no item of those kinds was drawn); H2 passed but **cannot fail** with its one FIT item; the other
lines passed ([../eval/RESULTS.md](../eval/RESULTS.md)). 9 of the 11 held-out postings were already in an earlier fetch
([../eval/PLAN.md](../eval/PLAN.md), Amendment 3).

## What it is not for

Applying, emailing, messaging, logging in, contacting recruiters; ranking or judging a real person; reading posting
pages or any host outside the allow-list; deciding a work-authorization question for the candidate; using anyone's real
résumé. No code path does any of these ([03-action-surface-map.md](03-action-surface-map.md)).

## What would make it inappropriate

- A real candidate whose data is used without their consent, or who cannot see and contest why a posting was skipped.
- Any step that applies or sends without a person's approval at a gate (the agent has no such code; adding it would end
  this brief).
- A board's terms forbidding this access (not found for the public GET endpoints, but not cleared either:
  [02-data-boundary.md](02-data-boundary.md), terms).
- Treating the filter's skip as a verdict on a job, or the Claude judge's labels as a person's.

## Changed since the October pitch

Varnika's October pitch was **"Terraform Docs, Quoted"**: "a Python tool that will answer questions about Terraform's
AWS provider from the official docs, and back every answer with the exact docs line it came from"
([its README](../../final-project-film/README.md), in the GitHub repo only). On **2026-11-23 Varnika switched** the final project to
her job-search agent (JS1–JS5), because the final project must be agentic and the job-search agent already had a loop,
a permission policy, state and an independent checker ([the four-part film's README](../../final-project-film/four-part-film/README.md):
"This replaces my October pitch film"; reasons in its FRICTIONAL.md). This folder is that agent, grown from JS5.
