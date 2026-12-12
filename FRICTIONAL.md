# FRICTIONAL — honest log

> **DRAFT for Ethan to rewrite in his own words.** Claude wrote this from the session record: my requests are paraphrased, and the
> facts, numbers and commit messages are real. Replace the wording, keep what's true, and remove anything you don't agree with.

For JS5 I kept the habit from the earlier assignments: I wrote the gate's rules in APPROVAL.md before any gate code existed. The
decisions were mine, usually after asking Claude why, and Claude wrote the code, the tests and the drafts from them. The hard part
wasn't the gate. It was keeping the record honest while the rules changed under it. I caught the first version of the gate breaking
my own sponsorship rule, and changed it. I tried to fool my own agent, and 4 of my 6 attempts got through at first. A fresh reviewer
then found 20 things, including two real bugs and a claim we had marked done that wasn't. This log walks through those moments, with
the decisions, commits and tests behind each one.

## 1. Starting point and the gate before the code

I started a new repo from my submitted JS4 agent, its 216 tests and both earlier snapshots. Before any code, I answered the questions
APPROVAL.md needed:
- an approval lasts 48 hours
- one review covers at most 10 postings
- Evan needs sponsorship
- my controlled-failure prediction was a stale approval: a posting closing after I approve it

I also chose a fresh snapshot, fixing JS4's three filter findings as FILTER v1.4, a fresh Claude Code session as the reviewer, and no
Madison. APPROVAL.md v0.1 was committed before any gate code.

While building, Claude found that v0.1 put a security clearance under both "escalate" and "skip". The fix was logged as a dated
clarification rather than edited in quietly.

## 2. FILTER v1.4 and the first real run

The three fixes, each test-first:
- Lever's country field decides the location
- Lever's remote field earns the remote bonus
- empty descriptions fall back to the full text

They changed only what they should. Three Stockholm postings went from "cannot tell" to rejected, and one Spotify role rose from 48 to
53.

The fresh snapshot of 2026-12-10 had 2,480 postings, and the filter kept 8. I asked why only 6 reached review when every board was
used, and Claude walked me through the funnel, rule by rule. **Spotify's board answered with an empty list.** I asked Claude to check
it: the board was still empty 18 minutes later, and two of its earlier postings answered 404. A web search suggested Spotify still
uses Lever, perhaps at another address the agent isn't allowed to reach. I decided that didn't need resolving for the assignment. It
is the register's "stop and ask a person" case.

## 3. My approvals and the controlled failure

I approved the first proposal myself, in my own terminal. The gate's approval command refuses to run in Claude's terminal, which
isn't interactive. The gate then re-checked every posting and released 6.

Next, two demonstrations:
- **The fingerprint demo.** Changing one score by a point made the gate refuse the old approval.
- **My predicted stale approval.** It was committed before the trigger. One shortlisted posting was looked up at the URL of a posting
  that had really closed. The gate got a real 404, refused, and released nothing.

I approved the recovery proposal, and 5 were released. All my predictions held. One thing I didn't expect: my approval of the
recovery took 86 seconds. FAILURE.md records that a quick yes is still a yes.

## 4. Catching the gate breaking my own rule

After the first release, I asked whether jobs that don't offer sponsorship were still being allowed. In JS3 I had decided that
sponsorship only adds points and never blocks a job. They weren't being allowed:
- the gate would have skipped "unable to sponsor"
- it had held back the two Samsara postings, because of a "legal right to work" line

The way Claude had described the option I picked earlier ("Evan needs sponsorship") had let this through, and I had accepted it without noticing the conflict. I asked whether the assignment requires a
never-block rule. It doesn't, but it does expect an authorization mismatch to be skipped.

I decided:
- **sponsorship never blocks;** it is shown as offered, not offered, unclear or not stated
- **a required security clearance or US citizenship blocks the posting,** because Evan isn't eligible
- a preferred one escalates

The gate rules' version went into the proposal's scope, so my old approval stopped counting automatically. I approved the new
proposal: 8 postings, the Samsara ones back at the top. I also asked for the release to show each posting's sponsorship status,
because that was the thing I actually wanted to know.

## 5. Trying to fool my own agent

Of 6 attempts, 4 fooled the first agent:
- keyword stuffing
- "Boston, Lincolnshire, UK"
- a refusal without the word "sponsor"
- a sentence that reads two ways

I asked what each one was, and whether they should and could be fixed. My decisions:
- **I chose to report them as known limits** rather than chase them. Rules can be patched phrase by phrase, but not taught meaning.
- **Then I fixed only the one with a clean fix,** the Boston-in-England case, as FILTER v1.5. It changed nothing on the real
  snapshots. I approved the resulting proposal once more.

