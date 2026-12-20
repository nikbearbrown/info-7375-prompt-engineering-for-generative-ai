# AUDIT.md — the audit note and the Gap Account

Ethan Gomes · INFO 7375 · 2026-12-10

## 1. My predictions (written and committed before the review)

I predict a fresh Claude Code reviewer will raise these:

1. **Too few jobs, and the coverage can't be called complete.** There are 6 postings from 7 boards, Spotify's board is empty, and the
   filter has known misses.
2. **The approval can be faked.** The interactive-terminal guard can be bypassed, for example with a fake terminal, so it can't prove a
   human approved.
3. **The seeded tests aren't real.** The controlled failure used a substituted URL, and the attempts to fool the agent are made-up
   postings.

I did **not** predict that it would call the evaluation set weak, although only 8 of its 17 postings were skipped for the reason they
were chosen to test.

## 2. The review

A fresh Claude Code session reviewed the whole project on 2026-12-10, after the final release (FILTER v1.5). It saw the brief, the
repo, the code, the tests and every run output, and it edited no files. Its reply is in full in Appendix A.

**How my predictions did:**

| I predicted | Did it raise it? |
|---|---|
| Too few jobs, coverage not complete | **Yes:** "7 boards" hid 3 that returned nothing (C3), and every skip came from the old filter (B5) |
| The approval can be faked | **Yes:** a typed name and a fixed `interactive: true` (B1) |
| The seeded tests aren't real | **Yes:** C9 overstated the staged 404 (C1), and attempts were written alongside the rules that catch them (B6) |
| *(Not predicted)* the evaluation set is weak | **Yes, it raised this too** (B5): the one I left out |

**What neither I nor Claude expected:**
- escalation answers that the gate never read (B2)
- a pause switch that only stopped the JS5 scripts (D1)
- factual errors in REGISTER.md ("75 minutes" was 18; a scan that missed "report into") (D2)
- contradictions inside APPROVAL.md (D3)
- the link checker's limits (C4)
- my own 88- and 89-second final approvals (B4)

## 3. My verdict on each finding

**How I judged.** I checked all 20 findings myself, against the files, in my own terminal:
- **four on 2026-12-10, right after the review** (B2, D1, D2a, C3)
- **the other 16 on 2026-12-11**, by commands that show each file as the reviewer saw it (commit `45b75b4`)

The output of the 2026-12-11 checks is saved word for word, with only my email and my machine's name removed:
`out/audit/ethan_checks_2026-12-11.txt`.

**What was mine and what was Claude's:**
- Claude gave me one check per finding, and explained what the output showed when I asked.
- What I saw, and every verdict, are mine.
- Three facts below come from Claude's checks, not from my terminal:
  - that both TS/SCI lines were added in commit `565d6e4` (B6)
  - which wording each named-person match uses (D2c)
  - what the two Spotify hashes are (D2e)

The 20th finding (D2e) had no verdict in the first version of this table. Claude noticed that while preparing these checks.

