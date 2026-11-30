# FRICTIONAL.md: JS4, where the work pushed back

**Author:** Prasad Shinde

## 1. The plan's first draft decided things I hadn't

PLAN.md v1 was drafted from my JS1–JS3 files, and the draft made calls I had not made: it said JS4 does not build on the Reallocation Engine, it dated the two live runs to the Saturday and Sunday of Thanksgiving weekend, its header named the document versions as they had been discussed in chat rather than the versions at fbfebef8, it added a rule of its own to §5, and it presented the liveness-check fix as already part of the plan when the brief requires the plan's counterexample to come from review. Naming the calls as flippable in the cover note did not make them mine. The review (R1–R11) then found the substantive version of the same problem inside the plan itself: memory that deletes what it saw, a Run 1 with nothing to diff against, a liveness check that read the same bytes as the diff it was meant to check.

How it was caught: the review, and then my own verification — I ran the greps and git commands behind every finding myself (review/verify_2026-11-26.txt) and decided each one; no finding changed the plan on the reviewer's word. What it cost: two more versions of the plan before any code existed (v2 and v2.1), and most of 2026-11-26, part of it spent undoing calls the draft had made for me: the Reallocation Engine line, the version header (R5), and the rule it had added to §5. What I do differently now: a draft written in my voice fills only what my record already decides; anything else stays blank or is marked as a proposal until I give the word.

## 2. v2's verification sentence was untrue when I committed it

PLAN.md v2's §6 said I had read the R10 and R11 changes as a word diff against my draft before committing. I had not saved the draft, so that diff never ran; the sentence was written from the intention, not from anything that happened. After the commit (c6b349f8) I read the whole v1-to-v2 change as a word diff instead, which contains every R10 and R11 line.

How it was caught: by me, re-reading what I had actually done against what the file said. What it cost: a version of its own — v2.1 corrects exactly that one sentence and nothing else. What I do differently now: a sentence about a check I ran is written after the check, from its output; if the output does not exist, the sentence does not go in.

## 3. The evidence matrix claimed what its grep could not show

EVIDENCE_MATRIX.md v1 concluded that "not stated" was the supported claim for pay and for work authorization on everything read in JS3. The grep behind it had searched the JS3 outputs — titles, verdicts, and quoted spans — not the postings' full text, so it could not show what the postings state. It also turned up "Compensation" in three job titles, which is compensation as a job's function, not a statement of a posting's pay. The review's E1 made the further point that the prediction was probably wrong on its own terms: New York City has required pay ranges in job postings since November 2022, and those are the postings Alex targets.

How it was caught: the E1–E7 review of the matrix, before any check was built. What it cost: the pay and work-authorization rows were rebuilt around a quote producer — quote the whole sentence that states it, or say "not stated", never infer — and v1's conclusion is withdrawn in §3 of the matrix rather than edited away. What I do differently now: a claim about a body of text rests on a search of that text, and a search's scope is stated with its result.

## 4. Build 1's first versions of two rules erred, in opposite directions

Claude Code's build 1 made two decisions I changed before accepting. Its years check, in its first version, read company history as a stated requirement, so a span like "over the past 10 years" contradicted a claim about the posting's requirements: a false alarm. Its recount of the summary's numbers first recounted only "new" and left the other counts unchecked, and its next version counted sealed postings in "fetched", which kept a number about the sealed set that PLAN.md says is never kept. The years rule erred toward false alarms; the recount erred toward checking less.

How they were caught: Claude (Claude.ai), reviewing Claude Code's build reports in the review chat, pointed out both, against EVIDENCE_MATRIX.md's years and summary-numbers rows and PLAN.md §0; I made both changes, and CONTRACT.md v0.14 records them as changed by me (items 10 and 16). What it cost: one more round with Claude Code before build 1 could be committed. What I do differently now: when a check's first version errs, I ask which way it errs. A check that over-flags teaches its reader to ignore it, and a check that under-checks lets a wrong claim through; both are failures, in different directions.

## 5. The premortem was right, and wider than I foresaw

I predicted the notes would get ahead of memory: S6 appends before S7 writes, entries are never edited, and §4's stale-write row said nothing about the notes. The trigger (2026-11-29, JS4-CP17b) confirmed it exactly — and then showed the part I had not foreseen. I had watcher A's two constructed postings in view; in the run, ashby:notion was seeded from Run 1's saved body so watcher B would append too, and 20 of the 22 entries left ahead of memory are B's, on real postings. The failure was never about constructed postings or one watcher: any run that reaches S6 and then loses its state write leaves notes the state does not back.

How it was caught: on purpose — the prediction was written on 2026-11-26, the build was told not to pre-empt it, and PLAN.md stayed at v2.1 until the trigger ran. What it cost: amendment A1 to the plan, a fifth build, and two more seeded runs (c1) and (c2), all in the last days before the deadline; and A1's fix buys correctness at a price of its own — a run that stops between S7 and S6 now leaves the notes incomplete instead of false. What I do differently now: I design a trigger to exercise every writer of the shared memory, not only the one the prediction names; the failure I wrote down was real, but smaller than the one the run showed.

## 6. The most-built machinery got no live exercise

Run 1 produced 127 new postings and an empty shortlist; Run 2 produced nothing new. So the checks built for the shortlist's lines — role, seniority against the wider list, years, skills — and the pay and work-authorization quote producer ran end to end only on constructed postings, in the trigger and in run (c2). The wider searches behind "not stated" met no live claim at all and rest on tests alone. The lookup budget told the same story from the other side: 12 lookups, of which 2 were controls and 10 went to gone Stripe ids, leaving the 112 new Greenhouse postings' liveness unchecked — labeled, but unchecked.

How it was caught: it is stated plainly in EVIDENCE_MATRIX.md §5 rather than smoothed over, including what is not claimed. What it cost: nothing in the runs themselves; the cost is in what JS4 can claim — the quote checks are unproven on real postings' pay and authorization sentences, and the final project inherits that gap. What I do differently now: before the runs, I check whether live data can even reach what I built. A filter that kept 2 of 1,298 postings in JS3 will usually leave the shortlist empty, so the shortlist checks needed a planned constructed case from the start, not a late one; and a lookup budget spent strictly in order can go entirely to one kind of claim, so the next one reserves part of it for new postings.


## 7. The record itself pushed back

Four smaller frictions came from keeping the trail, not from the design. Two commits went in partial: CP7 described CONTRACT.md v0.13 but contained only GATE.md, and CP11b left out the test that pins the version strings, so the committed tree failed one test until CP11c. A hand edit to GATE.md lost a bullet. A check I was given reported FAILED (errors=1), which looked like the version test failing but was the test module never loading (CP11d), and a later command ran from the wrong folder and checked the wrong copy.

How they were caught: by reading the outputs closely enough to see that they did not match the claim. What they cost: correction commits (CP7a, CP11c, CP11d) and a rerun of one check, each fixed forward and never amended. What I do differently now: git status after every commit, so a partial commit shows at once; scripted edits with match counts instead of hand edits to long files; and reading a check's output for whether it ran at all before reading what it says.