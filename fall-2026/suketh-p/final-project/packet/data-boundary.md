# Data boundary

Drafted by Claude Code on 2026-12-17 from the record, after the build. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

Chapter 15 puts the data boundary among the six documents written before Claude executes anything. This one was written after every run. These earlier records set the boundary:

| What | When (EST) | What it says about data |
|---|---|---|
| The October pitch, §5 ([final-project-film/PROJECT-BRIEF.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/8e244c3c/fall-2026/suketh-p/final-project-film/PROJECT-BRIEF.md)) | 2026-10-14 (`8e244c3c`) | In: "public postings from Greenhouse, Lever and Ashby, read only from an allowlist of hosts". And: "The repository uses a fictional profile; mine stays on my machine." |
| Claude Code's design, section 5.2 "Data" ([design/DESIGN.md](../design/DESIGN.md)) | first written by 11:58 on 2026-12-12, last changed at 14:06 on 2026-12-13 ([design/README.md](../design/README.md); git dates the copy 2026-12-15) | Public job-board APIs only, a new capture approved before it runs, and a seeded sample of 60 |
| `.gitignore`, in the folder's first commit | 12:09 on 2026-12-13 (`f30bed79`) | "Anything personal (a real résumé, transcripts, an application tracker) stays outside the repo." |
| Capture request C1, "What is saved" ([approvals/REQUEST-C1.md](../approvals/REQUEST-C1.md)) | 13:20 on 2026-12-13, before the capture at 13:37 | Everything goes inside `runs/2026-12-13-capture-1/` and nowhere else |

The pitch's §5 also lists "the sponsorship record" as an input. What it was to be is not recorded, and no separate sponsorship source is in the folder.

## The policy applied

The course brief's "Privacy and boundaries" (`assignments/assignment-final-project.md` in the course repository) asks for four things:
- real data, the résumé, contacts and conversation transcripts stay on the student's machine;
- a fictional persona, and synthetic or public data, wherever a person appears;
- for other people's data: whose it is, how they consented, and how someone affected could contest a result;
- respect for every site's terms of use.

