# 08 · Artifact — the final report of the supervised run

*Part of the ten-document packet ([index](README.md)). Every factual sentence carries a tag. `python3 -m agent.claimgraph` re-checks each tag against its record and writes [CLAIM_GRAPH.md](../CLAIM_GRAPH.md).*

## What the agent produced

On the live run of 2026-12-07 04:54 UTC, the agent read 422 postings from three boards [C1]. It proposed 18 of them in three review batches of at most 8 [C2], a skip rate of 95.7% [C3]. On the Nov 30 data the same rules skip 96.5% [C4]. Two Robinhood Government Products postings were held as ESCALATED: they are restricted to US citizens or lawful permanent residents, and the persona's authorization is not stated [C5]. Of the 18, 14 had a live result in the run's own liveness check and 4 were new and not yet checked [C15].

## What checked it

The run's own verification first **withheld** it (2 of 151 claims failed) [C6]. A posting that returned 404 on Nov 30 was listed again on Dec 7 [C7], and verify v1.3 could not recount a relisting. After the v1.4 fix the same run re-verified 151 of 151 [C8]. A fresh recheck of batch 1, 53 seconds after the board fetch, found all 8 items live with unchanged text [C9].

## What the gate refused

The six-day-old Nov 30 list still passes the agent's own verification today [C10]. All 14 of its items were still live and unchanged [C11], but the gate refused it on expiry [C12]. The Nov 30 yes, presented for today's batch 1, was refused, naming `affirm:8207833003` as never reviewed [C13]. In the seeded demo, one planted pay edit turned an approved batch into a refused one [C14].

## Against my own evaluation set

Of 85 postings I said should be skipped, the JS4 pipeline skipped 79 and the gate 82 [C16]. The gate's screen for who may hold a job is tested on the real Robinhood wording [C17].

## Status

All 108 tests passed on 2026-12-07 [C18]. I approved batch 1 after opening its 8 postings, and the gate decided APPROVED [C19]. Batches 2 and 3 have not been reviewed.
