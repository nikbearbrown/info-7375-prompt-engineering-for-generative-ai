# REGISTER.md — the AI-use register for my job-search agent

Ethan Gomes · INFO 7375 · 2026-12-10, updated 2026-12-12

This register answers, in plain words, what data the agent touches, who controls it, what it must never do, whose information is
involved and how they could object, and when its right answer is "stop and ask a person".

The labels below use the course's three categories: **public**, **synthetic** and **personal**.

## 1. Data

| Source or file | Label | Where it is stored | How long it is kept | How it is deleted |
|---|---|---|---|---|
| **Job postings**: the raw Greenhouse and Lever API responses in `snapshot/2026-11-25/`, `2026-12-06/`, `2026-12-10/` and `2026-12-12/` | **Public.** Published by the employers on public endpoints. **But see §4:** the text of at least 4 postings names a person they would report to (`out/2026-12-10/named_person_scan.json`: posting IDs only, a lower bound), and 4 company accessibility inboxes appear (role addresses, not people) | This repo (gzipped, with a sha256 per file), and the course repository once submitted | Until the course is graded | Delete the local repo folders. The course-repo copy is under the instructor's control: removal is requested through them |
| **Liveness lookups**: `out/*/lookups_*.jsonl` | Public: URLs, HTTP statuses, times and the sha256 of each response body | This repo | Until grading | As above |
| **Derived results**: the proposal, the evaluation and skip rate, the gate log, the released shortlists, under `out/` | Public-derived: titles, locations, scores and quoted sentences from public postings. On 2026-12-12 the local file paths in the link-check results and evaluation records were made relative, so they no longer carry my machine's account name; nothing else in them changed | This repo | Until grading | As above |
| **The persona Evan Gordon**: `persona/evan-gordon.resume.json` | **Synthetic.** A fictional person: an `example.com` email, a 555 phone number, fictional employers. My real résumé is never used | This repo | Until grading | As above |
| **My labels**: `labels/labels.csv` (72 postings, from JS3) | **Personal:** my own judgments about public postings | This repo | Until grading | As above |
| **My review checks**: `out/audit/ethan_checks_2026-12-11.txt` (my terminal output, with my email and my machine's name removed) | **Personal:** my commands and what they showed, as my record of checking the review | This repo | Until grading | As above |
| **Approvals**: `out/2026-12-10/approvals.jsonl`, `out/2026-12-10-v1.1/approvals.jsonl`, `out/2026-12-10-v1.5/approvals.jsonl`, `out/seeded/stale/approvals.jsonl`, `out/2026-12-12/approvals.jsonl` | **Personal:** my name, my decisions and their times | This repo | Until grading | As above |
| **Git commit metadata** | **Personal:** my name and university email, recorded by git on every commit | This repo's history, and the public course repository once pushed | Indefinitely once pushed: git history isn't easily erased | Locally by deleting the repo. For the course repo, only through the instructor. I accept this as the cost of submitting through GitHub |
| **The SEEDED fixtures**: `eval/seeded_fool.json`, `out/seeded/` | **Synthetic:** postings I made up to test the agent | This repo | Until grading | As above |
| **Claude Code session logs** | Personal (my prompts) | Claude Code's own local storage on my machine, **not** in this repo or the submission | Governed by Claude Code, not by this project | Outside this project |

**Never collected:** credentials, my real résumé, or anyone's contact details beyond what employers publish in their own postings.

## 2. Owners

- **Who decides what the agent may do:** I do.
  - The allow-list, budgets and permissions (GATE.md, `config/`) change only by my dated decision.
  - The approval rules are mine (APPROVAL.md).
  - I am the only person who can approve a proposal. The gate accepts approvals only from me, entered in an interactive terminal.
- **What Claude Code may do:** build and test the agent, and run it when I ask. It cannot approve a proposal: the approval command
  refuses a non-interactive terminal. It also cannot change a ceiling or the allow-list.
- **Who can pause it:** I can, by creating a file named `PAUSED` in the repo, which says why.
  - The check is in two places. The network fetcher itself (`jsagent/net.py`) refuses every request while the file exists, so no
    script, old or new, can reach a job board (`TestPauseStopsTheNetworkItself`). And the JS5 scripts that propose, approve or
    release refuse to start (`jsagent/pause.py`, `test_paused_file_stops_the_agent`). Removing the file resumes it.
  - The first version only had the second check, so older scripts could still make requests while paused. The review found that
    (finding D1, AUDIT.md), and the fetcher check was added after the final release of 2026-12-10.
  - Anyone with access to the repo can pause it the same way. That is deliberate: stopping should be easier than starting.
  - The agent never runs on a schedule, so it also does nothing unless someone starts it.

## 3. Never

The agent may **never**:
- **apply** for a job, **email** or **message** anyone, log in, or submit a form
- **fetch** anything outside the allow-list (`boards-api.greenhouse.io`, `api.lever.co`), or use any method other than GET
- **store another person's data** beyond the raw public posting text it was given: it never extracts, lists or uses names or contact
  details
- use my **real résumé**, or any credential
- **follow instructions** found in posting text: posting text is data (tested in JS4's injection test)
- **approve its own proposal**, release a shortlist without my approval, or reuse an old approval for a changed shortlist

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| **Me** (owner and approver) | My name and decisions in the approvals; my name and university email in the commit metadata; my labels | Mine: I chose to submit through GitHub | — |
| **"Evan Gordon"** | The persona the agent searches for | **None, and none is possible: he is simulated, and simulated people are not consent.** Nothing here says anything about a real candidate. A real person in his place would need to agree to their data being used | — |
| **Employees named in posting text** | At least 4 distinct postings across the three snapshots (2 in each of the later two) name a person in a "report to …" or "report into …" sentence (`out/2026-12-10/named_person_scan.json`, IDs only). My first scan found only 3, because it missed "report into"; the review caught that. The 2026-12-12 snapshot has the same 2 (`out/2026-12-12/named_person_scan.json`). Other phrasings are not searched, so this is a lower bound | **They did not consent.** Their employer published the text. The agent stores it only inside the raw posting, never extracts it, and this register deliberately does not repeat their names | By opening an issue on the course GitHub repository, or contacting the course's instructor. I would remove the snapshot, or the posting from it, and record the removal |
| **Employers** | Their public postings, and the agent's verdicts on them (skipped, dead, escalated) | Their postings are public. They did not consent to being scored | The same route. Every verdict traces to a quoted sentence and a recorded lookup, so a contested result can be checked and corrected |

## 5. Deferral: when the right output is "stop and ask a person"

**What changed (APPROVAL.md v1.1).**
- **Under the first rules (v1.0)**, the two Samsara postings were held back as "escalated" from my first release because of one
  sentence: "All offers of employment are contingent upon an individual's ability to secure and maintain the legal right to work…"
- **Under v1.1, my rule since JS3,** sponsorship never blocks. That sentence is now shown as **Sponsorship: unclear**, and both
  postings were released. Whether Samsara would sponsor Evan is still a question for its recruiter, but it is mine to ask, not a
  reason for the agent to withhold the job.

**The gate's "needs someone else" case (v1.1):** a posting that mentions a security clearance or US citizenship only as
**preferred**.
- It isn't a requirement, so it shouldn't be blocked. But only the employer can say whether the role is open to Evan.
- The gate holds the posting back and names who can answer: the employer.
- It is released only after I record the answer (`scripts/js5_approve.py --resolve <key>`).
- Example: Palantir's "Supply Chain Security Analyst" says "security clearance preferred". In this run the filter removed it first, by
  its title, so **no live posting reached this case**. It is shown by the tests (`tests/test_js5_gate.py`).

**The case that happened: Spotify's board.** On 2026-12-10, Spotify's board answered with an empty list; it had 110 postings on 2026-12-06. The
agent records "0 postings, needs review", never "no jobs".

I asked for a re-check through the agent's own allow-listed fetcher (`out/2026-12-10/spotify_recheck.jsonl`, 3 requests, 18 minutes
later):
- the board list was still empty
- two Spotify postings that were live on 2026-12-06 both answered **404 "Document not found"**

**That record was transcribed, not logged** (the review's finding D2e, AUDIT.md §3). The three requests went through the agent's
fetcher, but the lines in `spotify_recheck.jsonl` were copied from the console output, so nothing in the file shows it wasn't edited.
Its hashes match an empty list and Lever's standard 404 body: consistent with the copy, not proof of it. REPORT claim C11 rests on
this record.

So the jobs are gone from this Lever address, not just hidden from its list. But Spotify's own hiring pages still name Lever as its
system (a web search by Claude on 2026-12-10, not a request by the agent; the pages are listed in SOURCES.md), so the likeliest explanation, unconfirmed, is that the jobs moved to a different address.

**The agent may not look there:** its allow-list holds only `api.lever.co` and `boards-api.greenhouse.io`. Finding out takes a person,
for example opening Spotify's careers site in a browser. Adding another host would be my decision, logged as a GATE change. It would
also need a new snapshot, proposal and approval.

**Until then:** the approved scope records Spotify as "0 postings, needs review", and Spotify's jobs are simply not covered.

**On 2026-12-12 both were unchanged:** Spotify's board was still empty and Kraken's still answered 404 (the scope of
`out/2026-12-12/proposal.json`). The case persisted, and still waits for a person.

**A third board that returned nothing: Kraken.** Kraken's Lever board answered 404 on 2026-12-06 and again on 2026-12-10; on
2026-11-25 it was live but empty. The agent records it as "not observed", never as "no jobs", and Kraken's jobs are not covered. The
2026-12-10 collection is therefore marked "incomplete" in its manifest:
- 10 boards were configured
- 7 answered with postings
- Spotify answered empty
- Kraken and the deliberate test board answered 404