Chapter 14 lets only public, synthetic and internal data through without review (`chapters/14-governance-and-ethics.md` in the course repository, the validator's contract).

**The classes, as Claude Code reads them:**

| Class | Here |
|---|---|
| public | Published by its owner for anyone to read: the employers' postings |
| synthetic | Made up for this project and labelled so: SYNTHETIC postings, PLANTED replies, SIMULATED test fixtures, Alex |
| internal | Made in this project, about the project: code, logs, run records, reports |
| personal | By or about a real person: the student's name and words, values taken from the student's résumé |
| unknown | The record does not settle it |

The student confirmed the classes given below on 2026-12-18, with the rest of this page.

## Inventory

All 616 files tracked in this folder at the commit that adds this version of the page (`git ls-files`), 6.2 MB, in 22 rows. The 141 files of the evidence bundle, which the commit leaves out, are named in rows 1, 4 and 5 but not counted in that total. The student asked for the inventory to be updated at the release commit: `5712b865`, pushed on 2026-12-18, held 598 files; `09135020`, which adds the logs of its two clones from GitHub, held 600; and `cdc24285`, which adds the demo's record (row 22), held 614. This version counts the commit that adds it, which adds one file: the log of the checks at `184f9d69` (row 15). The file added before it was the terminal output of the student's own clean clone (row 11), in `a1c1c729`, which held 615. A later commit that adds files changes these counts again. The first version of this table counted 545 files at commit `2d2f2006`, in 17 rows; that count stays correct for that commit (the review's finding 15).

**Access, for every row.** Every file but the evidence bundle's is tracked in git on the branch `final-project`. README.md's clone commands fetch that branch from GitHub. Anyone with a copy can read those files. The evidence bundle's files (rows 1, 4 and 5) are not in the commit: the student keeps them and shares them only as README.md says, but the commits already on GitHub, up to `3738c07e`, the last before `688c83c3` took them out, still hold them: the student chose a forward-only release, which leaves that history as it is ([SOURCES.md](../SOURCES.md), section 4). The student's fork on GitHub is public, and so is the course repository, where the branch is an open pull request (`gh repo view`, 2026-12-17).

**Retention and deletion, for every row.** The student's schedule covers the evidence bundle's files (rows 1, 4 and 5) and every local copy of them ("Retention and deletion", below). The files in the commit have no deletion date. A file deleted in a later commit stays in every earlier commit, and in every copy already pushed or cloned. Exceptions are in the row.

| # | Files | Count | Class | Provenance | Notes |
|---|---|---|---|---|---|
| 1 | Raw posting bodies, `runs/*/raw/*.body.gz` | 0 here; 19 in the evidence bundle | public, with other people's data inside (below) | The boards' public APIs: 9 from capture C1 (2026-12-13), 5 from each open-status check, L1 (2026-12-15) and L2 (2026-12-17). Saved compressed, as they arrived | 8.5 MB. A replay rebuilds every posting from the capture's bodies (`_postings` in [fineprint/run.py](../fineprint/run.py)), so without them the replay stops. On the student's decision they are kept out of the public commit, in the evidence bundle (SOURCES.md, section 4); the commits on GitHub up to `3738c07e` still hold them |
| 2 | Capture and open-status records: `runs/2026-12-13-capture-1/trace.json` and `results.md`, and each `open-status.json` | 4 | internal | Written by the `collect` and `liveness` commands | The capture's trace lists each request's status, size and SHA-256. Each `open-status.json` gives each posting's state, HTTP status and check time |
| 3 | The sample: `eval/sample.json`, `eval/seen-keys.json`, `eval/SAMPLE.md`, `evidence/sample/` | 6 | internal; the postings' board names and keys are public | `python3 -B -m fineprint sample`, seed 20261213 ([eval/SAMPLE.md](../eval/SAMPLE.md)) | |
| 4 | Labels, `labels/` | 4 here; the labelling page in the evidence bundle | internal; the labelling page holds public posting text | The page and template from the `label-page` command. A GPT-based desktop workspace assistant filled `labels.tsv` at the student's request, from that page, the student's contract and Alex's background ([SOURCES.md](../SOURCES.md), section 4). It was committed in `8d8d0366` (10:07 EST, 2026-12-14) as the file the student gave in the chat, before Fine Print's first model call | The page's posting text went to that assistant ("What leaves the machine"). On the student's decision the full-text labelling page is kept out of the public commit, in the evidence bundle (SOURCES.md, section 4) |
| 5 | Model runs: `runs/2026-12-14-dev-1` to `dev-4` and `runs/2026-12-14-heldout-1` | 256 here: 135 records and 121 redacted replies; the 121 saved replies in the evidence bundle | public posting text in the saved replies, public quotes in the rest; internal records; unknown for the account-linked IDs | 121 saved replies, 120 posting results, and each run's `results.json`, `trace.jsonl` and `RESULTS.md`. The redacted copies in each run's `replies-redacted/` were made from the saved replies by `scripts/redact_replies.py` on 2026-12-17 | Each reply file holds the system prompt, the user prompt, the model, the CLI version and the CLI's JSON reply as returned. That reply includes a session ID, a UUID and a reported cost. On the student's decision the saved replies, whose prompts hold complete postings, are kept out of the public commit, in the evidence bundle (SOURCES.md, section 4). Each redacted copy replaces the two prompts with their SHA-256 and keeps the rest, so the session IDs, UUIDs and costs of all 121 are public. They were public before the release too: the saved replies that hold them are in the commits already on GitHub, up to `ee94435c`, and dev-1's session ID is also in its `RESULTS.md`, `results.json` and `trace.jsonl`. A scan of the reply text found no email address, phone number, home folder or name from a private list ([the log](../evidence/bundle/2026-12-17-redacted-replies.txt)) |
| 6 | Synthetic and planted cases: `eval/controlled-failure/`, `eval/deliberate/`, `runs/2026-12-14-cf-1`, `cf-2`, `cf-control` and `deliberate-1`, `evidence/controlled-failure/` | 24 | synthetic; the six deliberate cases point to captured, public postings | Claude Code wrote the SYNTHETIC posting and its control (2026-12-13) and the PLANTED replies (2026-12-14). Label CF1 is `eval/controlled-failure/student-label.tsv`. Like the 60, it matches a generated file, the student says (row 4) | No network request and no model call made any of them. The deliberate postings are five from the development split and one Databricks posting outside the 60 (case 2), which has no label: a departure from REQUEST-H1, recorded in plan.md under "Where the build departed from the written plans" |
| 7 | The gate: `proposals/` and `shortlist/` | 19 | personal (the student's name, as approver); public quotes; internal | Eight review pages and their JSON from `propose`. `decisions.jsonl` and the shortlist from `gate-decide`, run by the student. [shortlist/README.md](../shortlist/README.md) is Claude Code's note on the student's withdrawal of L01 from the working shortlist, which points to their words in APPROVALS.md | The pages and the decision log name the approver. The shortlist's entries do not |
| 8 | State, `state/fineprint.json` | 1 | internal | Written by `run`: which postings each split read, and model calls per UTC day | A missing state file reads as empty (`test_missing_file_is_empty_revision_0`). Deleting it would lose the day's call count and the record of which postings were read |
| 9 | Approvals, `approvals/` | 8 | personal (the student's own words); internal | Claude Code's requests, with the student's replies copied word for word | |
| 10 | The student's rules, reflection and journal: `CONTRACT.md`, `contract/field-rules.json`, `packet/pre-mortem.md`, `packet/transfer-reflection.md`, `FRICTIONAL.md` | 5 | personal (the student's own words); internal | The student's words. Claude Code's headings and notes are marked in each file | |
| 11 | The stranger run, `STRANGER-RUN.md`, and the terminal output of the student's own clean clone, `evidence/stranger-run/` | 2 | personal (the student's own words); internal: the walkthrough is an assistant's report of a clean-copy check, and the terminal output is a command log. The classmate is not named and not quoted | From the student's message, received by 20:22 EST on 2026-12-15. On 2026-12-17 the student wrote that the walkthrough came from a clean-copy check their GPT-based desktop workspace assistant ran through `exec_command`, not from the classmate's session. On 2026-12-18 the student sent their account of their own clean clone, received by 11:54 EST, and the terminal output they saved, which Claude Code copied byte for byte | The student has no record of the classmate's permission to publish a direct quote, so none is published ("Whose data, consent, and contesting a result"). The terminal output holds no home path, user name or email address; the folder names in it are the course repository's |
| 12 | Alex, `persona/` | 2 | synthetic, with two values that are personal in a common form | `alex_morgan.json` is carried from JS5. `alex_background.json` was written by Claude Code on 2026-12-13 | Its `sources` mark the degree and location "kept-common": the student's own values, from their résumé, kept only in a common form |
| 13 | Code: `fineprint/`, `jobwatch/`, `scripts/`, `variants/`, `checks/` | 45 | internal, except one public data file: `jobwatch/data/iso3166.tab`, country names copied from tzdata, which marks the file public domain | Claude Code. `jobwatch/` and `variants/` are carried from JS5 `41098bdf` ([CARRIED.json](../CARRIED.json)). `checks/` holds the two packet checks, which Claude Code wrote for JS5; they were carried here on 2026-12-17, and Claude Code changed `checks/packet_links.py` after the review. For the release, Claude Code added `scripts/check_bundle.py`, `scripts/redact_replies.py` and `scripts/make_simulated_replay.py` on 2026-12-17 | |
| 14 | Tests, `tests/` | 37 | internal; 19 of the 37 files use the labels SIMULATED, SYNTHETIC or PLANTED | Claude Code, with 11 files carried from JS5: the 9 pinned in CARRIED.json, and the packet checks' 2. `tests/test_contract_student.py` holds the student's tests ([README.md](../README.md), folder map) | |
| 15 | Test logs, `evidence/test-runs/` | 117 | internal | Each log is a command and its output ([evidence/test-runs/README.md](../evidence/test-runs/README.md)) | Six early RED logs were first committed with the full home path, which names the computer's user account. A later commit replaced it with `~`; the earlier commits are unchanged (same README) |
| 16 | Live consoles, `evidence/live/` | 19 | internal; public quotes; the student's name in the gate console | The console output of each live step and of its scoring | The gate console was rebuilt from the student's paste. Each shell prompt is shown as `$ `, because it held the user and machine names ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L2) |
| 17 | Documents: `design/`, `README.md`, `INTERFACE.md`, `CARRIED.json`, `.gitignore`, `.gitattributes`, and in `eval/` the six Markdown pages and `frozen-prompt.json` | 17 | internal | Claude Code | |
| 18 | The packet and the sources: `packet/` but for row 10's two pages, and `SOURCES.md` | 12 | personal (the student's own words; the student's name in brief.md, evidence.md and the audit note's two sign-offs); internal | Claude Code drafted the pages from the record. The audit note's predictions, rulings, scores, corrections to the drafts, Gap Account and two sign-offs, and the driver's seat's task names and reasons, are the student's words ([SOURCES.md](../SOURCES.md)). `links.json` records, for each link in the packet, a phrase its target holds | |
| 19 | The packet checks and the review: `evidence/packet/` | 4 | internal | The packet checks' logs, from commands Claude Code ran, and the read-only review's brief and reply, word for word (commit `f53744a1`) | The review's reply quotes the documents it read |
| 20 | The evidence bundle's list and the redaction log: `evidence/bundle/SHA256SUMS` and `evidence/bundle/2026-12-17-redacted-replies.txt` | 2 | internal | Claude Code, 2026-12-17: the list from the 141 files themselves; the log from the commands that made, checked and scanned the redacted replies | The list has one line per file: its SHA-256 and its path. `scripts/check_bundle.py` (row 13) checks a copy of the bundle against it. The log prints no name from the private list, only counts; the capitalised word pairs it prints come from the postings |
| 21 | The SIMULATED replay fixture: `examples/simulated/` and `runs/simulated-1/` | 18 | synthetic | `scripts/make_simulated_replay.py`, 2026-12-17, running the real capture and run code with a fake board transport, a fake clock and a stand-in for `claude -p`. `examples/simulated/README.md` is Claude Code's | No request and no model call made any of it. Its three postings and four replies are CONSTRUCTED. The capture's addresses name a board "simulated" that was never asked |
| 22 | The demo's record, `evidence/demo/` | 14 | personal (the narration the student sent; the record of how their own recording of it was edited; the student's name in four files); internal | Claude Code, 2026-12-18: the commands, the cards' text and the two pages; the recordings of the commands' output and the records of the narration's edit and of the assembly, written by the scripts that made the demo. The narration is the text the student sent, unedited, and the demo plays the student's own recording of it ([evidence/demo/README.md](../evidence/demo/README.md)) | The MP4, the student's recording and the narration's audio files are not here: the course repository's root `.gitignore` keeps `.mp3` and `.mp4` files out of git, and the MP4 goes in the Canvas zip. The MP4 holds the student's voice, which they share through its Google Drive link and Canvas. B7.cast holds the student's name because it shows `fineprint/gate.py` and the gate console |

