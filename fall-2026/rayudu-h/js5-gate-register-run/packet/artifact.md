# 8. Artifact: the approved shortlist

> Part of the JS5 packet (Chapter 15). **A link is a claim**: every link below has the words it says the target contains, and `python -m js5.packet links` opens each target and checks them. Links to JS1–JS4 are pinned to each assignment's final commit.

**The final list is `9f042e1a`: 13 postings, released at 1:19 PM EST on Dec 16, 2026.** Hemanth approved it with "approve 9f042e1a". All 13 were live at release.

**How it was reached.** Each list below was approved and released on its own fingerprint:

| Time | List | Items | What Hemanth did |
|---|---|---|---|
| 12:18 | `cb7dd8eb` | 10 | approved as proposed (later narrowed) |
| 12:40–12:42 | `4a11541e` | 5 | reviewed the 10, dropped 5 ("4+ years"), approved |
| 12:50 | `ad6476c6` | 10 | changed FILTER R17 ("reject 4+ years, I don't have that much experience"); kept all 5 new postings; approved |
| 13:19 | `9f042e1a` | 13 | after FILTER v1.4 and the budget of 15, dropped the 2 "3+ years" Applied AI Architect postings; approved |

**The 13:**
1. MTS (GTM Engineer, Growth)
2. MTS (Software Engineer, Computer Growth)
3. MTS (Software Engineer, Training Infrastructure)
4. Business Systems Engineer
5. MTS (Site Reliability Engineer, Cloud Infrastructure)
6. MTS, AI Products (Early Career – Industry)
7. AI Infrastructure Operations, Demand Planning
8. Research Engineer / Scientist, Pretraining
9. Software Engineer, Infrastructure Security
10. Research Engineer, Notion Labs
11. Integrations Engineer, GTM Systems
12. Product Engineer, Finetuning
13. Legal Operations Engineer

- [the released final list](../approved/2026-12-16T120454-live-js5-live-filter-v14-narrowed.json) says: "9f042e1ab132632e242aa4dabf106b380d5ecfaecce7a4e9ba76e01dc00ae1f1"
- [the release record](../releases/2026-12-16T120454-live-js5-live-filter-v14-narrowed--2026-12-16T131910-0500.json) says: "all of P1-P7 hold"
- [Hemanth's last review](filter-v14.md) says: "1. drop, coz 3+ years, 2 drop 3+years experience, 3 keep, 4 and 5 keep"
- [JS3: relevance is not entailment](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/879f70e/fall-2026/rayudu-h/js3-filter-tool-score/SHORTLIST.md) says: "## 3. Relevance is not entailment"

**Hemanth kept #1 (GTM Engineer) and #4 (Business Systems Engineer).** Claude Code had called them keyword-only matches, so on these two Hemanth's judgment and Claude's differ, and the gate follows Hemanth.

**A mistake in releasing it.** Claude Code ran the release of `9f042e1a` twice, at 13:19:10 and 13:19:12. Both releases were allowed. The gate doesn't stop releasing the same yes twice. Both records are kept.
