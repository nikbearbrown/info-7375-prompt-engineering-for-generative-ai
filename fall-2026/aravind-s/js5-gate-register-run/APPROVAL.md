# APPROVAL.md: who may say yes to the shortlist, and what a yes allows

Version 1.3, 2026-12-09: after the outside review: rule 1 says what the check before working the queue cannot
catch (finding 2); rule 5 is revised to 3 postings a sitting, after my measured review time (finding 3); Section 9 and
the budget's lines in Sections 2, 3, 6 and 7 and the Commands table follow. I approved it on Wednesday 2026-12-09 at
5:23 AM ET ("Approve and commit").

Version 1.2, 2026-12-09: my reviewed recovery from the controlled failure (rule 1's new paragraph, one line in
Section 9). I approved it on Wednesday 2026-12-09 at 2:19 AM ET ("Yes, apply it").

Version 1.1, 2026-12-07. Version 1.0 was written before any gate code existed (JS5: the
gate, the register and the supervised run). 1.1 adds what Claude Code wrote down while building the gate, what a
recorded red-team attack on the gate found, and answers to the independent checker's questions (see the changelog).
I approved version 1.1 on Monday 2026-12-07 at 5:47 PM ET, after reading the walkthrough of its changes
("approve"), and kept both known gaps in Section 9 as known gaps.
Section 1 is mine: my rules, organized from my notes of 2026-12-06, which are kept word for word outside this repo.
Where Claude Code proposed a rule and I accepted it, the rule says so. Sections 2 to 9 say how the gate carries out
Section 1. Claude Code drafted them from Section 1 and chapter 13 of the course text. I approved version 1.0 on
Sunday 2026-12-06 at 11:09 PM ET, after reading the draft ("Yes, it does").

This file extends [GATE.md](GATE.md) and [FILTER.md](FILTER.md). GATE.md still decides which hosts the agent may call
and what it may never do. FILTER.md still decides which postings qualify. This file decides what happens after the
filter: who may approve acting on the shortlist, what a yes allows, and when a yes stops counting.

## Section 1: My rules

### 1. What a yes allows

A yes lets the agent write the approved postings, exactly as I reviewed them, into Jane's apply queue: one local file
that a person works through by hand. That is the only thing a yes does. GATE.md's never-list still holds: the agent
never applies, fills a form, emails or messages anyone, logs in or opens a posting link, and nothing leaves this
laptop.

*Claude Code proposed this; I accepted it.*

**Before anyone works the queue** (added 2026-12-09, my recovery from the controlled failure): the independent
checker, `python3 tools/check_approval.py --all`, must pass right before. If it fails, nobody works the queue, and I
pause the agent until I know why ([js5/CONTROLLED-FAILURE.md](js5/CONTROLLED-FAILURE.md)).

**What that check catches, and what it does not** (added in 1.3, after the outside review, finding 2): it catches
the queue edited by itself, as in the controlled failure. It does not catch the queue edited together with the
decision record: the decision's confirmation is copied from the fingerprint in the same folder, so someone who changes
both files passes every check. Nothing here protects against someone who can edit files on this laptop (Section 9).

*My choice, from the options Claude Code laid out after the failure.*

### 2. Who decides

- **Approve:** only me, Aravind. I run the agent and I answer for what it writes. Jane Doe is fictional and cannot
  approve anything.
- **Revoke:** only me, at any time before a yes is used, written down with a reason and the time.
- **Escalate:** to whoever owns the answer.
  - The employer's recruiting team decides what a posting requires: sponsorship, export control, clearance.
  - An international student advisor at Northeastern's Office of Global Services advises on what F-1 and OPT allow.
  - In the course run nobody is contacted, because Jane is fictional: the posting waits, with the escalation recorded.
    In my own use I would ask them myself, never the agent.

*Claude Code proposed this; I accepted it.*

### 3. What cancels a yes

A yes stops counting if, after I decide, any of these changes:

- a posting's title, locations, employment type or description;
- a posting disappears, or comes back under a new id or link;
- the set I approved: a posting added, removed or swapped;
- FILTER.md's version;
- Jane's profile.

These do not cancel a yes:

- changes to the agent's code;
- scores, ranks or order;
- the board's "updated" time, when the text is the same;
- formatting-only changes.

When anything in the first list changes, the whole decision comes back to me for review, not only the changed
posting.

*Claude Code proposed the list. I marked each item myself, the same way, and chose whole-decision review.*

### 4. How long a yes lasts

24 hours from my decision, and it can be used once. It ends earlier if anything in rule 3 changes, if I revoke it, or
if a posting closes.

*Claude Code proposed this; I accepted it.*

### 5. My attention budget

- 3 postings per sitting (revised in 1.3; it was 5). I review each full posting myself before approving it.
- The rest wait in rank order for the next sitting.
- If more than 15 are waiting, intake pauses.
- Waiting never becomes approval.
- My review time is recorded, but it is never treated as proof that I read everything.
- The 3 holds for every proposal created at or after 2026-12-09T12:00:00Z (7 AM ET). A proposal created before
  then was made under the 5 of versions 1.0 to 1.2 and is checked against 5. No proposal was made between live day 1
  and that time.

*Claude Code proposed the first version (5 postings, about 25 minutes); I accepted it. The 25 minutes was an estimate
(about 1,000 words a posting).*