| # | Finding | My verdict | What changed |
|---|---|---|---|
| A1 | README, SOURCES, FRICTIONAL, the sign-off and the decision are missing; the audit is only predictions; nothing posted | Genuine | Written after the review; posted at submission |
| A2 | Every commit says "Co-Authored-By: Claude", even "Ethan approved…", and nothing shows what was mine | Genuine | The sign-off and FRICTIONAL say what was mine. My approvals themselves are in the approval records |
| B1 | The owner check can be faked: a typed name, `interactive` always true; C4 "certified" it | Genuine (predicted) | C4 now says only what the record proves. Listed under "Not checked" |
| B2 | Escalated postings could never be released: the gate ignored `--resolve` answers | Genuine | Fixed test-first: an answer of "yes" releases the posting after a liveness check, "no" keeps it out, anyone else's answer is ignored |
| B3 | "No newer approval" reads one file; a code change was re-released on the same approval | Genuine | Logged as known limits (APPROVAL.md §8) |
| B4 | My final approvals took 88 and 89 seconds for 8 postings | Genuine | Stated in REPORT.md (C16, C18) and the sign-off |
| B5 | The evaluation set never exercises the gate; all 113 skips came from the JS3/JS4 filter | Genuine (not predicted) | C2 now says so |
| B6 | "2 of 6" is measured against attempts written alongside their rules | Genuine | C17 added; APPROVAL.md §9 qualified |
| B7 | Evan's citizenship and clearance were recorded nowhere | Genuine | Added to the persona (`search.work_authorization`) |
| C1 | C9 overstated: the 404 came from a substituted URL | Genuine (predicted) | C9 now says SEEDED, with a stricter check |
| C2 | Prediction timing; a staged "dead" in a record; an unlabeled seeded release | Genuine | Noted in FAILURE.md §3; seeded releases are labeled from now on |
| C3 | Kraken never mentioned; "7 boards" hid 3 | Genuine | C1 names all 10; Kraken added to REGISTER.md |
| C4 | The link checker uses the local clone, matches phrases anywhere, and passes bare headings | Genuine | Phrases are now body sentences; the limits are listed in CLAIMS.md |
| D1 | The pause switch didn't stop every script | Genuine | Fixed test-first: checked inside the network fetcher |
| D2a | "75 minutes" was 18 | Genuine | Fixed |
| D2b | "Spotify's pages name Lever" had no record | Genuine | The web search's pages are listed in SOURCES.md |
| D2c | "At least 3 postings name a person" had no record; the reviewer found 2 per snapshot | **Partly:** genuine on the missing record, a false positive on the count | Saved as a record, IDs only: 4 postings, a lower bound |
| D2d | The data table left out the v1.1 and v1.5 approval files | Genuine | Fixed |
| D2e | The Spotify re-check (`spotify_recheck.jsonl`) was copied from the console output, not logged by the agent | Genuine | REGISTER.md §5 and CLAIMS.md say that C11 rests on a transcribed record |
| D3 | APPROVAL.md contradicted itself | Genuine | Fixed; logged in §8 |

### What I saw, finding by finding

**Checked on 2026-12-10:**
- **B2:** there is no "resolve" anywhere in `jsagent/gate.py`.
- **D1:** there is no "pause" in `jsagent/net.py`.
- **D2a:** Spotify was fetched at 14:21:56 ET and re-checked at 19:40:03 UTC (14:40 ET), which is 18 minutes.
- **C3:** "Kraken" appears in neither REPORT.md nor REGISTER.md.

**Checked on 2026-12-11:**

**A1.** In the version the reviewer saw (commit 45b75b4), README, SOURCES, FRICTIONAL, SIGNOFF and DECISION were all missing; git
ls-tree 45b75b4 lists none of them. AUDIT.md was not filled in either: lines 21 and 25 still read "(Filled in after the review…)".
There was no js5 folder in the course repo, whose ethan-g/ folder contained only js1 through js4. This finding is genuine.

**A2.** All 53 of my 53 commits carry Co-Authored-By: Claude. My approval commit, 10e6098, shows nothing that was only mine. The
author line is my git identity, which every commit has, and the message refers to me in the third person ("Ethan approved…") with
Claude as co-author. The one part that could be mine is the approval record. But its approver is a name I typed, its interactive flag
is hard-coded, and I left the note empty. So the record cannot show that the approval was my own act. Genuine.

**B1.** The interactive field is not checked. js5_approve.py:65 writes it as True every time. The only real check is the script's
earlier isatty() test, and the result of that test is stored only as this hard-coded value. The gate then compares the typed name
against the string "Ethan Gomes" and checks that interactive is true, at gate.py:133 and again at :151. Anyone who types my name
passes. Genuine.

**B3.** The file I grepped, out/2026-12-10/approvals.jsonl, holds my first approval (19:28:10), not the one behind the 20:08:56
release. It has zero mentions of a91a40ca. My v1.1 approval file has none either. The second v1.1 release, at 20:09:29 UTC, and
commit bdee54b, at 15:09:29 Eastern (also 20:09:29 UTC), happened in the same second. So the release renderer changed after my
approval, and the gate re-released on that same approval. Genuine.

**B4.** I created the v1.1 proposal at 20:07:22 and approved it at 20:08:50, 88 seconds later. I created the v1.5 proposal at
20:18:06 and approved it at 20:19:35, 89 seconds later. Both covered 8 postings, and I left both notes empty. In FAILURE.md I called
the recovery's 86-second approval a warning sign, but I never said the same about these two. Genuine.