Under the final rules, 2 of 6 attempts still get through. The review later pointed out that this number is weak, because some
attempts were written alongside the rules that catch them.

Checking the final release, Claude noticed that two Samsara postings had swapped titles between Dec 6 and Dec 10. The agent was
right; the jobs had changed underneath their IDs.

## 6. The register

The register asked me to decide about data and people:
- the saved postings stay byte-for-byte, so their integrity checks still work, even though a few name an employee; the register
  refers to those postings by ID and never repeats the names
- job data is deleted after grading
- a `PAUSED` file stops the agent
- **no personal information of mine goes in the documents**, including the route for contesting a result, which goes through the
  course repository or its instructor

Evan is synthetic, and the register says plainly that simulated people are not consent.

## 7. Claims, links and the packet

Claude wrote a first report the way a summary would naturally read. The claim graph then flagged two claims with no record:
- "the shortlist covers every relevant data job"
- "every shortlisted job is live", which was only true at release time

Both were removed. The ten-document packet links back to JS1–JS4, and the link checker opens every link. It caught a stale "FILTER
v1.4" on its own after the filter changed.

## 8. The review

Before the review I predicted three findings:
- the coverage was incomplete
- the approval could be faked
- the seeded tests weren't real

The reviewer raised all three, plus the one I hadn't predicted: that the evaluation set never really exercises the gate. It found 20
things in all. Two were real bugs:
- the gate never read my answers to escalations, although the documents promised it did
- the pause switch didn't stop the older scripts

Its other findings were overstatements and errors in the records:
- "75 minutes" that was 18
- a "7 boards" that hid the 3 that returned nothing
- a staged 404 the report didn't call SEEDED

I checked four of the findings myself against the files (B2, D1, D2a, C3) that day, and the other 16 the next day, after reading
my JS4 feedback: Claude gave me one check per finding, I ran each in my own terminal, and the verdicts are mine (AUDIT.md §3).
Doing that turned up a 20th finding that had never been given a verdict. Both bugs were
fixed test-first, and the claims were reworded to what their records prove. When I asked whether everything from the review was
done, Claude found one fix it had marked done that wasn't (the qualification for "2 of 6"), and did it. I also asked how to make
sure my 88- and 89-second approvals weren't only mentioned in the audit, and all four approval times became a claim in the report.

## 9. What I accepted, modified and rejected from Claude

**Accepted:** most of Claude's recommendations, after asking why:
- the expiry and attention budget
- stale approval as the failure to trigger
- the escalate-or-skip clarification
- the order of the fixes

**Modified:**
- the gate's authorization rules, which went against my own JS3 rule until I caught it
- the contest route, which I made free of any personal information

**Rejected:**
- the first gate's sponsorship rules, which Claude built from how it had framed my choice
- Claude's suggestion to escalate a required clearance: I chose to block it
- fixing every attack that fooled the agent: only the clean one, s2, was fixed
- Claude's recommendation to leave all three remaining attacks alone: I fixed s2

**Claude's mistakes that were caught:**
- a gate that held back jobs my rule allowed
- "75 minutes" instead of 18
- a name scan that missed "report into"
- a stale filter version in the packet
- a claimed fix that hadn't been made
- two crashes in its own gate script during the controlled failure

## 10. What I learned

⟨ETHAN: your own words. Some starting points: a yes is only as good as what it's bound to and the attention behind it; rules I wrote
myself can still be broken by how a question was framed; a reviewer with every file can still not reach whether a job is right for
me; checks are mechanical, but deciding what counts is not.⟩

## 11. Known limits and traceability

**Known limits (found during JS5, deliberately not fixed):**
- an approval record proves a typed name, not who typed it, or how carefully
- keyword stuffing and citizenship in unusual words still fool the agent
- the student role still passes the filter
- 3 of 10 boards returned nothing on 2026-12-10
- the scope names the rules and filter by version strings, not by code
- the "no newer approval" check reads one file
- the escalation and pause fixes came after the final release

**Traceability:** my requests above are from 2026-12-10. `git log --oneline` shows each step in order:
- "Starting point", then "APPROVAL.md v0.1" before any gate code
- each "Test first" commit before the code it tests
- the real run and each approval and release
- the controlled failure, with its prediction committed before the trigger
- the v1.1 and v1.5 changes
- the review fixes

There are 269 tests. The evidence is in `out/`, `snapshot/2026-12-10/` and `eval/`.
