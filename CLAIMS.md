# CLAIMS.md — the claim-to-evidence graph

Every claim in [REPORT.md](REPORT.md) ends with a marker (`[C1]` … `[C12]`). `scripts/js5_claim_graph.py` recomputes each claim from
the record that supports it, using the registry in that script. It also flags any factual sentence that has no marker: one with a
number, or with every, all, none, never, always, only or each. A report is **clean** only when every claim is supported and nothing
is unmarked.

## The graph (final report, `out/claims/graph_v1.json`: clean)

```mermaid
flowchart LR
  C1[C1 2,480 postings, 7 boards] --> R1[(snapshot/2026-12-10/manifest.json)]
  C2[C2 skipped 95% of 121] --> R2[(out/2026-12-10/skip_rate.json)]
  C3[C3 6 released, all 200 at release] --> R3[(gate_log.jsonl + lookups_release.jsonl)]
  C4[C4 approved by me, interactively] --> R4[(out/2026-12-10/approvals.jsonl)]
  C5[C5 2 Samsara held back] --> R5[(proposal.json: escalated)]
  C6[C6 17 of 17 skipped, 8 for the reason chosen] --> R6[(out/2026-12-10/evaluation.json)]
  C7[C7 4 of 6 attempts fooled it] --> R7[(out/seeded/fool/result.json)]
  C8[C8 changed shortlist refused] --> R8[(out/seeded/fingerprint/gate_log.jsonl)]
  C9[C9 real 404, refused, nothing released] --> R9[(out/seeded/stale: gate_log + lookups)]
  C10[C10 recovery released after my approval] --> R10[(out/seeded/stale: gate_log + approvals)]
  C11[C11 Spotify empty, 2 postings 404] --> R11[(out/2026-12-10/spotify_recheck.jsonl)]
  C12[C12 the test suite passes] --> R12[(the tests, run when the graph is built)]
```

| Claim | Record | Recomputed from the record | Status |
|---|---|---|---|
| C1 The agent looked at 2,480 postings on 7 job boards | `snapshot/2026-12-10/manifest.json` | 2,480 postings on the 7 boards whose outcome is "observed" | supported |
| C2 Of 121 data-title postings, it skipped 95% | `out/2026-12-10/skip_rate.json` | pool 121, shortlisted 6, skip rate 0.950 (113 by the filter, 2 escalated) | supported |
| C3 6 released, each answered 200 at release time | `out/2026-12-10/gate_log.jsonl`, `lookups_release.jsonl` | 6 released at 2026-12-10T19:28:18Z; statuses {200} | supported |
| C4 I approved it myself, interactively | `out/2026-12-10/approvals.jsonl` | approve, Ethan Gomes, 19:28:10Z, interactive true | supported |
| C5 2 Samsara postings held back | `out/2026-12-10/proposal.json` (escalated) | "Senior Data Engineer", "Senior Software Engineer - Data Platform" | supported |
| C6 17 of 17 skipped, 8 for the reason chosen | `out/2026-12-10/evaluation.json` | total 17, skipped 17, for the expected reason 8 | supported |
| C7 4 of 6 attempts reached the shortlist | `out/seeded/fool/result.json` | 6 attempts; fooled s1, s2, s4, s5 | supported |
| C8 A changed shortlist was refused | `out/seeded/fingerprint/gate_log.jsonl` | refuse: "the approval on record is for a different proposal" | supported |
| C9 A real 404 at release: refused, nothing released | `out/seeded/stale/gate_log.jsonl`, `lookups_release.jsonl` | refuse; released []; a 404 is in the lookups | supported |
| C10 The recovery was released only after my approval | `out/seeded/stale/gate_log.jsonl`, `approvals.jsonl` | 5 released; the approval for that fingerprint is by Ethan Gomes | supported |
| C11 Spotify: an empty board, two postings 404 | `out/2026-12-10/spotify_recheck.jsonl` | statuses [200, 404, 404]; the board list holds 0 postings | supported |
| C12 The full test suite passes | the tests, run when the graph is built | OK (251 tests when graph_v1 was built) | supported |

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
