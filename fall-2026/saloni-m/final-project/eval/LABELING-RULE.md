# Labelling rule (frozen before any rule was written)

Written 2026-12-20, before `optc/rules.py` existed. Labeller: Saloni M, by hand, from the **live
posting page** in a browser, not from the agent's output. The agent never sees these labels.

> **How the labels were actually made (added 2026-12-20, after the fact; Claude's wording):** the rule above
> said "by hand". The file used for scoring (`eval/labels.csv`, commit `cfeb8531`) was drafted
> with AI assistance and then reviewed and corrected by Saloni, as she states in [SOURCES.md](../SOURCES.md#what-i-did-saloni).
> Treat it as AI-assisted and human-reviewed, not as independent ground truth.

## The set

- 40 real public Greenhouse postings at Massachusetts employers, chosen mechanically by
  `scripts/collect.py` (11 carried from my 2026-10-21 run, 29 listed on 2026-12-20). See that file's
  docstring for the selection rule.
- **Split:** the 20 postings with the lowest SHA-256 of `optc-split-2026-12-20:<uid>` are **held
  out**. The split was committed before the rules were written. I do not look at held-out results
  until the rules are frozen (`config/rules.json` committed), and I run the held-out evaluation once.
- Evidence snapshot: `eval/evidence-snapshot-2026-12-20.json` (dated API status and extracted facts, no
  full text). The agent is evaluated offline on this snapshot so the result can be re-checked.

## The persona I label for

Ananya Rao (fictional, `config/persona.json`): new grad, 1 year of experience, needs H-1B sponsorship,
target roles data analyst / BI analyst / software engineer level I–II. Runway on 2026-12-20:
90 − 28 used − 10 buffer = **52 days**. Hiring-time guesses: `config/employers.json`.

## Columns I fill in `eval/labels.csv`

| column                | values                                         | how I decide                                                                                                                                                                                                                                                                                                                                                                                                                              |
| --------------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `open`                | `yes` / `no`                                   | Open the URL on 2026-12-20. `no` if it says the job is closed, not found, or redirects to a general careers page.                                                                                                                                                                                                                                                                                                                         |
| `refuses_sponsorship` | `yes` / `no`                                   | `yes` only if the posting **explicitly** says it will not sponsor, or requires U.S. citizenship / no future sponsorship. Silence is `no`. Closed postings: `no` (cannot see text).                                                                                                                                                                                                                                                        |
| `years_required`      | a number, or blank                             | The minimum years of experience the posting asks for. Blank if it does not say.                                                                                                                                                                                                                                                                                                                                                           |
| `decision`            | `apply` / `network first` / `skip` / `blocked` | What I think is right for Ananya: **skip** if closed, refuses sponsorship, clearly too senior for 1 year (asks for 4+ years, or Senior / Staff / Principal / Manager title), or hiring time is longer than her runway; **blocked** if I could not confirm the company's H-1B record in `data/sponsors-ma.csv`; **apply** if open, no refusal, within reach, strong sponsor, and the timeline fits with room; otherwise **network first**. |
| `notes`               | free text                                      | Anything odd: e.g. "sponsorship case-by-case", "location is India".                                                                                                                                                                                                                                                                                                                                                                       |

## What this rule cannot do

- My labels are one person's judgment on one day. There is no second labeller, so I cannot report
  agreement between labellers.
- `decision` depends on the same hiring-time guesses the agent uses, so it is not independent of
  them. The primary pass bar is on `open` and `refuses_sponsorship`, which do not depend on guesses.
