# Approvals · Fine Print

Every live step and every gate decision needs the student's approval, given in the chat before the step runs. An approval covers what it names and nothing more. This file quotes each request and each reply word for word, then records what ran under it. The approvals are the student's; Claude Code keeps this record.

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
