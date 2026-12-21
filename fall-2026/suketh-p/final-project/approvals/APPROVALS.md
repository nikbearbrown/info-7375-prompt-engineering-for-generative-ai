# Approvals · Fine Print

Every live step and every gate decision needs the student's approval, given in the chat before the step runs. An approval covers what it names and nothing more. This file quotes each request and each reply word for word, then records what ran under it. The approvals are the student's; Claude Code keeps this record.

**Note, 2026-12-17.** Where this record calls a label the student's, or says the student labelled a posting, it means the committed label file. A GPT-based desktop workspace assistant filled the labels at the student's request ([SOURCES.md](../SOURCES.md), section 4).

## 2026-12-13 · C1: one download of nine public job boards

**Asked.** Section 2 of the student's Sunday task list asked the student to approve nine boards, one public listing request each, with the role-and-level fallback. Claude Code wrote that list at 12:43 EST, and it stays on the student's machine. After Claude Code's 12:46 EST check of that list, the question box read: "Approve the nine job sites, and the fallback rule, as written?" Capture request C1 ([REQUEST-C1.md](REQUEST-C1.md)) was committed at 13:20 EST as `9687b998`. The question box then read: "Approve capture request C1: one read-only download from each of the nine job boards?"

**The student's reply**, received at 13:21:43 EST on 2026-12-13, as section 2 of a message answering the whole task list, word for word:

> Suggested approval wording
> Approved as written. Use one public listing request each for Anthropic, Databricks, Linear, Stripe, Figma, HubSpot, Miro, OpenAI and Notion. If fewer than 30 unseen postings pass the full filter, fill the gap with unseen postings that pass the engineering title and level rules. Report how many passed the full filter and how many came through the fallback.

**What the reply covers.**
- The reply arrived inside a long message, about a minute after C1 was committed. So it answers section 2 of the task list, not C1's full text.
- It names what C1's download does: the nine boards, one public listing request each (`--approve 2026-12-13-capture-1:9`), and the fallback.
- It adds one requirement: the sample's report must say how many postings passed the full filter and how many came through the fallback.
- C1's other parts are Claude Code's, stated in C1: the run ID, the time limits, the seed, and which earlier folders count as seen.
- The reply does not cover any other request, a lookup of any posting's own page, or any Claude call.

**Ran:** 2026-12-13, 13:37:45 to 13:37:57 EST, on commit `fdc54122`, with the command C1 names. The review of the capture command found nothing critical. Its one fix for the capture, lowercase slugs, was in before the run.
- All nine boards answered HTTP 200 with a job list: 9 of 9 approved requests, in 12.06 s.
- Postings per board: Anthropic 718, Databricks 802, Linear 30, Stripe 731, Figma 147, HubSpot 51, Miro 11, OpenAI 904, Notion 172. That is 3,566 in all.
- Record: `runs/2026-12-13-capture-1/` (results.md, trace.json, raw/) and the console output in `evidence/live/2026-12-13-capture-1-console.txt`.
- No other request was sent, and no Claude call was made.

**The sample drawn under it:** 2026-12-13, 13:51 EST, on commit `48a36e87`, with seed `20261213` and fallback `role-level` (`evidence/sample/2026-12-13-sample.txt`). The counts the reply asked for:
- **Passed the full filter: 8** unseen postings, and all 8 are drawn as keeps.
- **Came through the fallback: 22.** Of these, 5 were sent to review by the filter, and 17 were rejected for reasons other than role and level.
- Rejects: 30. Each stratum is split in half between development and held-out (30 and 30).

