# 09 · Audit note

> Claude Code wrote the headings, the questions in *italics* and the "Facts" box at the end (2026-12-20). Every
> answer under a heading is written by Akshit Verma.

## 1. The unresolved audit: what I checked, and how

*How was the sample drawn, and when was it committed relative to your checking? For each company, what did you do
to look for a board? What counted as "missed", and why did you mark six as unknown rather than no?*

## 2. What the misses tell me

*Three boards were never proposed, and all three companies file under a legal name unlike the brand. What does that
say about the exact-name rule and the alias step? Two boards were proposed and refused at G1: Watershed (41 postings
at fetch) and Coursera (0 postings at fetch). Why did you refuse each one at the time, and looking back, was each
refusal right?*

## 3. Other findings a reviewer should see

*Which findings from the evaluation would you want a reviewer to see first, and what do you make of each? For
example: no held-out APPLY-TAILOR, so the pass line can't be judged; Figma's two postings that you judged right
for Jack but that the signed title rule rejects; the development APPLY-TAILOR for a posting in Tel Aviv.*

## 4. An independent review

*Did anyone other than you, or a fresh reviewer session that didn't help build it, review the packet or the run?
If yes: what did you predict they would find, what did they find (their words, saved unchanged, with the date), and
which findings do you judge genuine? If no: say so, and say what that leaves unchecked.*

### My prediction (written before the review)

#### What I expect the reviewer to find

- **The labels and the code share an author.** In 07-evidence and CONTRACT §9, it will say I wrote both the rules and the held-out labels, so APPLY precision measures agreement with my own reading, not correctness.
- **The APPLY sample is too small.** In 07-evidence, it will say the APPLY count behind the pass line is too small to support "works": either "cannot judge", or a pass whose Wilson interval is too wide to mean much.
- **The controlled failure changed company.** In CONTROLLED_FAILURE.md §2, it will flag the switch from the development set to Extend, a held-out company, as a change to the plan. It will ask whether the held-out evaluation was affected, even though I explain why it wasn't.
- **Rule 7 never fires.** In CONTRACT §3.1, it will say rule 4 already gives NETWORK whenever there's no approved board, so rule 7 can never decide anything.
- **The gates rest on my word.** In 05-gates and the sign-off, it will say nothing shows that the 84 G1 decisions were made by me. The TTY check proves only that the terminal was interactive.

#### Which finding I expect to be the most serious

Finding 1. The pass line is the one place the evaluation can say no. If the same person writes the rules and the labels, a "no" becomes less likely. Every other finding is about wording, scope or process. This one goes to whether my main result means anything.

#### What I expect it won't find, or can't check

The reviewer sees only the documents: no code, run files, git history or web. So it can't check:

- whether the code enforces what the contract says (the allow-lists, the TTY check, the masking);
- whether the SHA-256s, commit hashes and counts I cite are real;
- whether the labels were really committed before stage 3;
- whether replay actually gives done.

Weak spots it can't see from the documents:

- In pass 1 of labeling, I marked rows "no" in bulk with title filters (Senior, Manager, Sales…). That mirrors the code's title rule almost exactly, which makes finding 1 worse than the documents show.
- I made most G1 decisions in long sittings, which raises the chance of a wrong board approval (premortem row 7).

#### How I'll judge whether my prediction held

- **Hit:** the same issue in the same document or section.
- **Half-hit:** the same kind of issue in a different place.
- **Miss:** anything I predicted that it doesn't raise.

I'll count hits, half-hits and misses, and list every finding I didn't predict.

What would surprise me:

- It says nothing about the labels or the sample size.
- It finds a contradiction between two documents that I didn't foresee, such as counts that don't add up across the packet (the 153 verdicts against 123 + 30), or a link that doesn't say what the linking text claims.

### The reviewer

