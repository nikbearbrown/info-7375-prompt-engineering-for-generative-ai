# REGISTER — AI-use register for the job-search agent

**2026-12-03 · Smit P.'s decisions (owner, pause, retention, deferral case) chosen from options Claude
offered; Claude wrote the register up and checked each line against the files.**

## Executive summary

This page is the house rules for the job-search agent, written the way a team would write them.
It covers:

- **Data.** Every piece of data the agent touches, whether it is public, invented or personal,
  where it lives, how long it is kept and how it is deleted.
- **Control.** Who decides what the agent may do, and who can pause it.
- **Limits.** What the agent may never do.
- **People.** Whose information is involved, whether they agreed, and how someone could object
  to a result.
- **Deferral.** One case where the agent must stop and ask a person.

## 1. Data

Labels follow the privacy rules this project has used since Job-Search Agent 1:

- **public** means published by its owner for anyone to read;
- **synthetic** means invented for the project;
- **personal** means about a real person, and stays on the owner's machine unless it is only
  that person's own decision record.

| Data | Label | Where it is stored | How long | How it is deleted |
|---|---|---|---|---|
| Job-board responses (`runs/*/raw/*.json`), from the public Greenhouse, Lever and Ashby APIs | **public** | this folder (Smit's Mac); the committed runs also on GitHub | local copies that are not committed: **30 days** (Smit's choice); committed runs: kept as graded evidence | `python3 src/retention.py --delete` removes untracked raw files older than 30 days. Committed files: `git rm` and a commit, but **git history keeps a copy**, so deletion from the repository is not complete deletion |
| Memory (`memory/state.json`, `notes.json`, versions, logs): ids, titles, locations, claims and ≤400-character excerpts of posting text | **public** (derived from public postings) | this folder; committed | as above | as above |
| The candidate résumé (`persona/aarav-patel.resume.json`, "Aarav Patel", `@example.com`, `555` phone) | **synthetic** | this folder; committed | for the life of the project | a commit |
| Smit's approval decisions (`runs/*/approval.json`, `recovery/approval.json`): the name "Smit P.", decision, time | **personal** (Smit's own decision record, committed with his consent as part of the graded work) | this folder; committed | as graded evidence | a commit; git history keeps a copy |
| Approved shortlist (`private/shortlist-*.md`) | **personal** (what Smit chose to pursue) | Smit's Mac only; `private/` is git-ignored | 30 days | `src/retention.py --delete` |
| Smit's real résumé, tracker, contacts, conversation transcripts | **personal** | never in this folder | — | — |
| Text sent to Claude: run counts and ids (summary); quoted posting sentences (Job-Search Agent 4's sponsorship check) | **public** (counts, ids, public posting text) | Anthropic's service, under its terms | not controlled by this project | not controlled by this project; that is why no personal data is sent |

## 2. Owners

| Question | Answer |
|---|---|
| Who decides what the agent may do? | **Smit P.**, by editing `APPROVAL.md`, this register, or the agent's budgets (Job-Search Agent 4's plan rule B2), in a commit. |
| Who may approve a shortlist? | **Smit P. only** (APPROVAL.md section 2; enforced by `gate.verify`, test `test_only_smit_may_approve`). |
| Who can pause it? | **Anyone** with access to the folder, by creating `config/PAUSE`. Pausing is always allowed. The gate (`gate.py`) and the only action (`use.py`) then refuse to run. The collector (`agent.py`) and the test scripts (`embarrass.py`, `controlled_failure.py`) do **not** check it, so a pause stops approval and use, not collection. The test `test_pause_file_is_seen` checks that the pause is detected, not that each script refuses. **Only Smit** removes the file to resume. |
| Who answers questions the agent must not decide? | a **course TA** (Smit's choice; APPROVAL.md section 3). |

## 3. Never

The agent may never do any of these. None of them exists in the code, so the agent cannot do them:

- apply to a job, submit a form, or log in anywhere;
- email, message or contact anyone, or send a draft. It writes no drafts;
- fetch any host outside the allow-list `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`,
  or follow a redirect (`agent.check_url`, `_NoRedirect`);
- store another person's data beyond the public posting text it was given. It does not collect
  names, profiles or contact details of recruiters or employees;
- approve its own proposal, or treat a Claude reply as an approval;
- interpret visa or work-authorization terms for the candidate (section 5).

## 4. People

| Person | Whose data | How they consented | How they could contest a result |
|---|---|---|---|
| Smit P. (owner) | his decisions and name ("Smit P.") | chose to build and run the project, and to commit his decisions as course work | he owns the files; he can change or remove them |
| Aarav Patel | **fictional**: an invented persona | **a simulated person cannot consent, and none is claimed**. Using a persona is what keeps a real person's data out | — |
| Employers and their staff | public posting text. The only email addresses in today's responses are role mailboxes (`reasonableaccommodations@airbnb.com` and its French form `raisonnableaccommodations@airbnb.com`, `accommodations-ext@figma.com`, `security@linear.app`), and none of them was copied into the notes | **no consent was asked**. The postings are published for job seekers to read; the project relies on that, and on each API's public terms | write to Smit (through the course repository's issues). The posting's entries are then removed from memory, and the change is committed and logged. A wrong verdict ("dead", "non-US") can be checked against the live source |
| A course TA | the escalation contact: receives a quote from a posting, never personal data | asked at the time of escalation; no TA data is stored | — |

**Not checked:** posting texts were scanned for email addresses only, not for people's names, so a
posting that names a hiring manager would be stored as part of its ≤400-character excerpt.

## 5. Deferral: a case where the responsible output is "stop and ask a person"

**Visa and work-authorization wording that is not a plain yes or no** (Smit's choice). An example:
"Work authorization for employment in the United States is required (CPT/OPT with 2-year STEM
extension is acceptable)", a real Airbnb sentence seen in Job-Search Agent 4.

For an F-1 OPT candidate, whether that sentence is good news depends on details only a person with
the facts can weigh: the OPT end date, the STEM extension, and the employer's E-Verify status. The
agent's answer is **escalate**: it stops, shows the exact quote, and marks the posting
"needs a TA". **It sends nothing:** the person takes the quote to the TA. It never labels such a
posting suitable or unsuitable.

This is enforced by `gate.judge_posting`, tested by `test_escalate_unclear_authorization`, and
observed on **SEEDED-6**, a posting written with that real wording, in `eval/embarrass-results.json`.
The live run on 2026-12-03 had no such posting among those that passed the filter (escalate count 0
in `runs/live-20261203/gate-evaluation.json`).

**Correction after the review (finding 3, judged genuine by Smit).** An earlier version of this
section cited SEEDED-4 as this case. SEEDED-4 says "authorized to work in the U.S. without
sponsorship", which is a plain no. It was escalated only because the sentence splitter cut it at
"U.S." and lost the "without". That was a detection miss, not the deferral working. After the fix it
is refused.
