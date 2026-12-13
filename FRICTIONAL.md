# FRICTIONAL — honest log

> **DRAFT for Ethan to replace with his own.** Claude wrote this on 2026-12-12 from the session record, in the order things happened,
> including §14. Ethan's requests are paraphrased; the facts, numbers and commits are real. It was not written as things happened.

For JS5 I kept the habit from JS2–JS4: the rules came first. APPROVAL.md was committed before any gate code, though Claude wrote it
from my answers, the same way it wrote JS4's PLAN.md. The hard part wasn't the gate. It was keeping the record honest while the rules
changed under it, and then being honest about whose work the record shows. I caught the first gate breaking my own sponsorship rule.
I tried to fool my own agent, and 4 of 6 attempts got through at first. A fresh reviewer found 20 things, including two real bugs. Then
my JS4 grade pointed out that I had let Claude check the reviewer and draft my prediction, and I saw the same pattern in JS5. So I
checked all 20 findings myself, wrote a second prediction entirely in my own words, and that prediction found a bug that had been in
the code since JS2. This log goes through those moments, with the decisions, commits and tests behind them.

## 1. Starting point and the gate before the code (Dec 10)

I started a new repo from my submitted JS4 agent (`9c680b2`): its 216 tests, both earlier snapshots and my JS1 persona. Before any code, Claude
asked me what APPROVAL.md needed, and I answered: a fresh snapshot for the proposal; FILTER v1.4 to fix JS4's three filter findings;
a fresh Claude Code session as the reviewer; no Madison; an approval lasts 48 hours; one review covers at most 10 postings; Evan needs
sponsorship; and my controlled-failure prediction would be a stale approval. I asked whether I could still make small changes to
APPROVAL.md later.

APPROVAL.md v0.1 was committed at 13:48 (`38650e3`), before any gate code (`5902044` its tests, `a58b1ac` the gate). While building, Claude found that it put a security clearance under
both "escalate" and "skip"; the fix was logged as a dated clarification (`55a5763`).

## 2. FILTER v1.4 and the first real run

The three FILTER v1.4 fixes went in test-first (`6543768`, then `35d6588`): Lever's country field decides the location, Lever's remote field earns the remote
bonus, and an empty description falls back to the full text. They changed only what they should.

The 2026-12-10 snapshot had 2,480 postings from 7 of the 10 boards (`abeaf5d`). I asked how many boards were being used and whether it was the
same set as before, and then why only 6 postings reached review when every board was used. Claude walked me through the funnel, rule by
rule: 121 data titles, 6 for review, and 2 Samsara postings escalated over a "legal right to work" line.

Spotify's board answered with an empty list; it had 110 postings on Dec 6. I asked Claude to check it. Re-checked 18 minutes later, the
board was still empty and two of its earlier postings answered 404 (`4309a57`). A web search by Claude suggested Spotify still uses Lever, possibly
at an address the agent isn't allowed to reach. I asked whether it needed resolving and decided it didn't: it is the register's "stop
and ask a person" case.

## 3. My first approvals and the first controlled failure

The prediction for the first controlled failure was drafted with Claude from my choice of a stale approval, and committed at 14:23:37,
82 seconds after the proposal run whose 404 it quotes, and before the trigger (`ec7f8d8`).

When I ran the approval command, I asked what "type the first 8 characters of the fingerprint" meant. I approved the proposal in my own
terminal, about 6 minutes after it was built; the command refuses to run anywhere that isn't interactive. The gate looked every posting
up again and released 6 (`10e6098`).

Then came the demonstrations. A shortlist changed by one point was refused on my old approval (`cb17b80`). For the stale approval, one shortlisted
posting was looked up at the URL of a posting that had really closed: a real 404, so the gate refused and released nothing (`40bbf0b`). I approved
the recovery proposal 86 seconds after it was built, and 5 were released (`45f1ede`). The gate script crashed twice along the way, on relative
paths, and both crashes were fixed.

## 4. The register

The register asked me to decide about data and people. The saved postings stay byte-for-byte, so their integrity checks still work,
even though a few name an employee; the register refers to those postings by ID only. Job data is deleted after grading. A `PAUSED`
file stops the agent (`b9a347d` its test, `d8d298f`; the register itself is `3c3f125`). No personal information of mine goes in any document, including the route for contesting a result, which goes
through the course repository or its instructor. Evan is synthetic, and the register says plainly that simulated people are not consent.

