# FRICTIONAL — honest log

Ethan Gomes · INFO 7375 · 2026-12-12

With JS5, I stuck to the same approach I'd used from JS2 through JS4 and set the rules before writing anything else. I committed APPROVAL.md before any of the gate code existed, although Claude drafted it based on my answers, just like it had drafted PLAN.md for JS4. Building the gate turned out to be the easy part. What really took effort was keeping the record accurate while the rules kept shifting underneath it, and then being upfront about whose work that record actually reflects.

A few moments stand out. The first version of the gate broke my own sponsorship rule, and I caught it. When I tried to trick my own agent, 4 out of 6 attempts got past it on the first try. A fresh reviewer flagged 20 issues, two of which were genuine bugs. Then my JS4 grade pointed out that I had let Claude verify the reviewer's findings and draft my prediction, and I realized I'd been doing the same thing in JS5. So I went through all 20 findings myself and wrote a second prediction completely in my own words. That prediction ended up uncovering a bug that had been sitting in the code since JS2. In this log, I walk through each of these moments along with the decisions, commits and tests behind them.

## 1. Starting point and the gate before the code (Dec 10)

I began by setting up a new repo from the JS4 agent I had submitted (`9c680b2`), which brought along its 216 tests, both of the earlier snapshots and my JS1 persona. Before writing any code, Claude asked me what APPROVAL.md should include, and I laid it out: a fresh snapshot for the proposal, FILTER v1.4 to address the three filter findings from JS4, a fresh Claude Code session acting as the reviewer, no Madison, approvals that expire after 48 hours, a limit of 10 postings per review, a requirement that Evan needs sponsorship, and a stale approval as my controlled-failure prediction. I also asked whether I'd still be able to make small changes to APPROVAL.md down the line.

I committed APPROVAL.md v0.1 (`38650e3`) before any of the gate code went in, with its tests following in `5902044` and the gate itself in `a58b1ac`. While building, Claude noticed that it had listed a security clearance under both "escalate" and "skip." I recorded the fix as a dated clarification (`55a5763`).

## 2. FILTER v1.4 and the first real run

I added the three FILTER v1.4 fixes test-first (`6543768`, followed by `35d6588`). Now Lever's country field determines the location, Lever's remote field is what earns the remote bonus, and when a description is empty the filter falls back to the full text. Each fix changed only what it was meant to change.

The 2026-12-10 snapshot pulled in 2,480 postings from 7 out of the 10 boards (`abeaf5d`). I asked how many boards were actually being used and whether they were the same ones as before, and then why only 6 postings made it to review even though every board was in use. Claude took me through the funnel one rule at a time: 121 postings had data titles, 6 went to review, and 2 Samsara postings were escalated because of a line about "legal right to work."

Spotify's board came back as an empty list, even though it had shown 110 postings in the earlier snapshot. I asked Claude to look into it. When it checked again, the board was still empty and two of its earlier postings returned 404 (`4309a57`). Claude ran a web search that suggested Spotify still uses Lever, possibly at an address the agent doesn't have permission to reach. I asked whether this needed to be resolved and decided it didn't, since it falls under the register's "stop and ask a person" case.

## 3. My first approvals and the first controlled failure

The prediction for the first controlled failure was drafted with Claude, based on my choice of a stale approval. It was committed right after the proposal run whose 404 it quotes, and before the trigger (`ec7f8d8`).

When I ran the approval command, I asked what "type the first 8 characters of the fingerprint" meant. I approved the proposal in my own terminal shortly after it was built, since the command won't run anywhere that isn't interactive. The gate then looked up every posting again and released 6 of them (`10e6098`).

After that came the demonstrations. When I changed a shortlist by one point, the gate refused it under my old approval (`cb17b80`). For the stale approval, I had one shortlisted posting looked up at the URL of a posting that had actually closed. That produced a real 404, so the gate refused and released nothing (`40bbf0b`). I approved the recovery proposal soon after it was built, and 5 postings were released (`45f1ede`). Along the way, the gate script crashed twice because of relative paths, and I got both crashes fixed.