**B5.** All 113 skips in my final run came from the filter. None came from the gate's own checks: dead, authorization, escalated and
deferred are all 0. The 93% skip rate belongs to the filter I built in JS3 and JS4, not to the JS5 gate. Genuine.

**B6.** Yes. Commit 565d6e4 changed both jsagent/gate.py and eval/seeded_fool.json. `git show 565d6e4` shows both TS/SCI lines added
in that commit, the \bTS/SCI\b regex and the "Must hold an active TS/SCI." attack; the version before it has none. I wrote the attack
at the same moment as the rule that catches it, so catching it proves little. Genuine.

**B7.** No. In the reviewer's version, my persona file said nothing about citizenship, clearance or sponsorship; my grep returned
nothing. My v1.1 rule, that Evan is not eligible for a required clearance or citizenship, rested on a fact I had never recorded. I have
added these fields since. Genuine.

**C1.** The gate logged the lookup under my shortlisted posting's key, lever:zoox:978e36ef…. The request actually went to the URL of
a different posting, 5e03b357, and that URL returned the 404. At my final release, 978e36ef answered 200. My old C9 sentence, "When a
shortlisted posting's release-time lookup got a real 404…", did not say the failure was staged. Genuine.

**C2.** The proposal run came first, at 14:22:15 Eastern. I committed the prediction at 14:23:37, 82 seconds later, and it quotes a
404 from that run. It does come before the trigger at 14:28, so it predates the failure, but not the whole run. "Dead at release" is
not true of 978e36ef, which answered 200 at both later releases. The recovery shortlist is not labeled SEEDED: its heading is "#
Approved shortlist (snapshot/2026-12-10, FILTER.md v1.4)", and the reviewer found no SEEDED mark anywhere in the file. Genuine.

**C4.** My course-repo links resolve to my local copy of the course repo, not to GitHub. The checker's docstring says so: "Links into
the course repository resolve to the local clone of it, so no network is used." So my link check confirms what is on my laptop, not
what a grader will see on GitHub. Genuine.

**D2b.** No. SOURCES.md did not exist at 45b75b4, and REGISTER line 86 says that "Spotify's own hiring pages still name Lever" without
citing anything. Genuine.

**D2c.** The reviewer's version had no scan file: out/2026-12-10/ at 45b75b4 contains no named_person_scan.json. On the counts, the
reviewer and I were each partly right. The reviewer was right that 2026-12-06 and 2026-12-10 each have 2 matching postings, and right
that my claim had no record behind it. But the reviewer's "2 per snapshot" doesn't hold for 2026-11-25, which has 4. My "at least 3"
was therefore true, only unsupported. I count this as genuine on the missing record and a false positive on the count.

**D2d.** My register table listed only out/2026-12-10/approvals.jsonl and out/seeded/stale/approvals.jsonl. It left out
out/2026-12-10-v1.1/approvals.jsonl and out/2026-12-10-v1.5/approvals.jsonl. The v1.5 file holds the approval my final report relies
on. Genuine.

**D2e.** Yes, it matters to me. C11 is marked as supported by a record, but that record is my hand transcription, not something the
agent logged, so nothing in it shows it wasn't edited. The empty board list's body_sha256 (4f53cda1…) matches the Spotify hash in my
snapshot manifest, and the 404 body hash (66f6c1fa…) matches the agent-logged lookup of 5e03b357. The hashes match an empty list and
Lever's standard 404 body, so they're consistent with the copy, but they don't prove the requests happened as recorded. Still, I
should say in REGISTER and CLAIMS that C11 rests on a transcribed record, or redo the re-check through a script that logs its own
output.

**D3.** No, they did not agree. My "v1.1" header is right for the gate rules, but my final proposal ran under FILTER v1.5, as §8's
last row and §9c say. §1, line 14, still named FILTER v1.4; the v1.4 mentions at line 124 in §8 and line 148 in §9a are dated
history, so those are fine. §5, lines 88–89, still listed "Hidden refusal" and "reads two ways" as attacks, though my own §8 v1.1 row
and §9b say s4–s6 are no longer attacks. §1, line 17, also promised the liveness lookup's "status and time" in the proposal, which
stores only "liveness": "live". Genuine.

**What the review confirmed as sound:**
- all 258 tests pass in a clean export
- every test-first pair fails first and passes after
- the records behind most of the run's claims match
- "sponsorship is my rule since JS3" is backed by JS3's FRICTIONAL.md

