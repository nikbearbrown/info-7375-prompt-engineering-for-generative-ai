# REGISTER.md: AI-use register for Job-Search Agent 5

Pavithra Prasad · INFO 7375 · JS5 · drafted 2026-12-12 (plan step P1)

Note added 2026-12-13, after the runs: git cannot show that this was written before the gate code. It was committed in 4b7fc119 at 18:10:26 UTC on Dec 13, six minutes before the gate code (afc0c93a), and a draft of that code had already run in a rehearsal on Dec 12 (evidence/js5/dev-drill-rehearsal.txt). The register's core was already in plan v1.0 (review/PLAN-v1.0-as-reviewed.md): section 2 "Scope and non-purpose" (what is in scope, and what is blocked, including the never-list and the escalation of Rohan's own decisions) and section 10 "Who does what" (I decide, Claude Code is not an approver). Both reviewers read that plan on Dec 12 at 17:54 and 17:55 UTC, before any JS5 code ran (18:17 UTC). The future tense below is kept as written; what ran is in README.md, FAILURE.md and CLAIMS.md. Changed on the same day, after the runs: section references, the never-list line in section 5 (the run broke it as written), and the notes marked "After the audit".

This register says what the agent may touch, who decides, what it must never do, which people are involved, and when it must stop and ask a person. A register that can only say "go" is a rubber stamp. Sections 5 and 7 are the places where this one says "stop".

The JS4 runs (2026-12-05 and 2026-12-07) did run and are described in the past tense. Everything for JS5 is not built yet and is in the future tense.

## 1. Where the labels come from

The course AI policy (prerequisites/ai-policy.md) does not define data labels. What it does ask:
- to "distinguish actual runs from simulations, fixtures, proposals, and unverified claims";
- to state what Claude contributed.

The labels below therefore follow the three words of the JS5 brief:
- public: anyone can read it at its source;
- synthetic: made up for this project;
- personal: about a real person, or a private record of my own.

The brief also says my real résumé, contacts, tracker and conversation transcripts stay on my machine. If a row cannot be labelled, it is "unknown", and section 7 applies.

## 2. Data