**How the fallback was read (Claude Code's reading, dated 2026-12-13).**
- C1 says keeps come from postings the filter "keeps or sends to review", and that a shortfall is filled from "the same pool as the rejects".
- The student's words differ. Section 2 says "If your filter keeps fewer than 30", and the reply says "pass the full filter" and "pass the engineering title and level rules".
- The code follows the student's words. Only a posting the filter keeps is a keep. A posting sent to review passes the title and level rules but not the whole filter, so it can come in only through the fallback.
- This was changed in `8c7adf0b`, before the draw.

**Other facts about the sample.**
- Postings with the same text on one board (103 groups, 264 postings) are drawn at most once per group.
- By board, the 60 are OpenAI 36, Stripe 16, Figma 4, Notion 3 and Anthropic 1.
- The 1,530 seen postings are all on the three boards captured before. That is why the sample comes almost entirely from the new boards, and mostly from OpenAI, the largest of them.
- Record: `eval/sample.json` (SHA-256 `388aeff5634afde38e969a007328666bba530e5bb4602af0bb33a9a88f8b7c27`) and `eval/SAMPLE.md`, which gives counts only.

## 2026-12-14 · The controlled failure's recovery: the student's review

**Asked.** The premortem's point 4 ends "I’ll review the trace for both results" (`packet/pre-mortem.md`). After the recovery (`7ed4cfa5`) and its two runs, Claude Code pointed to both runs' summaries and traces and asked: "Do you accept the rule 3 fix after reading the two summaries? [...] Please answer both in your own words."

**The student's reply**, received by 10:48 EST on 2026-12-14, point 1 of their message, word for word:

> I accept the Rule 3 fix. The replay flagged the five-year line under “Nice to have” when it was marked as required and returned worth a look, which matches the CF1 label. The same line under “Minimum qualifications” still ruled Alex out.

**What the reply covers.**
- The change to rule 3 (`7ed4cfa5`), checked by the two runs it names:
  - the rerun of the same planted reply, `runs/2026-12-14-cf-2` (`56840d58`), which the student calls "the replay";
  - the control, `runs/2026-12-14-cf-control` (`21763988`).
- The failure itself is `runs/2026-12-14-cf-1` (`2cbaf6ce`), and the student's label is `bfbf4076`.

## 2026-12-14 · D1: the development run

**Asked.** Development run request D1 ([REQUEST-D1.md](REQUEST-D1.md)) was committed at 09:59 EST as `f7ce7a17`. In the same message as the review, Claude Code asked: "And do you approve development run D1, which reads the 30 development postings with Claude Opus 5.5, at most 120 calls and no lookups? Please answer both in your own words."

**The student's reply**, received by 10:48 EST on 2026-12-14, point 2 of the same message, word for word:

> I approve D1 (`2026-12-14-dev-1`). Run Claude Opus 5.5 on the 30 development postings, with a maximum of 120 calls in total and zero lookups. Use the committed labels to score the results.

**What the reply covers.**
- One live run: run ID `2026-12-14-dev-1`, the 30 development postings, Claude Opus 5.5, at most 120 calls in total, and no lookups. The command is `--approve 2026-12-14-dev-1:120`, with no `--lookups`.
- Scoring against the committed labels: `labels/labels.tsv`, `8d8d0366`.
- It does not cover any of these:
  - a resume under another run ID;
  - a rerun after a prompt change;
  - the held-out postings;
  - any lookup.

**Ran:** 2026-12-14, 10:49:07 to 10:49:08 EST, on commit `8f7b31c1`, with the approved command. It stopped at its first call.
- The first posting, L02, turn 1: `claude -p` exited with code 1, "Failed to authenticate. API Error: 401 OAuth access token has expired. Re-authenticate to continue." It returned no model output, 0 tokens and a cost of 0.
- Under the run's rules, a failed call is not the model's answer. So the run stopped with `error`: 1 of 120 approved calls counted, 1 posting stopped, 29 not read, and no decision.
- Record: `runs/2026-12-14-dev-1/`, `evidence/live/2026-12-14-dev-1-console.txt`, and `state/fineprint.json` (1 call on the UTC day 2026-12-14).
- **Why (Claude Code's diagnosis, by 10:52 EST).** The `claude` command keeps its own stored sign-in, separate from the desktop app's. That sign-in had expired and could not be refreshed. Claude Code tested this with requests naming a model that does not exist, so no model output was possible:
  - in this session's environment;
  - without the desktop host's refresh variable;
  - in a nearly empty environment.
  Each time the answer was "OAuth session expired and could not be refreshed". Anthropic's API and sign-in hosts were reachable. Signing in again is the student's to do.
- Under D1's terms, a resume needs a new run ID and a new approval. This approval does not cover it.

## 2026-12-14 · D1's rerun: 2026-12-14-dev-2

**Asked.** D1 stopped at its first call because the `claude` command's sign-in had expired (above). The student signed in again by 11:41 EST. Claude Code checked the sign-in at no cost at 11:40:29 and 11:41:56 EST: a request naming a model that does not exist got a 404 for the model, at a cost of 0. Claude Code then asked: "Do you approve rerun 2026-12-14-dev-2? Claude Opus 5.5 would read the 30 development postings, using at most 119 calls (120 in total with D1's failed one) and no lookups, and I'd score the results against your committed labels. Please answer in your own words, because I'll commit them exactly as you write them." After the student ran `claude auth status`, it asked again and listed the points the answer should cover: the run ID, the 30 development postings read by Claude Opus 5.5, at most 119 calls, no lookups, and scoring against the committed labels.

**The student's reply**, received by 14:20 EST on 2026-12-14, word for word:

> I approve rerun 2026-12-14-dev-2. Use Claude Opus 5.5 for the 30 development postings, with zero lookups and a cap of 119 calls. Including D1’s failed call, the combined cap is 120. Score the rerun against the committed labels.

**What the reply covers.**
- One live run: run ID `2026-12-14-dev-2`, the 30 development postings, Claude Opus 5.5, at most 119 calls, and no lookups. With D1's one failed call, that makes at most 120, D1's approved number. The command is `--approve 2026-12-14-dev-2:119`, with no `--lookups` (it defaults to 0).
- Scoring against the committed labels: `labels/labels.tsv`, `8d8d0366`.
- The run is D1's run as [REQUEST-D1.md](REQUEST-D1.md) describes it, with the run ID and the call cap changed. No code or prompt has changed since D1 ran on `8f7b31c1`; the commits since then add only D1's record.
- It does not cover any of these:
  - another resume or rerun;
  - a rerun after a prompt change;
  - the held-out postings;
  - any lookup.

**Ran:** 2026-12-14, 14:21:29 to 14:24:43 EST, on commit `f0eb068e`, with the approved command. It finished: all 30 development postings read, with 30 of the 119 approved calls (one per posting), no lookups, in 193.6 s.
- Decisions: worth a look 3, ruled out 13, needs a person 14.
- With D1's failed call, the state holds 31 calls on the UTC day 2026-12-14.
- Record: `runs/2026-12-14-dev-2/`, `evidence/live/2026-12-14-dev-2-console.txt`, and `state/fineprint.json`.

**Scored** against the committed labels (`8d8d0366`) by `python3 -B -m fineprint score`, as the reply asks: **FAIL** by rule 10.
- Agreement: 13 of 18 scored rows agree; 17 are needed. The misses are L06, L29, L36, L42 and L60.
- Unsupported clearances: L29, L36 and L42 came out worth a look where the label says ruled out, each on experience.
- No false exclusions, and every accepted quote was found again in the saved postings.
- Report: `eval/DEV-1.md`; its console: `evidence/live/2026-12-14-dev-2-score-console.txt`.
- Under this approval's terms, any further run, including one after a prompt change, needs a new approval.

## 2026-12-14 · D2: the second development run, 2026-12-14-dev-3

**Asked.** Development run request D2 ([REQUEST-D2.md](REQUEST-D2.md)) was committed at 14:41 EST as `695616b9`. It follows the two fixes the student chose with "Yes, make both": prompt fp-2 and the code check, both in `428c76e9`. Claude Code's next message reported both fixes, the offline recheck of dev-2, and its own reading of the case where Alex meets a line marked preferred without rule 3's words. It ended: "Do you approve run D2? Under run ID `2026-12-14-dev-3`, Claude Opus 5.5 would read the 30 development postings with the new prompt fp-2, using at most 119 calls and no lookups, before 7 pm ET today. I'd score the results against your committed labels into `eval/DEV-2.md`. Please answer in your own words, because I'll commit them exactly as you write them."

**The student's reply**, received by 15:59 EST on 2026-12-14, word for word:

> yes proceed with the run

**What the reply covers.**
- The reply is a yes to the question above, so it covers the one run that question names: run ID `2026-12-14-dev-3`, the 30 development postings, Claude Opus 5.5, prompt fp-2 (`01eada6c…`), at most 119 calls, no lookups, before 7 pm Eastern on 2026-12-14. The command is `--approve 2026-12-14-dev-3:119`, with no `--lookups` (it defaults to 0).
- Scoring against the committed labels (`labels/labels.tsv`, `8d8d0366`) into `eval/DEV-2.md`.
- 31 calls already stand on the UTC day 2026-12-14: D1's failed call and dev-2's 30. With the day cap of 150, 119 is the most that day leaves.
- No code or prompt has changed since `428c76e9`. The commits since then add the prompt log, an offline recheck script and the request.
- It does not cover any of these:
  - another run, including a resume or a rerun;
  - a further prompt change;
  - the held-out postings;
  - any lookup.
- It does not answer Claude Code's reading given in the same message: when Alex meets a line marked preferred without rule 3's words, the posting is not sent to a person for that line (`CONTRACT.md`). That reading stays Claude Code's until the student rules on it. (The student accepted it on 2026-12-17: `CONTRACT.md`, "The student's rulings on Claude Code's two readings".)

**Ran:** 2026-12-14, 16:00:46 to 16:03:50 EST, on commit `b022d205`, with the approved command. It finished: all 30 development postings read, with 30 of the 119 approved calls (one per posting), no lookups, in 184.0 s.
- Decisions: worth a look 0, ruled out 16, needs a person 14.
- The state now holds 61 calls on the UTC day 2026-12-14.
- Record: `runs/2026-12-14-dev-3/`, `evidence/live/2026-12-14-dev-3-console.txt`, and `state/fineprint.json`.

**Scored** against the committed labels (`8d8d0366`) by `python3 -B -m fineprint score`, as the approved question says: **FAIL** by rule 10, on agreement alone.
- Agreement: 16 of 18 scored rows agree; 17 are needed. The misses are L06 and L60, and Fine Print sent both to a person.
- No unsupported clearances and no false exclusions. Every accepted quote was found again in the saved postings.
- Report: `eval/DEV-2.md`; its console: `evidence/live/2026-12-14-dev-3-score-console.txt`. The comparison with fp-1 is in `eval/PROMPT-LOG.md`.
- Under this approval's terms, any further run needs a new approval.

## 2026-12-14 · D3: the third development run, 2026-12-14-dev-4

**Asked.** After D2's score, the student chose "Try another fix" (received 16:28:57 EST), then "Build it" (received 17:14:09 EST) for the kind-versus-amount fix. Prompt fp-3 and its code are committed as `17687b7d` (tests first) and `948c7d9b` (`CONTRACT.md`, "Experience without a number"). Development run request D3 ([REQUEST-D3.md](REQUEST-D3.md)) was committed at 17:23 EST as `7d8eb818`. Claude Code's next message reported the change, one reading the proposal had not mentioned ("deep" before "learning", "neural" or "reinforcement" names a technique), the offline recheck and the expected effect. It ended: "Do you approve development run D3? Under run ID 2026-12-14-dev-4, Claude Opus 5.5 would read the 30 development postings with prompt fp-3, using at most 89 calls and no lookups, before 7 pm ET today. I'd then score the results against your committed labels into eval/DEV-3.md. Please answer in your own words, because I'll commit them exactly as you write them."

**The student's reply**, received at 17:34:20 EST on 2026-12-14, word for word:

> Yes I approve

**What the reply covers.**
- The reply is a yes to the question above, so it covers the one run that question names: run ID `2026-12-14-dev-4`, the 30 development postings, Claude Opus 5.5, prompt fp-3 (`ec8b4de8…`), at most 89 calls, no lookups, before 7 pm Eastern on 2026-12-14. The command is `--approve 2026-12-14-dev-4:89`, with no `--lookups` (it defaults to 0).
- Scoring against the committed labels (`labels/labels.tsv`, `8d8d0366`) into `eval/DEV-3.md`.
- 61 calls already stand on the UTC day 2026-12-14: D1's failed call, dev-2's 30 and D2's 30. With the day cap of 150, 89 is the most that day leaves.
- No code or prompt has changed since `948c7d9b`. The commits since then add the prompt log, the offline recheck log and the request.
- It does not cover any of these:
  - another run, including a resume or a rerun;
  - a further prompt change;
  - the held-out postings;
  - any lookup.
- It does not answer the "deep learning" reading, about which the same message said "tell me if you'd rather drop it". That reading stays Claude Code's until the student rules on it. (The student accepted it on 2026-12-17: `CONTRACT.md`, "The student's rulings on Claude Code's two readings".)

**Ran:** 2026-12-14, 17:35:09 to 17:38:19 EST, on commit `13dfb37a`, with the approved command. It finished: all 30 development postings read, with 30 of the 89 approved calls (one per posting), no lookups, in 190.8 s.
- Decisions: worth a look 2, ruled out 16, needs a person 12.
- The state now holds 91 calls on the UTC day 2026-12-14.
- Record: `runs/2026-12-14-dev-4/`, `evidence/live/2026-12-14-dev-4-console.txt`, and `state/fineprint.json`.

**Scored** against the committed labels (`8d8d0366`) by `python3 -B -m fineprint score`, as the approved question says. Every line checked passes; the score reads "not passed" only because the deliberate failure cases are not checked yet.
- Agreement: 17 of 18 scored rows agree; 17 are needed. The one miss is L60, which Fine Print sent to a person.
- No unsupported clearances and no false exclusions. Every accepted quote was found again in the saved postings.
- L37, which the student labelled needs a person (not scored), came out worth a look: its experience lines are all under "Preferred qualifications".
- Report: `eval/DEV-3.md`; its console: `evidence/live/2026-12-14-dev-4-score-console.txt`. The comparison with fp-2 is in `eval/PROMPT-LOG.md`.
- Under this approval's terms, any further run needs a new approval.

## 2026-12-14 · H1: the held-out run, 2026-12-14-heldout-1

**Asked.** After D3's score, Claude Code recommended freezing fp-3, and the student answered "Freeze fp-3" (received by 17:47:49 EST). The prompt was frozen at 17:49 EST (`7dcebdf4`, `eval/frozen-prompt.json`). Held-out run request H1 ([REQUEST-H1.md](REQUEST-H1.md)) was committed at 17:52 EST as `82d5a9e4`. Claude Code's next message reported the freeze, a correction to the prompt log, and the request. It ended: "Do you approve run H1? Under run ID 2026-12-14-heldout-1, Claude Opus 5.5 would read the 30 held-out postings once with the frozen prompt fp-3. It would use at most 120 calls and no lookups, after 7 pm Eastern tonight and before 1 pm Eastern tomorrow. Afterwards I'd score it against your committed labels, together with the six deliberate cases, into eval/REPORT.md. Please answer in your own words, because I'll commit them exactly as you write them."

**The student's approval**, received by 18:04:29 EST on 2026-12-14, word for word:

> I approve H1 under run ID 2026-12-14-heldout-1. Use Claude Opus 5.5 with the frozen fp-3 prompt to read the 30 held-out postings once, with a maximum of 120 calls and zero lookups. Start after 7 p.m. ET on 14 December and finish before 1 p.m. ET on 15 December. Score the run against the committed labels and include the six deliberate case results in eval/REPORT.md.

**What the approval covers.**
- **The run:**
  - run ID `2026-12-14-heldout-1`, Claude Opus 5.5 and the frozen prompt fp-3 (`ec8b4de8…`, `eval/frozen-prompt.json`);
  - the 30 held-out postings, read once;
  - at most 120 calls and zero lookups;
  - starting after 7 pm Eastern on 2026-12-14 and finishing before 1 pm Eastern on 2026-12-15.
- **The command:** `--approve 2026-12-14-heldout-1:120`, with no `--lookups` (it defaults to 0).
- **The day cap:** at 7 pm Eastern the UTC day 2026-12-15 begins with no calls counted; its cap is 150.
- **The score:** against the committed labels (`labels/labels.tsv`, `8d8d0366`), with the six deliberate case results, into `eval/REPORT.md`.
- **The deliberate cases:**
  - the six picks are Claude Code's, as the Phase 2 plan and the request say;
  - they are committed before the held-out results are read;
  - the deliberate run makes no model call.
- It does not cover any of these:
  - a resumed run or a rerun, which needs its own approval;
  - any lookup, including Tuesday's liveness check (request L1);
  - any change to the prompt, the code or the labels.

**The deliberate cases**, as the approval says:
- The six picks were committed before the held-out run (`dbeb2826`, 18:12 EST on 2026-12-14).
- They ran at 18:12 EST with no model call: `runs/2026-12-14-deliberate-1`, committed as `7d7f4fcc`.
- 6 of 6 planted faults were caught.

**Ran:** 2026-12-15, 09:43:55 to 09:47:21 EST, on commit `7d7f4fcc`, with the approved command. It ran inside the approved window, after a zero-cost sign-in probe at 09:43:48 EST. It finished: all 30 held-out postings read once with the frozen prompt fp-3, using 30 of the 120 approved calls (one per posting), no lookups, in 206.5 s.
- Decisions: worth a look 1, ruled out 16, needs a person 13.
- The state now holds 30 calls on the UTC day 2026-12-15.
- Record: `runs/2026-12-14-heldout-1/` (commit `7f6fe283`), `evidence/live/2026-12-14-heldout-1-console.txt`, and `state/fineprint.json`.

**Scored** once, at 09:48 EST, against the committed labels (`8d8d0366`) with the six deliberate case results, into `eval/REPORT.md`, as the approval says. **FAIL** by rule 10, on agreement alone.
- Agreement: 17 of 19 scored rows agree; 18 are needed. The misses are L01 (label ruled out) and L53 (label worth a look). Fine Print sent both to a person.
- Accepted misquotes: none (57 quotes rechecked). Unsupported clearances: none. False exclusions: 0. Deliberate failure cases: every planted fault caught.
- **Why, from the saved readings:**
  - L01: Claude abstained on three lines, and rule 9 sent each to a person. The student's label rules Alex out on the start date.
    - start date: "start right away, no date given";
    - graduation window: "says not a new grad role, no graduation dates given";
    - experience: "asks 0-2 years (less than two years), an upper limit not a minimum".
  - L53: Claude abstained on "deep database and scaling experience" as an amount without a number, as fp-3's line says. The student's label says Alex meets it.
- The held-out result stands. The held-out postings are read once (`REQUEST-H1.md`), and no prompt or code change follows from this result.
- Console: `evidence/live/2026-12-14-heldout-1-score-console.txt`.
- Under this approval's terms, any further run needs a new approval.

## 2026-12-15 · L1: the open-status check, 2026-12-15-open-1

**Asked.** Open-status check request L1 ([REQUEST-L1.md](REQUEST-L1.md)) was committed at 11:25 EST as `406f9062` and pushed to GitHub at 12:32 EST, in `2232bbc2`. Claude Code's message reporting the push ended: "Do you approve open-status check 2026-12-15-open-1? It makes at most 5 read-only requests to the public Greenhouse and Ashby job-board addresses, at a time you choose. If yes, type the approval in your own words with the run ID, the 5 requests, and when it may run. Your gate verdicts must come within six hours of the check."

**The student's approval**, received by 12:36:09 EST on 2026-12-15, word for word:

> I approve open-status check 2026-12-15-open-1 for 2 p.m. ET on 15 December. Make at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses. I’ll give my gate verdicts within six hours of the check.

**What the approval covers.**
- **The check:** run ID `2026-12-15-open-1`, with at most five requests in total. Each is a read-only HTTPS GET to one of the public Greenhouse or Ashby job-board addresses in REQUEST-L1's table.
- **The command:** `python3 -B -m fineprint liveness --run-id 2026-12-15-open-1 --approve 2026-12-15-open-1:5 --results runs/2026-12-14-heldout-1`.
- **When:** 2 pm Eastern on 2026-12-15. Claude Code's reading, which the student can change: the check starts at 14:00 EST. If it cannot start by 14:10 EST, for example because the computer is asleep, it does not run, and a later time needs the student's word.
- **The gate:** the student gives the verdicts within six hours of the check. The gate holds to the same limit: `fineprint/gate.py` defers any verdict made more than six hours after the check (rule 11).
- **Not part of the approval, because they send no request:** the four proposal pages, the review and the gate decisions (REQUEST-L1, "After the check").
- It does not cover any of these:
  - a second check or a rerun, which needs its own approval;
  - any call to Claude;
  - any change to a result, label, prompt or code.

**The time moved.** Received by 13:04:15 EST on 2026-12-15, word for word:

> Lets do it in the night after 8 as I have other works to do now

**What it changes.**
- Only the time. Claude Code's reading, which the student can change: the check runs after 20:00 EST tonight, 2026-12-15, when the student says they are ready. That way the six hours for the gate verdicts start while they are at the desk.
- The 2 pm run never happened. Claude Code stopped its waiting job at about 13:04 EST, before anything was sent. Neither `runs/2026-12-15-open-1/` nor its console log exists.
- The rest of the approval stands:
  - run ID `2026-12-15-open-1` and the same command;
  - at most five read-only requests in total, to the public Greenhouse and Ashby job-board addresses;
  - the student's gate verdicts within six hours of the check.

**Ran:** 2026-12-15, 20:02:57 to 20:03:04 EST, on commit `63714890`, with the approved command. Claude Code took the student's message "Lets continue where we left off", received by 20:02:28 EST, as their word that they were ready.
- It used 5 of the 5 approved requests, in REQUEST-L1's order, and made no call to Claude.
- All 14 postings are open. The 11 Ashby postings are on their boards' listings. The 3 Greenhouse postings each answered 200 with their own job ID.
- The answers were checked between 20:02:58 and 20:03:03 EST. By rule 11, every gate verdict must therefore come before 02:02:58 EST on 2026-12-16.
- Record: `runs/2026-12-15-open-1/` (`open-status.json` and the five saved bodies) and `evidence/live/2026-12-15-open-1-console.txt`.

**Gate:** no decision. The four pages (`proposals/2026-12-15-open-1-p1` to `-p4`, issued at 20:03:43 EST on 2026-12-15) expired at 20:03:43 EST on 2026-12-16 (24 hours, rule 11) with no decision in this project. Approvals had to come before 02:02:58 EST on 2026-12-16. The next check is L2.

## 2026-12-17 · L2: the second open-status check, 2026-12-17-open-2

**Asked.** Open-status check request L2 ([REQUEST-L2.md](REQUEST-L2.md)) was committed at 20:18 EST on 2026-12-16 as `9ae8d183`, after L1's pages expired. Its run ID was changed to `2026-12-17-open-2` at 12:03 EST on 2026-12-17 (`36bd98c2`), before any approval. The student sent their 14 gate verdicts first, received by 12:01:50 EST on 2026-12-17; they are recorded with the gate decisions. Claude Code's next message said the approval was still missing, quoted the student's L1 approval as an example, and listed what the new one must include: the run ID `2026-12-17-open-2`, when it may run ("for example now"), at most five read-only requests to the public Greenhouse and Ashby job-board addresses, and verdicts within six hours of the check.

**The student's approval**, received by 12:08:48 EST on 2026-12-17, word for word:

> I approve 2026-12-17-open-2 to run now with at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses, and I’ll submit my gate verdicts within six hours of the check.

**What the approval covers.**
- **The check:** run ID `2026-12-17-open-2`, with at most five requests in total. Each is a read-only HTTPS GET to one of the public Greenhouse or Ashby job-board addresses in REQUEST-L2's table, the same five as L1.
- **The command:** `python3 -B -m fineprint liveness --run-id 2026-12-17-open-2 --approve 2026-12-17-open-2:5 --results runs/2026-12-14-heldout-1`.
- **When:** now. Claude Code's reading: right after this record is committed, on 2026-12-17.
- **The gate:** the student submits the verdicts within six hours of the check, and `fineprint/gate.py` defers an approval made later (rule 11). The student runs `review` and `gate-decide` in their own terminal. Claude Code fills the student's verdicts into the commands and runs neither (REQUEST-L2, "After the check").
- **Not part of the approval, because they send no request:** the four proposal pages, the review and the gate decisions.
- It does not cover any of these:
  - a third check or a rerun, which needs its own approval;
  - any call to Claude;
  - any change to a result, label, prompt or code.

**Ran:** 2026-12-17, 12:09:31 to 12:09:38 EST, on commit `7bb52157`, with the approved command.
- It used 5 of the 5 approved requests and made no call to Claude.
- All 14 postings are open. The 11 Ashby postings are on their boards' listings. The 3 Greenhouse postings each answered 200 with their own job ID.
- The answers were checked between 12:09:32 and 12:09:38 EST. By rule 11, every approval must therefore come before 18:09:32 EST on 2026-12-17.
- Record: `runs/2026-12-17-open-2/` (`open-status.json` and the five saved bodies) and `evidence/live/2026-12-17-open-2-console.txt`.

**Gate:** decided by the student on 2026-12-17, from 12:11:29 to 12:12:12 EST. All four pages were accepted, within six hours of the check.

**The student's verdicts**, received by 12:01:50 EST on 2026-12-17, word for word. They came before L2 was approved and before its pages existed. They follow the format Claude Code's message asked for: one line per label, with "accept sponsorship unknown" on an approval whose sponsorship the page marks unknown.

```text
L01: approve, accept sponsorship unknown
L07: refuse, at least 7 years of hands on experience required mentioned.
L11: refuse, especially required at least 3+ years of experience in Mechanical Engineering experience, Visa sponsorship allowed, but still refuse.
L21: approve, accept sponsorship unknown
L23: approve, accept sponsorship unknown
L27: approve, accept sponsorship unknown
L33: refuse, at least 8 years of hands on experience required mentioned in the Job Description as a minimum requirement.
L35: approve, accept sponsorship unknown
L45: approve, accept sponsorship unknown
L49: refuse, since android applications development is primary requirement for the role.
L52: defer
L53: approve, accept sponsorship unknown
L58: approve, accept sponsorship unknown
L59: approve, accept sponsorship unknown
```

**How they reached the gate.**
- Claude Code filled the verdicts into one `review` and one `gate-decide` command per page. A script mapped each label to its posting through `eval/sample.json`, and read each page's verdict keys and SHA-256 from `review`. Before the check, the commands were tested in a throwaway copy of the project, against L1's expired pages with the clock set inside L1's window. That test decided nothing in this project.
- The student ran `review` and then `gate-decide` for each page in their own terminal, and pasted the output into the chat. Claude Code ran neither command in this project.
- Every approval acknowledged the posting's sponsorship unknown, as the verdicts say.

**Result** (`proposals/decisions.jsonl`, four accepted decisions; `shortlist/shortlist.json`):
- shortlisted (9): L01, L21, L23, L27, L35, L45, L53, L58, L59;
- refused (4): L07, L11, L33, L49;
- deferred (1): L52.

**The console**, `evidence/live/2026-12-17-open-2-gate-console.txt`, was rebuilt by Claude Code from the student's paste, received by 12:14:17 EST:
- Each shell prompt is shown as `$ `, because the prompt held the user and machine names. The last, empty prompt is left out.
- Each review's output is the page as `review` prints it. It starts with the page's `.md` bytes and ends with the same two lines as the paste: the SHA-256 and "To decide".
- Each `gate-decide` output equals the paste line for line. It also equals the command's own printing of the decision recorded in `proposals/decisions.jsonl`.

**Audit correction, 2026-12-17: L01 is withdrawn from the working shortlist.** The student's words, received by 12:49:52 EST, copied word for word:

> I stand by the original ruled out label. The posting asks for a full-time start right away, and Alex can start on 15 January 2027. The 17 December check confirmed that the posting was open. It gave me no evidence that the employer could wait until 15 January.
>
> I’d withdraw L01 from the working shortlist through a dated audit correction. The gate receipt should still show that I approved it on 17 December. The frozen evaluation still scores 17 of 19 against the original labels.

What this changes, and what it does not (Claude Code):
- The gate's own records stay as written. `proposals/decisions.jsonl` and `shortlist/shortlist.json` still show L01 approved and shortlisted at 12:11:29 EST on 2026-12-17. The gate accepts one decision per page ("already decided"), so the correction sits beside the receipt, not in it.
- The working shortlist is the gate's 9 minus L01: 8 postings ([shortlist/README.md](../shortlist/README.md)).
- The labels and the score do not change. The held-out run still scores 17 of 19 against the labels committed on 2026-12-14.


## 2026-12-15 to 2026-12-18 · Pushes to GitHub

Recorded by Claude Code on 2026-12-17 from its working notes, which are not in the repository; the push of 2026-12-18 was added that day. Each push sent the branch `final-project` to the student's fork on GitHub, and only after the student's go-ahead: a reply button they clicked in the chat. Each push after the first moved the branch forward from the one before; none was forced. Claude Code's notes record no other push.

| Pushed (EST) | Commits | The student's go-ahead |
|---|---|---|
| 2026-12-15, 10:12:06 | the new branch, at `05df278d` | "Push it" |
| 2026-12-15, 10:47:24 | `05df278d..b6b8149d` | "Push it" |
| 2026-12-15, 12:32:35 | `b6b8149d..2232bbc2` | "Push it" |
| 2026-12-17, 12:25:16 | `2232bbc2..2d2f2006` | "Push it" |
| 2026-12-17, 13:43:03 | `2d2f2006..ee94435c` | "Push them" |
| 2026-12-18, 09:48:40 | `ee94435c..5712b865` | "Push 5712b865" |

A later push is not in this table. The final commit named in Canvas is the one GitHub holds at submission.