## 5. Catching the gate breaking my own rule

After the first release I asked whether jobs with no sponsorship, or no information about it, were still allowed, as I had decided in
JS3. They weren't: v1.0 would have skipped "unable to sponsor", and it held back the two Samsara postings. The way my earlier answer
"Evan needs sponsorship" had been turned into rules let this through, and I hadn't noticed the conflict when I accepted it.

Before deciding, I asked whether blocking a required security clearance would cause major changes, asked for an example of one, and
asked whether the assignment requires a never-block rule (it doesn't, but it expects an authorization mismatch to be skipped). I decided:
sponsorship never blocks and is shown as offered, not offered, unclear or not stated; a required security clearance or US citizenship
blocks the posting, because Evan isn't eligible; a preferred one escalates (`8cef175` the tests, then `565d6e4`).

The gate rules' version went into the proposal's scope, so my old approval stopped counting. I approved the v1.1 proposal 88 seconds
after it was built: 8 postings, with the Samsara ones back at the top (`eb9ad97`). I asked for the release to show each posting's sponsorship
status, and the gate released the same approval again with that column (`bdee54b`), a re-release the reviewer later flagged.

## 6. Trying to fool my own agent

Under v1.0, 4 of 6 attempts fooled the agent: keyword stuffing, "Boston, Lincolnshire, UK", a refusal without the word "sponsor", and a
sentence that reads two ways. I asked which four they were, and why they wouldn't be fixed, and chose to report them as known limits (`6864081`).
Under v1.1 the two sponsorship attempts were no longer attacks, and three eligibility attempts were added, in the same commit as the
rule that catches two of them.

I then asked whether the remaining ones should and could be resolved, and fixed only the one with a clean fix, s2, as FILTER v1.5 (`472c7a9`, then `5613050`). It
changed nothing on the real snapshots. I approved the v1.5 proposal 89 seconds after it was built (`45b75b4`), and 2 of 6 attempts still get
through (s1 and s8). Checking the release, Claude noticed that two Samsara postings had swapped titles between Dec 6 and Dec 10.

## 7. Claims, links and the packet

Claude's first report was written the way a summary naturally reads, and the claim graph flagged two claims with no record behind them
("the shortlist covers every relevant data job" and "every shortlisted job is live"). Both were removed (`d3551ac` the draft graph, `ebd8a4d` the fix). The ten-document packet (`bb1a42b`) links
back to JS1–JS4, and the link checker opens every link. It caught a stale "FILTER v1.4" after the filter changed. A loophole in the
checker itself was also closed, test-first: it had been counting phrases inside the target's hidden comments (`4173e90`).

## 8. The review

My predictions of the review's findings were picked from options Claude wrote, and committed before the review (`aa7890c`): incomplete coverage, a
fakeable approval, and seeded tests that aren't real. A fresh Claude Code session raised all three, plus one I hadn't predicted (the
evaluation set never exercises the gate), and 20 findings in all. I asked Claude for the best course of action, and checked four
findings myself in my terminal (B2, D1, D2a, C3). All four were real. The two bugs, escalation answers the gate never read and a pause
switch that didn't stop every script, were fixed test-first (`cac21ef`, then `8dcc3ce`), and the overstated claims were reworded.

When I asked whether everything from the review was done, Claude found one fix it had marked done that wasn't (the qualification of
"2 of 6") and made it (`c74309b`). I asked how to make sure my 88- and 89-second approvals weren't only mentioned in the audit, and all four
approval times became a claim in the report (`d7cf5e8`). I then asked for drafts of README, SOURCES, the sign-off, the decision and this log.

## 9. My JS4 feedback, and checking all 20 findings myself (Dec 11)

My JS4 grade came back: top quartile, 27 of 30, with points lost because Claude built my plan, Claude checked the reviewer's claims,
Claude drafted my premortem prediction, and my frictional log was written after the work. I asked what needed to change, and saw the
same pattern in JS5: I had checked 4 of the 20 findings, and accepted the rest as Claude recommended.

