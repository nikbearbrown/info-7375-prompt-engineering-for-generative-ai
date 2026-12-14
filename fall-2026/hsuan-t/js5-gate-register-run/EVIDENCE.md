# JS4 tool evidence

The checks use saved board responses, saved memory, and the run trace (the event log). The rule uses the fictional Aarav Patel profile. A supported claim agrees with the cited evidence. A contradicted claim disagrees with it. An insufficient result leaves the claim open.

## Evidence matrix

| Claim | Generator | Check | Failure it catches | Why it fails differently | Limit |
|---|---|---|---|---|---|
| `still_live` | The agent proposes true for kept list entries and for the Stripe sample, which includes previously listed IDs now missing. | Look up the ID in the live list. For the Stripe sample, also use a detail GET and check the returned ID on a listed control. | A stale listing claim, a wrong ID, or a detail response that fails to confirm the list. | The list lookup bypasses the adapter but uses the same response. The detail GET is a separate response from the same provider. | “Listed at fetch time” is the supported claim. OpenAI uses list membership only. A saved replay cannot check current liveness. |
| `new` (posting) | Compare checks the in-memory set of seen IDs. | Look up the ID in the saved pre-write `seen` snapshot. | A previously seen key reported as new. | The check opens the saved version and reads the raw key. Both paths still depend on the same history and key convention. | New means first seen by this state. The baseline reports `n/a (baseline)`. |
| `location` | The board adapter builds the location string. | Read Greenhouse `location.name` and `offices`, or Ashby `location`, address country, and `secondaryLocations` directly. | A dropped office or a wrong location mapping. | Same data, different code. The check bypasses the adapter. | Field agreement cannot verify where the employee can actually work. |
| `remote` | Greenhouse uses “remote” in the adapted location. Ashby uses `workplaceType`. | Read Greenhouse fields for explicit wording. For Ashby, compare `workplaceType` and `isRemote`. | An adapter omission or inconsistent work-mode fields. | The Ashby check adds a second field from the same response. Greenhouse reads raw fields with separate code. | Silence or a conflict gives insufficient evidence. A remote label does not specify eligible regions. |
| `sponsorship` / work authorization | A kept posting gets the claim “no 'no sponsorship' phrase found in the posting text.” | Search decoded raw text for a separate list of work-eligibility phrases and quote any hit. | A restriction the filter's phrase list missed. | A different phrase list can catch different wording. The two phrase lists have no exact overlap. Both paths use the same posting and share HTML decoding. | The list can miss other wording. A hit can flag eligibility without settling sponsorship. |
| `pay` | `salaries_in` supplies the low and high dollar amounts from adapted posting text. | Match and quote dollar ranges in the saved raw text, then compare the low and high values. | A range the generator missed or a number it misread. | Separate patterns read the same underlying text and share HTML decoding. Either pattern can miss a valid format. | The check compares dollar amounts. It does not verify a pay offer or all parts of compensation. |
| `fetched` | The summary claim copies the fetch trace count. | Recount raw `jobs`, compare the trace, and compare Greenhouse `meta.total` when present. | A changed summary count, or a raw count that disagrees with the trace or metadata. | The raw count bypasses the adapter and trace. The metadata is a separate field in the same response. | Agreement cannot show that the public board included every job. |
| `new` (count) | Compare counts fetched adapter keys absent from seen memory. | Recount raw keys absent from the saved pre-write version. | A wrong set difference or count. | Raw IDs and the saved snapshot bypass the in-memory comparison. Both use the same capture and history. | A job can be old on the board and new to this state. The baseline gives no numeric new count. |
| `missing` (count) | Compare counts previously listed keys absent from the current adapter output. | Recount the same difference using raw keys and the saved version. | A dropped adapter entry or a wrong missing count. | The check reconstructs both sets from disk. Both paths depend on the board list and saved history. | Missing means absent from this response. Only sampled Stripe IDs had detail checks. |
| `kept` (count) | The claim counts entries kept by the rule. | Count rule trace rows marked `relevant`. | A summary tally that disagrees with the logged decisions. | The check recounts trace rows separately. It relies on the same rule verdicts. | It cannot show whether the rule made a good decision for Aarav. |

[Claim generator](job_agent/js4/claims.py) · [Check code](job_agent/js4/checks.py) · [Work-eligibility phrase list](data/js4_work_auth_phrases.json)

## Checks that ran

Each row counts check results. Board-level rows (the four counts per board) and posting-level rows are counted separately by `reports/js4_facts.py`, so no result is counted twice. On a baseline run, a posting's `new` claim has the value `n/a (baseline)`; its check is recorded as `supported` only in the sense "the saved v0 snapshot is empty, so this really is the first sighting". It is not evidence that the posting is new on the board. [Recomputed counts](evidence/js4/facts.txt) · [Recount script](reports/js4_facts.py)

