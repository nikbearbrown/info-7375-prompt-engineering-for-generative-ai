# FRICTIONAL — Job-Search Agent 5

## 2026-12-06
- Asked Claude to explain the JS5 brief in full, then to set up the folder and give me the APPROVAL.md questions as one list.
- I started JS5 on a new branch, `js5-gate-register-run`, from my JS4 commit `b9d74894`, with an empty folder skeleton (set up by Claude). No code yet.
- **Open question:** the brief says to label data "by the real policy", but no data-classification policy exists in the repo. I had `SYLLABUS.md`, `ASSESSMENT.md`, `risks.md`, and `README.md` searched, and none of them has one. Which policy to cite is my decision.
- Answered all 22 APPROVAL.md questions myself, several differently from the suggestions: a fresh collection instead of JS4's keeps, a 24-hour expiry instead of 72, the raw hash kept outside the fingerprint, a constructed 404 instead of calling JS4's absent postings "dead", and separate skip rates for the filter and the gate. I told Claude to fall back on its suggestion only where an answer didn't make sense. All 22 were used as given.
- My answers became APPROVAL.md v1.0 (Claude's wording, my decisions). The draft also added implementation details in section 8 and two open questions in section 9 that I still had to settle: how much of the fingerprint to type, and when to re-check liveness. No gate code yet.
- Accepted both section 9 recommendations ("Accept both"): typing the first 12 characters of the fingerprint, and re-fetching the boards in scope at the start of each sitting. APPROVAL.md is now v1.1. I hadn't reviewed section 8 yet.
- For the evaluation set, I wanted real cases from JS4's saved day-3 data, not invented ones. `eval/build_cases.py` (Claude's code) produced 21 cases (15 real, 6 constructed), each with a full-text file, plus a blank `eval/labels.md` for me to label.
  - **What the search found:** none of JS4's nine keeps mentions sponsorship at all. So the "explicit refusal on a keep" case had to be constructed (C02), while the real refusal cases (Veeva) are all postings the filter rejects for other reasons.
  - **Real wording R4 misses:** "will not provide sponsorship at this time" and "does not anticipate providing sponsorship".
- Decided section 8. Accepted 2, 4, 5, and 7, adding a distinction to 4 (the proposal's fetch time and a sitting's verification fetch time are separate facts, and a re-fetch never extends expiry) and to 5 (a fixed, tested normalization version).
  - **Changed 1:** a TTY doesn't prove who typed, so I dropped Claude's line "Claude can never record a decision". Only my actual review counts.
  - **Changed 3:** expected labels are offer, refuse, or defer; "approve" is kept for my own later decision.
  - **Expanded 6:** before acting, the gate also checks the original scope and run, plus a successful, non-suspect sitting-start verification.
- With those changes in, APPROVAL.md became v1.2, and `eval/labels.md` switched to offer, refuse, or defer before I filled it in. Every section of APPROVAL.md is now decided by me.
- Only once APPROVAL.md was decided did I say "Yes, build". The gate Claude built from v1.2:
  - `gate.py`, `propose.py`, and `evaluate.py`
  - 35 offline tests, all passing, with `-W error::ResourceWarning`
  - I was told the gate had been broken seven ways on purpose, each caught by a test. **(Later removed as an unsupported orphan claim: the script and its output weren't saved. See `CLAIMS.md`, T2, and the audit note, finding 10.)**
- **A test found a real inherited bug:**
  - **What happens:** JS3's loop, also in JS4, saves a retry's error response under the same filename. A board that answers 5xx twice trips the no-overwrite rule and stops the run.
  - **Where it's fixed:** JS5's copy of `loop.py`, the only change to inherited code. JS3 and JS4 are left as submitted.
- **Fixed before any run:** the constructed London case (C01) changed only the location field. The office list still said "San Francisco; US", so the filter would still have kept it as a US posting. It was caught while the office list was being added to the cases (by Claude), and both fields were changed before I labeled anything.
- **I kept the gate off the evaluation cases until I'd labeled them,** so the results couldn't anchor my labels: APPROVAL.md says the labels are frozen before the evaluation runs. The tests use their own short constructed postings and phrases.
- Not run yet: the live proposal (waiting on my go-ahead), the evaluation (waiting on my labels), and any sitting (mine to run, in my own terminal).
- Labeled all 21 cases, and asked for two fixes before freezing:
  1. The labels assume a historical replay clock near the saved 11-30 fetch, since at today's date every window has expired.
  2. The set had no clean defer case.
- **What changed because of my two fixes:**
  - `evaluate.py` now judges each case at a replay clock, the start of JS4's day-3 run (2026-11-30T15:48:18Z), and `--today` shows the expired view.
  - **New case C07:** R02 with its location and office list set to "Remote" and no country.
  - **Labels:** filled in with my 21 labels unchanged. C07's reason was written from my instruction (Claude's wording).
  - **Tests:** 37, all passing.
  - **APPROVAL.md:** now v1.3.
