# CLAIMS.md — the claim-to-evidence graph

Ethan Gomes · INFO 7375 · 2026-12-12

Every claim in [REPORT.md](REPORT.md) ends with a marker (`[C1]` … `[C12]`). `scripts/js5_claim_graph.py` recomputes each claim from
the record that supports it, using the registry in that script. It also flags any factual sentence that has no marker: one with a
number, or with every, all, none, never, always, only or each. A report is **clean** only when every claim is supported and nothing
is unmarked.

## The graph (final report, `out/claims/graph_final.json`: clean, 20 of 20 supported)

The final report describes the final run: FILTER v1.5 and the v1.1 gate rules (`out/2026-12-10-v1.5/`). C8–C11 and C14 are events from
the first run, under the v1.0 rules (`out/2026-12-10/`, `out/seeded/`), and the report says so.

**Earlier versions:**
- `graph_v1.json` (v1.0, 12 claims), `graph_v2.json` (v1.1) and `graph_v3.json` (v1.5) described the earlier runs.
- **v4 rewords claims the review found overstated** (AUDIT.md):
  - C1 now names the 3 boards that returned nothing
  - C2 says every skip came from the filter
  - C4 says only what the record proves
  - C9 says SEEDED, and its check now requires the substitution and the real 404
  - C16 (the 89-second approval) and C17 (attempts written in the same change as their rule) are new
- **v5 adds C18:** all four approval times, so none of them appears only in AUDIT.md.
- `graph_v6.json` is v5 rebuilt after the audit update (no claim changed).
- **v7 adds C19–C21:** the second controlled failure (FAILURE.md §4–§5), from the 2026-12-12 records.
- `graph_v8.json`–`graph_v11.json` rebuild v7 after later document edits; v11 runs after the checker learned to skip the byline, and `graph_final.json` on the signed version. No claim changed.

```mermaid
flowchart LR
  C1["C1 On 2026-12-10 the agent asked 10 configured boar"] --> RC1[("snapshot/2026-12-10/manifest.json")]
  C2["C2 Of the 121 postings with a data-related title, i"] --> RC2[("out/2026-12-10-v1.5/skip_rate.json")]
  C4["C4 An approval of the final proposal FILTER v1.5 wa"] --> RC4[("out/2026-12-10-v1.5/approvals.jsonl")]
  C16["C16 That approval came 89 seconds after the proposal"] --> RC16[("out/2026-12-10-v1.5/proposal.json (created_at) + approvals.j")]
  C18["C18 My four approvals came about 6 minutes, 86 secon"] --> RC18[("the four proposal.json (created_at) and approvals.jsonl (at)")]
  C3["C3 The gate released 8 postings, each of which answ"] --> RC3[("out/2026-12-10-v1.5/gate_log.jsonl + lookups_release.jsonl")]
  C5["C5 Sponsorship never blocked a posting the 2 Samsar"] --> RC5[("out/2026-12-10-v1.5/proposal.json + gate_log.jsonl")]
  C14["C14 Under the first rules, those 2 Samsara postings "] --> RC14[("out/2026-12-10/gate_log.jsonl (the first run, v1.0 rules)")]
  C15["C15 Each time I changed the rules or the filter, my "] --> RC15[("out/2026-12-10-v1.1/old_approval_check/ and out/2026-12-10-v")]
  C6["C6 The evaluation sets 17 should-skip postings were"] --> RC6[("out/2026-12-10-v1.5/evaluation.json")]
  C7["C7 Of 6 postings my rules say should be skipped, wr"] --> RC7[("out/seeded/fool_2026-12-10-v1.5/result.json")]
  C17["C17 Two of those 6 were written in the same change a"] --> RC17[("git commit 565d6e4")]
  C8["C8 A shortlist changed by one point was refused on "] --> RC8[("out/seeded/fingerprint/gate_log.jsonl")]
  C9["C9 In a SEEDED test, the release-time lookup for on"] --> RC9[("out/seeded/stale/gate_log.jsonl + lookups_release.jsonl")]
  C10["C10 The recovery proposal was released only after I "] --> RC10[("out/seeded/stale/gate_log.jsonl + approvals.jsonl")]
  C11["C11 Spotifys board answered with an empty list, and "] --> RC11[("out/2026-12-10/spotify_recheck.jsonl")]
  C19["C19 On 2026-12-12, in a second SEEDED test, one post"] --> RC19[("out/seeded/timeout/gate_log.jsonl + lookups_release.jsonl")]
  C20["C20 About 9 minutes later I re-ran the gate myself w"] --> RC20[("out/2026-12-12/gate_log.jsonl + approvals.jsonl, out/seeded/")]
  C21["C21 Those 3 attempts were recorded as connection, no"] --> RC21[("out/seeded/timeout/ and out/seeded/timeout_after_fix/ lookup")]
  C12["C12 The full test suite passes."] --> RC12[("the test suite, run now")]
```