So I checked the other 16 myself. Claude gave me one command per finding, against the version the reviewer saw, and I ran each in my own
terminal (two had a typo and were run again). I asked Claude for the answers for reference; it explained what each output showed, and I
wrote my own verdict for each. Claude checked my verdicts against the records, and four sentences said more than the records showed;
I accepted the corrections. I judged D2c only partly genuine: right about the missing record, wrong about the count. Preparing the
checks, Claude found that one finding, D2e (the Spotify re-check copied from the console), had never been given a verdict. I judged it
genuine, decided to disclose it rather than re-run it, and had my terminal output saved as a record (`f456706`).

## 10. A second controlled failure, in my own words (Dec 12)

My JS4 feedback said to write my own premortem prediction. I asked to see the first one again, then asked what a prediction needs to
contain, and was given the headings only. I wrote my prediction myself: a release-time lookup that times out, with the gate deferring
instead of releasing or refusing, and the same approval still counting afterwards. It was committed at 17:26:58, exactly as I wrote it,
with no Claude co-author, before the trigger existed (`edff943`).

Claude built the SEEDED timeout option test-first (`1a44d93` the test, `97b0807` the test-data fix, `01ebce4` the option), and collected a
fresh snapshot (`8625988`): 2,482 postings, and a proposal with the same 8 postings. I approved it 95 seconds after it was built, with an empty
note (`b12a728`), and asked Claude to pick which posting would time out. The gate deferred and released nothing (`fa79494`).

I compared the records with my prediction line by line. Every point held except one: the three attempts were labeled "connection",
not "timeout". I traced it myself to the fetcher, which only counts a `TimeoutError` as a timeout, while on Python 3.9 a socket timeout
is a different class; Claude confirmed it with a local reproduction. I ran the recovery in my own terminal 8 minutes 41 seconds later,
and the gate released all 8 on the same approval (`7b2abb7`; my comparison is `9124959`). I decided to fix the label test-first (`e8d739b`, then `9d1ecdb`), and the same trigger run again recorded all
three as "timeout".

## 11. Writing my own documents

At my request, Claude's drafts of the decision, this log, the Gap Account and the sign-off's "By hand" part were removed, and I got a
fact sheet instead (`d424fff`); I asked to keep the decision draft for now. My first Gap Account kept the same six points, in the same order, as
Claude's draft, and Claude pointed that out. I rewrote it (`95c8302`, then `fcdf6a4`) with points only I could make: why my approval notes are always empty, that
neither of my predictions was made blind, and that a written reason can't show whose judgment it was. I accepted two corrections where
a sentence said more than the record. Claude also found two outdated lines in FAILURE.md, in its own parts, and fixed them.

Before writing my decision, I asked whether this is a good agent for its job. Claude's answer was that it is a good supervised
pipeline and a weak job finder, and I asked whether "narrow" would cost marks and what it would take to ship. I then wrote DECISION.md
myself (`2dc1b78`): narrow, with what I would and wouldn't use it for, the evidence for each point, and four conditions that would move me to
"ship". Claude checked it against the records, and I accepted three corrections where a sentence said more than they showed. I wrote
the sign-off's "By hand" part myself (`198c853`), and changed one of its sentences (`8e63b57`) when I realized I had compared my prediction against records
Claude pasted into the chat, not files I opened. I read the rest of the sign-off and agreed with it.

## 12. Checking my work against the brief

I went through the brief step by step with Claude. Step 1 was met, but APPROVAL.md said the gate's answers were logged in
`approvals.jsonl`, when they are in `gate_log.jsonl`; that was corrected and logged in its decisions table (`61f29c6`). I also had the one-posting
fingerprint change and the Dec 12 deferral added to its results (§9, §9d), and the unsaved seeded result from Dec 12 left uncounted.
For Step 2, my saved terminal output still showed my laptop's name and username; I had them removed rather than listed. The pause
description was updated to the fixed version, and the Dec 12 state of Spotify and Kraken was added (`fb69cce`). The brief asks for data
"labeled … by the real policy"; I decided that means the course's own rules, not a university policy, and had the line saying no
institutional policy was checked removed (`807a3f3`). For Step 3, I chose to disclose in this log, rather than in AUDIT.md, that my audit
predictions were picked from Claude's options, and had the packet's artifact and transfer-reflection pages brought up to date (`77d6da5`).

## 13. What I accepted, modified and rejected from Claude

