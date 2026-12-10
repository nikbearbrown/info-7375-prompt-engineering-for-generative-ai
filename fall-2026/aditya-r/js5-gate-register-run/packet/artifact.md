# Artifact: the proposal Aditya reviews

*Packet document 8 of 10. Its job: the usable output itself, and how to reproduce it.*
- **Produced by:** the run in [evidence §5](evidence.md#5-the-production-run-the-real-proposal).
- **Judged in:** the [audit-note](audit-note.md).
- **Used (or not) by:** the decision in the [transfer-reflection](transfer-reflection.md).

## The artifact

| | |
|---|---|
| Full view | [`out/runs/production/PROPOSAL.md`](../out/runs/production/PROPOSAL.md). It ends with the exact fingerprinted JSON. |
| Object | [`out/runs/production/proposal.json`](../out/runs/production/proposal.json) |
| Fingerprint | `da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e` ([`fingerprint.txt`](../out/runs/production/fingerprint.txt)) |
| Independent check | [`check.json`](../out/runs/production/check.json): `PASS_WITH_FLAGS` (2 flags) |
| Scope | greenhouse:databricks, greenhouse:figma, ashby:notion, as observed **2026-12-06T20:54:51–52Z** (LIVE by JS4; replayed here) |
| Expires | **2026-12-13T20:54:51Z**, which is Sunday 2026-12-13, 15:54:51 EST |
| Attention budget | 5. Covered: 2. Overflow: 0. |
| Reproduce | `python3 -m js5 run`. It is byte-identical on rerun (P-f; `test_deterministic`). |

### THIS DECISION COVERS EXACTLY

1. **`greenhouse:figma:6233043004`, AI Engineer, Internal Tools.**
   - Location: "San Francisco, CA • New York, NY • United States".
   - Workplace: "can be held from one of our US hubs or remotely in the United States".
   - Level: "5+ years of software engineering experience…". The flag is `YEARS_ABOVE_PRIYA`.
   - Pay: "$153,000 — $296,000 USD". The checker flagged this quote: the source has no spaces around the dash.
   - Authorization: no statement found by this screen.
   - Aditya's JS3 label: `yes` (S43).
2. **`greenhouse:figma:5551532004`, Software Engineer - Machine Learning.**
   - The same location and the same remote sentence.
   - Level: "5+ years of industry experience in software engineering, with 3+ years focused on applied machine learning or AI". Flag `YEARS_ABOVE_PRIYA`.
   - Pay: "$153,000 — $376,000 USD" (flagged the same way).
   - Aditya's JS3 label: `yes` (S05).

### NOT COVERED: needs a person (2)

- **S50**, `ashby:notion:85947779-…`, Software Engineer, Early Career (AI).
  - The workplace is **conflicting**: `isRemote` true, `workplaceType` "Hybrid", "#LI-Onsite"; San Francisco.
  - The question goes to Priya (the candidate).
- **`ashby:notion:e32799d2-…`**, Software Engineer, New Grad (Dec 2026).
  - The same workplace conflict.
  - Two graduation wordings: "graduate in December 2026" and "graduate by Dec 2026".
  - Two questions go to Priya.

### NOT COVERED: skipped after the filter (15) and rejected by the filter (1,140)

The 15 skips are each listed with every reason and one evidence line in the [view](../out/runs/production/PROPOSAL.md):
- 5 DEAD (JS3 shortlist ids);
- 7 location-only, or location plus graduation window (5 + 2);
- 1 level exclusion (`8546367002`);
- 1 authorization + location conflict (`8760167002`);
- `8805655002`, which the filter cannot tell, plus Tokyo.

The 1,140 filter rejects are in [`filter_rejected_keys.txt`](../out/runs/production/filter_rejected_keys.txt), sha256-bound in the proposal.

## What this artifact does not say

- It does not say that either Figma role is open today.
- It does not say that Priya is eligible.
- It does not say that applying is wise. Both ask for 5+ years; she has 0 full-time years.
- It does not say anything about S50 beyond "a person must answer".

## Aditya's decision on it

**DEFERRED.**
- **Record:** [`decisions/D-20261210-01.json`](../decisions/D-20261210-01.json), 2026-12-10T04:59:23Z.
- **His reason:** "Both are useful leads, but both ask for 5+ years, and our evidence establishes what the boards showed on December 6. I would check current availability and read the experience requirements before spending time on either."
- **Effect:** nothing is approved, and `out/approved/` does not exist.

## The corrected artifact (X1), unapproved

- **Why it exists:** he chose to have the generator fixed, so that every "verbatim" quote reproduces the source.
- **The result:** [`out/runs/corrected/PROPOSAL.md`](../out/runs/corrected/PROPOSAL.md), fingerprint `3c7397bdec11326666c1d5877a392d45a739f8dfc99fb2637f85a9f660468e95`, check **PASS**. It has the same two covered items.
- **What differs:** only the pay quotes (`$153,000—$296,000 USD`, `$153,000—$376,000 USD`), the label, and the rule version.
- **Its status:** **no decision.** His DEFER of the original is STALE against it.
- **How to reproduce it:** `python3 -m js5 run --rules S1.1 --name corrected`. The proposal expires at the same time (2026-12-13T20:54:51Z).