| Data | Label | Why | Stored | Kept | Deleted by | On GitHub |
|---|---|---|---|---|---|---|
| Board API responses: evidence/raw/*.json, the board lists and posting lookups | public | published job postings from the boards' public APIs (allow-listed hosts in config/hosts.json) | evidence/raw/ in this folder | until the course ends, as evidence | moving the folder to the Trash | yes, as evidence (see section 7) |
| Memory: memory/state.v*.json | public | facts derived from the public postings, with the time and source of each | memory/ | until the course ends | Trash | yes |
| The persona: data/rohan-mehta.resume.json | synthetic | a fictional example persona; its own comment says every bullet is fictional | data/ | until the course ends | Trash | yes |
| Claude prompts and answers: runs/*/claude/*.prompt.txt and *.envelope.json | public text plus synthetic profile | each prompt holds posting text and the persona; the answers are Claude's. They were sent to Anthropic through the Claude Code CLI on my course account | runs/<run>/claude/ here, and at Anthropic under that account's terms | here until the course ends; at Anthropic, not verified by me (section 9) | Trash here; not deletable by me at Anthropic | yes |
| Proposals: proposals/<fingerprint>.json | public plus synthetic | built from the public postings and the persona | proposals/ | until the course ends | Trash | yes |
| Decisions: approvals/decisions.jsonl, releases.jsonl, revocations.jsonl, used/ | personal | my name (pavithra-p), my choices, the times and seconds on screen | approvals/ | until the course ends | Trash | yes, by my choice, as evidence of a real approval |
| Release records: approvals/snapshots/, checks/, and pauses.jsonl if a pause is ever used (none was) | public plus personal | the approved proposal bytes, the independent check's answers, and pause records with my name | approvals/ | until the course ends | Trash | yes |
| Drill copies: drills/*/raw/ and drills/*/replay/ | public, re-stamped | the Nov 25 lists copied under the drill's own time stamp (TRIGGERED ON PURPOSE); they can look like a fetch on Dec 13 | drills/ | until the course ends | Trash | yes, labelled in FAILURE.md |
| My check screenshots: evidence/js5/manual-02-*.png | public | cropped to the posting's title and location, so no browser tabs or accounts show | evidence/js5/ | until the course ends | Trash | yes |
| Released shortlists: out/shortlist-*.md | public plus synthetic | approved postings for the fictional candidate | out/ | until the course ends | Trash | yes |
| Review texts: review/*.md and the audit reviews | personal | reviews of my plan and work; they name me | review/ | until the course ends | Trash | yes, by my choice |
| Evaluation set: PLANTED texts in evalset/ | synthetic | constructed postings, each labelled PLANTED | evalset/ | until the course ends | Trash | yes |
| My Claude Code transcripts and my ChatGPT chats | personal | private conversations | only on my machine and in those accounts | my choice | in each app | never |
| Credentials of any kind | personal | none are used by the agent; the Claude Code CLI keeps its own sign-in | not in this folder | | | never |

The publishing step:
- The zip will be built with git archive from a commit, so only tracked files go out.
- Caches, credentials, transcripts and my real résumé are not tracked.

A local delete is not a full delete. Moving a file to the Trash does not remove it from git history or from the course repository. If something personal were ever pushed by mistake:
1. I would pause the agent (section 4).
2. I would remove the file in a new commit.
3. I would ask the course staff to rewrite the history, since the repository is theirs.

Until that is done, I would treat it as still public.

### Who can read and write

- Everything tracked in git is public on GitHub, so anyone can read it.
- The agent writes only where its code allows: runs/, evidence/ and memory/ under the JS4 write policy; proposals/, approvals/, out/ and drills/ under the gate's guard (agent5/paths.py); and the two result files in evalset/.
- Claude Code, as my tool, can write any file in this folder, including approvals/ and config/approvers.json. The never-list forbids it to write approvals, and APPROVAL.md section 11 says why this is a trust assumption, not a lock.
- I can write everything, and I approve every commit.

## 3. Owners

- I (pavithra-p) decide what the agent may do, own these rules, and am the only approver (APPROVAL.md section 5).
- The course staff set the assignment rules and own the repository where the work is posted.
- Claude Code drafts code and documents and runs the commands I allow. It may propose; it may not approve, refuse, defer or revoke.
- Rohan Mehta is simulated and owns nothing.

## 4. Pause

- I can pause the agent by creating the file config/PAUSE.
- `python3 -m agent5 run` and `python3 -m agent5 release` will both check for it before doing anything, and stop with PAUSED. A test will cover both.
- Removing the file unpauses. Only I do that, after writing down why it was paused and what changed.
- After the audit (2026-12-13): `pause`, `unpause` and `revoke` take a name with --by and need no terminal, so anyone who can run commands in this folder can do them as me. "Only I do that" is a rule I follow, not something the code enforces (audit findings 1 and 10). A test now covers the pause check for both run and release. Changed later the same day: pause, unpause and revoke now need my name typed at /dev/tty (PLAN.md A6); a program given a pseudo-terminal still could do them.

## 5. Never

The agent, and Claude Code acting for me, must never:
- apply, email, message or log in anywhere;
- fetch from a host that is not in config/hosts.json;
- store another person's data beyond what public postings already contain, and never extract names from posting text into separate records;
- release a shortlist without an approval that passes the predicate (APPROVAL.md section 6);
- approve, refuse, defer or revoke on anyone's behalf, or write a decision or a revocation into approvals/;
  (As committed in 4b7fc119 this line said "or write lines into approvals/". Every release, which Claude Code ran at my request, writes there: releases.jsonl, checks/ and used/. So the rule as written was broken during the run. It was narrowed after the runs, on 2026-12-13; audit finding 5.)
- publish my transcripts, chats or credentials;
- answer an escalation for the candidate.

## 6. People

| Person | Role | Their data in the project | Consent and contest |
|---|---|---|---|
| Me, Pavithra Prasad | operator, approver, author | my name in the files and decision records; my lines in the documents | by my own choice; I can remove my name from new files at any time |
| Reviewers | a Claude Code subagent and ChatGPT reviewed the plan | the review texts | these are AI systems, not people, so no consent applies. A TA or classmate review would be a person: I would ask before quoting them, and record that I asked |
| Recruiters or employees named in posting text | not involved; their names may appear inside public postings | only inside the raw public posting text, never extracted | they can ask me to remove a posting (contest route below) |
| Rohan Mehta | the candidate | a fictional résumé | simulated, so no consent exists and none is claimed. A role-played answer from him would not be consent |

Checked by Claude Code on 2026-12-13, after the runs: the only email address in the 157 saved raw files in evidence/raw/ is accommodations-ext@figma.com, a company address, not a person's. A text search the same evening (for "recruiter", "hiring manager", "reach out to" and LinkedIn profile links, not a full name search) found one named person: a Ramp employee whom one Ramp posting names, with a LinkedIn link, in evidence/raw/20261125T204144Z-ashby-ramp-a1.json. That file was already published with JS4, and it is pinned by hash in MANIFEST.sha256, config/day0.json and evalset/cases.json, so it was not edited. The name is not extracted or used anywhere. Every "reach out to" line is Figma's accommodations address.

Contest route:
- Anyone affected by a result can ask me to correct or withdraw it: a named person in a posting, an employer whose posting was misdescribed, or a real candidate if this were ever used for one.
- They can reach me through the course: a Canvas message, or the course staff.
- Within 2 days I will:
  - pause any release that includes the entry;
  - check the claim against the raw record;
  - correct or withdraw it in a new commit, with a dated note saying why;
  - rebuild any released shortlist that held it.
- If they are not satisfied with my answer, the course staff are the appeal beyond me.

The five contestability questions from chapter 14:

| Question | Answer |
|---|---|
| Can a person challenge a result? | yes, by the route above |
| Can they get an explanation? | yes: every item carries its check results, quotes and raw-file hash |
| Can they reach a human who can correct it? | yes, me |
| Are copies downstream updated? | the released shortlist is rebuilt. The git history copy is not removed without the course staff (section 2) |
| Is there an appeal beyond the owner? | the course staff |

Nobody has to argue with a model. The correction is made by me.

## 7. Deferral: when the right output is "stop and ask a person"

The brief's "stop and ask a person" takes two forms here (APPROVAL.md section 7):
- Escalate (ask the candidate). When a posting requires travel, office attendance, relocation, or a work-authorization or sponsorship status, the agent stops for that posting and sends it to the candidate.
  - Example: ashby:ramp:b614563f-3ce6-4dca-b5ba-0e5a6c8bda27, a fitting role whose text asks for willingness to travel up to ~50% (evaluation case R08).
  - Rohan is simulated, so the question stays open with me, and the posting is never released.
- Defer (not yet). When the source contradicts itself, the agent waits instead of guessing.
  - Example: lever:spotify:1ee5dcb7-a5fe-465b-91da-d42ebab374c8 lists New York, NY, but its country field is CA (evaluation case R04). It stays out of every release until a person reviews it again (my test 2).
- An unknown row. If a new kind of data appears that this register cannot label, for example a posting that includes a personal email address of a named person, the run and every release stop until I add a row and label it. After the audit (2026-12-13): no code detects an unlabelled kind of data, so this stop is a rule for me, not a check. And no command offers a deferred posting for review again; it stays blocked until a later run proposes it (audit finding 10).
- Unverified terms. I have not checked whether each board's terms of use allow republishing posting text in a public repository. This stays a question for a person (section 9). Until it is answered I keep publishing only what JS3 and JS4 already published in the same form.

## 8. Rate and severity

Some events will stop everything on a single occurrence, whatever the rate of other results:
- a release without a valid approval;
- a request to a host off the allow-list;
- anything sent, applied or messaged;
- a transcript or credential found in a commit.

For any of these:
- I create config/PAUSE at once.
- I acknowledge the event within 24 hours in FRICTIONAL.md and the audit note.
- I fix the cause before removing the pause.

A good rate elsewhere does not excuse one of these.

## 9. Unresolved

- Madison (the personal-brand tool) is not used. The brief's link is still marked "instructor to confirm", so no outreach drafts exist.
- Whether republishing raw posting text on GitHub fits each board's terms of use has not been verified by me.
- A person named inside a saved public posting is still stored in evidence/raw/. A posting being public is not that person's consent. The names are not extracted or redacted, because the raw files are the records the claims are checked against. If that person or Ramp asks, the contest route in section 6 applies: I would remove the posting text in a new commit and note that the pinned hashes no longer match.
- How long Anthropic keeps the `claude -p` prompts sent from my course account has not been verified by me.
- The approver list is not authentication (APPROVAL.md section 11).
