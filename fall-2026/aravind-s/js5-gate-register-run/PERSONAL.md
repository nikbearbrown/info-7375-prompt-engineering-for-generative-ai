# Private mode (P1): the agent on my real profile

Version 1.2, 2026-12-03: after the first daily run, a title with no software word whose posting names none of my skills is a catch to check, not a fit. Version 1.1, 2026-12-02: rebased onto JS4; experience caps count only my software engineering roles; a posting with no title is listed as "cannot tell". Version 1.0, 2026-11-20. This is the personal layer from my design: the same agent as JS1 to JS4, run on my real profile from a private folder outside this repo. It is not part of a JS submission. This file describes private mode without any real data: no profile values, no board list, no application and no digest from my search is in this repo, and the tests below prove it. I built it with Claude Code as my AI coding agent.

**What it does:** each run reads my approved boards (Ashby, Greenhouse and Lever only, through GATE.md's permission policy), compares each board with its saved state, checks every new posting against my past applications, drops only the postings with one of my five blockers (each shown with the posting's own words), ranks everything else, and writes a morning digest: the counts line first, then the new postings that fit me, freshest first by hours since posted. It never applies, emails, messages or logs in, and it makes no Claude calls.

## Commands

From the repo root. Every action needs `--private-dir`; there is no default, so nothing private is read by accident.

```bash
python3 -m job_agent private init --private-dir DIR
```
Creates the private folder and its `imports/`, `state/` and `runs/`.

```bash
python3 -m job_agent private build-boards --private-dir DIR --ranked RANKED.md
python3 -m job_agent private approve-boards --private-dir DIR --by NAME --words "THE APPROVAL"
```
Drafts `boards.json` from my ranked list of openings, then records my approval of exactly those boards.

```bash
python3 -m job_agent private import-applications --private-dir DIR --tracker TRACKER.xlsx
```
Imports my past applications from the tracker spreadsheet. The spreadsheet is only read.

```bash
python3 -m job_agent private check --private-dir DIR
```
Checks the profile, the board list and its approval, and the newest import, then scans this repo for anything from the private folder (see Privacy). Fetches nothing.

```bash
python3 -m job_agent private run --private-dir DIR
```
One private run over my boards, then the digest. This is the only action that reaches the network. `--max-boards`, `--max-requests` and `--max-seconds` lower a budget for one run (raising one is refused), and `--approve "<reason>"` allows replacing a board's state, as in GATE.md. Exit codes are the loop's: 0 finished, 1 incomplete, 4 budget-exhausted, 2 broken input, 3 refused.

```bash
python3 -m job_agent private digest --private-dir DIR
```
Prints the newest run's digest (or `--run RUN_ID`).

## The private folder

- **Named only on the command line.** Refused when it is inside this repo, when this repo is inside it, when it sits in any git work tree, or when it does not exist. The path is resolved first, so a symlink that points into the repo is refused too.
- **Layout:** `profile.json` (the profile), `boards.json` (the board list and my approval), `imports/<UTC time>-applications.json` (each import, never overwritten; a run reads the newest), `state/<system>-<name>.json` (one state per board, as in the course loop), `runs/<run id>/` (saved answers with SHA-256, trace, digest).
- **Writes:** a private run writes only in `runs/` and `state/`; an import writes only a new file in `imports/`; only `build-boards` and `approve-boards` write `boards.json`. These are checked by the same permission module as the course loop (`policy.Files`), so `..`, look-alike folders and symlinks are refused as in GATE.md.
- **The marker:** every file private mode writes carries a marker line. No file in this repo may hold it.
- Deleting the folder deletes everything private mode knows.

## The profile

`profile.json` uses Jane Doe's schema (`persona/jane-doe.json`) with my real values, and adds the fields only private mode reads: `experience.full_time_months`, `availability.graduation`, and the title lists `preferences.outside_lanes`, `preferences.off_target`, `preferences.level_words` and `preferences.skills`.