> **[Claude Code] Facts**
> - **Who:** a fresh Claude Code session (`claude -p`, `claude-opus-5-5`, `--safe-mode`, no tools, no session
>   persistence), run by `scripts/run_review.py` (committed in `741e5f8` before it ran), asked at 2026-12-20 15:53 UTC.
>   My prediction above was committed first, at 10:53 ET (`9479fcb`).
> - **What it was given:** only README, SOURCES, CONTRACT, DECISIONS, tests/CASES.md, experiments/CONTROLLED_FAILURE.md,
>   packet 01–08 and the evaluation report. Not 09 or 10, and nothing from the session that built SponsorScout.
> - **Its reply, unchanged:** [out/review/claude_review_20261220T155332Z.md](../out/review/claude_review_20261220T155332Z.md) <!-- says: "# Audit of the SponsorScout final-project packet" -->,
>   with its exact input and prompt beside it in `out/review/` (commit `27d643f`).
>
> **Facts that bear on the findings (from the run files; no judgment):**
> - Finding 1: the report defines "right" as "at least one posting the code qualified is labeled 'qualifies' by me";
>   CONTRACT §9 lists four conditions. With 0 held-out APPLY verdicts, neither definition was applied.
> - Finding 2: the "does not work" checks cover all 153 companies' cards, so the location check covered HUMAN INC; it
>   passes because Israel isn't on the persona's list.
> - Finding 3: 27 of the 1,477 committed raw files in `out/runs/live-3/raw/` contain an email-like pattern.
> - Finding 5: the labels were committed at 09:06:17 ET; the controlled failure's stage 3 stopped at 09:12:50 ET. The
>   read-only scan that found Extend ran in between and is not saved as a file.
> - Finding 6: `out/state/g1_decisions.jsonl` has 85 live-3 records (one board decided twice), from 05:30:14 to
>   05:50:13 UTC, with no gap longer than 5 minutes and no deferrals. Stage 2 has two stops, both `done`
>   (05:48:42 and 05:50:13 UTC).
> - Finding 10: the run log records G0's end as reason `done`, detail "G0 approved"; CONTRACT §8 lists only
>   `g0-stopped` for G0.

### My judgment of each finding

| # | Finding (the reviewer's title) | Predicted? | Genuine or false positive, and why | What was done about it |
|---|---|---|---|---|
| 1 | The held-out evaluation never tested a single positive decision, but 07 says it "could say no" | Yes, a hit: my "APPLY sample too small" prediction, in 07 | Genuine. The held-out set gave 0 APPLY-TAILOR, so every agreement is "both say no", and always guessing NETWORK would have scored 27 of 30. The report's definition of "right" is also looser than §9's. | I retitle that part of 07 to say the pass line couldn't be judged, add the constant-NETWORK baseline, and align the report's "right" with CONTRACT §9. |
| 2 | One of the only three APPLY-TAILOR verdicts sends Jack to Israel, while the location check reports PASS | No | Genuine. HUMAN INC's APPLY-TAILOR is a wrong verdict on real data, not just a known limit. The PASS only means "not on the excluded list". | 07 and the README call it a wrong verdict. The check is renamed "no APPLY posting in a listed excluded location". The rules stay unchanged after the held-out draw. |
| 3 | The Privacy section says no real contacts are in the repo, but the committed raw responses can contain recruiters' emails and phone numbers | No | Genuine. 27 of the 1,477 committed raw files contain an email-like pattern, so the README sentence is false. Saving responses byte for byte is the contract's choice, but SOURCES doesn't cite the providers' terms. | I correct the README sentence, report the 27-file count, and cite each provider's terms in SOURCES. |
| 4 | The stranger run and the demo, both required by Akshit's own decisions, are missing | No | Genuine for STRANGER-RUN.md and the demo. False positive for 09 and 10: the review script didn't send them, on purpose. | I do the stranger run (Ethan, or my own clean clone labeled as such) and record the demo before submitting. |
| 5 | "The labels provably come first" rests only on commit times written by Claude Code in Akshit's identity | Half-hit: same kind as my "gates rest on my word" prediction, different place | Genuine. Claude Code made the commits in my git identity, while the contract says I commit the labels. Commit times can be set by hand. The scan that chose Extend isn't saved as a file. | 07 says who made the commits, and "provably" becomes "by commit time". The contract gets a dated amendment for "committed by me". |
| 6 | G1 was done in one sitting of 84 decisions, against the premortem's own mitigation, and the audit found wrong refusals | No. I listed long sittings as something it couldn't see, and it found them from 04's timeline. | Genuine. There are 85 records from 05:30 to 05:50 UTC with no deferrals, so I didn't follow row 7. I refused Watershed even though it had 41 postings. The 12-character prefix check is weaker than the contract's typed SHA-256. | I report the single sitting and the Watershed refusal in 09 §2. The prefix rule is either recorded in the contract by dated amendment or changed in code. |
| 7 | Several things the premortem promised to report are absent from 07 | Half-hit: "the labeler is the rule author" was my top prediction | Genuine. The no-match count, worksite mismatches, the labeler statement, the number of unsure labels and the email-search result are all missing. The reasons for the two disagreements are blank. | I add each item to 07 and fill in the reasons for the two Figma disagreements. |
| 8 | Key rules and plans are presented as Akshit's but were proposed by Claude Code | No | Partly true. CONTRACT §3 labels them itself: "suggested by Claude Code, chosen by me". D4 says "Recommended by Claude Code and accepted when I said "Start"". (Wording suggested by Claude Code, chosen by me.) | No changes required. |
| 9 | Safety nets are cited as working, but they were never exercised on real data, and live-1 broke a core invariant without explanation | No | Mostly genuine. The LLM disagreement path never fired on live data, and the TTY refusal was tested only with fixtures. live-1 ended without a stop reason, which breaks TC-62. The stage-2 re-check point is minor, because the approvals command did the same check. | 05 says "held in fixture tests". The README gives live-1's cause, or says it's unknown. |
| 10 | Some counts don't reconcile, and several citations can't support the claims they are attached to | No. A count contradiction was on my "would surprise me" list. | Genuine, low severity. The film's figures (38, 39, 44) don't agree. G0 done isn't a stop reason in §8. The 6 audit "unknowns" aren't accounted for when scaling to the 69. The link checker only matches phrases. | I reconcile the film figures, add G0 done by dated amendment, state the unknowns in the audit estimate, and note the link checker's limit. |

