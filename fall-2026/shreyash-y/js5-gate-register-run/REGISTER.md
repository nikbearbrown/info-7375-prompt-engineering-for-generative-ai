# REGISTER.md: what this agent holds, who controls it, and who it affects

**Written** 2026-12-13 by Claude Code. The values are Shreyash's decisions, from
[`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md) (E1–E5) and
[`inputs/answers-round1b-2026-12-13.md`](inputs/answers-round1b-2026-12-13.md). Each is quoted where it is
used. **[`register.json`](register.json)** is the same register in a form the gate reads every time
it decides ([`js5/register.py`](js5/register.py)). A proposal records the register's fingerprint, so
a register changed after a proposal was built makes that proposal's yes invalid.

The register's seven Chapter 14 fields, in [`register.json`](register.json):

- **owner:** Shreyash Yadav.
- **purpose:** find public postings for the fictional Alex Morgan, check them, and, with a recorded
  yes, add up to five to Alex's local tracker. Nothing else.
- **data_classes:** section 1 below.
- **retention_days:** 30 / 30 / 90 / 90.
- **approver:** Shreyash Yadav.
- **evaluation:** [`evalset/`](evalset/) and `tests/test_js5_*.py`.
- **incident_contact:** Shreyash Yadav.

## 1. Every source and file, labelled by the real policy

**Labels.**

- *public*: as published by an employer or by this project.
- *synthetic*: made up for the project: the persona, seeded, planted and fixture data.
- *personal*: about a real person.

Shreyash's retention decision (E1), word for word: *"Keep raw postings and run outputs for 30 days, and
approval records and Claude transcripts for 90 days. After that, delete the local files using a cleanup
script. I would avoid pushing sensitive records to GitHub because deleting them from the latest commit does
not remove them from its history."*

| Source or file | Label | Stored | Kept | Deleted how |
|---|---|---|---|---|
| Postings as the boards' public APIs served them: `runs/<run>/*/collect/*/raw/*.json` | public | this folder; pushed to the public fork | 30 days (E1) | `python3 -m js5 cleanup --apply` deletes a dated run folder's files after 30 days. Pushed copies stay in git history |
| Each posting's own page asked again: `runs/<run>/*/lookups/` | public | same | 30 days | same |
| Run outputs: `report.md`, `report.json`, `check-report.json`, `filter.jsonl`, steps | public (made from public postings and the synthetic persona) | same | 30 days (E1) | same |
| The notes store `runs/memory/`, and `runs/planted/`, `runs/state/` | public and synthetic | same | **not enforced** | **Gap:** these folders have no date in their name, so the cleanup lists them as `kept_undated` and never deletes them ([`evidence/js5/cleanup-dry-run-2026-12-13.json`](evidence/js5/cleanup-dry-run-2026-12-13.json)) |
| The persona Alex Morgan: [`persona/alex_morgan.json`](persona/alex_morgan.json) | synthetic (fictional, JS1 `CONTRACT.md`) | this folder; fork | while the project exists | by hand |
| Seeded, planted and fixture postings: `seed/`, [`evalset/planted/`](evalset/planted/), `tests/fixtures/`, `tests/js5_fixtures.py` | synthetic, each labelled in the file | this folder; fork | while the project exists | by hand |
| Proposals: `gate/proposals/`, `gate/review/` | public (built from public postings) | this folder; fork if pushed | 90 days, as approval records | **not enforced:** the cleanup deletes only `gate/archive/<date>/`, and nothing moves files there, so the script never deletes these (review finding R7) |
| **Decision records:** `gate/decisions.jsonl`, with Shreyash's name, his typed reason and the times | **personal** | this folder; pushing is section 5's question | 90 days (E1) | **not enforced by the script:** it lists a live log for a person once its oldest record is 90 days old. **A pushed copy cannot be deleted from git history.** |
| The run log, ledger and pause file: `gate/audit.jsonl`, `gate/ledger/`, `gate/heads.json` | personal (they name Shreyash as approver) | this folder; fork if pushed | 90 days | as above |
| Alex's tracker: `tracker/alex-morgan.jsonl` (2 rows since 19:44 EST) | synthetic person, public postings | this folder; fork | **30 days** (Shreyash, 22:02 EST) | by hand, then the local copy is deleted: the cleanup script does not cover it. Pushed copies stay in git history |
| Shreyash's answers: `inputs/*.md` | personal (his words) | this folder; fork | **90 days** (Shreyash, 22:02 EST) | by hand, then the local copy is deleted. Pushed copies stay in git history |
| Claude transcripts of this work | personal | his Mac only (`~/.claude/projects/…`), **never in this folder** | 90 days (E1) | by hand. `python3 -m js5 cleanup --transcripts <dir>` lists files older than 90 days and never deletes them |
| His real résumé, contacts and real job tracker | personal | **not in this folder or the fork**: they stay on his machine (the brief) | n/a | n/a |
| Code, tests, `register.json`, the Markdown documents | public (they name Shreyash as owner) | this folder; fork | while the project exists | by hand |
| Scratch copies (decide dry run, barriers, the REFUSE demo) | synthetic or SIMULATED | `/private/tmp/…/scratchpad`, outside the folder | until the OS clears it | not kept |
| **The W3 scratch copy:** `evidence/js5/controlled-failure/w3-copy/`. Its `gate/` holds **copies of the decision log and run log**, naming Shreyash | personal | **inside this folder**; pushed | not decided | **not covered by the cleanup**, which never scans `evidence/` (review finding R7) |
| Other evidence: `evidence/`, `review/` | public; personal where it quotes Shreyash's typed words | this folder; pushed | not decided | not covered by the cleanup |
| JS3's posting corpus: `data/corpus.jsonl` | public | this folder; pushed | not decided | not covered by the cleanup |

**Shreyash's retention decision for the tracker and `inputs/`** (22:02 EST, [`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md)):

> There is still no contest route or assigned maintainer. Keep the tracker for 30 days and the inputs for 90 days, then delete the local copies. Files already pushed to GitHub will remain in its history.

**Deletion, tested like any other behaviour** (Chapter 14).

- [`tests/test_js5_register.py`](tests/test_js5_register.py) `Retention` runs the cleanup on labelled
  FIXTURE files with dates passed in. A dry run deletes nothing. `apply` deletes exactly the listed
  files and nothing outside the folder. A 2026-09-01 approval archive is deleted under the 90-day
  rule. A transcript is listed and never deleted.
- The real dry run today found nothing due. The oldest run, `20261125T220655Z`, is 18 days old, so
  the first deletion is due on 2026-12-26.

## 2. Who decides, who can pause, and what the agent may never do

- **Who decides what the agent may do.** Shreyash alone. A2: *"Only I can approve. Claude, the agent
  and other automated tools can never approve on my behalf."*
  - The gate enforces it: case 8, `test_b08_non_human_approver`.
  - `decide` refuses to run without an interactive terminal, so Claude Code cannot record a yes
    *through `decide`*. **That is the only barrier.** A direct call to the library
    (`State.append_decision`, for example from `python3 -c`) needs no terminal and writes a record
    the gate cannot tell from Shreyash's (review finding R1, corrected after the review). The name is
    typed, not verified: a speed bump, not authentication.
  - The one thing a yes allows is A1: *"My yes only allows the agent to add approved postings to Alex's
    local tracker as "to apply.""*
- **Who can pause.**
  - Shreyash: `python3 -m js5 pause` in a terminal.
  - Nobody else today. Round 1b, question 2: *"Nobody yet, only me"*. `maintainer` is `null`.
  - The agent pauses itself on one of four serious violations. Shreyash, round 1b, question 3, word for word:

    > All four count as serious violations:
    > - Any action on the never-list.
    > - Claude, the agent or another tool acting as the approver.
    > - Unauthorized changes to approval records, the single-use ledger or audit logs.
    > - Any request to contact a host outside the allow-list.
    > The agent must stop immediately, record the reason and wait for me to review the issue. Only I can allow it to resume.

  - Each of the four is tested in `tests/test_js5_gate_more.py`. A real REFUSED-and-paused run on a
    scratch copy is in [`evidence/js5/refuse-demo-2026-12-13.json`](evidence/js5/refuse-demo-2026-12-13.json).
- **Who can resume.** Only Shreyash (E2): `python3 -m js5 resume`, terminal only. A pause also ends
  every yes given before it (A4), even after a resume (`test_a_pause_after_the_yes_ends_it_even_after_resume`).
- **Never.** The agent never does any of the following.
  - From the brief: applies, emails, messages, or logs in.
  - From A1: contacts anyone.
  - From E3, word for word: *"Add uploading resumes, sharing personal information, bypassing access
    restrictions, changing approval records and removing audit logs to the never-list."*
  - Claude Code added nearby forms to the list in `register.json`: "application", "submit",
    "reach out", "scrape", "store personal".
  - How it is enforced:
    - Structure: the agent has no code that sends, posts, uploads or logs in. Its network policy
      allows only GET to three hosts ([`jsagent/policy.py`](jsagent/policy.py),
      [`js4/lookup.py`](js4/lookup.py)).
    - The gate: it refuses every action except `add-to-tracker-as-to-apply`, and a never-list word
      in an action or an unknown field pauses the agent.

## 3. People, consent, and how to contest a result

| Person | Their data here | Consent | Can they contest? |
|---|---|---|---|
| **Alex Morgan** | the persona, the tracker | **none: Alex is fictional.** A simulated person cannot consent, so nothing here counts Alex's "agreement" as anyone's consent | n/a |
| **Shreyash Yadav** (owner, approver) | his name, typed reasons and answers in `gate/` and `inputs/` | his own decisions as owner. On 2026-12-13 at 19:39 EST he chose to keep his real name as approver and signer (question dialog, option "Keep my name") | he controls the records; see section 5 for pushing them |
| **Employers** (Oscar, Klaviyo, Linear, Palantir, Whoop) and anyone named in a posting | their public postings, read through public APIs and stored as served | **not asked.** The basis is that the postings are public and used read-only, inside each API's terms. That is a basis, not consent. The agent never contacts them | **not yet.** E4, word for word: *"An employer or a person can contact the project maintainer privately to report incorrect information. I will review the original evidence, correct the mistake and record what changed."* But round 1b, question 4: the route is **"Not set up yet"**, so `contest_route` is `null` |
| Course staff reading the fork | none of theirs | n/a | n/a |

**Contesting today.**

- In code, `python3 -m js5 contest --key <posting> --what <claim> --from <who>` holds a posting.
  Every proposal containing it is DEFERRED until Shreyash closes the contest
  (`test_a_contested_posting_holds_the_proposal`).
- What is missing is the way in. An employer who thinks the agent misread their posting has no
  listed channel to Shreyash, so the code path cannot be reached from outside. **Unresolved, and
  recorded as unresolved** rather than assigned to a channel nobody agreed to (Chapter 14).

Chapter 14's five questions for the route:

1. Can a person challenge a result? Not yet: there is no channel.
2. Can they get an explanation? The queue file gives a reason for every posting not offered.
3. Can they reach a human who can correct the record? Shreyash can, once a channel exists.
4. Are downstream copies updated? No: pushed copies stay in git history.
5. Can they appeal beyond the owner? No.

## 4. The case where the right output is "stop and ask a person"

Shreyash, E5, word for word: *"If a posting has unclear visa sponsorship requirements, the agent should stop
and ask a person instead of guessing."* A5:
*"Escalate if the issue needs someone with more knowledge, such as an immigration advisor for unclear
visa requirements."*

- **How the agent does it.** Stage check S3 reads the whole posting. A work-authorization sentence that
  is neither clearly "cannot sponsor" nor clearly "sponsors" becomes **ESCALATED**. An escalated
  posting is never offered for a yes, and the agent does not guess.
- **Shown.** A PLANTED copy of a real Day 3 posting with one added sentence, *"You must be authorized
  to work in the United States."*, comes out `escalate`
  ([`evidence/js5/deferral-case-E5-2026-12-13.json`](evidence/js5/deferral-case-E5-2026-12-13.json)).
  The unit tests do the same with two constructed sentences (`test_an_unclear_authorization_sentence_is_escalated`).
- **Who is asked.** Nobody yet. `escalation_contact` is `null`, because nobody has accepted the role
  (round 1b, question 2). An escalated posting therefore waits.
- **What happened for real on Day 4.** No posting needed escalation (0 escalated). The agent stopped
  and waited for a person twice:
  1. The Linear posting was **held**: its location claim failed, and its listing could not be
     checked again, because Ashby has no single-posting page.
  2. The 03:32 EST proposal expired with no answer and became **DEFERRED** ("timeout is not
     approval": [`evidence/js5/case14-real-expiry-2026-12-13.txt`](evidence/js5/case14-real-expiry-2026-12-13.txt)).

## 5. Pushing the gate's records

E1 says to avoid pushing sensitive records, because a pushed file stays in git history after it is
deleted. `gate/decisions.jsonl` and `gate/audit.jsonl` hold Shreyash's name, his typed reason and the
times. They are also the evidence that he, and not a tool, approved. They are committed locally.
**Shreyash's decision on pushing them:** recorded in [`README.md`](README.md#what-shreyash-decided-at-the-end).