- **I had my reasons checked against the posting texts:** every experience and graduation fact in my reasons (R01, R03–R09, R12–R14) matches its posting.
  - **Flagged, not changed:**
    - My refusals of R01, R03, R04, and R06 rest on a two-year requirement. Riley's JS1 contract sets `max_required_years: 2`, so the labels are stricter than Riley's own contract.
    - "a stretch Riley previously chose to consider" (R02): no earlier record of that choice was found.
- **"Frozen by" is still blank** until I review and adopt the labels myself.
- Decided "Match the contract": a two-year requirement is within Riley's JS1 contract (`max_required_years: 2`), so it no longer justifies a refusal.
  - **R01, R03, R04:** changed from refuse to offer.
  - **R06:** stays refuse, now on the nine required skill areas Riley's résumé lacks (AI/ML, advanced statistical modeling, capacity planning, and others). That reason is Claude's reading of the posting, not mine; mine to confirm.
  - **R07:** stays refuse on FP&A; the years were dropped from its reason.
- The five reasons were rewritten to match my decision. I still hadn't signed "Frozen by".
- Froze the labels myself ("Frozen by: Atharva Hambir"; no date written; the evaluation recorded the file's sha256 `4ed6f016…`). Only then did the evaluation run: `python3 evaluate.py` (`runs/2026-12-06T220346Z_eval`) and `--today` (`runs/2026-12-06T220348Z_eval_today`). Both are offline.
- **Results at the replay clock:**
  - **Rates:** the filter rejected 6 of 22. The gate refused **11 of 22 (50%)**, deferred 1, and offered 10. The gate's output matched my labels on 18 of 22.
  - **The 4 misses are all "offer" where I labeled "refuse":** R05 (an internship for students graduating in 2027 or 2028), R06 (nine required skill areas), R07 (FP&A, the planned keyword-only case), and R09 (Salesforce administration). The gate checks evidence and sponsorship wording; it can't judge whether a role fits Riley. The keyword-only match got through the filter *and* the gate.
  - **What the gate refused that the filter kept:** R15, C02, C04, C05, and C06, i.e. absent, refused sponsorship, constructed absent, 404, and suspect. The injection case C03 got the same result as R02.
  - **A gap in the gate's own rules:** with no filter in front, a clearly non-US posting (R10 Toronto, C01 London) is *deferred*, not refused, because section 4 only names "US location not established" as a deferral. Refusing non-US postings relies on the filter's R3.
  - **Filter consistency:** filter v1.2 recomputed on the 14 real cases JS4 judged agrees with JS4's record on every one.
- **At today's date:** all 22 refused as expired, as expected.
- The gate was not changed after seeing the results.
- Agreed the 4 misses are role-fit cases and told Claude to "do the recommended thing". The recommendation was to leave the gate and the frozen labels unchanged.
  - **The reasoning:** role fit is my "approve" decision in the sitting, not the gate's job. Rules written after seeing those four would be fitted to them.
  - **What changed:** APPROVAL.md v1.4 says so in section 6. No gate code changed.
- I had `eval/FINDINGS.md` drafted from `eval.json` (Claude's draft): the skip rate, each attempt to fool the gate, the role-fit misses, the fact that every offer is sponsorship-unknown, and the non-US gap. I still need to review it.
- Gave the go-ahead for the live run ("run the live proposal now"): `python3 propose.py` (`runs/2026-12-06T220746Z_proposal`, 42 seconds, GET requests to the three allow-listed hosts only, 27 writes, all under `runs/`).
- **The collection:** 14 of 14 boards succeeded, none suspect. Filter v1.2 rejected 4,252 of 4,259 postings.
- **The gate:** it refused **0 of 7** keeps and offered all 7.
  - **So on the live shortlist, the gate skipped none,** far below the half target. The 50% on the evaluation set came from cases built to fail. Real keeps that pass the filter rarely trip an evidence rule.
  - **Every offer is sponsorship-unknown.**
- **Three of the 7 are postings I labeled refuse in the evaluation, on their 11-30 text,** for role fit: Axios Salesforce BA (R09), Datadog FP&A (R07), and the Stripe Data Analyst Intern (R05).
- **Three 11-30 keeps are absent from today's responses:** Stripe Data Analyst SF (R01), FanDuel Campaign Analytics (R02), and Stripe Operations Insights (R06). R01 and R02 were offer labels. Absent isn't proof they're closed.
- **New since JS4:** Coinbase "Marketing Insights Analyst, Growth Marketing" (Remote - USA).
- **The window:** the proposal integrity check passes. The earliest expiry is Coinbase's, at 2026-12-07T22:07:59Z (5:07 pm ET, Dec 7). My sitting has to happen before then.
- **During my sitting,** I asked Claude for each posting's title and required experience. That turned up a filter miss on live data:
  - **The posting:** Coinbase "Marketing Insights Analyst" asks for "4+ years in marketing or growth analytics".
  - **Why R2 missed it:** the rule needs the word "experience" within 50 characters of the number, and this line never says "experience". The filter kept it, and the gate offered it.
  - **What it means:** a years requirement beyond Riley's contract (`max_required_years: 2`) got through both layers. The filter is frozen, so this is recorded, not fixed.
- **My sittings: three in all, decision details trimmed to counts on 2026-12-06 under REGISTER answer 4.** The per-item record stays local in `state/`.
  - **Sitting 1** (`runs/2026-12-06T221405Z_sitting`): all 7 items passed the re-check at the start and were shown. **1 decision was recorded.**
    - **What went wrong:** I typed the first posting's fingerprint prefix for every posting. The gate rejected the other 6 as designed, and they stayed unreviewed.
    - **The usability gap:** the gate doesn't re-prompt after a wrong prefix, or after any key other than a/r/d. It just moves on, so one typo silently leaves an item unreviewed.
    - **Why the gate wasn't changed mid-proposal:** the gate version is part of every fingerprint, so a code change would void the proposal.
  - **I asked Claude to write the 6 intended decisions into the log. Claude declined:**
    - APPROVAL.md section 2 says a hand-edited log is not authority to act.
    - Section 8.1 says only my own interactive review counts.
    - A decision Claude writes would be a fabricated approval.
    - Instead, Claude listed each posting's own prefix, to retype.
  - **Sitting 2** (`runs/2026-12-06T222225Z_sitting`): my first try ran from the wrong folder and failed with "can't open file gate.py". From the JS5 folder, **5 decisions were recorded.**
  - **Sitting 3** (`runs/2026-12-06T222526Z_sitting`): **1 decision was recorded.**
  - **The result: all 7 offers decided, 5 approved and 2 refused.** The 5 approvals still authorize action until each expires.
    - `gate.py status` shows no orphan log or tracker lines.
    - Every log line is `source: interactive`.
  - **The attention budget wasn't met as recorded.** The review times recorded in sittings 2 and 3 measure retyping, not reading, and they are far below the planned 3 minutes per item. The reading happened during sitting 1, which recorded a time only for its one decision.
- **Answered the 20 REGISTER.md questions,** correcting three of Claude's suggestions:
  1. The decision log holds personal review details, so it stays local, not committed.
  2. The raw postings contain recruiter identifiers (`#LI-` initials), so Claude's "never counted" was wrong: the data check had counted them.
  3. R13 was refused overall. Only its sponsorship check called for escalation.
- **Where my answers were checked against my earlier decisions:**
  - **Answer 18** asked not to quote the privacy rule as verbatim unless the exact text was found. It was found, in the JS4 brief text I pasted. So REGISTER quotes it, as my earlier decision #21 chose, alongside the JS5 brief and the AI policy video.
- **What I got built from my REGISTER answers:**
  - **Local-only records:** a folder `.gitignore`, so `state/approvals.jsonl`, `state/tracker.jsonl`, `config/approver.json`, `state/PAUSED`, and each `sitting.json` stay out of GitHub. `config/approver.example.json` is committed instead, and the tests use their own approver.
  - **`redact.py`:** wrote `runs/2026-12-06T224233Z_redacted/decisions.json` (5 approve, 2 refuse), without my name, typed prefixes, times of day, or review seconds.
  - **The `state/PAUSED` switch:** checked before any collection request, before a sitting starts, and before an approval or tracker write. Three tests.
  - **Tests:** 43, all passing.
  - **REGISTER.md v1.0.**
- **Decided "Trim to counts":** I had my sitting entries above rewritten to give counts only.
  - **Removed:** which posting got which decision, my review times, the prefixes I typed, and the times of day.
  - **Still in the record:** the per-posting decisions remain in the local `state/` files, and in the committed redacted summary (`runs/2026-12-06T224233Z_redacted/decisions.json`), which REGISTER answer 4 allows.
- **Answered the 15 controlled-failure questions** (quoted in full in `FAILURE.md`). I chose a forged "approve" for the Stripe intern I refused, forged in an isolated copy, never the real log.
  - **My prediction:** `gate.py status` will show the forged line as `authorizes: true` and list it under `approvals_without_tracker_line`; a separate checker will find no matching approve in the sitting record.
  - **What I had built from my answers, before any trigger:** `crosscheck.py` (compares the log with each sitting's record; doesn't import `gate.py`; 11 tests), `failure.py` (copies the records into a separate, git-ignored `failure_workspace/`, then appends the forged line there; 5 fixture-only tests), and `FAILURE.md`'s prediction. Tests: 59, all passing.
  - **Checked read-only on my real records:** the log and the 3 sitting records agree (7 of 7 lines).
  - **Committed locally before the trigger,** as answer 7 asked, so the commit order shows the prediction came first: commit `effdbfcc`. Not pushed.

## 2026-12-07
- **Made the failure workspace and ran the baseline,** but after the approvals had expired (22:07:59–22:08:25Z). The live baseline showed all 5 approvals no longer authorizing, and the checker agreeing 7 of 7.
  - **The problem:** forged now, the line would also fail on expiry, which would hide the weakness I'm testing.
  - **Following my answer 3,** I had `failure.py replay-status` added, which runs the workspace's own `gate.py status` at a labeled replay clock, `2026-12-07T22:00:00Z`, chosen before the trigger. One test added; 60 pass. Committed before the trigger: commit `e6bbe0d3`.
- **Ran the forge on the copy at 23:14:00Z, then the observation.** Everything matched my prediction at the replay clock: `status` called the forged Stripe approve `authorizes: true` and listed it as having no tracker line, and `crosscheck.py` flagged it against the sitting's refusal. The real log was unchanged.
  - **At the live clock** the forged line didn't authorize, but only because it had expired. The gate didn't catch it.
- **The recovery proposed to me** (Claude's proposal, waiting for my review): a `status()` fix that also requires the gate's tracker line and the sitting record; 4 regression tests that fail on the old gate and pass on the new one, plus one that documents the known limit; and `failure.py remove-forged` for me to run. Tests: 66, all passing.
  - **I was also told** that an earlier test (Claude's) listed a hand-edited line without checking whether it authorized, and that a forged "refuse" line could hide a posting from review. That second gap is untested and recorded as unresolved.
- **Removed the forged line from the copy** (23:23:28Z) and re-ran the checks. The copy's log is byte-identical to the real one again, `crosscheck.py` agrees 7 of 7, and both the old and the fixed gate show the 5 real approvals authorizing at the replay clock. On my real records, the Stripe intern is still refused, and all 5 approvals have expired.

## 2026-12-08
- **Reviewed the first `status()` fix and asked for changes:** check the sitting id, proposal run, and proposal fingerprint against the approval line; require exactly one matching decision; add a test with an older sitting for the same posting; describe the tracker hash as evidence the files match, not proof of who wrote them; keep the forged-refusal gap unresolved.
  - **What changed after my review:** `support_problems()` and the wording. Three new tests (older sitting, two decisions, a record naming another sitting) fail on both the old gate and the first fix, and pass on the revision. 69 tests, all passing.
  - **The known-limit test also had to change,** because the "exactly one" rule now catches its old forgery. The test now rewrites the refusal instead, so the limit is still documented.
  - **My review decision is still to come.**
- **Accepted the revised `status()` fix** as the recovery (FAILURE.md 5c, in my words), including its stated limit: matching local files can't prove who wrote them, and the forged-refusal case stays unresolved. All of JS5 up to here is in commit `c542cbde`.

## 2026-12-10
- **The claim-to-evidence graph** (`CLAIMS.md`, `check_claims.py`): 26 claims traced, each one recomputed from its record by the script (Claude's code).
  - **The results:** 21 supported (3 of them only from my local records), 1 contradicted, and 3 unsupported.
  - **The contradiction (R1):** REGISTER.md says "147 recruiter tags, 33 distinct". That count also matched `#LI-HYB`, `#LI-ONS`, and `#LI-REM`, which are work-arrangement tags, not people. Recruiter initials alone come to 111 tags, 30 distinct. **Correction not yet decided.**
- **I chose the orphan to remove: T2,** the README claim that "seven deliberate breaks of the gate were each caught". The script was a scratch file, and its output was never saved, so nothing backs the claim.
  - **What I had done:** the claim was removed from README.md, with a note there saying what was removed and why.
  - **What stays, labeled as unsupported:** S5 (my account of reading during sitting 1) and F5 (the saved outputs match my paste).
- **Asked why Claude recommended correcting R1, then decided to correct it.** The register is meant to be an accurate inventory of the data it keeps about people, and the old number counted three work-arrangement tags as if they were recruiter identifiers.
  - **What changed:** REGISTER.md v1.1 now says 111 tags, 30 distinct, and states how they were counted and that some short tags may still not be people. The claim graph, the T2 removal, and REGISTER v1.1 are in commit `a5af90f2`.
  - **The result:** `check_claims.py` reports no contradicted claims: 20 supported, 3 supported only from my local records, 2 unsupported but labeled, and 1 removed. It exits 0.
- **The packet** (`packet/`): documents 1–8 were assembled from my JS1–JS5 work (Claude's assembly). Each is short, and it links to the work that already does that job.
  - **How the links are checked:** `check_packet.py` opens every link target and confirms the quoted text is in it. On its first run it caught one wrong quote (`eval.md` says "frozen by Atharva Hambir", not "Frozen by"), which was fixed. Now 79 links, 64 quoted, 0 failing.
  - **Its limit:** the checker confirms the words are there, not that they support the sentence around the link.
  - **Left for me:** the audit note (9) and the decision and transfer reflection (10).

## 2026-12-13
- **I wrote my audit-note predictions before any review:** about six findings, roughly four genuine and two false positives, with a prediction for each area and for what a file-only reviewer can't reach. They're in `packet/audit-note.md`, word for word, committed in `f70af789` before the review started.
- **I chose a fresh Claude agent as the reviewer,** recorded as a model review. It gets the folder at a fixed commit plus the brief, and FRICTIONAL is included, but it must separate what's already disclosed from new findings. My personal records stay out.
- **I asked Claude not to fix the stale README line I predicted,** so the review sees the folder as it was.
- **The model review came back with 19 findings and 7 possible false positives,** far more than the six I predicted. I judged 16 genuine and 3 false positives (4, 18, 19). My reasons are in the audit note, in my words.
  - **The one I least expected was finding 3:** my own live approvals included two postings I had labeled "refuse" in the evaluation (Datadog FP&A and Axios Salesforce BA). I can't call each approval a mistake, because "approve" only means "worth reading". But I also can't claim my review caught the role-fit misses, so I had the write-up changed to say that.
  - **Finding 1 also matters for Riley:** common refusal wording like "without the need for employer sponsorship" reads as "unknown".
- **I chose to fix only wording and small things tonight** (3, 6, 9, 10, 11, 14, 16(d)), and to leave the rest recorded as open rather than change gate logic on the due date. I kept `eval/labels.md` unedited even though its status line is stale, because its hash is my evidence that the labels didn't change.
- **I wrote the Gap Account myself** (`packet/audit-note.md`, section 5). The part I couldn't resolve: I don't remember why I approved Datadog and Axios after labeling them "refuse", and nothing recorded explains it. I asked for finding 3 to stay genuine and for no reason to be invented.
- **My decision is narrow** (`packet/transfer-reflection.md`). I wouldn't rely on this gate for my real search tomorrow: it missed real no-sponsorship wording, a changed proposal can extend its own expiry, and it refused 0 of my 7 live keeps. I'd use it only to collect public leads with saved source evidence, and check every one myself.
- **I wrote the sign-off** (`SIGNOFF.md`) and said plainly that Claude wrote the tests and checkers, and that I didn't write a JS5 test before reading Claude's code. I ran the 69 tests, `check_claims.py`, and `check_packet.py` myself.
  - **One wording change I asked Claude for:** my "Not claiming" ended with "I am not signing off on this gate for my real job search", which read like I was withholding while also signing. I had Claude reword it to say what the agent doesn't show, then signed the record.
- **Still open when I submitted:** findings 1, 2, 5, 12, 13, 15, 16(a, b, c, e), and 17, plus the forged-refusal case. None of them were fixed in gate logic.
- **I reviewed `eval/FINDINGS.md`,** which Claude drafted on 12-06. That closes the open item from that day.
- **The review, my verdicts, the Gap Account, my decision, and the sign-off are in commit `4065dadf`.**

## What I learned (2026-12-13, my own words)
1. **Six predicted, 19 found:** I expected the reviewer to find mostly limits I already knew. It found 19 findings, and I judged 16 genuine. My tests and my familiarity with the project did not expose several basic problems, including missed sponsorship wording and editable expiry. I need an independent review earlier, before I rely on a passing test suite.
2. **My approvals versus my labels:** I approved Datadog and Axios after labeling those same postings “refuse,” and I do not remember why. Having a human gate did not make my decisions consistent. I should record a brief reason against the full posting at the time of each decision and defer when I cannot explain a change in judgment. I will not invent reasons afterward.
3. **50% versus 0 of 7:** The 50% result described the combined filter and gate on a selected set built to expose failures. The gate itself refused none of the seven live keeps. Constructed failure cases showed that particular rules worked; they did not predict performance on live postings. Next time I will report selected, held-out, and live results separately.
4. **What approval meant:** Reusing one prefix showed that the gate could reject a mistyped confirmation, but being handed the correct prefixes later did not prove I had read the postings. Asking Claude to write my decisions would have made the log claim authority it did not have; its refusal kept that boundary. An approval must be my decision about the specific item I saw, with a reason I can explain, not just a correctly typed prefix or a line in a file.
5. **What I would change in JS6:** I would write the failure prediction and independent check before the supervised run, reserve real held-out cases, and review common employer wording before fixing the rules. I would derive and verify expiry from the original fetch time, test edited and rehashed proposals and forged refusals, and record the code hash with each run. I would make each human decision record a short reason and allow a retry or deferral when the confirmation goes wrong. Changes after evaluation would get a new version and a fresh evaluation, not a revised score on the old cases.
