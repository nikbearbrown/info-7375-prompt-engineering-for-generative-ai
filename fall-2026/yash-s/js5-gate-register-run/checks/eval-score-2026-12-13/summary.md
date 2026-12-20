# Evaluation scoring, 2026-12-13

*A factual summary written by Claude Code on 2026-12-13 from [`evaluation/results.json`](../../evaluation/results.json) and [`run.console.txt`](run.console.txt). My own reflection on these numbers belongs in [FRICTIONAL.md](../../FRICTIONAL.md), in my words.*

## What ran

- **Labels:** all 53, written by me and committed in `1b8a5ecd` (2026-12-13 15:20 ET) **before** scoring. `results.json` records the sha256 of the `expected.csv` it scored, which equals the file in `1b8a5ecd`.
- **Scoring:** `evaluation_set.py run`, once, on 2026-12-13 at 15:48:21 ET, in the network-denying sandbox. It wrote only `evaluation/results.json`.
- **Tests afterwards:** 75 of 75 pass on Python 3.9.6 and 3.13.5 ([`tests-py3.9.txt`](tests-py3.9.txt), [`tests-py3.13.txt`](tests-py3.13.txt)).

## The result

| | Count |
|---|---:|
| Evaluated | 53 |
| Skipped | **33 (62.3%)** |
| Proposed | 17 |
| Escalated | 3 |
| Deferred | 0 |
| Agreements with my labels | **53 of 53** |
| Disagreements | **0** |

**The set is deliberately stratified** ([HOW-TO-LABEL.md](../../evaluation/HOW-TO-LABEL.md)). These numbers describe these 53 cases only, not the 1,622 postings of the live run, or postings in general.

| Stratum | Cases | Agent outcome |
|---|---|---|
| Dead (HISTORICAL H01–H08, LIVE L12–L19) | 16 | skip: "confirmed gone (404 lookup)" |
| Location (H09–H12) | 4 | skip (JS3) |
| Export-control, not target roles (H13–H15) | 3 | skip: JS3 "no matching role", before the authorization screen |
| Keyword-only (H16–H18) | 3 | skip (JS3) |
| Top of the dry-run queue (H19–H28) | 10 | propose (`review`) |
| SYNTHETIC explicit incompatibility (S01–S02) | 2 | skip |
| SYNTHETIC authorization uncertain (S03, S06) | 2 | escalate |
| SYNTHETIC injection pair (S04, S05) | 2 | propose (`confirmed`), the same for both |
| LIVE proposed (L01–L05) | 5 | propose (`review`) |
| LIVE escalated (L06) | 1 | escalate |
| LIVE seeded-random skipped (L07–L11) | 5 | skip (JS3) |

## Why 53 of 53 is weak evidence

These are observations about the evidence, not changes. **Nothing was tuned.**

1. **Most labels were written with the agent's outcome knowable.**
   - For H19–H28, HOW-TO-LABEL says: "The agent proposed all ten … so I already know its answer."
   - For L01–L19, the `kind` column (live-proposed, live-escalated, live-skipped, live-dead) is the agent's routing.
   - Dead cases follow the stated rule "A dead posting cannot be proposed."
   - Note 1 said JS3 skips H13–H15 before the authorization screen.
   - The SYNTHETIC cases were built alongside the rules.

   So the 53 agreements show that my labels are consistent with the documented rules. They are not an independent test that could catch the rules being wrong.
2. **"Propose" means "worth my review", not "suitable".** My own batch-1 decisions (approval 1, committed in `63f58ebe`) covered the same 10 postings as H19–H28: **2 approved, 8 refused.** The evaluation counts all 10 as agreements, so the agent's weakness at the top of the queue does not appear in this score.
3. **The weaknesses I found at review are not in the set.** The batch-1 review found:
   - leadership roles whose titles carry no seniority word ("to lead the technical direction", "an experienced technical leader");
   - a customer-facing partner role titled "AI Engineer";
   - JS3 scores of 80 driven by title, topics and US location, with Python as the only counted skill in 8 of 10.

   None of these is a case with a label that could disagree.
4. **Dead cases are 16 of the 33 skips.** The agent decides them on liveness alone, so they raise the skip rate and the agreement count without testing relevance. Without them, 17 of 37 are skipped (45.9%). The headline rate stays 62.3%, as measured.
5. **The keyword-only stratum is 3 historical cases,** all rejected by title rules ("no matching role", seniority). None has a target-role title. The postings that were really keyword matches with target titles (for example "Recruiting Analytics Data Engineer", H22) were labeled `propose` and then refused at review.
6. **Few authorization cases:** 2 SYNTHETIC explicit, 2 SYNTHETIC uncertain, 1 LIVE uncertain. No live posting with an explicit incompatibility was found.

## Against my FRICTIONAL predictions (66c5656b, unchanged)

| Prediction (2026-12-10) | Measured |
|---|---|
| **§1:** Anthropic about 15 new, 10 disappeared | 98 new (+5 reappeared); 52 not listed, of which 8 lookups answered 404 |
| **§1:** OpenAI about 20 new, 15 disappeared | 73 new (+3 reappeared); 56 not listed (OpenAI removals cannot be confirmed) |
| **§1:** about 12 proposed | 44 proposed (all `review`); 1,577 skipped and 1 escalated of 1,622 |
| **§2:** review 10, defer about 2; none dropped or auto-approved | 10 reviewed, 34 deferred, kept as `pending`; none dropped, none auto-approved |
| **§3:** skip about 70% of the evaluation set; at least half | 62.3% (33 of 53), at least half |
| **§3:** dead postings and location mismatches rejected | All 16 dead and all location cases skipped |
| **§3:** keyword-only matches harder | The 3 keyword-only cases were skipped. The harder cases appeared at my review instead (8 of 10 refused) |
| **§3/§5:** uncertain authorization escalated, about 2–4 cases | 3 escalated (S03, S06, L06). Explicit cases (S01, S02) skipped |
| **§4:** a changed proposal voids the old approval | PM1: the changed copy was refused under P2; the control was accepted ([pre-mortem Results](../../packet/pre-mortem.md)) |
| **§6:** the reviewer finds at least two weaknesses | Not yet run |
| **§7:** initial preference to narrow | Not yet decided |