| Claim | Record | Recomputed from the record | Status |
|---|---|---|---|
| **C1** On 2026-12-10 the agent asked 10 configured boards and 7 answered with postings, 2,480 in all; Spotify's answered with an empty list, and Kraken's board and the deliberate test board answered 404. | `snapshot/2026-12-10/manifest.json` | `{"configured": 10, "with_postings": 7, "postings": 2480, "spotify": "0 postings, needs review", "kraken": "not observed", "deliberate_404": "not obser…` | supported |
| **C2** Of the 121 postings with a data-related title, it skipped 93%, every one of them by the filter carried over from JS3 and JS4; the gate itself skipped none. | `out/2026-12-10-v1.5/skip_rate.json` | `{"pool": 121, "shortlisted": 8, "skip_rate": 0.9338842975206612, "by_stage": {"filter": 113, "dead": 0, "authorization": 0, "escalated": 0, "deferred"…` | supported |
| **C4** An approval of the final proposal (FILTER v1.5) was recorded in my name, from an interactive terminal; the record cannot prove who typed it. | `out/2026-12-10-v1.5/approvals.jsonl` | `{"decision": "approve", "approver": "Ethan Gomes", "at": "2026-12-10T20:19:35+00:00", "interactive": true}` | supported |
| **C16** That approval came 89 seconds after the proposal was built, for 8 postings. | `out/2026-12-10-v1.5/proposal.json (created_at) + approvals.jsonl (at)` | `{"proposal_built": "2026-12-10T20:18:06+00:00", "approved": "2026-12-10T20:19:35+00:00", "seconds": 89.0, "postings": 8}` | supported |
| **C18** My four approvals came about 6 minutes, 86 seconds, 88 seconds and 89 seconds after their proposals were built (v1.0, the SEEDED recovery, v1.1 and v1.5); the records show how long I took, not how carefully I read. | `the four proposal.json (created_at) and approvals.jsonl (at) pairs` | `{"v1.0": 355, "recovery (SEEDED)": 86, "v1.1": 88, "v1.5": 89}` | supported |
| **C3** The gate released 8 postings, each of which answered 200 to a lookup at release time. | `out/2026-12-10-v1.5/gate_log.jsonl + lookups_release.jsonl` | `{"released_at": "2026-12-10T20:19:42+00:00", "released": 8, "releases": 1, "statuses": [200]}` | supported |
| **C5** Sponsorship never blocked a posting: the 2 Samsara postings, whose sponsorship is unclear, were released with that status shown. | `out/2026-12-10-v1.5/proposal.json + gate_log.jsonl` | `{"samsara_sponsorship": {"Senior Data Engineer": "unclear", "Senior Software Engineer - Data Platform": "unclear"}, "escalated": 0}` | supported |
| **C14** Under the first rules, those 2 Samsara postings had been held back and 6 postings released; I changed the rules to match my own. | `out/2026-12-10/gate_log.jsonl (the first run, v1.0 rules)` | `{"released": 6, "held_back": ["greenhouse:samsara:7922530", "greenhouse:samsara:8141959"]}` | supported |
| **C15** Each time I changed the rules or the filter, my earlier approval was refused on the new proposal. | `out/2026-12-10-v1.1/old_approval_check/ and out/2026-12-10-v1.5/old_approval_check/ gate logs` | `["refuse", "refuse"]` | supported |
| **C6** The evaluation set's 17 should-skip postings were all skipped, 8 of them for the reason they were chosen to test. | `out/2026-12-10-v1.5/evaluation.json` | `{"total": 17, "skipped": 17, "for_the_expected_reason": 8}` | supported |
| **C7** Of 6 postings my rules say should be skipped, written to fool the agent, 2 reached the shortlist. | `out/seeded/fool_2026-12-10-v1.5/result.json` | `{"expected_skip": 6, "fooled": ["s1", "s8"]}` | supported |
| **C17** Two of those 6 were written in the same change as the rule that catches them, so they test that rule less than an outside attempt would. | `git commit 565d6e4` | `{"commit": "565d6e4", "changes_rule_and_attempts": true}` | supported |
| **C8** A shortlist changed by one point was refused on the old approval. | `out/seeded/fingerprint/gate_log.jsonl` | `{"answer": "refuse", "reasons": ["the approval on record is for a different proposal (the fingerprint differs)"]}` | supported |
| **C9** In a SEEDED test, the release-time lookup for one shortlisted posting was sent to the URL of a posting that has really closed; it got a real 404, and the gate refused and released nothing. | `out/seeded/stale/gate_log.jsonl + lookups_release.jsonl` | `{"answer": "refuse", "released": [], "shortlisted": "lever:zoox:978e36ef-e8e9-4874-ade6-f33a80e46309", "looked_up_at": "lever:zoox:5e03b357-0cc1-4194-…` | supported |
| **C10** The recovery proposal was released only after I approved it, with 5 postings. | `out/seeded/stale/gate_log.jsonl + approvals.jsonl` | `{"released": 5, "approved_by": ["Ethan Gomes"]}` | supported |
| **C11** Spotify's board answered with an empty list, and two of its earlier postings answered 404. | `out/2026-12-10/spotify_recheck.jsonl` | `[200, 404, 404]` | supported |
| **C19** On 2026-12-12, in a second SEEDED test, one posting's release-time lookup was given a 0.001 s timeout; after 3 attempts the gate answered defer and released nothing, although the other 7 postings answered 200. | `out/seeded/timeout/gate_log.jsonl + lookups_release.jsonl` | `{"answer": "defer", "released": [], "seeded_timeout": {"greenhouse:samsara:7922530": 0.001}, "attempts": 3, "others_live": 7}` | supported |
| **C20** About 9 minutes later I re-ran the gate myself without the SEEDED option, and it released all 8 on the same proposal and my one approval. | `out/2026-12-12/gate_log.jsonl + approvals.jsonl, out/seeded/timeout/gate_log.jsonl` | `{"minutes_after_defer": 8.7, "released": 8, "same_fingerprint": true, "approvals": 1}` | supported |
| **C21** Those 3 attempts were recorded as "connection", not "timeout"; after a test-first fix, the same trigger recorded all 3 as "timeout". | `out/seeded/timeout/ and out/seeded/timeout_after_fix/ lookups; git commits e8d739b, 9d1ecdb` | `{"before_fix": ["connection", "connection", "connection"], "after_fix": ["timeout", "timeout", "timeout"], "test_commit_before_fix": true}` | supported |
| **C12** The full test suite passes. | `the test suite, run now` | `{"ran": "Ran 272 tests in 0.740s", "ok": true}` | supported |

