# FRICTIONAL.md: JS5, where the work pushed back

**Author:** Prasad Shinde
**Drafted by Claude (Claude.ai) in my main chat at my request, from the record; the judgments in each entry — what it cost, what I do differently — are mine, and entry 1's facts are from my own account.**

## 1. The first push did not land

APPROVAL.md v1 was committed on 2026-12-03 (JS5-CP1, 2694bf72), and the push to GitHub was refused: origin/main had moved since my last pull, with other students' commits on it. By 2026-12-04 origin/main was at 40924ee6 and CP1 was not on GitHub. The folder's work continued on top of a commit the repository did not have.

How it was caught: by a check, not by the push — as my F13 ruling in the audit note puts it, "CP1's push failed once already and was caught by a check, not by the push." What it cost: the decision it forced, kept for the rest of the assignment — commit at every checkpoint, push once at the end, and merge origin/main rather than rebase, so every hash cited in the documents stays valid; a rebase would have changed the hashes the README and the commit messages cite. Measured now, 38 commits are local only — every JS5 commit from CP1 on. What I do differently now: a push is verified on GitHub, by the hash, before the work built on it is treated as published.

The same friction closes the assignment: check C on 2026-12-08 found origin/main 378 commits ahead, none of them touching fall-2026/prasad-s/ (review/audit_checks_2026-12-08.txt; the audit's F13), with the merge and push left to Friday.

## 2. A draft described edits that did not exist

On 2026-12-04 the main chat filled APPROVAL.md §9's review record: decision and "in v2" lines for G1–G18, and a v2 changelog entry. The v2 it described was v1 word for word in §§0–§7, so every "in v2" line described an edit that was not in the file; the changelog claimed GATE.md and PLAN.md amendments that did not exist; "how I verified" named checks that had not run; and two rulings, G6's date and G12's harness, were the drafting chat's picks written as mine.

How it was caught: by me, reading the fills against the file. What it cost: the fills were reset to blanks — nineteen of them — and the rulings were made again, by me, on 2026-12-05. What I do differently now: a draft that describes a change is checked against the file as it stands, not against the plan for it; delivery is not acceptance.

## 3. A citation to a line that was not there

APPROVAL.md v1 §3 cited a "Final Project Film's methods line" for the rule that approval is non-agentic and never an MCP tool. The film's files contain no such line; the sentence had been drafted in the review chat and cited as if found. The review's own G17 caught it: every "non-agentic" match in the film folder is AP2's rule, and the one "MCP tool" heading does not state my rule.

How it was caught: the review, searching the film folder. What it cost: the citation was withdrawn and the rule is now cited as what it is — my decision from the film work, dated 2026-11-21 to 2026-11-23. What I do differently now: a citation is written from the passage open in front of me, with its location, or it is not written.

## 4. A replacement block dropped a sentence the design rests on

APPROVAL.md v1 as committed had lost §2's "exact bytes" sentences: the review chat's replacement block began mid-paragraph, and the fingerprint's definition — a SHA-256 of the proposal file's exact bytes, no normalization — was gone from the file the gate was to be built against.

How it was caught: the review's G18, and a count: "no normalization" occurred zero times in the committed file. What it cost: v2 restored the sentences, with the changelog naming the loss. What I do differently now: after a block replacement, I re-read the whole section, not only the changed lines; a block that starts mid-paragraph can take the paragraph's head with it.

## 5. Commands that checked the wrong thing, and read as clean

Twice, check commands ran from inside the JS5 folder against paths in other folders and failed; one interim reading took a failed-path run as "no matches". A grep pattern also missed a line it was meant to find. Each failure looked, at first glance, like a clean result.

How they were caught: by reading the output closely enough to see the command had not run where it claimed to. What they cost: reruns, and one correction to a conclusion already drawn. What I do differently now: a check's output is read first for whether it ran at all — the path, the folder, the count of files searched — before it is read for what it says.

## 6. Run 3 ran before its prediction

Run 3 ran live on 2026-12-06 at 18:17:08Z with no prediction committed before it. The expectations file was written afterwards, its §§1–4 filled in in past tense with every expectation correct — indistinguishable from hindsight, and its first title claimed it was written before the run. The file was relabeled as reconstructed before its commit, and CLAIMS.md C18 removes the orphan claim.

How it was caught: the file's own creation time, 13:29:50 -0500, after the run began at 13:17:08 (review/verify_run3_2026-12-06.txt). What it cost: Run 3 can never show what I expected; the audit's F4 and the sign-off both carry the exception. What I do differently now: the prediction is committed before the run starts, or the run waits — the rule I set on 2026-12-06 for every remaining run, after this one broke it.

## 7. The predictions and answer keys were largely Claude's

Much of the work that was supposed to be my judgment first was drafted by Claude and ratified by me: three answer keys' Expected cells, the evaluation's verdicts presented as a worksheet and kept as presented, most of the supervised run's expected results, the audit note's §1 predictions and §3 rulings. The changelogs say so, honestly. But "I read each Expected cell" is stated, not shown, and the tests partly measure Claude's code against Claude's expectations (the audit's F3).

How it was caught: the review named it, and §1's own ratification wording had already admitted the shape of it. What it cost: the audit's Gap Account is largely this entry; the record shows my agreement more clearly than my judgment. What I do differently now: the expectation is decided by me, in my words, before any sentence is drafted — a prediction Claude writes is Claude's forecast, not mine.

## 8. The human pass that started from a draft

The audit's F6 asked for a sampled human pass over the packet's links, and my §3 ruling promised my own reading of ten. The ten verdict lines were drafted by Claude (Claude.ai) in the main chat, at my request; I then opened each of the ten targets myself, read it, and checked or edited its line before committing (review/links_sample_2026-12-09.txt). All ten matched.

How it was caught: it was not caught; it was chosen, and recorded. What it cost: §5's row is true and §3's "I will read" is met, but the reading started from a draft that already said "matches" ten times, so it checked Claude's verdicts more than it formed my own. What I do differently now: when a check's whole point is that a person does it, the person writes the verdict before seeing anyone else's.