### Day 1 — SEEDED replay of the 2026-11-08 capture

The run used real state and made zero network requests. All current-liveness checks were insufficient. [Checks](runs/js4-2026-12-06T183647Z/checks.json) · [Summary](runs/js4-2026-12-06T183647Z/summary.md)

| Check | Supported | Insufficient | Contradicted |
|---|---:|---:|---:|
| Summary recount — fetched, new, missing, kept (board level) | 8 (2 each) | 0 | 0 |
| List membership / Stripe detail GET — `still_live` | 0 | 61 | 0 |
| Saved-version `new` — baseline, posting level | 59 | 0 | 0 |
| Direct location fields | 59 | 0 | 0 |
| Direct remote fields | 3 | 56 | 0 |
| Work-eligibility phrase search | 0 | 59 | 0 |
| Pay range | 3 | 56 | 0 |
| **Total** | **132** | **232** | **0** |

### Day 2 — LIVE on 2026-12-06

The run used real state. Its seven requests fetched both lists and five Stripe details. Three missing IDs returned HTTP 404. The two listed controls returned HTTP 200 with the same IDs. [Checks](runs/js4-2026-12-06T183700Z/checks.json) · [Summary](runs/js4-2026-12-06T183700Z/summary.md) · [Detail responses](runs/js4-2026-12-06T183700Z/detail/)

| Check | Supported | Insufficient | Contradicted |
|---|---:|---:|---:|
| Summary recount — fetched, new, missing, kept (board level) | 8 (2 each) | 0 | 0 |
| List membership / Stripe detail GET — `still_live` | 5 | 0 | 3 |
| Saved-version `new`, posting level | 3 | 0 | 0 |
| Direct location fields | 3 | 0 | 0 |
| Direct remote fields | 0 | 3 | 0 |
| Work-eligibility phrase search | 0 | 3 | 0 |
| Pay range | 0 | 3 | 0 |
| **Total** | **19** | **9** | **3** |

On the live day, every posting-level `supported` came from location fields and list membership. Pay, remote and sponsorship had **0** supported results: the three new kept postings gave no range the check could match (one was the pay-check bug below), no clear work mode, and no work-eligibility phrase.

## The planted error

In the PLANTED, SEEDED scratch run, the Stripe `fetched` claim was 99. The saved list had 766 jobs, Greenhouse `meta.total` was 766, and the trace still said 766. The check marked the claim `contradicted`. The summary put this line under **Withheld**. [Raw response](evidence/raw/2026-11-08T234257Z/stripe_content.json) · [Trace](runs/js4-2026-12-06T183717Z/trace.jsonl) · [Checks](runs/js4-2026-12-06T183717Z/checks.json) · [Summary](runs/js4-2026-12-06T183717Z/summary.md)

> - "stripe/fetched": withheld 99 (contradicted, "raw recount and saved version or rule evidence"; evidence shows 766)

The test is `test_planted_count_is_withheld_and_trace_retains_original`. [Test file](tests/test_js4.py)

## When the check was wrong

Stripe posting `8421452` said `$193,149.00 - $285,600.00/yr.` The live generator extracted the right amounts. The old check pattern expected whole dollars before the range separator, so it missed the range and returned `insufficient`. The fixed pattern accepts cents and found the range on the same saved response. The live check file still shows the original result. [Pay recheck output](evidence/js4/pay_recheck_8421452.txt) · [Plan changes](PLAN.md#changes-after-the-plan-was-written)

## Remote conflict and sponsorship

| Check | What the saved runs showed |
|---|---|
| Ashby remote | In the SEEDED replay, 23 kept OpenAI postings paired `workplaceType: Hybrid` with `isRemote: true`. One kept LIVE OpenAI posting had the same conflict. The check quoted both fields and returned `insufficient`. The other LIVE OpenAI entry had no recognized workplace type. The LIVE Stripe entry had no explicit remote wording. |
| Work authorization / sponsorship | On the kept postings the JS4 phrase list found nothing, so all 59 SEEDED and all 3 LIVE sponsorship checks were `insufficient`. That alone cannot tell a working check from a dead one, so I ran both lists over **every** posting of the live day (`reports/js4_facts.py`, section "phrase hits"): Stripe 0 of 750 for both lists; OpenAI **10 of 884** for the JS4 list and **0 of 884** for the filter's list. Example: "Support Delivery Lead, Government" says "applicants for this position must be U.S. citizens, U.S. nationals, or U.S. persons". The filter's list misses that wording; the JS4 list catches it. So the two lists really do fail differently. Not all 10 hits are restrictions (one only mentions "security clearances" as a skill), and the miss rate of either list is still unknown. |