The counts of tracked files add up to 616: Claude Code matched each tracked file to one row with a read-only script on 2026-12-18, and none was left over. The script is not committed. The student's full name is in 34 of the 616 files: the 8 review pages and their 8 JSON files, the decision log, the gate console, `fineprint/gate.py`, three test files, requests L1 and L2, README.md, INTERFACE.md, the Phase 2 plan, three packet pages: brief.md, evidence.md and the audit note, and four files of the demo's record: its README.md, NARRATION.md, cards.json and B7.cast (`git grep -l`).

## Other people's data inside the postings

Claude Code's count, on 2026-12-17, with a read-only script over the capture's nine bodies. The script is not committed.
- **Linear.** One email address, on Linear's own domain, is in all 30 Linear postings. Its local part is not a role word such as "jobs". Whether it names a person was not checked. No Linear posting was sampled, so it never went to Claude. It is in the capture's raw body.
- **Figma.** One accommodations mailbox, on Figma's own domain, is in all 147 Figma postings. The 4 sampled Figma postings carried it into 8 of the 121 prompts.
- **Names of people** in the postings were not checked.

Under the student's decision in SOURCES.md, section 4, the raw responses left the public release in `688c83c3`; the commits before it still hold them. The reply text in the redacted copies holds no email address (row 5).