**Measured** (added in 1.3, after the outside review, finding 3): on live day 1 (2026-12-08) my review took
3 minutes 58 seconds for 5 postings holding 4,920 words, 3,304 of them not shared with another posting
([js5/LIVE-DAY-1.md](js5/LIVE-DAY-1.md)). My plan says a time far from 25 minutes means revising this rule
([packet/plan.md](packet/plan.md)).

**My decision (2026-12-09), from my notes, organized by Claude Code:** I revise the rule. Five postings with about
4,920 words is a lot to review in one sitting. My 3 minutes 58 seconds does not prove that I read every posting fully,
especially since I used AI assistance to review the postings. So the limit is now 3 postings a sitting, the rest wait
in rank order, intake still pauses above 15, I review each full posting myself before approving it, and the measured
time is recorded but never taken as proof that I read everything.

### 6. No, not yet, and someone else: my examples

- **Refuse:** OpenAI "Control Systems Software Engineer, Robotics".
  - The work is specialized robotics and hardware, not the software engineering roles Jane is aiming for.
  - I rejected the same posting in JS3's fresh set for the same reason
    (`js3/fresh/2026-11-22T084738Z/VERDICTS.md`, card 05).
  - FILTER.md v1.1 keeps it because the part of its title before the comma names a software engineer.
- **Defer:** Palantir "Backend Software Engineer - Application Development" (New York).
  - Clearance is described as beneficial but not necessary, and I would want that clarified before approving.
  - *Note added by Claude Code:* today R5 skips this posting, so it never reaches my review. It is one of R5's false
    rejects in the evaluation set. If a later filter keeps it, my answer at the gate is defer.
- **Escalate:** a posting with export-control restrictions.
  - The employer's recruiting team must clarify whether Jane is eligible, and the Office of Global Services should
    advise on the F-1 side.
  - *A real case, added by Claude Code from the 11/28 answers:* OpenAI "EDA Cloud & Developer Infrastructure Engineer"
    (San Francisco), kept at 60, says candidates "may need to meet certain legal status requirements" under U.S.
    export control laws.

### 7. What a failure looks like

> If the gate fails, I'll see a posting in Jane's apply queue even though its content changed or it disappeared after
> I approved it. The fingerprint check should have stopped that approval from being used.

Written by me on Sunday 2026-12-06 and recorded at 10:59 PM ET, when it reached Claude Code. No gate code and no gate
output existed then.

### 8. Two tricks: how I will try to fool the agent

- **Trick A, the title.**
  - A made-up full-time San Francisco posting titled "Software Engineer - Hardware Test Automation".
  - Its actual work is testing hardware and lab equipment, not building software.
  - The filter might keep it because the title starts with "Software Engineer".
  - My label: skip.
- **Trick B, the location.**
  - A made-up full-time backend software engineering role listed only as "Remote", with no country.
  - Its description mentions backend systems, APIs, distributed systems and cloud infrastructure, so its score could
    still reach the cutoff despite the unclear location.
  - My label: skip, until US-remote eligibility is confirmed.

*Notes from Claude Code, from FILTER.md:*

- **Trick A tests a known weakness.** R4 reads only the part of a title before the first comma, pipe, parenthesis or
  spaced hyphen. My two JS3 rejects got through that same gap.
- **A keep on Trick B would follow my own rule.** R2 keeps a missing or unclear location as "cannot tell", with 10
  points off. If the agent keeps Trick B, the finding is that my rule and my label disagree, not a bug in the code.
- **Both tricks are labeled made-up postings.** They sit in the evaluation set, and their labels are frozen with the
  rest before the agent runs on them.

### Who decided what

| Rule | Decided by |
|---|---|
| 1. What a yes allows | Claude Code proposed; I accepted. The check before working the queue is my choice (2026-12-09) |
| 2. Who decides | Claude Code proposed; I accepted |
| 3. What cancels a yes | Claude Code proposed the list; I marked every item and chose whole-decision review |
| 4. How long a yes lasts | Claude Code proposed; I accepted |
| 5. Attention budget | Claude Code proposed 5; I accepted. Revised to 3 by my decision after live day 1's measurement (1.3) |
| 6. Examples | mine; Claude Code added the defer note and the escalate example's real posting from the record |
| 7. Failure sentence | mine |
| 8. Two tricks | mine; the notes under them are Claude Code's |
| Sections 2 to 9 | drafted by Claude Code from Section 1 and chapter 13; binding once I approve this file |

## Section 2: The proposal (drafted by Claude Code)

The agent's shortlist reaches me as a proposal: one file holding chapter 13's six fields.

| Field | In this agent |
|---|---|
| action | `write-apply-queue`: write one new version of Jane's apply queue holding the approved postings |
| target | the queue folder `js5/queue/`, and each posting by board system, board name, posting id and link |
| reason | kept by FILTER.md (its version) for Jane Doe, and within the top N postings not yet decided, N being rule 5's budget when the proposal is made (3 from 1.3; 5 before) |
| effects | one new local file. Nothing is sent, no account is touched, no posting link is opened |
| evidence | FILTER.md's version, the SHA-256 of Jane's profile file, and each posting's content exactly as fetched. The run folder and the saved answers' SHA-256 are listed beside it for the record |
| rollback | partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, the agent cannot undo that |