## 4. The register

The register made me make decisions about data and people. I kept the saved postings byte-for-byte so their integrity checks would still work, even though a few of them name an employee. To handle that, the register only refers to those postings by their ID. Job data gets deleted after grading, and dropping a `PAUSED` file in place stops the agent (`b9a347d` for its test, `d8d298f` for the change, and `3c3f125` for the register itself). None of my personal information appears in any document, and that includes the process for contesting a result, which goes through the course repository or its instructor instead. Evan is synthetic, and the register states clearly that simulated people can't give consent.

## 5. Catching the gate breaking my own rule

After the first release, I asked whether jobs with no sponsorship, or no information about it, were still allowed, as I had decided in JS3. They weren't. v1.0 would have skipped "unable to sponsor," and it held back the two Samsara postings. The way my earlier answer "Evan needs sponsorship" had been turned into rules let this slip through, and I hadn't spotted the conflict when I accepted it.

Before deciding, I asked whether blocking a required security clearance would mean major changes, asked for an example, and checked whether the assignment requires a never-block rule (it doesn't, but it expects an authorization mismatch to be skipped). My decision was that sponsorship never blocks and is shown as offered, not offered, unclear or not stated. A required security clearance or US citizenship blocks the posting since Evan isn't eligible, while a preferred one escalates (`8cef175` for the tests, then `565d6e4`).

Since the gate rules' version became part of the proposal's scope, my old approval no longer counted. I approved the v1.1 proposal shortly after it was built, and it released 8 postings with the Samsara ones back at the top (`eb9ad97`). I asked for the release to show each posting's sponsorship status, so the gate re-released the same approval with that column added (`bdee54b`), which the reviewer later flagged.

## 6. Trying to fool my own agent

Under v1.0, 4 of my 6 attempts fooled the agent: keyword stuffing, "Boston, Lincolnshire, UK," a refusal that never used the word "sponsor," and a sentence that could be read two ways. I asked which four had gotten through and why they wouldn't be fixed, and I chose to report them as known limits (`6864081`). Under v1.1, the two sponsorship attempts no longer counted as attacks, and I added three eligibility attempts in the same commit as the rule that catches two of them.

Next, I asked whether the remaining ones should be resolved and whether they even could be. I fixed only s2, since it was the one with a clean fix, and released it as FILTER v1.5 (`472c7a9`, then `5613050`). It didn't change anything on the real snapshots. I approved the v1.5 proposal shortly after it was built (`45b75b4`), and 2 of the 6 attempts still get through (s1 and s8). While checking the release, Claude noticed that two Samsara postings had swapped titles between the two snapshots.

## 7. Claims, links and the packet

Claude's first report read the way a summary naturally does, and the claim graph flagged two claims that had no record backing them: "the shortlist covers every relevant data job" and "every shortlisted job is live." Both were removed (`d3551ac` for the draft graph, `ebd8a4d` for the fix). The ten-document packet (`bb1a42b`) links back to JS1 through JS4, and the link checker opens every one of those links. It caught a leftover "FILTER v1.4" after the filter had changed. A loophole in the checker itself was also closed, test-first, because it had been counting phrases inside the target's hidden comments (`4173e90`).

## 8. The review

I made my predictions of the review's findings by picking from options Claude wrote, and committed them before the review happened (`aa7890c`): incomplete coverage, an approval that could be faked, and seeded tests that aren't real. A fresh Claude Code session raised all three, along with one I hadn't predicted (the evaluation set never actually exercises the gate), for 20 findings in total. I asked Claude what the best course of action was and checked four of the findings myself in my terminal (B2, D1, D2a, C3). All four were real. The two bugs, escalation answers that the gate never read and a pause switch that didn't stop every script, were fixed test-first (`cac21ef`, then `8dcc3ce`), and the overstated claims were reworded.

When I asked whether everything from the review had been addressed, Claude found one fix it had marked as done that actually wasn't (the qualification of "2 of 6") and completed it (`c74309b`). I also asked how to make sure the speed of my approvals wasn't only mentioned in the audit, so all four approvals became a claim in the report (`d7cf5e8`). After that, I asked for drafts of the README, SOURCES, the sign-off, the decision and this log.

## 9. My JS4 feedback, and checking all 20 findings myself (Dec 11)

My JS4 grade came back in the top quartile at 27 out of 30. Based on the feedback, I asked what needed to change, and I recognized the pattern in JS5: I had checked only 4 of the 20 findings and accepted the rest on Claude's recommendation.

So I went back and checked the other 16 myself. Claude gave me one command per finding, run against the version the reviewer had seen, and I ran each one in my own terminal (two had a typo and had to be run again). Claude then checked my verdicts against the records and found four sentences that claimed more than the records supported, and I accepted those corrections. I judged D2c to be only partly genuine, since it was right about the missing record but wrong about the count. While preparing the checks, Claude noticed that one finding, D2e (the Spotify re-check copied from the console), had never received a verdict. I judged it genuine, decided to disclose it instead of re-running it, and had my terminal output saved as a record (`f456706`).

## 10. A second controlled failure, in my own words (Dec 12)

My JS4 feedback told me to write my own premortem prediction, so I asked to see the first one again and then asked what a prediction needs to contain, and I was given only the headings. I wrote the prediction myself: a release-time lookup that times out, with the gate deferring instead of releasing or refusing, and the same approval still counting afterwards. It was committed exactly as I wrote it, with no Claude co-author, before the trigger even existed (`edff943`). Claude then built the SEEDED timeout option test-first (`1a44d93` for the test, `97b0807` for the test-data fix, `01ebce4` for the option) and collected a fresh snapshot (`8625988`) of 2,482 postings, which produced a proposal with the same 8 postings. I approved it shortly after it was built, with an empty note (`b12a728`), and asked Claude to choose which posting would time out. The gate deferred and released nothing (`fa79494`).

I compared the records against my prediction line by line, and every point held except one: the three attempts were labeled "connection" instead of "timeout." I traced this myself to the fetcher, which only treats a `TimeoutError` as a timeout, while on Python 3.9 a socket timeout belongs to a different class, and Claude confirmed it with a local reproduction. I ran the recovery in my own terminal afterwards, and the gate released all 8 postings on the same approval (`7b2abb7`, with my comparison in `9124959`). I decided to fix the label test-first (`e8d739b`, then `9d1ecdb`), and when the same trigger was run again, all three attempts were recorded as "timeout."

## 11. Writing my own documents

At my request, Claude's drafts of the decision, this log, the Gap Account and the "By hand" part of the sign-off were removed, and I got a fact sheet instead (`d424fff`), though I asked to hold on to the decision draft for the time being. My first Gap Account ended up with the same six points in the same order as Claude's draft, and Claude pointed that out. So I rewrote it (`95c8302`, then `fcdf6a4`) around points only I could make: why my approval notes are always empty, that neither of my predictions was made blind, and that a written reason can't show whose judgment it actually was. I accepted two corrections where a sentence claimed more than the record supported. Claude also found two outdated lines in its own sections of FAILURE.md and fixed them.

After that, I wrote DECISION.md myself (`2dc1b78`). I kept it narrow, laying out what I would and wouldn't use the agent for, the evidence behind each point, and four conditions that would move me to "ship." Claude checked it against the records, and I accepted three corrections where a sentence went further than the records showed. I also wrote the "By hand" part of the sign-off myself (`198c853`) and changed one of its sentences (`8e63b57`) once I realized I had compared my prediction against records Claude pasted into the chat rather than files I opened myself. I read through the rest of the sign-off and agreed with it.

## 12. Checking my work against the brief

I worked through the brief step by step with Claude. Step 1 was met, but APPROVAL.md said the gate's answers were logged in `approvals.jsonl` when they're actually in `gate_log.jsonl`, so that was corrected and noted in its decisions table (`61f29c6`). I also had the one-posting fingerprint change and the latest deferral added to its results (§9, §9d), and left the unsaved seeded result from that same round uncounted. For Step 2, my saved terminal output still showed my laptop's name and my username, so I had them removed instead of listed. The pause description was updated to match the fixed version, and the latest state of Spotify and Kraken was added (`fb69cce`).

The brief asks for data "labeled … by the real policy," and I decided that refers to the course's own rules rather than a university policy, so I had the line saying no institutional policy was checked removed (`807a3f3`). For Step 3, I chose to disclose in this log, instead of in AUDIT.md, that my audit predictions were picked from Claude's options, and I had the packet's artifact and transfer-reflection pages brought up to date (`77d6da5`).

## 13. What I accepted, modified and rejected from Claude

Accepted: mostly after asking why: the approval expiry and the 10-posting attention budget, stale approval as the first failure, the escalate-or-skip clarification, the review's other verdicts until I checked them myself, the order of the fixes, disclosing D2e instead of re-running it, fixing the timeout label, Claude's commit message for my prediction, the corrections wherever my writing claimed more than the records showed, and the fixes found when checking against the brief. My three predictions of the review's findings were my choices, but Claude wrote the options.

Modified: the authorization rules, which went against my own JS3 rule until I caught it; the contest route, which I kept free of personal information; the Gap Account, which I rewrote twice; the decision, which I rewrote myself; and my saved terminal output, where I had my machine's name removed.

Rejected: the first gate's sponsorship rules, Claude's suggestion to escalate a required clearance (I chose to block it), both fixing every successful attack and leaving them all alone (I fixed only s2), deleting the decision draft before I was ready, and looking up Northeastern's data-classification policy, since "real policy" means the course's rules.

Claude's mistakes that were caught: a gate holding back jobs my rule allowed (by me), two gate-script crashes (by the first controlled failure), two orphan claims (by the claim graph), a stale filter version (by the link checker), a wrong re-check interval, a weak name scan and an overstated C9 (by the reviewer), a fix wrongly marked done (by my question), a missing verdict, an invalid test ID, a miscounted approval total, inaccurate draft lines and the wrong log file named in APPROVAL.md (by Claude on re-reading), and a timeout label that had been wrong since JS2 (by my second controlled failure).

## 14. What I learned

A yes is only as good as what it's bound to and the attention behind it. The fingerprint and scope made sure my approval couldn't carry over to a changed shortlist, rules or filter, and that held every time. But most of my approvals were given quickly with empty notes, so nothing in the record shows what my yes was based on. My own rules can also be broken by how my answers get turned into code, which is how "Evan needs sponsorship" became a gate blocking jobs my JS3 rule allowed. The timeout showed that "can't tell" has to stay separate from both yes and no, and that the record has to say what actually happened.

Checking the reviewer myself turned up a finding nobody had judged, a count I disagreed with and four of my own sentences that overclaimed. A prediction is only worth what I didn't already know when I wrote it, and even the one I wrote entirely myself missed something. The records show the order of events but not whose judgment was behind them, so saying what was mine and what was Claude's has to be done on purpose. `git log --oneline` shows each step in order, with every "Test first" commit before its code, each prediction before its trigger and my own edits as the commits without a Claude co-author. There are 270 tests, all 42 packet links check out, and the evidence is in `out/`, `snapshot/2026-12-10/`, `snapshot/2026-12-12/` and `eval/`.

## 15. Known limits (found during JS5, deliberately not fixed)

An approval record only proves that a name was typed, not who typed it or how carefully they did. Keyword stuffing and citizenship requirements phrased in unusual ways still fool the agent, and the part-time student role still gets past the filter. Three of the ten boards returned nothing on both runs. The scope refers to the rules and the filter by their version strings rather than their actual code, and the "no newer approval" check only reads a single file. Escalation, the attention budget, an authorization skip and an approval expiring after a deferral have never come up in a real run. The escalation, pause and timeout-label fixes were all made after the final release of 2026-12-10, and the timeout-label fix after the 2026-12-12 release too, so the timeout records written before the fix still say "connection."