## Gap Account

**What a reviewer like this one can never reach.**

The reviewer can open every file in my repo, so any claim my records don't back up is within its reach. What it can't reach is anything I never wrote down, or anything that exists outside the repo:

- **Whether these jobs are right for Evan, or for me.**
  My records can show that a posting met my rules, answered 200 and scored 69. They can't show whether the team is good, the commute is workable, the pay is fair or the company is one I'd want to work for. Deciding whether a job is worth applying to is still my call.

- **Whether I actually read the postings.**
  The reviewer saw that I approved 8 postings in 89 seconds. What it couldn't see is that I had already gone through the shortlist with Claude and questioned it before I ran the approval command. From the records alone, a careful review and a quick click-through look the same. A timestamp records how long something took, not how much attention I paid.

- **Why my approval notes are always empty.**
  Every approval I entered has "note": "". The reviewer can see that the notes are empty, but not why. My questioning of the shortlist happened before I ran the command, in my conversation with Claude, and none of it went into the note field. An empty note looks the same whether I thought hard about the postings or not at all. Leaving the note empty was my choice, and it cost me the one place the record could have shown my thinking.

- **Who approved.**
  All the approval record holds is the name I typed. Nothing in it proves the person at the keyboard was me; only I know that.

- **Whether my predictions were made blind.**
  The reviewer can see when each prediction was committed, but not what I already knew when I wrote it, and that differed between my two predictions.

  - First prediction (Dec 10): I committed it after the proposal run, and it quotes that run's 404 for the student posting. So I already knew which posting was closed and that the trigger would get a real 404.
  - Second prediction (Dec 12): I wrote it myself, and it was committed exactly as I wrote it, with no Claude co-author, before the trigger. So it was informed by the code, not written blind. Even so, it missed something: it predicted the attempts would be labeled "timeout", and they were labeled "connection".

  Neither prediction was blind. The records show the order of events, but not what I had seen or been told before each one was written.

- **The world outside the allow-list.**
  The reviewer can now reach part of this. SOURCES.md lists the pages Claude found in a web search on 2026-12-10, including Spotify's own "how we hire" and "AI notice" pages, which still name Lever. But those are links, not saved copies. SOURCES.md records what Claude read on them that day, but the links only show the pages as they are now. None of it shows where Spotify's jobs actually went, and one of the sources (LoopCV) disagrees and names Greenhouse. Nothing in the repo shows whether Kraken moved to another system. Nothing shows whether a posting that answers 200 is still taking applications. Answering these takes a person looking outside the two board hosts my agent is allowed to contact.

- **The people named in postings.**
  Nothing in the repo can show whether the employees named in posting text would consent, or whether they'd object. No one ever asked them.

- **Why decisions were made, and whose they were.**
  Some of my reasons are recorded. APPROVAL.md §8 says why I changed the sponsorship rule back to my own after the first release. But every commit is co-authored by Claude, and a written reason can't show whether it was my judgment or a suggestion I accepted. The records also can't show what I considered and rejected, because most of that happened in my conversations with Claude and never reached a file.

## Appendix A. The review, word for word

The reply from the fresh Claude Code session (2026-12-10), exactly as I received it.

