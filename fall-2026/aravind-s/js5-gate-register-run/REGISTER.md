# REGISTER.md: what data the job-search agent touches, who answers for it, and when it goes

Version 1, 2026-12-08 (JS5: the gate, the register and the supervised run). I read and approved it on 2026-12-08 ("Yes, commit").
Changed on 2026-12-09 after the outside review, by my choice (the parts marked there), and on 2026-12-12 before submission (marked *updated 2026-12-12*: the label policy, two rows for the course's copy, one folder of
records and the employers' consent).

The Owners, Never, People and Deferral sections, and every retention rule in the Data tables, come from my rough notes of 2026-12-08. Lines marked *From the record* are facts checked on this laptop or in the
repo, added under my notes. The Data tables' rows come from the repo; I set how long each kind is kept.

`tools/check_register.py` checks this file's shape: the five sections, every tracked file in exactly one row, the
labels, the days and the verbs. It cannot check that a label is the true one, that a deletion happened, or that
anything here is right. "Ready for review" from it is never an approval.

## Data

**Labels:** public (published by its owner, or code and documents anyone may read), synthetic (made up: Jane Doe,
test fixtures, Jane's queue), personal (about a real person, here only me). **Kept (days):** whole days, or
indefinite. Everything committed to git stays in its history and on GitHub even after the file is deleted, so every
committed row says indefinite; "Deleted how" says what I delete locally and when. **Verb:** how far the row has been
checked (chapter 14): listed (written down), confirmed (looked at and found as described), exercised (the deletion or
control was actually run), verified (checked by something independent).

**Label policy** *(updated 2026-12-12: the rule the rows below already follow)*: a file is
labeled by what it is mainly about. Records of me, my decision records in `js5/approvals/` and my Frictional notes,
are personal, though I publish them. Documents about the project that quote my decisions, labels, verdicts or
sign-off (the live-day records, the evaluation's LABELS.md, the audit note, js5/SIGNOFF.md) keep the document's
label, public: I publish them, and what they say I decided is about public postings for a fictional applicant. The
one private fact about me that public files hold, my visa situation, is listed under the table.
[packet/data-boundary.md](packet/data-boundary.md) follows the same rule.

"Grading" below means the end of INFO 7375's grading for Fall 2026.

### Files in this repo

| Files | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
|---|---|---|---|---|---|---|
| `job_agent/*.py`, `job_agent/personal/**` | the agent's code: course loop, filter, approval gate, MCP server, and private mode's code (private mode's data is never here) | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `tools/**` | checkers and scripts: planted mistakes, the register checker, the independent approval checker | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `tests/*.py` | the tests, my own two tests among them | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `tests/fixtures/**` | made-up postings and board answers for the tests | synthetic | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `persona/jane-doe.json` | Jane Doe's profile; Jane is fictional. One line is personal: its `_comment` says her situation is like mine (F-1, not a U.S. person, needs H-1B sponsorship later, May 2027 start), published by me (see below) | synthetic | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `boards.json`, `boards/**`, `state/**` | the course board list and what the loop remembers per board (posting ids and content hashes) | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `runs/**` | saved answers from public job boards (copies of public postings, each with its SHA-256), traces and reports. The saved Claude prompts in `runs/*/claude/` copy Jane's profile, so they repeat its one personal line (see below) | public | this repo, GitHub (public) | indefinite | kept through grading for audit; local working copies deleted 30 days after grading; git history keeps them | confirmed |
| `js5/runs/**` | the gate's fresh fetch at the moment of use (saved board answers) | public | this repo, GitHub (public) | indefinite | kept through grading for audit; local working copies deleted 30 days after grading; git history keeps them | listed |
| `js5/approvals/**` | the gate's records: proposals, review pages, my decisions with reasons, revocations, closings, refused uses | personal | this repo, GitHub (public) | indefinite | kept through grading and 90 days after; then local copies deleted where possible; git history keeps them | listed |
| `js5/queue/**` | Jane's apply queue: the postings I approved, as I reviewed them; nobody applies from it | synthetic | this repo, GitHub (public) | indefinite | kept as written while the course runs; after grading the whole folder is deleted by hand; git history keeps it | listed |
| `js5/attack/**` | the recorded red-team attack on the gate, its scripts and reruns | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `js5/eval/**` | JS5's evaluation set: blind cards of public postings, the two made-up tricks, sealed kinds | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `experiment/**`, `prompts/**`, `labels/**`, `filter-drafts/**` | JS2's experiment and labels, and the filter's drafts. The saved prompts copy Jane's profile, so they repeat its one personal line (see below) | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `js1/ACTION-SURFACE.md`, `js1/DECISIONS.md`, `js1/README.md`, `js1/SOURCES.md`, `js2/MY-CHECKS.md`, `js2/README.md`, `js2/REVIEW-PACKET.md`, `js2/SOURCES.md`, `js3/README.md`, `js3/SIGNOFF.md`, `js3/SOURCES.md`, `js3/audit/**`, `js3/checks/**`, `js3/claims/**`, `js3/filter-run/**`, `js3/fresh/**`, `js3/heldout/**`, `js3/mcp/**`, `js3/score/**`, `js4/**`, `js5/*.md`, `js5/CLAIM-GRAPH.json`, `js5/review/**`, `js5/day2/**`, `js5/day3/**`, `js5/checker-helper/**`, `js5/checks-2026-12-12/**`, `packet/**` | each assignment's write-ups, checks, claims and evidence. One line is personal: js4/README.md line 18 (JS4's README, moved there on 2026-12-09) states my own visa situation, in my words (see below) | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `FRICTIONAL.md`, `js1/FRICTIONAL.md`, `js2/FRICTIONAL.md`, `js3/FRICTIONAL.md` | my dated working notes: what I tried, checked, changed and accepted or rejected | personal | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |
| `SNAPSHOT.md` | only in the course folder and the Canvas zip, never in this repo: which commit the snapshot holds, when it was made and its test run, written by my snapshot script *(updated 2026-12-12)* | public | the course repository on GitHub (public) and Canvas | indefinite | not deleted; the course repository and Canvas keep it | listed |
| `APPROVAL.md`, `BOUNDARY-TESTS.md`, `CONTRACT.md`, `FILTER-CHANGES-PENDING.md`, `FILTER.md`, `GATE.md`, `LABELING-RULE.md`, `PERSONAL.md`, `PLAN.md`, `README.md`, `REGISTER.md`, `SOURCES.md`, `.gitignore` | the project's rules, contracts and documents. One line is personal: CONTRACT.md line 111 states my own visa situation, in my words (see below) | public | this repo, GitHub (public) | indefinite | not deleted; git history keeps every version | listed |

**Personal lines inside files labeled public or synthetic** (added 2026-12-09, after the outside review, finding 14,
by my choice):

- One fact about me, my visa situation (F-1 student, not a U.S. person, needs H-1B sponsorship later, earliest
  full-time start May 2027), is published by me in this repo: in `persona/jane-doe.json`'s `_comment`, in js4/README.md
  line 18 (JS4's README) and in CONTRACT.md line 111.
- The persona's comment is also copied word for word into the saved Claude prompts: 205 files in all hold it,
  counting the persona, in `experiment/` and `runs/*/claude/`. Those are records kept as they were sent, so they are
  not edited.
- Those lines are personal, mine, and published by me. The rest of Jane's profile is synthetic, and the rest of those
  files keeps its label. Git history keeps every version, so deleting the lines now would not unpublish them.
- *From the record:* the count is `git grep -l "She has a situation like the author's" | wc -l` on
  2026-12-09.

### Places outside this repo

| Place | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
|---|---|---|---|---|---|---|
| private folder: profile | my real résumé values in Jane's format; no name, email, phone or links | personal | my private folder, outside every repo, on this laptop only | indefinite | kept while I am using it; I delete the file or the folder | confirmed |
| private folder: imports | my list of applications: company, title, link, status, date | personal | my private folder, on this laptop only | indefinite | kept while I am using it; I delete the file or the folder | confirmed |
| private folder: runs and state | the daily digest's outputs and its saved board answers | personal | my private folder, on this laptop only | 30 | I delete digest outputs older than 30 days by hand | listed |
| the daily digest's clone | a second copy of the public repo that the scheduled task runs from | public | a folder on this laptop | indefinite | deleting the folder | listed |
| the scheduled task "Job agent: morning digest" | runs private mode once a day at about 8:12 AM ET | public | the Claude app's Scheduled tasks, on this laptop | indefinite | I turn it off or delete it in Scheduled tasks | listed |
| Claude Code's transcripts | every Claude Code conversation on this project, with my notes and the files Claude Code read | personal | this laptop, in Claude Code's own folder | indefinite | unknown: nothing deletes them today (see the note under Never); I can delete the project's transcript folder by hand | confirmed |
| Anthropic, through Claude Code | the same conversations, sent to Anthropic to be processed, on Northeastern's Claude plan | personal | Anthropic's servers | indefinite | unknown: set by Northeastern's agreement with Anthropic, not by me | listed |
| GitHub | the public repo AravindKumar2504/job-search-agent | public | GitHub's servers | indefinite | deleting the repo removes GitHub's copy; copies others already made cannot be recalled | listed |
| the course repository | my fork of the course's repository and my pull request to it: a snapshot of one commit of this repo, plus SNAPSHOT.md *(updated 2026-12-12)* | public | GitHub's servers | indefinite | I can delete my fork; the pull request and its commits stay in the course's repository, and I cannot delete them | listed |
| Canvas | each submitted zip | public | Northeastern's Canvas | indefinite | kept by Northeastern; I cannot delete a submission | listed |
| the job boards (Ashby, Greenhouse, Lever) | each request from this laptop: its IP address and time | personal | the boards' servers | indefinite | unknown: each board's own policy | listed |

## Owners

- **Who decides what the agent may do:** me. I own the agent and make all decisions about it. Only I can approve or
  revoke an approval (APPROVAL.md rule 2).
- **Who can pause it:** only me. If I am unavailable, no approval is used and nothing is written to the queue.
  - *From the record:* this holds without anyone acting, because only I run `use` and a yes ends 24
    hours after my decision (rule 4).
- **The daily digest:** I can turn off "Job agent: morning digest" in the Claude app's Scheduled tasks.
  - *From the record:* the digest does not stop by itself when I am away. It runs every day until I turn
    it off. It never touches the gate or Jane's queue: it only writes a digest to my private folder.
- **What makes me pause it at once:** any one of these:
  - an unapproved or changed posting reaches the queue (my failure sentence, rule 7);
  - a checker fails unexpectedly;
  - the agent reaches a website outside the allowed list.

## Never

GATE.md's never-list holds: the agent never applies, fills a form, emails or messages anyone, logs in, opens a
posting link or reaches a site outside the allowed list, and nothing it gathers leaves this laptop except by my own
commit and push. I add:

- The agent never collects or stores personal information about other real people, such as applicants, recruiters or
  employees.
- It never publishes my private résumé or my personal information.

*From the record (checked 2026-12-08):*

- The saved board answers hold public postings exactly as the employers published them. A scan of every tracked file
  under `runs/`, `js3/`, `js5/`, `state/` and `experiment/` for email addresses found one: a company's accommodations
  address, not a person's. The boards' fields name no person (Lever's, Ashby's and Greenhouse's fields were listed).
  If a posting's own text ever names an employee, that text is in the saved answer as published; the agent reads
  nothing from it and does nothing with it.
- My private profile holds none of name, email, phone and links, and private mode refuses a profile with any of them
  (PERSONAL.md). My applications list names companies, not people.
- "Nothing leaves this laptop" is about the agent. Claude Code itself sends our conversations to Anthropic (the
  Places table), and Claude Code's transcripts on this laptop are not being cleaned up: the oldest are from
  2026-10-22 and were still there on 2026-12-08, though the default is said to be 30 days.

## People

Whose data this touches:

- **Employers:** their public job postings, saved as published. No employer was asked, and none has agreed to its
  postings being saved here: they are public pages, read through each board's public API, and the boards' terms were
  read by a model, not a lawyer ([js5/TERMS-OF-USE-2026-12-09.md](js5/TERMS-OF-USE-2026-12-09.md); the audit note's
  Gap Account, gap 7). *(Updated 2026-12-12.)*
- **Jane Doe:** fictional. Simulated people are not consent: nothing about Jane counts as anyone agreeing to
  anything.
- **Me:** my real résumé and applications, only in my private folder outside every repo, never committed; my
  decisions and notes in the repo, which I publish myself.

How someone affected can push back:

- **First route:** an issue on the public GitHub repository.
- **Second route:** a direct message to me on LinkedIn.
- I review every complaint, and I correct or remove inaccurate information where appropriate.
  - *From the record:* a correction or removal applies from the next commit on. What is already in git
    history and in submitted zips stays there.

## Deferral

**A posting with export-control restrictions is escalated, never approved by me alone.**

- My answer at review is escalate (APPROVAL.md rule 6, its escalate example). The real case: OpenAI "EDA Cloud &
  Developer Infrastructure Engineer" (San Francisco), which says candidates may need to meet legal status
  requirements under U.S. export control. My label for it in the evaluation set (card 10) was keep, with the reason
  "escalate export-control requirements".
- The employer's recruiting team clarifies whether the candidate is eligible.
- Northeastern's Office of Global Services can advise on what it means for F-1.
- In the course run nobody is contacted, because Jane is fictional: the posting waits with the escalation recorded.
  In my own use I would ask them myself, never the agent (APPROVAL.md rule 2).

*Changed 2026-12-09, after the outside review (finding 8), by my choice:* this section first named a remote posting
that does not say its country. APPROVAL.md rule 8 and my label for Trick B (card 07) say such a posting should be
skipped before it reaches me, so it was not a case of stopping to ask a person. It stays a skip.

*From the record:* nothing is ever approved automatically; every yes is mine at review. FILTER.md never
rejects for an export-control line: it costs 10 points and is shown as a caution, so such a posting can reach my
review, and this rule says what I answer there.