## The orphan claims removed

The first draft of the report was written by Claude, the way a summary would naturally be written. Its graph (`out/claims/graph_draft.json`,
committed before the fix) was **not clean**:

| Draft claim | Verdict | Why it was removed rather than supported |
|---|---|---|
| "The shortlist covers every relevant data job on these boards." `[C13]` | **unsupported:** no record | **No record could support it, and the evidence points the other way:** Spotify's jobs are not covered at all (C11); FILTER v1.4 still keeps a student role I judged not relevant (APPROVAL.md §9); JS3's audit found relevant jobs the filter rejected. A coverage claim needs a census of relevant jobs, and nobody took one |
| "Every shortlisted job is live." (no marker) | **unmarked:** the checker found a universal claim with no record | The records show the jobs answered 200 **at release time** (C3), not now. Liveness is a fact about a moment ("fresh is not true", JS4). The sentence was removed, and C3 states what the record supports |

## What this graph cannot do

- **The unmarked-claim check is a heuristic.** It catches sentences with numbers or universal words. A claim like "the agent finds
  the jobs Evan would want" has neither, and would pass unflagged unless someone reads the report.
- **A record can only support what it recorded.** The checks recompute counts and statuses. They cannot tell whether a released job
  is a good job for Evan; that judgment stays mine.
- **C12 is re-run each time the graph is built,** so it says the suite passed then, not forever.
- **C11 rests on a transcribed record** (the review's finding D2e). `out/2026-12-10/spotify_recheck.jsonl` was copied from the
  console output, not logged by the agent. The graph recomputes C11 from that copy, so "supported" means the copy says so.
- **A record proves what was written, not who wrote it.** C4 says an approval was recorded in my name from an interactive terminal.
  Anyone who typed my name into a terminal would produce the same record.
- **The link checker has three limits** (the review's finding C4):
  - it resolves course-repo links to my local clone, not to what GitHub serves
  - it finds a phrase anywhere in the file, not in the section a link cites
  - a bare heading as the phrase proves almost nothing: an empty "## Gap Account" heading passed

  The packet's phrases were changed to sentences from the body of each target.
