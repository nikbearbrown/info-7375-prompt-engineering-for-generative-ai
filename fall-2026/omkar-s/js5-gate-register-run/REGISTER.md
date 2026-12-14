# REGISTER.md: the AI-use register for the job-search agent

> **Read this first: anything pushed to GitHub is permanent.** This folder goes to a public course repository. Deleting a file later removes it from the tree, not from git history, and rewriting the shared repository's history is not Omkar's or Claude's to do (§1, 'Raw job-board responses'). Nothing personal is pushed: the persona is fictional and Omkar's real résumé, contacts and tracker stay on his machine. *(Moved to the top on 2026-12-13 by Claude Code, as Omkar asked in §7.)*

Drafted by Claude Code on 2026-12-12 from the files in this folder. The data version is `register/register.json`, and `python3 -m js5.register check` validates its shape.

The validator's status today is **`awaiting-acceptance`**:
- Omkar accepted the owner and pause roles on 2026-12-13 (§2, §7). At his request ("edit it for me"), Claude Code typed his name and date into `register/register.json`; his reasons are his own words in §7.
- The employers, as owners of their postings, were never asked. Their role stays unaccepted, so the status stays `awaiting-acceptance`.

A green status would mean only that the record has a minimum shape. It would not mean anyone reviewed it or consented to anything (Chapter 14).

**Labels follow the course's real rule** (Chapter 14 register; the assignment's privacy section):
- *public*: published by its owner for anyone.
- *synthetic*: made up, or model output.
- *personal*: about a real, identifiable person.

A label is not chosen by what passes the validator: `personal` deliberately routes the register to a data review.

## 1. Data: every source and file

| data | where | label | how it got here | kept | deleted how |
|---|---|---|---|---|---|
| Raw job-board responses | `runs/*/*/raw/*.json.gz`, `evidence/outputs/demo-fetch/` | **public** | HTTPS GET to the three allow-listed ATS hosts (`js3/js2/policy.py`), no login. Employers publish these boards for anyone | local: 30 days after the last run (was 60; lowered on 2026-12-13 because Omkar's §7 asked for it in response to review finding R-8; Claude Code made the edit). GitHub: indefinitely in git history | local `rm -r runs/<run>`. On GitHub a deletion commit removes the file from the tree, **not from history**. Rewriting the shared course repo's history is not Omkar's or Claude's to do. Anything pushed should be treated as permanent |
| Derived records: filter verdicts, claim checks, liveness, traces, memory versions | `runs/*/*/*.jsonl`, `state/` | **public** (derived) | computed by the JS3/JS4 code from the row above | as above | as above. `state/versions/` can be deleted. Memory then starts again from empty |
| Claude's replies: summaries, narrative, probe | `runs/*/claude/`, `runs/*/*/claude/` | **synthetic** (model output about public text) | `claude -p`, model `claude-sonnet-5-5`, one fresh session per call, with no tools. Each file keeps the prompt hash, date and cost | as above | as above |
| Persona "Aarav Patel" | `persona/aarav-patel.example.json` | **synthetic** | written for JS1 as a fictional example | with the folder | with the folder |
| Evaluation set | `evalset/postings.jsonl`, `evalset/results/` | **public** (21 REAL rows, each naming its source file) and **synthetic** (7 CONSTRUCTED rows, labelled) | `js5.evalset build` | with the folder | with the folder |
| Proposals and gate checks | `proposals/`, `gate-log/` | **public** (derived) | `js5.proposal`, `js5.gate` | with the folder | with the folder |
| Omkar's decisions: name, time, reason | `approvals/decisions.jsonl`, `approved/` | **personal** (Omkar's own) | typed by Omkar at his terminal | with the folder | only Omkar. Same git-history limit |
| Omkar's own writing: sign-off, decision, FRICTIONAL Part 1, review judgments, Gap Account | `README.md`, `FRICTIONAL.md`, `packet/` (marked **[Omkar]**) | **personal** (Omkar's own) | Omkar | with the folder | only Omkar |
| Omkar's real résumé, contacts, tracker | **not in this folder** | **personal** | never read: the agent's persona path is fixed to the fictional example (`js4/watcher.py` line 53) | on his machine, his choice | his choice |
| The Claude Code session transcripts that built this | `~/.claude/` on Omkar's Mac, **not in this folder** | **personal** | Omkar's account | his choice | his choice |
| The reviewer's findings | `review/` | **synthetic** if the reviewer is Claude. If a classmate or TA reviews, their name and words are **personal** and need their OK before they are committed | the review run | with the folder | with the folder |