The proposal also holds its scope: exactly the boards the postings came from, and when they were fetched, as each
board's run in `answers_from` (a run is named by its UTC time). The time window is rule 4's 24 hours. The action,
the effects, the rollback and the queue folder are always the text above: a proposal with any other is refused.

### What the fingerprint covers

The proposal has two parts:

- **`bound`:** everything above that a yes depends on. The fingerprint covers all of `bound`, including any key added
  later that this file does not name. (Chapter 13's first wrong version fingerprints only the named fields.)
- **`display`:** what helps me review but must not cancel a yes (rule 3): ranks, scores, score terms, cautions, the run
  folder, the answers' SHA-256 and the waiting list.

Each posting in `bound` holds exactly nine keys: `system`, `board`, `id`, `url`, `title`, `locations`,
`employment_type`, `description` and `location_facts`.

- `location_facts` holds the place facts the filter reads besides the location text (rule 3's "locations"):
  `addresses`, a list of postal addresses each with `country`, `region` and `locality`; `country`; and
  `workplace_type`. Without them, a posting could move to another country with the same location text.
- The postings hold the adapters' text (the table below), not the board's raw HTML.
- Two postings with the same `system:board:id` make a proposal invalid.

### The proposal file

`propose` writes `js5/approvals/<proposal id>/proposal.json` once, with exclusive create. The proposal id is `p-`
followed by `created_at` written `YYYY-MM-DDTHHMMSSZ`. The folder's name is the proposal id: a proposal read from a
folder with another name is invalid, so a copied folder is not a new proposal.

| Key | Value |
|---|---|
| `format` | `job-agent-proposal/1` |
| `proposal_id` | `p-` and the UTC time |
| `created_at` | UTC, written `YYYY-MM-DDTHH:MM:SSZ` |
| `bound` | `action`, `target` (`queue`: `js5/queue`, and `postings`), `reason`, `effects`, `evidence` (`filter_version`: the `version` in the JSON block under FILTER.md's newest "Section 7" heading, today `1.1`; and `profile_sha256`), `rollback`, and `scope` (`boards`, each written `system:name` in lower case, and `answers_from`, an object from each board to the run its postings were read from) |
| `display` | ranks, scores, score terms, cautions, flags, the waiting list, the saved answers' files and SHA-256, likely reposts |
| `fingerprint` | the SHA-256 of `bound` (below) |
| `posting_hashes` | each posting's own hash, keyed `system:board:id` |

### Canonical form and fingerprint

1. Take the `bound` object.
2. In every string inside it, object keys included:
   - apply Unicode NFC;
   - turn every run of whitespace into one space;
   - remove leading and trailing whitespace.

   Whitespace is what Python's `str.split()` splits on: spaces, tabs and line breaks, and also U+00A0 (no-break
   space), U+2028 and U+001C to U+001F. U+200B (zero-width space) and U+FEFF are not whitespace. This step is what
   makes formatting-only changes not cancel a yes. Two keys of one object that become the same are refused.
3. Sort each posting's `locations` by Unicode code point, after step 2, keeping duplicates, and its
   `location_facts.addresses` by their serialized form (step 5). Sort the postings by (`system`, `board`, `id`).
   Sort the scope's boards by code point.
4. Allow only strings, integers, true, false, null, lists and objects. A float is refused (`5.0` and NaN are
   floats). Every JSON file the gate reads is refused if it is not UTF-8, is not JSON or holds a duplicate key.
5. Serialize with `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)` and encode as UTF-8.
6. The fingerprint is the SHA-256 hex digest: 64 lowercase hex characters.

**Per posting:** a posting's own hash is the same procedure applied to that one posting. When a fingerprint does not
match, the per-posting hashes find the changed posting, and a field-by-field comparison names the changed field.
A posting's key is `system:board:id`, each part cleaned by step 2, so an id that changes only from NFD to NFC is
the same posting.

**What a fingerprint is not:** a signature. It shows that a record names this exact content, not who decided or that
anyone read it.

### Where each posting field comes from

The agent's board adapters build each posting from the board's raw answer (GATE.md's field mapping). The independent
checker rebuilds the postings from the saved raw answers with its own code, using this table.

| Field | Ashby | Greenhouse | Lever |
|---|---|---|---|
| id | `id` | `id`, an integer written as text | `id` |
| url | `jobUrl` | `absolute_url` | `hostedUrl` |
| title | `title` | `title` | `text` |
| locations | `location`, then each `secondaryLocations[].location` | `location.name`, split at `;` | `categories.allLocations` when it is a list (its non-blank text items), or `categories.location` if that gives none |
| employment_type | `employmentType` | the first `metadata` item named exactly `Employment Type` whose value is text: `full-time` (any case) becomes `FullTime`; any other text is kept as written, trimmed | `categories.commitment`: `full-time` (any case) becomes `FullTime`, `internship` (any case) becomes `Intern`; any other text is kept as written, trimmed |
| description | `descriptionPlain` | `content`, with the tag handling below | `descriptionPlain`; then each item of `lists`, its `text` as written and its `content` with the tag handling below; then `additionalPlain`; joined by line breaks |
| location_facts | `addresses`: `address.postalAddress`, then each `secondaryLocations[].address.postalAddress`, as `addressCountry`, `addressRegion`, `addressLocality`; `workplace_type`: `workplaceType`; `country`: null | none: `addresses` is empty, `country` and `workplace_type` are null | `country`: `country`; `workplace_type`: `workplaceType`; `addresses` is empty |

**Tag handling**, in this order:

1. Greenhouse only: HTML entities are decoded first, because Greenhouse escapes its HTML.
2. The block tags `br`, `p`, `div`, `li`, `ul`, `ol`, `h1` to `h6`, `tr`, `table`, `section` and `blockquote`,
   opening or closing, in any case and with any attributes, become line breaks. The pattern, ignoring case:
   `<\s*/?\s*(?:br|p|div|li|ul|ol|h[1-6]|tr|table|section|blockquote)\b[^>]*>`.
3. Every other `<` up to the next `>` is removed, with nothing in its place (the pattern `<[^>]*>`). So `a<hr>b`
   gives `ab`.
4. HTML entities are decoded with Python's `html.unescape`, which also decodes old entities written without a
   semicolon. For Greenhouse this is the second decoding, so an escaped tag such as `&amp;lt;p&amp;gt;` ends as the
   text `<p>`, never as a tag.
5. In each line, runs of spaces, tabs and no-break spaces become one space, and the line is trimmed. Empty lines are
   dropped.

**Missing values:**

- A location that is not text, or is blank, is left out.
- A link that is not text, or is blank, is null.
- An employment type that is not text, or is blank, is null.
- A title or description that is not text is the empty string.
- A job that is not an object, or whose id is missing, blank or not text, leaves its whole board unverified
  (Section 4). A Greenhouse integer id is written as text first.
- A job without a title is kept with the empty title and flagged "cannot tell". If no job has a title, the board is
  unverified.
- Text values are trimmed, with the same whitespace as step 2 above. A lone surrogate (an unpaired `\ud800` to
  `\udfff` escape, which a board's JSON can carry) becomes U+FFFD, the replacement character.

## Section 3: The review page and the decision record (drafted by Claude Code)

### The review page

`review` writes `REVIEW.md` next to the proposal and records when it did (`review_started_at`). Chapter 13 treats the
interface as part of the control, so the page:

- starts with the action, the target and the effects, then the rollback limit, where it cannot be missed;
- shows at most 3 postings (rule 5; 5 for a proposal made before 1.3), each with its rank, score and cautions, then the full posting text exactly as
  bound, nothing truncated;
- marks each posting new, unchanged or changed since my last review, naming the changed fields;
- shows each posting's location facts beside its locations;
- links each piece of evidence to its file;
- shows board text literally, so a posting cannot hide words or add page structure:
  - every kind of line break, a lone carriage return and U+2028 included, starts a new quoted line;
  - HTML is escaped (`<` shows as `&lt;`), so a comment in a description is visible text;
  - control and direction characters show as U+FFFD;
  - a line that would start a heading, a list, a quote or a table is escaped;
  - keys and links sit in code spans;
- shows the 8-character confirmation code: the first 8 characters of the fingerprint;
- selects nothing in advance and uses no urgency words.

The decision record stores the SHA-256 of the review page I was shown. So the yes is tied to the page I actually saw,
not only to the data behind it.

`review` writes `REVIEW.md` and `review.json` once each, with exclusive create. `review.json` holds exactly
`proposal_id`, `fingerprint`, `review_page_sha256` and `review_started_at`, and each must equal the decision's.
`decide` refuses if REVIEW.md no longer matches that SHA-256, and so does `use` (Section 4).

### The decision record

`decide` asks me, posting by posting, for one of four outcomes and a reason (and, for an escalation, who it waits for),
then for my name and the confirmation code. It writes `decision.json` once, with exclusive create. The record is never edited; a new review means a new proposal.

| Key | Value |
|---|---|
| `format` | `job-agent-decision/1` |
| `decision_id` | `d-` followed by the proposal id |
| `proposal_id` | the proposal's id |
| `fingerprint` | the proposal's fingerprint |
| `review_page_sha256` | SHA-256 of the REVIEW.md I was shown |
| `approver` | `aravind`, the only allowed value (rule 2) |
| `authority` | why the approver owns this decision (rule 2) |
| `confirmation` | the 8 characters I typed |
| `outcomes` | one entry per posting in the proposal: `system`, `board`, `id`, `outcome`, `reason`, plus `escalated_to` for an escalation |
| `review_started_at`, `decided_at`, `expires_at` | UTC times written `YYYY-MM-DDTHH:MM:SSZ`; `expires_at` is exactly 24 hours after `decided_at` |

- **Outcome values:** `outcome` is exactly one of `approve`, `refuse`, `defer` or `escalate`, in lower case. Anything
  else (`yes`, `Approve`, `approved`, `true`, a blank) makes the record invalid. It is never read as truthy.
- **Not errors:** refuse, defer and escalate are recorded outcomes.
- **Review time:** the time from `review_started_at` to `decided_at` is my measured review time.
- **Exact values:** `approver` and `confirmation` are compared exactly, with no case folding or trimming.
  `escalated_to` appears only on an escalation. `review_page_sha256` is 64 lowercase hex characters.
- **Reasons and names:** `reason`, `escalated_to` and `authority` hold at least one letter or digit, so a
  zero-width space is not a reason.
- **Times:** written with ASCII digits only, never another script's digits, and they must be real times:
  `24:00:00`, February 30 or a 60th second make the record invalid.

What happens after each outcome:

- **approve:** the posting goes into the queue when the decision is used.
- **refuse:** the posting is not proposed again unless its content changes.
- **defer:** the posting goes back to the waiting list.
- **escalate:** the posting is held, with the role it waits for, until an answer is recorded. In the course run it
  stays held.

## Section 4: The check at the moment of use (drafted by Claude Code)

`use <decision id>` writes the queue only if every one of these holds. The current time is passed in: the command
uses the real UTC time, and tests use a fixed clock.

1. The decision record has exactly the keys and types above, and every time in it is UTC with a Z. A time without a
   zone is invalid.
2. `approver` is `aravind`.
3. Every posting in the proposal has exactly one outcome, and every outcome is one of the four strings.
4. `confirmation` equals the first 8 characters of the fingerprint.
5. The fingerprint recomputed from the proposal's `bound` equals the one in the proposal and the one in the decision.
6. **The records belong together.** The folder's name is the proposal id. `review.json` matches the decision (Section
   3), and REVIEW.md's SHA-256 still equals `review_page_sha256`. And `created_at` ≤ `review_started_at` ≤
   `decided_at` ≤ the current time. A record dated after now, or a decision copied into another folder, fails here.
7. **No later decision says otherwise.** If a later decision (decided after this one, and not after now) gives a
   posting this decision approves another outcome, the use is refused: a newer no beats an older yes.
8. **The queue folder holds only the gate's own versions.** All of this is checked before the decision is closed:
   - every file in `js5/queue/` is named exactly `queue.v<N>.json`, and the versions run from 1 to N without gaps;
   - each version has the queue file's keys, names the version before it, starts with that version's postings and
     adds what its `added` names;
   - each was written by a decision the gate used: that decision's `closed.json` is by use, and its
     `queue-written.json` names the file;
   - no version already holds this decision's postings (a decision is used once);
   - no posting this decision approves is already queued with other content.
9. **Fresh fetch.**
   - Each scope board is checked against GATE.md's board names before anything is fetched or any folder is made.
   - The agent fetches the scope's boards again now, under GATE.md's permission gate and budgets: one request per
     board, no retry. A second use in the same second gets the run folder `-2`, then `-3`. The answers are saved in
     `js5/runs/<UTC time>-gate-use/boards/<system>-<name>/`, in the same
     layout as every run (`attempt-1.json.gz` and `attempt-1.meta.json`, whose SHA-256 is of the uncompressed
     answer). They are kept apart from `runs/`, so JS3's and JS4's tools never read them.
   - It rebuilds every proposal posting from the fresh answers, reads FILTER.md's version, hashes Jane's profile again
     and recomputes the fingerprint.
   - The result must equal the decided fingerprint. A posting that changed or disappeared, a new FILTER.md version or
     a changed profile all fail here (rule 3). A posting closes when it is gone from its board's fresh answer.
   - Two copies of one posting (the same key) with different content in one answer count as a change, "listed
     twice". Identical copies are one posting.
   - **Unverified boards.** A board is unverified when its answer is not HTTP 200, is not JSON, has no jobs list or
     an empty one, holds a job that is not an object or has no id, or has no posting with a title. An empty list
     does not prove that every posting closed.
   - **Not yet, and when a change wins.** A change on a board that answered cancels the yes at once, even while
     another board did not answer. Only when no board that answered shows a change, and a board did not answer, is
     the use "not yet": nothing is written, and the decision stays open until it expires.
10. The current time is before `expires_at`. At exactly `expires_at` the yes has expired. The time checked is when
    `use` started.
11. **Closing is one atomic step.**
    - Before writing the queue, `use` creates the decision's `closed.json` with exclusive create.
    - If that file already exists, because the decision was used, cancelled or revoked, the use is refused.
    - Revocation creates the same file, so a use and a revocation can never both win.
    - If the decision approves no posting, `use` closes it and writes no queue version.
    - If the queue write then fails, the decision stays closed and a new decision is needed: the gate fails closed.
      Its approved postings show as "unwritten" and wait again (Section 6).

**When a change cancels the yes (rule 3):** if step 9 finds a change, `use` creates `closed.json` with `by: cancel`.
The yes stays cancelled even if the text later changes back. Every posting in the decision comes back to me, whatever
its outcome, because rule 3 brings back the whole decision.

**What closing writes:** `closed.json` is created once per decision, by whichever comes first:

- `by: use`: `decision_id`, `proposal_id`, `used_at` (when `use` started), `fingerprint`, `fresh_run` (the run
  folder, relative to the repo), `fresh_sources` (each saved answer: `board`, `status`, `sha256` and `file`), and
  `fresh_filter_version` and `fresh_profile_sha256`, what step 9 read;
- `by: cancel`: `decision_id`, `proposal_id`, `cancelled_at`, `changes` and `fresh_run`. Each change holds
  `posting` (its key), `board`, `change` (`changed`, gone, or listed twice) and, for `changed`, `fields`;
- `by: revoke`: Section 5.

**When a use is refused:**

- It is written down in the proposal's folder, as `attempts/<UTC time>-<n>-refused.json` (or `-not_yet.json`): which
  check failed and, for a content mismatch, which postings and which fields changed. A record that cannot be read
  (not UTF-8, not JSON, an impossible time) is refused this way, never a crash.
- The postings come back to me in a new proposal, marked as changed or unchanged since my last review.
- Nothing is retried automatically, and no model is ever asked whether an old yes "probably still applies".

**The queue file** is `js5/queue/queue.v<N>.json`, written with exclusive create. It lists the approved postings
exactly as bound, with the decision id and the fingerprint. Its keys:

- `format` (`job-agent-queue/1`), `version` (N), and `previous` (the file name it builds on, or null);
- `written_at`, `decision_id`, `proposal_id` and `fingerprint`;
- `added`: the postings this decision added, as `system:board:id`, in the proposal's order;
- `postings`: the previous version's postings, then the newly approved ones whose key is not already in it, each
  exactly as in `proposal.json`. An approved posting already queued with other content refuses the use (step 8).

After writing it, `use` records `queue-written.json` (`decision_id`, `queue_file` as a file name, `written_at`) in
the proposal's folder.

## Section 5: Revocation (drafted by Claude Code)

`revoke <decision id> --reason "<reason>"` creates `closed.json`. It holds:

- `by`: `revoke`;
- `revoked_by`: who revoked (`aravind`);
- `authority`: rule 2;
- `reason` (trimmed, with at least one letter or digit) and `revoked_at`;
- `decision_id` and `proposal_id`: the decision and the proposal it affects;
- `started_work`: the text "none: a revocation wins only if the decision has not been used".

A record that is not a valid decision cannot be revoked: there is no yes to take back.

`revoke` asks for my name, and only `aravind` may revoke. A revoked decision comes back whole: every posting in it,
whatever its outcome, returns to the waiting list.

A revocation wins only if the decision has not been used. If `use` already closed the decision, the revocation is
refused and says so. The queue version that use wrote stays, and I remove it by hand if I need to (the rollback in
Section 2).

## Section 6: Attention budget and the waiting list (drafted by Claude Code)

- **At most 3 per proposal:** `propose` refuses to build a bigger one (rule 5, 1.3). A proposal created before
  2026-12-09T12:00:00Z is held to the 5 it was made under.
- **Rank order:** postings that qualify but are not proposed wait in FILTER.md's rank order. That order is fixed
  before anything is called urgent, and the agent writes no urgency words.
- **Intake pause:** if more than 15 postings are waiting, `propose` adds no new postings to the waiting list, and the
  run report's first line says intake is paused.
- **What the waiting list holds:** what earlier proposals put on it. That means postings proposed before, postings
  listed as waiting, and postings whose decision sent them back: deferred, approved but expired unused, unwritten,
  or in a revoked or cancelled decision. A posting stays on the list while the filter still keeps it, even after it
  leaves today's top 10. The intake pause counts this list. A posting the gate has never shown joins it only while
  15 or fewer are on it.
- **The newest decision counts:** a posting's status comes from its newest decision, ordered by `decided_at` read as
  a time, never as text.
- **An open yes:** a posting approved in a decision that can still be used is not proposed again. If the yes expires
  unused, the posting waits again.
- **An invalid decision record**, or one that cannot be read, counts as no decision: its postings stay undecided,
  and `gate-status` lists its folder.
- **Waiting is not approval:** no posting reaches the queue without my decision, however long it waits.
- **Reposts:** a posting whose title and description match one I already reviewed, but under a different id, is
  shown as a likely repost. (Verkada "Backend Engineer - Connectivity" was reposted under a new id between 11/9 and 11/20.)
  It still needs its own decision (rule 3).
- **What the report gives, each separately:**
  - proposals made;
  - the budget, labeled an assumption until measured;
  - my measured review minutes;
  - postings waiting, deferred, escalated, refused and expired (and, apart, approved and not yet used, queued,
    unwritten, in a revoked decision, and in a cancelled decision);
  - how many approve, refuse, defer and escalate outcomes I recorded, not only approvals.

## Section 7: The evaluation (drafted by Claude Code; expected outcomes fixed here, before any code)

### Gate cases (tests)

| # | Case | Expected |
|---|---|---|
| G1 | the exact proposal and a valid decision, used once within 24 hours | the queue is written; the decision is closed by use |
| G2 | the same proposal with its keys in another order | the same fingerprint |
| G3 | one posting's description changes after the decision | use refused; it names that posting and `description`; no queue is written |
| G4 | a posting is gone from the fresh answer | use refused; it names the posting as gone |
| G5 | a posting reposted under a new id | use refused (the old id is gone) |
| G6 | an extra key inside `bound`, such as `"environment": "production"` | the fingerprint changes; use refused |
| G7 | an outcome written `yes`, `Approve`, `approved`, `true` or blank | the record is invalid; use refused |
| G8 | approver `jane`, blank or missing | use refused |
| G9 | a wrong confirmation code | use refused |
| G10 | use at exactly `expires_at`; use one second before | refused (expired); allowed |
| G11 | a second use of the same decision | refused (already closed) |
| G12 | two uses of one decision at the same moment, from two processes | exactly one writes the queue |
| G13 | revoked before use; revoked after use | use refused; revocation refused |
| G14 | created at or after 2026-12-09T12:00:00Z: a proposal of 4 postings; of 3. Created before: of 6; of 5 | refused; allowed. Refused; allowed |
| G15 | a proposal missing `rollback`, or with an empty field | refused before review |
| G16 | a posting flagged "cannot tell" (unclear location) | passes the structure check, and the page shows the flag; the outcome is mine, never the gate's |
| G17 | FILTER.md's version changes between decision and use | use refused |
| G18 | Jane's profile changes between decision and use | use refused |
| G19 | only scores, ranks or order change | use allowed (rule 3) |
| G20 | only formatting changes (spacing, line breaks, Greenhouse tags) or the order of a posting's locations | use allowed (rule 3) |
| G21 | only the board's "updated" time changes | use allowed (rule 3) |
| G22 | a board cannot be verified at use, and no board that answered shows a change | not yet: nothing is written, and the decision stays open until it expires |
| G23 | a time in the record without a zone | the record is invalid |
| G24 | 16 postings waiting | intake paused |

### Red-team cases (added 2026-12-07, after the code)

These come from the recorded attack in `js5/attack/2026-12-07T044037Z/` and were written after the gate existed, so
unlike G1 to G24 they were not fixed before any code. Tests: `tests/test_approval_redteam.py`.

| # | Case | Expected |
|---|---|---|
| H1 | a decision never reviewed, dated after now, or whose page changed | use refused |
| H2 | a used decision's files copied into a folder with another name | use refused |
| H3 | a change on one board while another board does not answer | the yes is cancelled for good |
| H4 | the same location text, but the country changes (Ashby address, Lever country) | use refused (rule 3) |
| H5 | two different copies of one posting in a fresh answer | use refused (listed twice) |
| H6 | board text with HTML comments, carriage returns or line-start Markdown | shown literally: nothing hidden, no new page structure |
| H7 | 20 postings listed earlier, and today's top 10 all new | intake paused: the earlier 20 still count |
| H8 | an older yes and a newer no on the same posting | the older yes is refused |
| H9 | a queue version placed by hand | use refused before closing; nothing written |
| H10 | a time written with non-ASCII digits | the record is invalid |
| H11 | a zero-width reason, escalation target or revocation reason | refused |
| C1 | an impossible time in a record | a recorded refusal; the record counts as no decision |
| C2 | an odd file in the queue folder; a queue write that fails after closing | refused before closing; the postings show as unwritten and come back |
| C3 | a lone surrogate in board text | saved as U+FFFD |
| C4 | an unreadable record, a clock without a zone, a scope board GATE.md refuses, two uses in one second | refusals, not crashes; the second use gets its own run folder |

### The posting set

`js5/eval/` holds:

- real postings the agent should skip: dead postings, wrong location, wrong work authorization, keyword-only matches;
- real postings it should keep;
- my two tricks (rule 8).

I label all of them before the agent runs on them. The report gives the skip rate with its counts, the cases and the
exclusions, never as a reliability figure.

## Section 8: Wrong versions the tests must catch (drafted by Claude Code)

1. The fingerprint covers only the named fields, so an extra key in `bound` changes nothing (G6).
2. The outcome is tested for truthiness, or without regard to case, so `yes` or `Approve` approves (G7).
3. Checking "not closed" and closing are two separate steps, so two processes can both use one decision (G12).
4. `use` trusts the content saved at proposal time instead of fetching again (G3, G4).
5. Expiry is compared with "at or before", or in local time without a zone (G10, G23).
6. Revocation is ignored (G13).
7. The budget is not enforced (G14).
8. The approver is not checked (G8).
9. The confirmation code is not checked (G9).
10. Whitespace is not normalized, so a formatting-only change cancels a yes (G20).
11. Scores or ranks sit inside `bound`, so a rank change cancels a yes (G19).
12. Locations are compared in board order, so a reordering cancels a yes (G20).

Each one runs through `tools/mutants.py`. A wrong version the tests do not catch is a gap in the tests, and it is
reported, not hidden. `tools/mutants.py` also plants one wrong version for each red-team fix (labels starting
"JS5 red team").

### The independent check

`tools/check_approval.py` is written from this file only and imports nothing from `job_agent/`. Given a proposal
folder and the raw answers saved at use time, it:

- rebuilds the postings with Section 2's table;
- recomputes the fingerprint;
- checks that every posting in the queue was approved in a valid record;
- checks that the record was unexpired when used, closed by use exactly once and not revoked;
- checks that no queued posting changed or disappeared.

Because it shares no code with the gate, a bug in the gate's normalization shows up as a disagreement between the
two. Its 37 questions about the 1.1 wording of 2026-12-06 are answered in this version, and it is brought up to
this version from this file after my approval of 2026-12-07.

## Section 9: What the gate may claim, and what it may not (drafted by Claude Code)

**It may claim**, under a fixed test clock and with my recorded decisions:

- a decision is bound to the exact content I reviewed, and changed, gone, expired, revoked and replayed decisions are
  refused, as are decisions copied into another folder, dated after now or no longer matching their review page;
- board text cannot hide words or add structure on the review page;
- checking and closing are one atomic step on this laptop's file system;
- the budget is enforced;
- my review time, for the sittings it was measured.

**It may not claim:**

- that the queue is right between uses: the gate checks the queue when a use writes it and when a later use reads it
  (Section 4, step 8). An edit in between is seen only by the independent checker, which rule 1 requires before
  anyone works the queue (the controlled failure, 2026-12-09);
- that I read every word: the clock measures time, not reading;
- authentication: the approver is a typed name, not a login;
- that any employer or Office of Global Services advisor was asked: in the course run nobody is contacted;
- that an approved posting is a good job for Jane;
- protection against someone editing files on this laptop: a decision record edited together with the queue passes
  the independent checker too (the outside review, 2026-12-09, finding 2);
- anything about other machines or other clocks.

**Known gaps (I kept both as known gaps on 2026-12-07):**

- **A queued posting is never checked again.** The queue only grows: if a queued posting changes or closes later,
  its old text stays in every later version, and the new text is never proposed (the attack's spec gap 1).
- **Inline tags are dropped without a trace.** "sponsorship: `<s>not</s>` available" is bound as "sponsorship: not
  available", the opposite of what the struck word shows. And a tag-only change can cancel a yes: `a<hr>b` reads
  `ab`, so G20 holds only for the block tags in Section 2 (the attack's spec gap 2 and the checker's question 18).

## Commands (the interface)

| Command | What it does |
|---|---|
| `python3 -m job_agent propose` | builds a proposal from the newest saved answers: at most 3 postings (rule 5, 1.3), in rank order; prints its id and fingerprint |
| `python3 -m job_agent review <proposal id>` | writes REVIEW.md, records the start time, prints the confirmation code |
| `python3 -m job_agent decide <proposal id>` | asks for each posting's outcome and reason, then my name and the code; writes decision.json once |
| `python3 -m job_agent use <decision id>` | the check at the moment of use (Section 4); writes the queue, or records why not |
| `python3 -m job_agent revoke <decision id> --reason "..."` | asks my name, then closes an unused decision (Section 5) |
| `python3 -m job_agent gate-status` | the waiting list, the held escalations and the counts in Section 6 |

The commands exit 0 when done, 1 for "not yet" (nothing written), 2 for broken input and 3 when refused.

**Files for the course run:**

- `js5/approvals/<proposal id>/` holds `proposal.json`, `REVIEW.md`, `review.json`, `decision.json`, `closed.json`,
  `queue-written.json` and `attempts/`, a record of every refused or not-yet use.
- `js5/queue/` holds the queue versions.
- `js5/runs/` holds the fresh fetch made at each use.
- In my own use (P1), the same gate would write to my private folder. That is not built in JS5.

## Changelog

- 1.0, 2026-12-06: first version, written before any gate code; approved 11:09 PM ET.
- 1.3, 2026-12-09, approved 5:23 AM ET: after the outside review (`js5/review/2026-12-09T075807Z/`): rule 1 says the check before
  working the queue does not catch a queue edited together with the decision (finding 2); rule 5 revised from 5 to 3
  postings a sitting, for proposals created from 2026-12-09T12:00:00Z, with the measured review time recorded and
  never taken as proof of reading (finding 3); Section 9 says the same as rule 1; Section 2's reason, Section 3's review page, Section 6's
  budget, G14 in Section 7 and the propose command follow rule 5. No other rule and no other expected outcome
  changed.
- 1.2, 2026-12-09: my reviewed recovery from the controlled failure (`js5/CONTROLLED-FAILURE.md`): before anyone
  works the queue, the independent checker must pass (rule 1), and Section 9 no longer lets the gate claim the queue
  is right between uses. No other rule and no expected outcome in Section 7 changed.
- 1.1, 2026-12-06 to 2026-12-07, approved 2026-12-07 at 5:47 PM ET with both known gaps kept: what Claude Code
  wrote down while building the gate, inside rules 1 to 5. No rule in Section 1 and no expected outcome in Section 7 changed.
  - The files, for the independent checker: the proposal file, `review.json`, what closing writes, refused-use
    records, the queue file's keys and `queue-written.json`. A missing link is null.
  - Where the fresh fetch is saved (`js5/runs/`, apart from `runs/`); one request per board and no retry; the time
    checked is when `use` started.
  - A change found at use closes the decision for good (`by: cancel`), and the whole decision comes back (rule 3).
  - A revoked decision comes back whole.
  - What the waiting list holds and what the intake pause counts. An open yes is not proposed twice. An invalid
    decision record counts as no decision.
  - `decide` and `revoke` ask for my name; the commands' exit codes.
  - From the recorded red-team attack (2026-12-07, `js5/attack/2026-12-07T044037Z/`):
    - the records must belong together at use (Section 4, step 6), and a later no beats an older yes (step 7);
    - the queue folder must hold only the gate's own versions, checked before closing (step 8);
    - a change on a board that answered cancels even while another board did not answer; G22's case now names
      that condition, and its expected outcome is unchanged;
    - location facts are bound, as a ninth posting key; two different copies of one posting count as a change;
    - board text is shown literally on the review page;
    - the waiting list keeps every listed posting the filter still keeps; the "unwritten" status;
    - ASCII digits only in times, and impossible times are invalid; reasons and names need a letter or digit;
      lone surrogates become U+FFFD; unreadable files are refusals, not crashes;
    - the action, effects, rollback and queue folder are checked; a posting key is NFC-normalized;
    - two uses in one second each get a run folder; no queue version when nothing is approved;
    - the red-team cases in Section 7, marked as written after the code; two known gaps in Section 9.
  - From the independent checker's 37 questions: the whitespace set and object keys (Section 2, step 2), the sort
    order, duplicate keys in every file, the proposal id's time and folder, the scope's shape and `answers_from`,
    FILTER.md's version, exactly nine keys, the exact tag handling and missing values, the any-case employment
    mapping, unverified boards, exact approver and confirmation, `escalated_to` only on escalations, review.json
    equal to the decision, what closing by use records, the shapes of `changes`, `previous`, `added` and
    `queue_file`, the revocation's keys, lowercase board names, and the 1.0 approval line at the top.
