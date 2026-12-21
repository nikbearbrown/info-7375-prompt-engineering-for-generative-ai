# 3. Action-surface map: Fair Rate

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 17, 2026, from Hemanth's decisions in [roadmap.md](../roadmap.md): D3, D5, D8, D9. Items marked *(Claude's proposal)* await Hemanth.
>
> **Status:** draft, before any code.

The **permission policy is enforced in code**: the run's reads, its writes to `runs/<id>/` and every network call go through one `Policy` check first, adapted from JS5's `jsagent/policy.py`. A refused action raises an error before anything is read, written or sent, and the refusal is recorded.

**Not every write goes through it** (found by the review, #7; updated Dec 20). The model client also writes each live answer to `replay/<kind>/` and the running cost to `spend.json`, with no policy check, and `gates.py` writes each run's `state.json` inside `runs/<id>/` without one. `replay/` and `spend.json` are in `.gitignore`, so an answer from a real bill isn't picked up by `git add`; the saved answers already in the repo stay tracked.

| Action | Capability (can it?) | Authority (who allows it?) | Effect | Reversible? |
|---|---|---|---|---|
| Read the uploaded bill | yes, only the file the person uploaded | the person, by uploading | none outside the run | — |
| Read `data/rate_table.csv` | yes, **read-only** | the code; only Hemanth's reviewed edits change them | none | — |
| Read `replay/` saved answers | yes, read-only, in replay and test mode | the code | none | — |
| Propose fields (`extract_fields`) | yes, through the Claude API | **Gate 1 approval** required before the call | the masked text goes to Anthropic | **no**: sent text can't be recalled |
| Propose wording (`draft_explanation`) | yes, through the Claude API | the code; it sends calculator numbers only, never the bill | numbers go to Anthropic | no, but nothing personal is in them |
| Decide the next step after a failed check | yes, **fixed rules in code** (C1, C2) | Hemanth's rules | changes the run's path only | yes |
| Calculate (`lookup_rates`, `compare`) | yes | **Gate 2 approval** required | none | yes |
| Write records | yes, **only inside `runs/<id>/`** | the code | local files | yes: delete the folder |
| Save a live answer and its cost | yes: `replay/<kind>/` and `spend.json`, **not policy-checked** (review #7) | the code | local files, gitignored | yes: delete the files |
| Delete the bill | yes | the code, after the answer or after 12 hours deferred | the bill file is removed | no (intended) |
| Network | **only the Anthropic API host**; every other host is refused | the policy | — | — |
| **Switch supplier, sign up, contact a utility or supplier** | **no: the capability does not exist** | — | — | — |
| **Pick an offer for the user** | **no**: there is no offer list in this version (cut on Dec 19) | — | — | — |
| Email, message, publish | **no: the capability does not exist** | — | — | — |

## Evaluation mode

- Both gates use **"accept as read"**, which works only in evaluation; the policy refuses it everywhere else (test: `test_accept_as_read_outside_evaluation_is_refused`).
- Every score names this setting.
- The model calls use `replay/` unless `--live` is given. *(Claude's proposal, from the design review.)*

## Where the never-list lives

Hemanth's never-list is "never decide to switch on behalf of user, never leak bills, account numbers and address, and never switch directly", plus never picking an offer. It's enforced in two ways:
- by **absence**: there's no switching, contact or email code at all;
- by the **policy**: one allowed network host, the run's writes only to `runs/<id>/` (the two model-client writes above are the exception), masking before Gate 1.

A test checks each one.

## Links

- Data each action touches: [data-boundary.md](data-boundary.md)
- Where the gates sit in a run: [plan.md](plan.md)
- The gates themselves: [gates.md](gates.md)