## What leaves the machine

| To | What | When | Record |
|---|---|---|---|
| Greenhouse and Ashby | 19 read-only HTTPS GETs. The code sets two headers, `Accept: application/json` and `User-Agent: jobwatch/0.2 (INFO 7375 course project; read-only public job board client)` (`https_get` in [jobwatch/net.py](../jobwatch/net.py)) | 9 on 2026-12-13, 5 on 2026-12-15, 5 on 2026-12-17 | [approvals/APPROVALS.md](../approvals/APPROVALS.md) |
| Anthropic, through `claude -p` on the student's login | 121 calls by Fine Print: 91 on the UTC day 2026-12-14 (the first failed at sign-in) and 30 on 2026-12-15 ([state/fineprint.json](../state/fineprint.json)). Each sends the system prompt and one posting's title, location and text, the categories still unresolved, what code did with the last reply, and the budget left | 2026-12-14 and 2026-12-15 | The saved replies, row 5: in the evidence bundle, and redacted in the commit |
| Anthropic, outside Fine Print | Sign-in checks. On 2026-12-14 Claude Code sent requests naming a model that does not exist, so no model output was possible: several for D1's diagnosis, then at 11:40:29 and 11:41:56 EST. Before H1, "a zero-cost sign-in probe at 09:43:48 EST", which Claude Code ran (its working notes, kept on the student's machine, log it) | 2026-12-14 and 2026-12-15 | [approvals/APPROVALS.md](../approvals/APPROVALS.md), D1, D1's rerun and H1 |
| Other assistants the student used ([SOURCES.md](../SOURCES.md), section 4) | To fill the labels, a GPT-based desktop workspace assistant was given the labelling page, with the 60 postings' text, the student's contract and Alex's background, which holds two of the student's own values in a common form (row 12). On 2026-12-15 the same assistant ran the README's commands on a clean copy at `2232bbc2`, through `exec_command`, and saw their output. The OpenAI desktop workspace assistant helped draft the student's 17 December responses; what it was given is not recorded. A separate assistant ran the gate commands in a writable snapshot of the project at `44bedb13` ([eval/LIMITS.md](../eval/LIMITS.md), point 11) | By 10:07 on 2026-12-14; 2026-12-15; 2026-12-17 | The student's account. Where these assistants ran is not recorded |
| GitHub | The folder, by `git push`, on the student's go-ahead each time. Six pushes: at 10:12, 10:47 and 12:32 EST on 2026-12-15 (the last in `2232bbc2`), at 12:25 and 13:43 EST on 2026-12-17 (`2d2f2006`, `ee94435c`), and at 09:48 EST on 2026-12-18 (`5712b865`). The raw job-board responses in `runs/2026-12-13-capture-1/raw/` have been on GitHub since the first push (`05df278d`). From `688c83c3` on, the evidence bundle's files are not in the commits; the commits before it, up to `3738c07e`, are on GitHub and still hold them | 2026-12-15, 2026-12-17 and 2026-12-18 | [approvals/APPROVALS.md](../approvals/APPROVALS.md), "Pushes to GitHub"; [evidence/test-runs/README.md](../evidence/test-runs/README.md) |