```text
Review of Job-Search Agent 5 against the brief
The gate code, the fingerprint binding and the record-keeping are solid. The project is not finished, though: six required deliverables are missing or empty. Several claims also say more than their records show. I edited nothing; all reruns happened in a scratch copy.

A. Missing deliverables
README.md is missing. The brief asks for language, toolchain, exact commands and what ran. Commands exist only in script docstrings (e.g. scripts/js5_propose.py:3-4). The interpreter they assume, /usr/bin/python3 (3.9.6), is not documented anywhere.

SOURCES.md and FRICTIONAL.md are missing. Frictional alone is worth 10 points. This matters more than usual: all 44 commits carry Co-Authored-By: Claude Opus 5.5, including the "Ethan approved …" commits. Statements like "I caught this myself after that release" (APPROVAL.md §8) have no record saying what was Ethan's and what was Claude's.

There is no sign-off. A search for "Signed or withheld", "Not checked" and "sign-off" finds nothing. Step 4 (6 points) is absent.

The decision and transfer reflection are missing. packet/10-transfer-reflection.md links to DECISION.md, which does not exist. The project's own out/links/links_v3b.json records that link as "status": "missing". packet/01-brief.md promises "would I rely on it… the answer is in the transfer reflection." No answer exists.

The audit note is only predictions. AUDIT.md §2 (the review), §3 (the verdicts) and the Gap Account all read "(Filled in after the review.)". No reviewer ever ran. The predictions are also out of date: "6 postings from 7 boards" was true for the v1.0 run, but the final release has 8. Even so, packet/09-audit-note.md says the note covers all four parts.

Nothing is posted to GitHub. The local course clone has no fall-2026/ethan-g/js5-gate-register-run/ folder. Its latest commit is 508c207b, the Dec 6 JS4 submission.

B. The gate (Step 1)
The "who may approve" check can be satisfied by anyone who types the name.

The approver is whatever is typed at input("Your name: "), and the script writes interactive=True as a fixed value (scripts/js5_approve.py:64-66).
The gate only compares strings: a.get("approver") != OWNER or not a.get("interactive") (jsagent/gate.py:126).
approvals.jsonl is an ordinary file any process can append to, and the isatty() guard can be passed with a pseudo-terminal.
Even so, CLAIMS.md marks C4 ("I approved… myself, in an interactive terminal") as supported. Its check c4() just reads those same fields back.
AUDIT.md predicted this weakness, but nothing addresses it and the claim graph still certifies it.

Escalated postings can never be released. APPROVAL.md §4 and REGISTER.md §5 say an escalated posting "is released only after I record the answer (scripts/js5_approve.py --resolve <key>)". The resolve path does write a "decision": "resolve" record. But decide() never reads it: it releases only p["review"] (jsagent/gate.py:146). No test covers resolve-then-release; a search for "resolve" in jsagent/ and the JS5 tests finds no gate logic.

Two predicate conditions are enforced only partly.

"No newer approved proposal" (§3, condition 6) is checked only within one approvals.jsonl. Approvals are split across out/2026-12-10/, out/seeded/stale/, -v1.1/ and -v1.5/. Example: the original proposal c38df52e sits in out/2026-12-10/approvals.jsonl with no record of the newer recovery approval a91a40ca. Under the v1.0 code, js5_gate.py --run 2026-12-10 could have released it again.
Scope relies on hand-edited version strings (GATE_RULES, FILTER_VERSION), so code changes slip through. Example: v1.1 was approved at 20:08:50Z and released at 20:08:56Z. Commit bdee54b then changed the release renderer at 20:09:29Z, and the gate re-released on the same approval at 20:09:29Z (out/2026-12-10-v1.1/gate_log.jsonl, two release lines).
Fast approvals are flagged once but not where they matter.

FAILURE.md treats a 1 min 26 s approval of the recovery as a warning sign ("a quick yes is still a yes").
The final approvals were just as fast: v1.1 was proposed at 20:07:22 and approved at 20:08:50 (88 s); v1.5 was proposed at 20:18:06 and approved at 20:19:35 (89 s). Each covered 8 postings, and every note field is empty.
This is never mentioned for the approvals REPORT relies on.
The attention budget of 10 was never tested on real data, because the queue was 8.
The evaluation set never exercises the gate itself.

In the final evaluation.json, all 3 "dead" entries and all 4 "authorization" entries were stopped by the filter before reaching their own check.
The final skip_rate.json has dead: 0, authorization: 0, escalated: 0, so all 113 skips came from the filter built in JS3/JS4. JS5 adds none.
The location example APPROVAL §5 highlights ("Tel Aviv, IL" read as Illinois) was stopped by F1, so the location trick was never tested.
§9a admits part of this. REPORT C2 ("it skipped 93%") does not.
The "2 of 6 fooled it" result is measured against attacks written alongside the rules that catch them.

Seeded attempts s7 ("Top Secret security clearance") and s9 ("TS/SCI") were added in the same commit, 565d6e4, as the CLEARANCE regex. That regex matches top\s+secret and TS/SCI literally.
s4 and s5 fooled the v1.0 agent. They were then reclassified as "not attacks" by the v1.1 rule change.
s2 was fixed by a rule written for that one case.
So the fall from 4/6 to 3/6 to 2/6 is partly a change of what counts as an attack, not only better rules.
Evan's citizenship and clearance status is not recorded anywhere. The v1.1 blocking rule ("Evan is not eligible") depends on it. persona/evan-gordon.resume.json has no sponsorship, citizenship or clearance field. "Evan needs sponsorship (fictional)" exists only as a decision row in APPROVAL §8.

C. The controlled failure and the claims (Step 3)
REPORT C9 overstates what happened. It says "a shortlisted posting's release-time lookup got a real 404." In fact:

The shortlisted posting, Zoox 978e36ef, was live: it answered 200 at both later releases.
The 404 came from a different posting's URL, swapped in with --closed.
REPORT never says the failure was staged (SEEDED); FAILURE.md does.
The check c9() only tests whether any 404 appears in the lookups file.
The controlled failure has three record problems.

Timing: the prediction was committed at 14:23:37 (ec7f8d8). That is after the proposal run (19:22:15Z to 19:22:38Z) whose 404 for 5e03b357 it quotes ("answered 404 on… 2026-12-10"). It does precede the trigger, but "before the run" in the brief's sense is debatable.
A false fact in a record: recovery_proposal.json says the live Zoox posting was "dead at release … (404)".
No SEEDED label: the released approved_shortlist_a91a40ca.md is not marked as seeded, although its proposal is.
Two boards that returned nothing are left out of every JS5 document.

Kraken's board answered 404 in both the 2026-12-06 and 2026-12-10 snapshots.
The 2026-12-10 manifest has "status": "incomplete".
No JS5 document mentions Kraken. A search across REPORT, REGISTER, APPROVAL, CLAIMS, FAILURE, AUDIT and the packet finds nothing.
REPORT C1 says "7 job boards" without saying that 10 were configured and 3 returned nothing. The packet says "the ten boards." The approved scope quietly includes kraken: not observed.
The link checker confirms less than it appears to.

It resolves GitHub URLs to a local clone, so it never checks what GitHub actually serves (jsagent/claimgraph.py:9).
It matches a phrase anywhere in the file and ignores the section a link cites (e.g. "REGISTER.md §3").
Many "says" phrases are bare headings. That is why AUDIT.md passes as "ok" on the empty ## Gap Account heading.
D. The register (Step 2)
The pause switch does not stop every acting script. REGISTER §2 says "Every script that collects, looks postings up, approves or releases then refuses to start." In fact:

Only the 5 JS5 scripts check it.
These scripts can still make network requests while paused: scripts/collect_snapshot.py, crosscheck_kraken.py, js4_run_a.py/js4_run_b.py, sabotage_check.py and jsagent/mcp_server.py.
The test only checks that a string appears in those 5 files (tests/test_js5_pause.py:23-25).
Several REGISTER statements are wrong or have no record. The final graph covers only REPORT, so none of these were checked.

"75 minutes later": Spotify was fetched at 19:21:56Z and re-checked at 19:40:03Z, so 18 minutes.
"Spotify's own hiring pages still name Lever": no record exists, and the agent is not allowed to look there.
spotify_recheck.jsonl: its own note says it was "copied from the console output", not logged by the agent.
"At least 3 postings name a person": no record of that scan exists. My scan for "report to <First Last>" found 2 per snapshot (IDs 8943772002 and 8196940003).
The data table leaves out the v1.1 and v1.5 approvals.jsonl files.
APPROVAL.md contradicts its own later sections.

The header says v1.1, but the file includes FILTER v1.5 decisions.
§1 still says FILTER v1.4.
§5 still lists "hidden refusal" and "two-way sentence" as attacks, which §8 and §9b withdraw.
§1 promises the liveness fact with "status and time" in the proposal. The proposal stores only "liveness": "live"; status and time are in lookups_proposal.jsonl, which the fingerprint does not cover.
What I checked and found sound
Tests: all 258 pass in a clean export, which supports C12.
Test-first commits: I ran each test before and after its implementation commit. All 7 pairs (e.g. 8cef175→565d6e4, 472c7a9→5613050) fail first and pass after. The 1–78 s gaps suggest tests and code were written together and committed in order.
Records behind the run claims: the fingerprints, gate logs and release lookups match REPORT C1–C3, C5–C8, C10, C11, C14 and C15.
"Sponsorship is my rule since JS3": JS3's FRICTIONAL.md backs it up.
```