### How my prediction held

*Count your hits, half-hits and misses using the rule you set above. Which of your predictions did it not raise?
Which findings did you not predict? What does the difference tell you?*

## 5. The gap account: what this audit could never reach

*What could neither the audit nor the evaluation detect? Think about boards on ATSs other than Greenhouse, Lever and
Ashby, companies whose websites didn't load, postings that changed after the fetch, and whether any employer will
actually sponsor Jack.*

## 6. My decision on the audit

*Given what the audit found, what do you conclude about SponsorScout's coverage, and what, if anything, do you
change or report differently because of it?*

---

## Facts (Claude Code, from the evaluation report and the run files)

- **Sample:** 20 of the 69 development companies without an approved board, seed 7375, committed in `8c5eac1`
  before checking ([eval/audit_companies.sha256](../eval/audit_companies.sha256) <!-- says: "0e691e6cd6065134389da6c021752f203767e7ec4aa56179cb5c644da7a1ecfe" -->).
  Akshit's checks: [eval/audit.csv](../eval/audit.csv) <!-- says: "website did not load" -->.
- **Result:** checked 14, unknown 6. Boards found that SponsorScout doesn't have: 5 of 14, Wilson [0.163, 0.612],
  about 11 to 42 across the 69. Never proposed in this run: 3 of 14, Wilson [0.076, 0.476], about 5 to 33
  ([report](../out/eval/live-3/report.md) <!-- says: "## Unresolved audit (CONTRACT §9)" -->).

| Company (legal name) | Board found by hand | Proposed in live-3 | G1 | Postings at fetch |
|---|---|---|---|---|
| MANGO TECHNOLOGIES INC | jobs.ashbyhq.com/clickup | no | | |
| DEEPFRAUD TECHNOLOGIES INC | job-boards.greenhouse.io/evolutioniq | no | | |
| FUELCOMM INC | job-boards.greenhouse.io/stackline | no | | |
| WATERSHED TECHNOLOGY INC | jobs.ashbyhq.com/watershed | yes | refuse | 41 |
| COURSERA INC | job-boards.greenhouse.io/coursera | yes | refuse | 0 |

- **Other findings:** held-out APPLY-TAILOR 0 (pass line cannot judge); company agreement 29 of 30 (FIGMA INC:
  labeled APPLY-TAILOR, verdict NETWORK); the two postings labeled as qualifying, "Applied Data Researcher" and
  "Security Scientist", both fail the title rule; development APPLY-TAILOR HUMAN INC rests on a posting in Tel Aviv,
  Israel, a wrong verdict through TC-27's known limit ([07 · Evidence](07-evidence.md) <!-- says: "## A wrong verdict on real data" -->).
- **Review so far:** no review by anyone outside the build is recorded in this repository yet.