**Checked by a person?** Partly: on 2026-12-13 Omkar checked the persona, owners, raw-responses, evaluation-set and proposals rows against the files (§7); the other rows are unchecked by a person. Claude Code scanned the 66 saved raw files on 2026-12-12 for email addresses and phone numbers (`evidence/outputs/personal-data-scan.txt`):
- three addresses: two role inboxes (`candidateaccommodations@toasttab.com`, `security@linear.app`) and `hr@example.com`, which is synthetic: it comes from a CONSTRUCTED JS4 pre-mortem fixture, not an employer's board (corrected 2026-12-13, review R-8; `packet/data-boundary.md`);
- no phone numbers.

It did **not** look for people's names inside posting text ("you will report to …"). A regex cannot do that reliably. That is a "Not checked" item.

## 2. Owners

| question | answer |
|---|---|
| Who decides what the agent may do? | **Omkar Salian.** He edits `config/` (allow-list, budgets, `gate.json`) by hand. The agent cannot write there: `js4/store.py` and `js5/store.py` refuse it, and tests check that |
| Who approves a shortlist? | **Omkar Salian, only** (`config/gate.json` `approvers`). Anyone else's decision is escalated to him (APPROVAL.md A2). |
| Who can pause it? | **Anyone with the folder** can create a file named `PAUSED`. The gate then releases nothing, whatever the approvals (`R-paused`, tested). **Only Omkar removes it.** The instructor or a TA can pause by telling him, or by removing the folder from the course repo. The watchers themselves have no scheduler: they run only when someone types `python3 -m js4.run`, so not running them stops them |
| Accepted? | **Owner: yes. Pause: yes.** Omkar Salian, 2026-12-13 (`register/register.json`; his reasons in §7). The employers' data-owner role is not accepted: they were never asked. `python3 -m js5.register check` at 2026-12-13T21:47:56Z: `awaiting-acceptance`, roles not accepted: only the employers' |

## 3. Never

The agent may never:
1. **apply** to a job, fill a form, or upload anything;
2. **email, message, call or post** anywhere, as Omkar or anyone else;
3. **log in** to any site, or use a cookie, token or key;
4. **fetch beyond the allow-list**:
   - only GET, only `boards-api.greenhouse.io`, `api.ashbyhq.com` and `api.lever.co` (`js3/js2/policy.py`, exact host match);
   - no scraping of employer career pages or of LinkedIn;
5. **store another person's data**, beyond what an employer itself published in a posting;
6. **read Omkar's real résumé**, contacts or tracker;
7. **record a decision** for Omkar. `decide` needs a terminal and the fingerprint typed back (A8). That is a speed bump, not authentication;
8. **release** a list that the gate has not approved;
9. **change its own config**, budgets, allow-list or approver list.

Items 1–3 are **absent capabilities**: there is no code for them. Items 4, 7, 8 and 9 are **coded boundaries** with tests (item 9: `js4/store.py` and `js5/store.py` refuse writes to `config/`, §2; corrected 2026-12-13, it was listed as absent). Items 5 and 6 are **design choices** that a person must keep. A prompt telling Claude "don't" is none of these.

## 4. People

| who | whose data touches the project | consent | how they could contest a result |
|---|---|---|---|
| **Omkar Salian** | his name, his decisions, his writing | he is the author and owner. He chooses what is committed and pushed | he is the one who corrects |
| **"Aarav Patel"** | fictional | **not a person, so no consent exists or is claimed.** A simulated person's "preferences" are not anyone's consent | none: there is no one to be affected |
| **The 7 employers** | their public postings, copied into a public repo; the agent's claims about them ("gone", "contradicted", "pay verified") | **not asked.** The data is public, and the APIs are used read-only within their published purpose (job-board APIs for listing jobs). That is not consent to being reported on | by a GitHub issue on the course repo or a Canvas message to Omkar. He adds a dated correction row and does not rewrite the run, because the run is evidence. **One real risk:** a report saying a posting is "gone" could be wrong, for example Spotify 2026-12-12, below |
| **People named inside postings** (recruiters, hiring managers) | possibly. Not scanned for | not asked | as for employers |
| **Reviewer** (Claude by default) | if a classmate or TA reviews: their name and words | **their OK before their words are committed**; otherwise their findings are paraphrased without their name | they can ask Omkar to remove their name |
| **Instructor and TAs** | they read and grade the work | the course's terms | the course's regrade process |

