# 01 · Brief

Packet document 1 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20 from Isaac's
decisions (task log `final-project-film/DECISIONS.md` D6–D12, D18–D27). Isaac checks it at
sign-off ([SIGN-OFF.md](SIGN-OFF.md)).

## The need

A new-grad software engineer who needs visa sponsorship watches a few company job boards every day.
Most new postings do not fit: wrong level, wrong country, no sponsorship, missing skills. Reading
each one by hand takes time, and a good posting can be missed among the bad ones. The agent reads
the new postings once a day and puts only the plausible ones on a short morning list, each with
quotes from the posting that show why. The person still decides and applies by hand.

## Who owns it

Isaac owns the system, its rules and every decision it supports. Claude built most of the code
from his decisions ([DRIVERS-SEAT.md](DRIVERS-SEAT.md)). Only Isaac clears the human gate
([05-gates.md](05-gates.md)), changes a budget, or changes a rule in [GATE.md](../GATE.md).

## Who is affected

| Who | How |
|---|---|
| The job seeker (here the fictional persona Aarav Patel; in real use, Isaac) | Sees a shorter list. A wrong skip hides a job from him; a wrong apply costs him reading time |
| Companies whose public boards are read (Stripe, Cloudflare, OpenAI) | Their public postings are fetched once a run, at most 10 requests ([02-data-boundary.md](02-data-boundary.md)) |
| People named in postings (recruiters, team addresses) | Their names or addresses can appear in saved posting text. The agent never contacts them ([03-action-surface-map.md](03-action-surface-map.md)) |

## What success looks like

The pass lines Isaac set before the evaluation (D12), measured against his own hand labels on
held-out postings ([07-evidence.md](07-evidence.md)):

| Line | Need | Why |
|---|---|---|
| Recall | ≥ 0.90 | a hidden good job is the worst error |
| Precision | ≥ 0.70 | the list must be short enough to read |
| Made-up quotes | 0 | every reason shown must be really in the posting |
| Agent vs rule-only baseline | agent agrees with Isaac more often | otherwise the Claude calls are not worth their cost |

The held-out result met recall, quotes and baseline, and **missed precision (0.50)**. See
[EVAL_REPORT.md](../EVAL_REPORT.md) §1.

## What it is not for

- It does not apply, email, message, log in or fill a form. It only writes a list.
- It does not rank or judge people. It judges a posting against one résumé.
- It does not decide for the job seeker. An `apply` card means "worth your reading", not "apply".
- It is not a scraper of the whole web: three named boards, through their public posting APIs.

## When it would be inappropriate

- If a board's terms forbid automated reading, or a company asks us to stop: remove that board.
- If it were used on someone else's résumé without that person's consent.
- If its `apply` list were sent to employers or used to apply automatically: the evaluation
  (precision 0.50) does not support acting without a human.
- If the skip list were trusted without spot checks: the depth blind spot
  ([EVAL_REPORT.md](../EVAL_REPORT.md) §5) and model variation (§3) mean some verdicts are wrong.

## Must never (R50)

The full list is [GATE.md](../GATE.md) §8 and is enforced in `agent/common/policy.py`. In short:
never apply, email, message, log in, submit a form, fetch a host off the allow-list, contact a
person named in a posting, or bring the real résumé into this folder.