**What the prompt never holds.** Alex's background ([fineprint/prompt.py](../fineprint/prompt.py); `test_background_is_not_in_the_prompt` in [tests/test_fp_prompt.py](../tests/test_fp_prompt.py)). The student's name is in no saved reply. From the personal rows, the system prompt quotes rule 5's sentence "I cannot tell whether this role offers sponsorship." word for word. The rest of its wording is Claude Code's, drawn from the contract ([fineprint/prompt.py](../fineprint/prompt.py), its opening note).

**What Anthropic keeps** of these calls falls under the student's account terms. That was not checked for this page.

## Excluded

| What | Where it is instead | Record |
|---|---|---|
| The student's résumé | Not in this folder | [README.md](../README.md), "Data and privacy"; `.gitignore` |
| Résumé details in the student's first answers: Alex's education, experience and relocation | Replaced. Experience was made up; degree and location are kept only in a common form | [persona/alex_background.json](../persona/alex_background.json), `written_by` and `source_legend` |
| The first version of a Frictional paragraph, which gave details from the résumé | "stays on the student's machine" | [FRICTIONAL.md](../FRICTIONAL.md), the note on Entry 1 |
| The Sunday task list Claude Code wrote at 12:43 EST on 2026-12-13 | "it stays on the student's machine" | [approvals/APPROVALS.md](../approvals/APPROVALS.md), C1 |
| The Canvas brief as pasted | `private/`, a local folder kept off the repo | [design/README.md](../design/README.md) |
| Conversation transcripts | Outside the repo | `.gitignore` |
| Credentials | `.env` and `*.key` are ignored, and no such file is tracked | `.gitignore`; `git ls-files` |
| The classmate's name and words | Not given. The student records them only as "a classmate" and has no record of their permission to publish a direct quote | [STRANGER-RUN.md](../STRANGER-RUN.md); "Whose data, consent, and contesting a result" |
| User and machine names in shell prompts | Shown as `$ ` in the gate console | [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2 |
| Home paths | Shown as `~` in the test logs, except in six earlier commits (row 15) | [evidence/test-runs/README.md](../evidence/test-runs/README.md) |
| Caches | `__pycache__/`, `*.pyc` and `.DS_Store` are ignored | `.gitignore` |
| The evidence bundle: the boards' raw answers, the saved prompts with their replies, and the labelling page | On the student's computer, outside the repository, from `688c83c3` on; listed in `evidence/bundle/SHA256SUMS` | [SOURCES.md](../SOURCES.md), section 4; `.gitignore` |

## The boards' terms of use

- **Before 2026-12-17, no check was recorded.** A search of the tracked files outside `runs/` at `2d2f2006` for "terms of", "robots" and "rate limit" finds none (Claude Code, 2026-12-17).
- **The student's review** is in [SOURCES.md](../SOURCES.md), section 4, received by 12:49:52 EST on 2026-12-17, after every capture and check had run. With it came their decision to keep the raw responses, the full-text labelling page and the saved prompts that hold complete postings out of the public release. In the student's words of 2026-12-17, it was to stay pending "until the full-text copies and previously published history have been addressed". On their go-ahead that evening (received by 19:52:32 EST), the full-text copies left the release commit. For the published history, the student then chose a forward-only release (received by 20:32:15 EST): the earlier commits are not rewritten and still hold the full-text copies, and README.md says so (SOURCES.md, section 4). The same section has Claude Code's note on the three pages the student names, among them Ashby's integration partner page, which holds the statement about aggregators the student cites.
- **How the requests were made:** 19 in all, 1 second apart, each naming the course project in its User-Agent.

## Retention and deletion

- **The student's schedule**, received by 13:31 EST on 2026-12-18, copied word for word:

  > I’ll keep the evidence bundle and any other local copies containing the original postings, labelling page or saved prompts and replies for 30 days after my final grade is posted or any grade review closes, whichever is later. After that, I’ll delete the ZIP, extracted folders, and any local clones or backups I control that still contain those files, empty the Trash and check those locations.

- **What it covers**, as Claude Code reads it: the evidence bundle (rows 1, 4 and 5) and every copy of its files that the student controls, including local clones whose history holds them. It sets no deletion date for the files in the commit. It cannot reach the copies on GitHub or in other people's clones: under the forward-only release, the commits up to `3738c07e` keep rows 1, 4 and 5's files (below).
- **Git history.** A pushed file stays in the history even after a later commit deletes it. That includes the six early test logs with the full home path.
- **The release limit.** The student's ruling on the review's finding 6, 2026-12-17: "The documents identify which persona details came from me, and older logs contain a local account path. Review the release copy and the already published history together." The release copy was reviewed that evening: the saved prompts left it, and the reply text in the redacted copies was scanned (row 5). Under the forward-only release, the published history keeps the six logs and the original files (rows 1, 4, 5 and 15), and README.md says so.
- **Never committed:** `__pycache__/`, `*.pyc`, `.DS_Store`, `.env`, `*.key` and `private/` (`.gitignore`).
- **The evidence bundle**, the withheld files of rows 1, 4 and 5, is kept by the student on their computer, outside the repository. The replay and the quote recheck read its raw bodies (`_postings` in [fineprint/run.py](../fineprint/run.py); `capture_postings` in [fineprint/recheck.py](../fineprint/recheck.py)), and the replay reads its saved replies. It is shared only as README.md says, and the student's schedule above sets when it is deleted.
- **Outside this folder:** what Anthropic and GitHub keep was not checked.

The student's decision in SOURCES.md, section 4, keeps rows 1, 4 and 5's full posting text out of the public release, and says it must account for the commits already published. It is carried out for the release commit. For the commits already published, the student chose a forward-only release: they still hold those files, and README.md says so. The student's schedule above sets how long the withheld files are kept; the files in the commit have no deletion date.

## Whose data, consent, and contesting a result

The course brief asks three things about other people's data. The table is Claude Code's reading of the record on 2026-12-17. The two passages under it are the student's words, received by 13:21:04 EST on 2026-12-17, copied word for word.

| Whose | How they agreed | How someone affected could contest a result |
|---|---|---|
| The employers, through their postings (row 1) | Not asked. The postings were read from the boards' public APIs. The student's review of the boards' terms is in [SOURCES.md](../SOURCES.md), section 4 | On the project's pull request (below). Fine Print sends its results to no one, but they sit in this public folder |
| People named in the postings, such as the mailboxes above | Not asked | As anyone affected (below) |
| The classmate who took part in the stranger run (row 11) | Recorded only as "a classmate". The student has no record of their permission to publish a direct quote, so none is published | Through the course channel (below) |
| The student (rows 7, 9 and 10) | Their own project and words | They are the sole approver |

**How a result can be contested**, in the student's words:

> Anyone affected can bring me a posting ID or URL and the wording they think Fine Print misread. An employer can flag it on the project PR, and a classmate can contact me through the course channel. I’ll set the disputed result aside, check it against the captured posting and my contract, and record my ruling and any shortlist correction in a dated audit entry.

**The classmate's consent**, in the student's words:

> I’ve recorded the participant as “a classmate”. I don’t have a record of their permission to publish a direct quote. The walkthrough currently quoted in STRANGER-RUN.md came from the separate clean-copy run, so it belongs with the reproducibility evidence in row 1.12. I’ll use row 1.13 for observations I can verify from the classmate’s session.

Claude Code's notes:
- "The project PR" is the open pull request from this branch to the course repository, [nikbearbrown/info-7375-prompt-engineering-for-generative-ai#83](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/pull/83).
- The L01 withdrawal of 2026-12-17 is a dated audit entry of the kind the student describes ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L2, "Audit correction").
- Rows 1.12 and 1.13 are in [evidence.md](evidence.md). [STRANGER-RUN.md](../STRANGER-RUN.md) now says where its walkthrough came from.
- No one outside the project is told of a result. A challenge starts when someone brings one.

## What this boundary allows

This page constrains the action map ([action-surface-map.md](action-surface-map.md)). Inside these rows, Fine Print may:
- read only public postings, and only from the two hosts on the allow-list;
- send Claude only public posting text and the prompt, whose one sentence from the personal rows is rule 5's;
- write only inside this folder;
- send nothing to anyone else.

The pushes to GitHub, which carry the personal rows, are Claude Code's, outside Fine Print.
