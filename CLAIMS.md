# CLAIMS.md — the claim-to-evidence graph

Every claim in [REPORT.md](REPORT.md) ends with a marker (`[C1]` … `[C12]`). `scripts/js5_claim_graph.py` recomputes each claim from
the record that supports it, using the registry in that script. It also flags any factual sentence that has no marker: one with a
number, or with every, all, none, never, always, only or each. A report is **clean** only when every claim is supported and nothing
is unmarked.

## The graph (final report, `out/claims/graph_v2.json`: clean, 14 of 14 supported)

The final report describes the final run, under the v1.1 gate rules (`out/2026-12-10-v1.1/`). C8–C11 and C14 are events from the
first run, under the v1.0 rules (`out/2026-12-10/`, `out/seeded/`), and the report says so. An earlier version of this graph
(`graph_v1.json`, clean, 12 claims) described the v1.0 run.

```mermaid
flowchart LR
  C1[C1 2,480 postings, 7 boards] --> R1[(snapshot/2026-12-10/manifest.json)]
  C2[C2 skipped 93% of 121] --> R2[(v1.1 skip_rate.json)]
  C3[C3 8 released, all 200 at release] --> R3[(v1.1 gate_log + lookups_release)]
  C4[C4 approved by me, interactively] --> R4[(v1.1 approvals.jsonl)]
  C5[C5 Samsara released, sponsorship unclear] --> R5[(v1.1 proposal + gate_log)]
  C14[C14 first rules: 2 held back, 6 released] --> R14[(v1.0 gate_log.jsonl)]
  C15[C15 old approval refused on the final proposal] --> R15[(v1.1 old_approval_check)]
  C6[C6 17 of 17 skipped, 8 for the reason chosen] --> R6[(v1.1 evaluation.json)]
  C7[C7 3 of 6 attempts fooled it] --> R7[(seeded fool_2026-12-10-v1.1)]
  C8[C8 changed shortlist refused] --> R8[(seeded fingerprint gate_log)]
  C9[C9 real 404, refused, nothing released] --> R9[(seeded stale: gate_log + lookups)]
  C10[C10 recovery released after my approval] --> R10[(seeded stale: gate_log + approvals)]
  C11[C11 Spotify empty, 2 postings 404] --> R11[(spotify_recheck.jsonl)]
  C12[C12 the test suite passes] --> R12[(the tests, run when the graph is built)]
```

| Claim | Record | Recomputed from the record | Status |
|---|---|---|---|
| C1 2,480 postings on 7 job boards | `snapshot/2026-12-10/manifest.json` | 2,480 postings on the 7 boards whose outcome is "observed" | supported |
| C2 Of 121 data-title postings, it skipped 93% | `out/2026-12-10-v1.1/skip_rate.json` | pool 121, shortlisted 8, skip rate 0.934 (all 113 skips by the filter) | supported |
| C4 I approved the final proposal myself | `out/2026-12-10-v1.1/approvals.jsonl` | approve, Ethan Gomes, 20:08:50Z, interactive true | supported |
| C3 8 released, each answered 200 at release | `out/2026-12-10-v1.1/gate_log.jsonl`, `lookups_release.jsonl` | 8 released at 20:08:56Z (released twice: the second added the sponsorship column); statuses {200} | supported |
| C5 Sponsorship never blocked: Samsara released, shown as unclear | `out/2026-12-10-v1.1/proposal.json`, `gate_log.jsonl` | both Samsara postings: sponsorship "unclear", released; escalated 0 | supported |
| C14 Under the first rules, 2 held back and 6 released | `out/2026-12-10/gate_log.jsonl` | released 6; held back samsara 7922530 and 8141959 | supported |
| C15 The first-rules approval was refused on the final proposal | `out/2026-12-10-v1.1/old_approval_check/gate_log.jsonl` | refuse: "the approval on record is for a different proposal" | supported |
| C6 17 of 17 skipped, 8 for the reason chosen | `out/2026-12-10-v1.1/evaluation.json` | total 17, skipped 17, for the expected reason 8 | supported |
| C7 Of 6 should-skip attempts, 3 reached the shortlist | `out/seeded/fool_2026-12-10-v1.1/result.json` | 6 expected to be skipped; fooled s1, s2, s8 | supported |
| C8 A changed shortlist was refused | `out/seeded/fingerprint/gate_log.jsonl` | refuse: "the approval on record is for a different proposal" | supported |
| C9 A real 404 at release: refused, nothing released | `out/seeded/stale/gate_log.jsonl`, `lookups_release.jsonl` | refuse; released []; a 404 is in the lookups | supported |
| C10 The recovery was released only after my approval | `out/seeded/stale/gate_log.jsonl`, `approvals.jsonl` | 5 released; approved by Ethan Gomes | supported |
| C11 Spotify: an empty board, two postings 404 | `out/2026-12-10/spotify_recheck.jsonl` | statuses [200, 404, 404]; the board list holds 0 postings | supported |
| C12 The full test suite passes | the tests, run when the graph is built | OK (254 tests when graph_v2 was built) | supported |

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
