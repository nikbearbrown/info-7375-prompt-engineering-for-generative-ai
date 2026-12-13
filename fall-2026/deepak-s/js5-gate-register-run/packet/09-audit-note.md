# 09 Audit note

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S).

## 1. Predictions, written before the review

Recorded 2026-12-13 through AskUserQuestion and committed before the reviewer ran.

**What I predicted the reviewer would raise** (chosen from options drafted by Claude Code):
- "Approver is just a name": config/approvers.json holds a name string, and nothing authenticates who answered.
- "The failure was SEEDED": the closure was simulated with a real 404 body.
- "Small or soft eval set": 10 real items, both authorization items are also rejected by the filter, and the keyword-only item was skipped only because it had closed.

I did not predict "Claude wrote most of it", which was offered as an option.

**In my words:** "I expect the reviewer to identify the issues I documented, but may miss problems that only become visible through independent testing rather than reviewing the written evidence." (my words)

## 2. The review

Sections 2 and 3 were written by Claude Code (claude-opus-5-5), 2026-12-13, after the review. My judgments and my sentence in section 3 are quoted from my AskUserQuestion answers.

- **Reviewer:** a fresh Claude session run with `claude -p`, model claude-opus-5-5, Claude Code CLI 2.1.346. It started at 2026-12-13T21:19:09Z ([README](../evidence/audit-review/README.md) "model claude-opus-5-5 (from response.json, modelUsage)").
- **Isolation:** one turn, run from an empty scratch folder, with no project instructions, no MCP servers, and every file and web tool disallowed.
- **Input:** only the prompt, which holds the brief, APPROVAL.md, REGISTER.md, packet/01-10 and packet/LINKS.md as they stood at commit 28f6a02. The predictions in section 1 were committed in 28f6a02, before the review commit 2fbf2b7.
- **Output:** 12 findings ([response](../evidence/audit-review/response.md) "F12. The agent is set up for a fictional persona"). The raw JSON is evidence/audit-review/response.json.
- **What the reviewer could not see:** the code, the tests, the evidence files, the commit history and my private decision log. It says so itself ([response](../evidence/audit-review/response.md) "I checked only the files I was given").

**How my predictions did.** All three came up:
- "Approver is just a name" came up as F2;
- "The failure was SEEDED" as F3;
- "Small or soft eval set" as F4 and F7.

The reviewer also raised 8 things I did not predict: F1, F5, F6 and F8 to F12.

That hit rate is not independent. The reviewer's prompt contained section 1 with my predictions ([prompt](../evidence/audit-review/prompt.md) "What I predicted the reviewer would raise"), and all three were limits the documents already stated (found by TA review 2).

## 3. Findings and my judgments

I judged every finding genuine (12 of 12; chosen from options drafted by Claude Code, in three groups of four). Each option's description noted facts the reviewer could not see.

**Why, in my words:** "I judged the findings based on their actual impact, supporting evidence, and whether they revealed a reproducible issue rather than a theoretical concern. I prioritized findings that could affect correctness or reliability and rejected concerns that lacked sufficient evidence." (my words)

Note: my sentence speaks of rejecting concerns, but I rejected none; all 12 were marked genuine. Under my instruction to stop the continuous questions, Claude Code did not ask again, and the mismatch is stated here instead.

| Finding | My judgment | What was done (commit) |
|---|---|---|
| F1 audit note, Gap Account, decision and transfer missing | genuine | Not a code fix. They are my parts, filled after the review: this note's sections 2 to 4, and the decision and transfer reflection in packet/10. |
| F2 approval written by the AI, nothing ties it to me | genuine | Committed log of how each clearance was collected: the question shown, my answer and the recheck (9f91651). It is still not authentication; see SIGNOFF.md. |
| F3 controlled failure seeded, injection point unshown, recovery unreviewed | genuine | Injection point stated; the reason text was written from the prediction; the dropped posting is still live; the recovery review is linked (c456857). |
| F4 evaluation set built to be skipped | genuine | APPROVAL errata: one keyword-only item, not two; 7 of 10 follows from how the set was built; the fool-the-agent result added (4082415). |
| F5 link check confirms a phrase, not a claim | genuine | Phrases now state the claims; circular links removed; the limit is written in every packet header and in LINKS.md (b8dcaa2). |
| F6 Never 6 narrowed; personal data kept | genuine | REGISTER errata: mailboxes are stored verbatim in raw bodies and datasets; git rm keeps history; names unchecked; day-3 count (b053850). The rule itself is unchanged. |
| F7 DEFER and ESCALATE never shown | genuine | The gate returned DEFER and ESCALATE on real postings with real lookups, in SEEDED proposals (a3d1688). |
| F8 independence and coverage overstated | genuine | Five real boards plus one deliberate 404; Ashby is a weaker list check; no complete-run requirement (e538748). |
| F9 my words contradict the rules | genuine | My sentences stay verbatim. For expiry and contact, notes beside them already recorded my later answers ("Any new run ends it"; "Never, even with my approval"). For escalation ("and a human reviewer") and PAUSE ("checks the approval gate"), I was not asked again, so the mismatch stands as written. The rule text is what the code enforces. |
| F10 APPROVAL.md states day-3 results | genuine | git log shows the file was committed only before the gate code. The day-3 wording was a plan written in the wrong tense; errata added (4082415). |
| F11 48-hour reason spans 11 days | genuine | Errata: 102 is over 11 days, 86 unverified; 48 hours is a chosen limit (4082415). |
| F12 persona vs the real student | genuine | Whose search this is, stated in packet/01 and the REGISTER errata (5edc895). |

## 4. Gap Account

What a reviewer of this kind, a documentation-only Claude session, could never reach:

"A documentation-only reviewer could never independently verify that the code actually behaves as described, reproduce the test results, confirm that I personally read each posting, validate whether live sources still behave as captured, or assess knowledge and observations that I had but never recorded in the submitted documents." (my words)