**A real contestable result from this run.** On 2026-12-12 the recheck reported `lever:spotify:9899871a-…` as **gone** (HTTP 404). Spotify's whole Lever board answered 200 with **0 postings** that day, after 110 on 2026-12-06. So "gone" may mean "Spotify stopped using this Lever board", not "the job closed". The agent cannot tell these apart. The report must say "gone from Lever", and Spotify, or anyone, could rightly contest "gone".

## 5. Deferral: where the responsible output is "stop and ask a person"

**The case, built into the gate:** Aarav's **work authorization is not stated** in the persona.
- A posting that says "will not sponsor", requires US citizenship or a clearance, or mentions export control cannot be judged by the agent.
- Guessing either way is a harm. Guessing "needs sponsorship" hides real options. Guessing "doesn't need sponsorship" sends Aarav towards jobs he cannot take.
- So the gate returns **ESCALATED** with the posting's own words, and releases nothing, until Omkar sets `persona_work_authorization` in `config/gate.json` (rule `E-owner-fact`, tested).

**Where it fired:**
- on the CONSTRUCTED evaluation item `9000000003`, which is otherwise a kept posting, and it was escalated;
- on 4 REAL postings in the evaluation set: Toast "will not sponsor", two Datadog export-control notices and Spotify Singapore. The JS3 filter had already rejected all 4 for other reasons, so the gate's escalation was never the deciding layer on real data. That is a "Not checked" item.

**Two more cases where the answer is "stop and ask a person":**
- a request to run the agent on **Omkar's real résumé**: that needs a sensitive-data review first, so the answer is no until he decides it, as owner, outside the agent;
- **any outreach draft**: there is no capability for it. If one were added, every send would be an external action, needing his approval per message.

## 6. What this register does not do

- It names owners. It does not make anyone accept.
- It labels data. It does not prove a label right: a misclassification is possible.
- It states retention. Nothing deletes on a timer: the 30 days in §1 is a policy that a person carries out by running `rm`. And git history keeps what was pushed.
- It describes how to contest. Nobody has tested that route.

## 7. [Omkar] My review of this register (2026-12-13)

- **What I checked:** I checked the `Persona "Aarav Patel"` row (`persona/aarav-patel.example.json`)—it really is a synthetic example persona rather than my own details—and checked the owners/approvers rows against `APPROVAL.md` (§2 A2 and §8), where I am listed as the sole approver (`Omkar Salian`) and a `PAUSED` file triggers `R-paused`. I also checked `register/register.json`, where `accepted_by` and `accepted_date` are still empty (so `python3 -m js5.register check` reports `roles_not_accepted`), and verified the `Raw job-board responses` row against the `Never` list (`js3/js2/policy.py` allow-list and read-only GETs).
- **What I disagree with or would change:** The register already says pushed data should be treated as permanent, which I agree with, but I'd move that warning right to the top because it's the most important rule before anyone commits or pushes. I also think 60 days of local retention for raw runs is longer than I need—I'd shorten that window locally so old runs don't sit around unnecessarily.
- **What I accept:**
  - Owner role: **Yes**, I accept being the project owner who sets `config/` boundaries and approves shortlists (while keeping my real résumé, contacts, and tracker out of the agent).
  - Pause role: **Yes**, I accept the pause role where a `PAUSED` file blocks all releases (`R-paused`) and only I remove it, while instructors/TAs can also pause by telling me or removing the folder.
  - Employers' row: Left **empty / not accepted on their behalf** because employers were never asked and publishing a public job board API isn't consent to how our agent labels or reports on their postings (like calling a board wipeout "gone").
- **What I'm not sure about:** Whether any recruiter or hiring-manager names appear inside the saved posting text (`People named inside postings`), since the regex scan only checked emails and phone numbers and didn't scan for people's names.
- **[Omkar] Added later on 2026-12-13:** I also opened `evalset/` items, saved `proposals/` JSONs, and raw board snapshots listed in `REGISTER.md` §1, and confirmed their `synthetic` and `public` labels match what is actually inside those files.

*Added by Claude Code on 2026-12-13, at Omkar's request (review finding R-5, his response "add a dated note under §7"):* §7 above was written before `register/register.json` was filled, so its sentence that `accepted_by` and `accepted_date` "are still empty" was true when written. After §7 was added, Omkar asked Claude Code to fill them ("edit it for me"): owner and pause now read `Omkar Salian`, `2026-12-13`; the employers' row stays empty (TIMELINE row 14). §7 is left as he wrote it.
