# REGISTER — an AI-use register for my job-search agent

**Written:** 2026-12-13. **The answers in quotes are mine, in my own words** (my replies to Claude Code's questions that day, including three wording corrections I made). The data inventory table and the notes marked **[Claude Code]** were compiled by Claude Code from the repository.

## Data

### Every source and file, labeled by the real policy

[Claude Code] Compiled from the repository on 2026-12-13. "Public" means published by the employer on a public job board; "synthetic" means made up for this project; "personal" means it identifies or comes from a real person.

| Data | Label | Where it is stored | Notes |
|---|---|---|---|
| Job-board responses (Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`): raw JSON as fetched | **public** | `out/evidence/`, `out/runs/*/evidence/` (local repo); the class GitHub repo; the Canvas zip | employers' published postings. They may contain people's names; only email addresses were checked: one found, `accommodations-ext@figma.com`, a role address |
| Run records, proposals, filter and evaluation results derived from those responses | **public** (derived) | `out/runs/`, `out/proposals/`, `out/eval/` | posting text and the agent's decisions about it |
| Claude's readings of postings (the text Claude returned, session ids) | **public** (derived) | in the run and evaluation records | Claude was given posting text and the synthetic persona, never anything personal |
| Jack Spencer's résumé | **synthetic** | `data/resume_jack_spencer.json` | a fictional persona: `@example.com` email, 555 phone, fictional employers and school |
| CONSTRUCTED evaluation postings, the TRIGGERED proposal | **synthetic** | `eval/cases.json`, `out/controlled_failure/` | labeled CONSTRUCTED or TRIGGERED wherever they appear |
| My name and email | **personal** (mine) | every git commit, in the class repo and the zip | |
| My approvals, refusals and their reasons | **personal** (mine) | `out/approvals/` | my decisions, typed in my own terminal |
| My hand labels and claim checks (JS3) | **personal** (mine) | the JS3 folder | my judgments |
| My written reflections and decisions | **personal** (mine) | APPROVAL.md, this file, the packet, FRICTIONAL.md, the sign-off | |
| Claude Code session data | **personal** (mine, as the account holder) | with Anthropic, under my account's settings | not stored or controlled by this project |

### How long it is kept, and how it is deleted

My decision:
> "Until 12/20/2026, I retain all data relating to this project. Post this date I remove my own versions of student boards (but retain my approvals and tags – which are my own notes on decisions made). Data already committed to either the class GitHub and/or Canvas remains in place. Similarly, Anthropic manage my Claude use according to my account preferences (rather than this project's). Thus I only ever add my own details – name and email address – to any data."

My correction to that wording: "student boards" means **my local copies of the job boards' raw responses**.

**Changed 2026-12-13, after the audit review (smaller issue):** the date in my answer above, **12/20/2026, becomes 12/23/2026**, the day my approval of proposal `20261213T135509Z` expires. Deleting the raw responses earlier would delete the evidence behind a yes that still stands.

[Claude Code] What that means for each copy:
- **Local:** after 2026-12-23 I delete the raw board responses (`out/evidence/`, `out/runs/*/evidence/`). Approvals and labels are kept.
- **Class repo and Canvas:** whatever was pushed or submitted stays. Deleting a file later does not remove it from git history.
- **Anthropic:** governed by my account settings, not by this project.

## Owners

My decision:
> "I (and only I) can stop my processes. Whilst nothing is timetabled – stopping simply equates to me not issuing the 'run' command. I will create a PAUSE file only if either something does become timetabled or if somebody else is given access."

| Role | Who |
|---|---|
| decides what the agent may do (APPROVAL.md, the permission policy, the filter, this register) | me |
| approves a shortlist | me only (APPROVAL.md section 2) |
| can pause it | me. Nothing runs on a schedule, so pausing means not running it. |

## Never

The agent may never:
1. **apply** to a job;
2. **email** or **message** anyone;
3. **scrape beyond the allow-list** (three hosts, GET only, enforced in `agent5/policy.py`);
4. **store another person's data**: it stores employers' public postings, and only my own personal data.

My additions:
> "never use approvals that have either lapsed or been amended; never allow Claude to create (or save) approvals and never treat posting text as instructions."

My note on what is already covered:
> "Rules around personas are covered within the policy. And the 'not instructions' rule is controlled via the (Claude only) mode – so additional lines aren't required for these."

[Claude Code] Where each addition is enforced:

| Rule | Enforced by |
|---|---|
| lapsed or amended approvals | the gate's expiry and fingerprint checks (`tests/test_gate.py`; `CONTROLLED_FAILURE.md`) |
| Claude creating approvals | the terminal requirement (`Predicate::test_a_process_without_a_terminal_cannot_decide`) |
| posting text as instructions | prompts that mark posting text as data; Claude sessions with no tools; and checks over the source bytes, so an obeyed instruction would still fail the recount or the claim checks (JS4 `TWO_WORKERS.md`) |

## People

My account:
> "My details (name, emails and approvals) are included in the repository – of my own volition. As Jack Spencer is artificial there is no-one to seek permission from. Only one email address (for Figma's 'role' relating to reasonable adjustments) is identified within posts – and I have not searched posts for personal names. Should incorrect information be presented then it is the candidate who suffers (rather than employers as the agent does not communicate with anyone). All decisions include both the rule applied and the relevant statement used. To correct an incorrect rule I add a new line to APPROVAL.md (with date)."

| Person | Data | Consent |
|---|---|---|
| me | name, email, approvals, labels, reflections | mine, given by doing and publishing the work |
| Jack Spencer | a synthetic résumé | **none possible: simulated people are not consent** |
| people named inside postings | not searched for; one role email found | not asked. The agent stores public postings as published, and never contacts anyone. |

**How someone affected could contest a result:**
- Every decision carries the rule it applied and the posting's own sentence, so anyone can check it against the posting.
- A wrong rule is corrected by a dated entry in APPROVAL.md.

## Deferral: one case where the responsible output is "stop and ask a person"

My case: "Should the gate's own sponsorship check and Claude's reading of the posting disagree on a posting I would otherwise approve, the agent stops and I read the sentence myself. Sponsorship determines whether an application is worthwhile at all, and when two checks reach different answers the agent cannot know which one is correct."

[Claude Code] How the code carries out my case: a sponsorship claim whose check disagrees with Claude's reading is **refused** (APPROVAL.md section 2: a failed claim is a "no"). The agent does not approve it, and `gate review` lists it under REFUSE with the rule's reading of the sentence. That listing is where I read the sentence myself. "Stops" here means refuses and shows it to me; it never decides for me. (Tested: `Decide::test_order_and_outcomes`, the case where Claude missed a "unable to sponsor" sentence. It has not happened on real data: 0 refusals on 2026-12-13.)
