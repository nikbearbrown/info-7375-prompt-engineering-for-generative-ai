# 01 Brief

Drafted by Claude (Opus 5.5) on 2026-12-20 from Vrajesh's decisions in this project; Vrajesh reviews and edits it.

## The need

A job seeker applying to many software roles either sends one generic resume or rewords it by hand for each posting.
Rewording under time pressure is where people stretch the truth, and AI tools make stretching effortless: they add the
tools and numbers a posting asks for.

## What Proxa does

The user signs in with Google, uploads their resume once (it becomes the **master resume**, which they check and
confirm), and sets what jobs they want. Proxa reads public job boards, keeps the jobs that pass the user's criteria and
share enough skills with the master, and asks the user's own model (Claude Code, or ChatGPT through Codex CLI, since C13) to write a resume for each job **from master facts only**. Code
(not the model) checks every line against the master. Each resume then waits for the user to approve, refuse or defer
it. Nothing is applied for, sent or posted.

## Owner and people affected

| Who | Role |
|---|---|
| Vrajesh Nasit | Owner and builder; the first user; decides at the gate |
| Job seekers who use it | Their resume facts are the input; their name goes on the output |
| Recruiters and hiring managers | Read the resumes; harmed if a resume claims what the candidate never did |
| Anthropic, OpenAI | Run the model the user picked (Claude Code or Codex CLI) under the user's own plan; receive resume facts and job text |
| Greenhouse, Lever, Ashby boards | Public job data is read, never written |

## Success, and how it is measured

| Claim | Measured by | Where |
|---|---|---|
| No resume reaches "ready" with a new number, tool, skill or employer | Failure cases F02 to F10; held-out C1 results | `eval/`, `evidence/08-eval-fixture.txt` |
| What C1 cannot see is measured, not assumed | Human labels on held-out bullets | `eval/labels-heldout-*.csv` |
| Nothing is used without the user's approval of that exact resume | Gate tests and cases F23 to F25 | `tests/core.test.js`, `eval/failures/cases.json` |
| The loop stops on its own, never because the model says so | Loop tests and cases F19 to F22 | `proxa-web/js/core/agent.js` |
| A stranger can run it from the README | Stranger run | `STRANGER-RUN.md` |

## Not for

- Submitting applications, messaging recruiters, or anything else that acts in the user's name without them. Proxa
  can fill an application form's contact fields and attach the approved resume when the user clicks Fill, and the
  user checks the form and submits it themselves (05-gates G4).
- Writing a resume from nothing, or for experience the user does not have.
- Ranking or screening candidates for employers.

## Inappropriate uses

- Building a master from someone else's resume, or inventing a master to pass screens. Proxa checks the output against
  the master; it cannot know the master is true. That responsibility stays with the user at the Confirm master step.
- Approving resumes without reading them. The check reads words, not meaning (failure cases F11, F12).