**Accepted**, mostly after asking why: the 48-hour expiry and the attention budget of 10; stale approval as the first failure; the
escalate-or-skip clarification; the review's verdicts beyond the four I checked on Dec 10, until I checked them myself on Dec 11; the
order of the fixes; disclosing D2e rather than re-running it; fixing the timeout label; Claude's commit message for my prediction; the
corrections to my verdicts, my Gap Account and my decision where a sentence said more than the records; and the fixes to APPROVAL.md
and the packet found when checking against the brief. My three predictions of the review's findings were picked from options Claude
wrote; the choice was mine, the wording was Claude's.

**Modified:** the authorization rules, which went against my own JS3 rule until I caught it; the contest route, which I made free of
any personal information; the Gap Account, which I rewrote twice; the decision, which I rewrote myself from Claude's draft; and my
saved terminal output, where I had my machine's name removed instead of only listing the file as personal.

**Rejected:** the first gate's sponsorship rules; Claude's suggestion to escalate a required clearance (I chose to block it); fixing
every attack that fooled the agent (only s2 was fixed); Claude's recommendation to leave all of them alone (I fixed s2); deleting
the decision draft before I was ready; and looking up Northeastern's data-classification policy for the register, since the brief's
"real policy" means the course's rules.

**Claude's mistakes that were caught:** a gate that held back jobs my rule allowed (by me); two crashes in its gate script (by the first
controlled failure); two orphan claims in the first report (by the claim graph); a stale filter version in the packet (by the link
checker); "75 minutes" instead of 18, a name scan that missed "report into", and an overstated C9 (by the reviewer); a fix marked done
that wasn't (by my question); a finding never given a verdict, and an invalid ID in its own test data (by Claude); a fact sheet that
counted 6 approvals instead of 5 (by Claude, while updating the decision draft); inaccurate lines in its own decision and sign-off
drafts, and APPROVAL.md naming the wrong log file (by Claude, re-reading them against the records and the brief); and a timeout label
wrong since JS2 (by my second controlled failure).

## 14. What I learned

A yes is only as good as what it is bound to and the attention behind it. The fingerprint and the scope made sure my approval couldn't
carry over to a changed shortlist, changed rules or a changed filter, and that worked every time. But four of my five approvals took
between 86 and 95 seconds, and every note was empty, so nothing in the record shows what my yes was based on. A rule I set myself can
still be broken by how my answer gets turned into code: "Evan needs sponsorship" became a gate that held back jobs my own JS3 rule
allowed, and I only caught it because I asked. "No answer" is an answer of its own: the timeout showed the gate has to keep "can't tell"
apart from both yes and no, and that the record has to say what actually happened, which it didn't until the label was fixed.

Checking the reviewer myself was not a formality. Doing it turned up a finding nobody had judged, a count I disagreed with, and four of
my own sentences that said more than the records did. A prediction is only worth as much as what I didn't already know when I wrote
it; neither of mine was blind, and the one I wrote entirely myself still missed something. And the records can show the order things
happened in, but not whose judgment was behind them. Saying plainly what was mine and what was Claude's has to be done on purpose,
because the commits won't do it for me.

My requests above are from 2026-12-10 to 2026-12-12. `git log --oneline` shows each step in order: "Starting point", then "APPROVAL.md
v0.1" before any gate code; each "Test first" commit before the code it tests; the real run and each approval and release; each
prediction committed before its trigger; the v1.1 and v1.5 changes; the review fixes; and my own edits, the commits without a Claude
co-author. There are 269 tests, and the packet's 42 links all say what they claim. The evidence is in `out/`, `snapshot/2026-12-10/`, `snapshot/2026-12-12/` and `eval/`.

## 15. Known limits (found during JS5, deliberately not fixed)

An approval record proves a typed name, not who typed it or how carefully. Keyword stuffing and citizenship in unusual words still fool
the agent, and the part-time student role still passes the filter. 3 of 10 boards returned nothing on both run days. The scope names
the rules and the filter by version strings, not by their code, and the "no newer approval" check reads one file. Escalation, the
attention budget, an authorization skip and an approval expiring after a deferral have never happened on a real run. The escalation,
pause and timeout-label fixes came after the final release of 2026-12-10, and the timeout records written before the fix still say
"connection".
