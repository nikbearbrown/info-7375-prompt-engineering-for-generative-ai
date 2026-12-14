# 10. Transfer reflection

*Packet document 10 of 10. Previous: [audit-note](audit-note.md "says: The order is the point"). Back to [brief](brief.md "says: Decision scope"). Memo A is by Claude Code (2026-12-12). Memo B is **[Omkar]**'s.*

The question is: **would Omkar rely on this agent for his own search tomorrow?** Ship, narrow, defer or stop.

## Memo A: what Claude produced (the comparison, not the choice)

The criteria are Chapter 15's. **The weights are Omkar's to choose** (Memo B). Each cell cites a claim from [CLAIMS.md](../CLAIMS.md "says: claim-to-evidence graph") (K1–K14) or a record.

| criterion | ship (as is, for his own search) | narrow | defer | stop |
|---|---|---|---|---|
| **benefit** | 905 postings collected, 854 evaluated, 5 proposed (K2), each rechecked live (K3) | most of the same: the watch, the recheck and the gate | none until the conditions are met | none. A board's own job alerts give part of it (new postings), without the claim checks |
| **evidence strength** | a stale list caught (K4, K5); one changed posting blocked (K6); evaluation 19/23 (K8) | the strongest parts: liveness for Greenhouse and Lever, and the gate | — | — |
| **known misses** | 4 fooling cases open (K9). JS3's audit: Omkar would have **rejected 5 of 9** kept postings: "the filter counts keywords but ignores years and main stack" ([JS3 AUDIT §2](../../js3-filter-tool-score/AUDIT.md#2-omkar-the-hand-verdicts "says: Kept postings I would have rejected")) | drop the claims a lexicon cannot carry (sponsorship) and the Ashby "live" | the filter fixes are his decision ([JS3 SCORE §4](../../js3-filter-tool-score/SCORE.md "says: I reject senior roles")) | — |
| **data exposure** | **his real résumé would replace the fictional persona**: a sensitive-data decision ([REGISTER §5](../REGISTER.md#5-deferral-where-the-responsible-output-is-stop-and-ask-a-person "says: needs a sensitive-data review first")) | keep the fictional persona's filter; read his own fit by hand | until he decides what may enter the folder | none |
| **action consequence** | none outside the folder: the agent cannot apply or send (K12) | same | same | — |
| **reversibility** | a released list is one local file | same | — | — |
| **review labour** | about 25 min a day for ≤ 8 items (APPROVAL §6) | less, if Ashby and sponsorship are dropped | — | — |
| **consent** | none needed from Aarav (fictional). The employers were not asked (K13; REGISTER §4) | same | same | — |
| **maintenance** | boards move: Spotify left Lever on 2026-12-12 and the agent saw only "0 postings" ([day 5 REPORT](../runs/2026-12-12T09-57-52Z-day5-live/REPORT.md "says: HTTP 200 with 0 postings; last complete look had 110")) | a board list he reviews monthly | — | — |

**Against each option** (the chapter asks Memo A to argue against the preferred row too):
- *Ship* rests on a filter Omkar himself found too loose (5 of 9) and on a persona that is not him.
- *Narrow* still keeps a filter with the same known misses. It reduces the claims, not the misses.
- *Defer* is evasion unless it names a condition and an owner, and both are his.
- *Stop* throws away the one thing nothing else gave: a recheck that caught three postings answering 404 on a list whose times had been planted to look current (one, Spotify, because its whole board went empty, not because the role closed).

**Sensitivity** (what would flip it):
- if the duplicate and years-in-words misses were fixed and measured on a fresh held-out set;
- if Ashby had a per-posting check;
- if the independent recheck disagreed with the list on a fresh day;
- if the attention budget doubled.

## Memo B: [Omkar] the decision

| field | my entry |
|---|---|
| **The criteria I weigh most, and why** | **Data exposure**, **known misses**, and **review labour**. I am not putting my real résumé or work-authorization facts into a repo file a model reads (`REGISTER.md` §5), and a filter that ignores years of experience and main stack (letting through 5 of 9 postings I would reject in `JS3 AUDIT §2`) still forces me to read every shortlist item carefully—especially when I approved `4aae4cb3` at `07:44:32Z` (2:44 AM ET) after a long day. |
| **My decision (`ship` / `narrow` / `defer` / `stop`)** | **Narrow** — use it for my own search tomorrow strictly as a read-only, liveness-checked feed of software postings using the fictional `Aarav Patel` persona's broad filter while I judge my real fit by hand, keeping my real résumé out of the repo, dropping Ashby `"live"` and sponsorship claims, and never letting it apply automatically. |
| **Why, citing K-rows or files, not Claude's confidence** | Nine of ten of my gate predictions matched in `tests/omkar_scenarios.py`, and the read-only boundary (`K12`, `REGISTER.md` §3) plus live Greenhouse/Lever rechecks (`K3`, `K4`, `K5`) genuinely catch dead 404 postings before I waste time on them. At the same time, case S6 (`js5/gate.py:146` vs. `:164` showing `R-closed-text` isn't re-evaluated on recheck), Linear's board-list-only liveness check (`K3`, `APPROVAL.md` A7), `K9` (4 open fooling cases), `JS3 AUDIT §2` (no years or stack check), and `REGISTER.md` §5 (sensitive-data boundary on my real résumé) rule out shipping it as an automated personal matcher. |
| **What I add that the packet could not show** | How tired I actually am when reviewing late at night (such as approving `4aae4cb3` at 2:44 AM ET), what I know about Boston software hiring and companies like Spotify, and my rule against putting real immigration or work-authorization details into model-read files. |
| **If narrow or defer: the condition, its owner, the review date** | **Condition:** Keep `persona/aarav-patel.example.json` fixed (no real résumé) while judging fit manually, treat Ashby as list-only rather than full liveness, and fix the S6 recheck, years-of-experience (`JS3 AUDIT §2`), and duplicate-across-ID misses (`K9`, `packet/pre-mortem.md` row 4) before expanding scope. **Owner:** Omkar Salian. **Review date:** 2027-01-15. |
| **Who may revisit it, and what would make them** | **Omkar Salian** (owner and sole approver in `config/gate.json` and `REGISTER.md` §2), if the S6 closed-text recheck, years-of-experience, and duplicate misses (`K9`, `packet/pre-mortem.md` row 4) are fixed and tested on a fresh held-out set (`Memo A` sensitivity), and if I settle on a local-only privacy boundary for my résumé. |
| **What this packet does not establish (one sentence)** | It does not establish how the filter or gate performs on an unseen, independent set of postings for my real background—or whether any employer would object to public reporting on their board data (`REGISTER.md` §4, §6). |

## [Omkar] Transfer

| question | your answer | the record that shows it (file, line, commit, transcript excerpt) |
|---|---|---|
| **One task I will hand to an agent more readily after this work** | Running read-only API liveness rechecks (`HTTP 200` vs. `404`), hashing proposal snapshots, and drafting structured logs or register files from a clear schema while I stay in charge of the rules and final edits. | `js5/proposal.py:80` (fingerprint), `js5/gate.py:164` (hash-mismatch check), `CONTROLLED-FAILURE.md` (live recheck catching `greenhouse:klaviyo:7855793003` and `greenhouse:toast:8334794` 404s), and `REGISTER.md` header / §7 (initial register draft and follow-up edits). |
| **One task I will keep practising myself** | Reading the actual posting fact sheets before approving a shortlist and writing predictions *before* running tests or reviews so I spot edge cases like S6 and non-liveness contradictions myself. | `evidence/PREDICTIONS-omkar-gate.md` (frozen before `python3 tests/omkar_scenarios.py`), `FRICTIONAL.md` Part 1 (2026-12-13 S6 entry at `js5/gate.py:146` vs. `:164`), and `CONTROLLED-FAILURE.md` Part D (reading all 5 fact sheets and catching the Android role, 3+ years, and Toast contradictions). |
| **One decision I kept** | Approving or refusing a shortlist at my terminal, setting privacy/retention boundaries (keeping my real résumé out of the repo and leaving employer consent unaccepted), and judging each review finding (`revise` / `defend` / `acknowledge`). | `approvals/decisions.jsonl` (my terminal approval of `4aae4cb3` at `07:44:32Z`), `REGISTER.md` §7 (accepting owner/pause roles while declining employer consent and requesting shorter retention), and `packet/audit-note.md` §4 (`R-1`–`R-8` judgments). |

*Chapter 15: "If you cannot point to the transcript line or the edit that shows each, the split happened in your head and not in the record."*