- It must say `"private": true` and `"fictional": false`. So the course's validator refuses it (`check-resume` exits 3), and private mode refuses Jane.
- It holds **none of name, email, phone and links.** P1 never needs them, so they are never on disk to leak, never printed and never sent anywhere. A profile with any of them is refused, and the message names the field, never its value.

## The board list

- Each entry is a job system and a board name, never a URL, as GATE.md requires, plus the company's name.
- `build-boards` reads the Ashby, Greenhouse and Lever posting links in the ranked sections of my list and takes the board name from each link, lowercased. A name that GATE.md's rule for board names refuses (lowercase letters, digits and hyphens) is set aside with the reason and never changed further: names with a space (`%20`) or a dot.
- **The approval is bound to the list.** It records who approved, when, the words of the approval, and the SHA-256 of the sorted system/name pairs. A run refuses a list with no approval, or one whose boards changed since: adding or dropping a board needs my approval again (GATE.md: an allow-list change is mine to decide).
- Workday and other systems are not read yet.

## The private gate

GATE.md's budgets are for the course run's five boards and stay unchanged. A private run reads my own list, so it has its own numbers, in `job_agent/personal/limits.py` and nowhere else; `tests/test_personal_limits.py` fails if they differ from this table.

| Budget | Limit |
|---|---|
| Boards | 200 |
| HTTP requests, retries included | 400 |
| Claude calls | 0 |
| Wall clock | 1800 seconds |
| Pause between two boards | 1 second |

Everything else is GATE.md's, unchanged: the three hosts and their paths, GET only, no redirects, no proxy, one request at a time with at most 30 seconds each, one retry after 5 seconds for a transient failure only, the exits and their order, and an unverified board keeping its state.

## A private run

1. Check every input before anything is fetched: the profile, the board list and its approval, the newest import (a run with none says so in the digest), and each board's state.
2. Create `runs/<run id>/` and its trace.
3. Visit each board in the listed order with the course loop's own visit (`loop._visit`, unchanged): budgets, permission check, GET, the one retry, the saved answer and its SHA-256, the reading of the answer, the comparison with the board's state. A pause comes between two boards.
4. Check each new posting against my applications, then judge it (Blockers and catches).
5. Write the digest, then each read board's state, then `trace.md`.

A board read for the first time is a silent baseline (the kit's first idea): every posting is recorded as seen and none counts as new.

## Blockers and catches

Each verdict is a record: it can be recomputed from the saved answer and the profile (`job_agent/personal/assess.py`). A posting lands in one of four places, decided in this order.

1. **Outside my lanes:** the title names none of my role words; or the role part of the title (before the first comma, "|", "(" or spaced dash, as in the course rule) names none of them and names another job ("FinOps Specialist, Production Engineering", "Senior Consultant - Software"), while a role part that names a team or a program lets a later role word count ("New Grad - Software Engineer", "High Performance Compute (HPC) Storage Engineer"); or the role part names a word from `outside_lanes` ("Account Executive", "Sales Engineer", "Developer Relations") and no software word ("Privacy and Civil Liberties Software Engineer" stays in). Counted on the counts line and listed in `hidden.md`, never dropped silently.
2. **Blocked:** one of my five blockers, the only hard drops. Every one that applies is recorded, and the digest lists each blocked posting with its quote.
3. **A catch:** a reason the role is a worse bet but not an impossible one. Ranked below the fits, with the reason; never dropped (the kit's soft-versus-hard idea).
4. **Fits:** none of the above. The line says why: a new-grad title, the years asked, my skills the posting names, a sentence that says the employer sponsors visas.

**The five blockers:**

| Blocker | Blocks | Does not block |
|---|---|---|
| A start before my earliest start (`availability.earliest_full_time_start`; the examples are for May 2027) | "You can start immediately.", "Start within 30 days", "The program starts in January 2027.", "You must start by Dec. 2026." | "Start dates in January 2027 or June 2027." (a later option), "Target start dates: January 2027 and onward" (left open), past dates ("Since our start in March 2024, ..."), and dated sentences about pay, benefits or hiring steps ("Starting January 2027, [the company] will match a portion of 401(k) contributions") |
| Explicit no-sponsorship | "We are not able to offer visa sponsorship", "authorized to work in the US without sponsorship", "Visa sponsorship: No", "not eligible for visa sponsorship" | Silence about sponsorship; a question ("Will you now or in the future require visa sponsorship?"); "Whether or not you need sponsorship ..."; "No prior experience required; we sponsor visas." (the window never crosses a comma or a semicolon); and as a quoted catch, not a blocker: a refusal limited to other candidates or roles ("not able to sponsor new H-1B visas for candidates outside the US", "cannot ... sponsor a visa for every role and every candidate") |
| U.S. person, citizenship, green card, clearance or ITAR required | "Must be a U.S. citizen.", "U.S. Person Required", "Active US Security Clearance at or above the Secret level." | Equal-opportunity wording ("without regard to ... citizenship"), a green card the employer sponsors; and as a quoted catch, not a blocker: a hedged sentence ("may need to meet certain legal status requirements") or one that calls it a plus ("is beneficial but not necessary") |
| An experience cap below my countable months (`experience.full_time_months`: only my software engineering roles count, my rule of 2026-11-21) | "no more than 18 months of professional experience", "less than one year of experience" | A band ("0-2 years of experience"), a cap at or above my countable months ("Less than 5 years") |
| A graduation window that ends before my graduation month (`availability.graduation`; the examples are for April 2027) | "between December 2024 and December 2026", "2025 and 2026 graduates", "graduating in Fall 2026", "within the next 3 months" (counted from the run's date), a title such as "New Grad (2026)" | Any window that reaches April 2027 or later ("December 2026 or Summer/Fall 2027", "2024 or later"); "graduated within the past year" is a note on the line, because such postings usually also take students finishing their degree |

**The catches:** a level word in the title (Senior, Staff, Lead, ...), an internship or co-op, an employment type that is not full-time, a place outside my list, more years asked than I have (the course rule's v0.2 reading of years, skipping ceilings), an off-target specialty in the title (`off_target`), a status sentence that is hedged, wanted or has no requirement word, a sponsorship refusal limited to other candidates or roles, and a title with no software word (`CODE_TITLE_WORDS` in `assess.py`: Software, Backend, Full Stack, Developer, Forward Deployed, Platform, Infrastructure, DevOps, SRE, Cloud, AI, ...) whose posting also names none of my skills ("Controls Engineer", "PCB Layout Engineer": engineering, but maybe not software). Either one alone is enough to fit: some employers' software postings name no language at all.

**Places:** a posting fits when any of its locations does: a US address in California or in one of my cities, location text naming one of them ("NYC" and "Bay Area" are read as their cities), or remote in the US ("Remote - US", a remote posting with a US address, Lever's remote US postings). "Remote" with no country fits, and the line says the country is not stated. "Cambridge, United Kingdom" is not Cambridge, MA.

## How the words are read

- Sentences are split at line breaks and after ".", "!" or "?" with a space, except after a known abbreviation ("U.S.", "Dec.", "e.g."). So "You must start by Dec. 2026." stays one sentence, which fixes for private mode the start-date gap JS2's README lists for the course rule.
- Matching ignores case, and a word is a whole word. Short skills ("Go", "SQL", "AWS") match only with their own capitals, so "we go above and beyond" does not name Go.
- Dates are read as month and year ("June 2027", "Jun. 2027", "06/2027"), season and year ("Summer 2027", "Fall '26") or a year alone. For a start, a season is its first month (Winter is January, Spring April, Summer June, Fall September); for a graduation, its last (Spring May, Summer August, Fall and Winter December). A year alone reads as December.
- Quotes are the posting's own words with runs of whitespace collapsed: the whole sentence, or a window around the match cut at spaces.

## The digest

`runs/<run id>/digest.md` (and `digest.json`). The first line is always the counts line, even on a day with nothing new, so a quiet day never looks like a broken run:

```text
Private run <run id>: <N> boards (<r> read, <u> unverified, <n> not visited; <f> read for the first time). <P> postings. <new> new since the last private run: <a> fit you, <b> with a catch, <c> reposts of roles you applied to, <d> blocked, <e> outside your lanes, <g> unlisted. <h> you applied to (not new). <i> gone.
```

Then the exit line, then these sections, one line per posting:

1. **New and fitting you,** freshest first: `- <hours> | <company>: <title> | <place> | fits: <why> | <link>`.
2. **New, with a catch,** freshest first, each with its catch.
3. **Reposts of roles you applied to:** `repost: you applied on <date>, at <old link> | now: <verdict>`.
4. **You applied to these:** new ids that are applications I imported; not counted as new.
5. **Blocked,** each with the blocker and the posting's own words.
6. **Boards that need you:** each unverified board and why.
7. **Not listed here:** counts, with `hidden.md` listing every posting outside my lanes and every unlisted one.

**Hours since posted** are counted from the time the job system gives to the run's start: Ashby's `publishedAt`, Greenhouse's `first_published` (else `updated_at`; the field used is recorded), Lever's `createdAt`. A posting with no time sorts last and says so. A Greenhouse application deadline is shown on the line. After a first read, `baseline.md` lists the open postings that fit, have a catch or are blocked, once, for checking the rules against postings I already know.

## Past applications

- `import-applications` reads the tracker's "Roles" sheet with `zipfile` and XML only (no Excel, nothing installed), by its header names: Company, Role, Status, Date applied. It reads both ways a link can be stored: hyperlink relationships, and `HYPERLINK("url", ...)` formulas, which Google Sheets writes. Dates may be Excel serial days or text.
- A row counts as an application when its Status is Applied, Applied?, Screen, Interviewing, Offer or Rejected.
- **Never shown as new:** a new posting that is one of my applications, by posting id read from the link (`jobs.ashbyhq.com/<board>/<id>`, `job-boards.greenhouse.io/<board>/jobs/<id>` or a `gh_jid` parameter, `jobs.lever.co/<board>/<id>`) or by canonical link (lowercased, tracking parameters such as `utm_*`, `gh_src`, `lever-*`, `ref` and `source` dropped, the rest sorted; the kit's second idea).
- **The repost check:** a new posting with the same company (or the same board) and the same normalized title (lowercased, "&" read as "and", punctuation read as spaces) at a new link is listed as a repost with "you applied on <date>", or, when the tracker has no date, what its Status says (the kit's third idea).

## Privacy

What the tests prove on any copy of this repo, including a fresh clone and the Canvas zip (`tests/test_personal_privacy.py`):

- the private folder is refused inside the repo, around it, through a symlink into it, and inside any git work tree, and there is no default folder;
- no file in the repo holds the marker that every private output carries (saved `.gz` answers are read uncompressed), and the marker is never written whole in the source;
- the course's commands refuse a private profile, private mode refuses the fictional persona, and a profile with contact fields is refused without printing them;
- `job_agent/personal/` imports no networking library and starts no program, and it reaches the network only through `fetch.get_board`, passed to the loop's own board visit.

What only my Mac can prove, because only it has the private folder: `private check` (and the same test, when `JOB_AGENT_PRIVATE_DIR` names the folder) scans every file in the repo's working tree, a superset of what a fresh clone holds, for (1) the marker, (2) a byte-for-byte copy of any private file other than a saved board answer, and (3) any posting link from my imports or digests that the course's own saved answers do not also hold. It reports file names and kinds, never values.

The `.gitignore` lines from JS1 (`private/`, `*.private.*`, `*.real.*`) stay as a second fence.

## What was checked, and what was not

- **A rehearsal, not a live run:** on 2026-11-20 the course's saved answers of 2026-11-08 and 2026-11-09 (OpenAI, Verkada, Palantir; 1,464 postings) were replayed through private mode, in a scratch folder with a draft profile, two runs and no network. The second run found the same 15 new and 22 gone postings as the course run of 2026-11-09. The first run's `baseline.md` showed three rule errors, fixed before any live run: a 401(k) sentence ("Starting January 2027, Verkada will match ...") read as a start date; "clearance ... is beneficial but not necessary" read as a requirement; and "Privacy and Civil Liberties Software Engineer" hidden for the word "Civil".
- **The first live run** (2026-11-21, 02:24 UTC, at my OK, a silent baseline): my approved boards, all but two read, 13,134 postings recorded as seen, exit incomplete. One Ashby board answered HTTP 404, and OpenAI's board held one listed posting with an empty title, which GATE.md's error policy then counted against the whole board (no retry, state unchanged); both were escalated in the digest. Since my FILTER.md v1.0 (Section 3), a posting with no title is kept as "cannot tell" and the rest of its board is read.
- **Rule errors found in that run's postings, fixed after it:** every distinct start, cap, graduation and sponsorship quote among the 250 blocked postings, the most common status quotes, and a sample of the lines that fit were read against the postings. "Target start dates: January 2027 and onward" blocked though it leaves a later start open; "not able to sponsor new H-1B visas for candidates outside the US" and "cannot ... sponsor a visa for every role and every candidate" blocked though both are about other candidates; and role words in a team name ("FinOps Specialist, Production Engineering") or "Developer" in "Developer Relations" let non-engineering roles in. The fixes were re-checked offline on that run's saved answers (nothing fetched, the real state untouched), and each has a test and a planted mistake. The run's own saved digest is never edited.
- **The first daily run** (2026-12-03, 03:36 UTC, at my OK): the same approved boards, all but two read (each answered HTTP 404, so its state is unchanged and the digest escalates it), 13,501 postings, 1,080 new since the first live run. Every blocked quote, every line that fit and every hidden title with an engineering word were read, and the doubtful fits in full. Rule errors found, fixed after it: three non-software engineering roles fitted (environmental health and safety, logistics operations, wire-harness design), which the new catch above now ranks low; and three words in my profile's lists, so "Software Eng II" was hidden ("Eng" was not a role word), "Solution Engineer" and a developer-content "Content Engineer" role were not hidden like "Solutions Engineer" and the developer-relations titles, and "Analytics" in a team name ("Software Engineer - Pricing Analytics") was an off-target catch. Re-checked offline on that run's saved answers (nothing fetched): the catch moves 22 of 13,501 postings from fits to catches, all of them non-software or borderline; the run's own saved digest is not edited.
- **Not checked yet:** whether my hand check of `baseline.md` agrees with the rules (it comes first); the Greenhouse and Lever mappings beyond what these boards returned; a real timeout or retry.

## Known limits

- Only Ashby, Greenhouse and Lever are read. Workday and the other systems on my list come later.
- Board names with a space or a dot are set aside: GATE.md's board names cannot hold them.
- The tracker is the only source of past applications, so applications it does not hold, or holds without a date, cannot be checked by date.
- The years asked are the course rule's v0.2 reading, with its limits (REVIEW-PACKET.md, part 10, and JS2's README): "5+ yrs" is not read, and "We have grown 10x in 2 years" reads as 2 years (here, at worst, a wrong catch).
- Location text is read by city names and a short list of remote wordings. A place written another way is a catch, and the line shows the text.
- A posting with no title cannot be judged: it is listed in `hidden.md` as "cannot tell" (FILTER.md v1.0, Section 3), never ranked.
- English wording only. No follow-up reminders yet, and no Claude judge: P1's reasons come from the written rules.

## Where these choices come from

- **My facts and rules** (the values live only in my profile): OPT first, H-1B sponsorship needed later, not a U.S. person; any graduation window that reaches my graduation month or later counts (my rule of 2026-11-04); experience caps compare with my countable months, which count only my software engineering roles (my rule of 2026-11-21); my locations, the same as Jane Doe's (California, Austin, Greater Boston, NYC, Greater Seattle, on-site or hybrid, and US remote); silence about sponsorship is not a blocker.
- **From the kit a friend shared, as ideas only** (never run or copied): the silent first read, the canonical link, the repost check, the counts line first, ranking soft problems low instead of dropping them, and listing what the filter hid.
- **Defaults I accepted:** the private gate's numbers (approved 2026-11-20), the title word lists in my profile, the season months, the abbreviation list, and the wordings in `assess.py`.
