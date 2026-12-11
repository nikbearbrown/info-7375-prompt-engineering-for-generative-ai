## `FRICTIONAL.md` · Entry 1 · 11 December 2026

In Assignment 9, I ran the count checker on the November 8 and November 24 captures and checked both final state files with `shasum`. The checker found 271 posting keys missing from the later lists, and the state hashes matched the receipts. I could stand behind both checks. I still couldn’t tell which jobs had actually closed. The only closure I could point to came from the seeded fixture.

That distinction is familiar from my data-quality work. A reconciliation tells me what changed between two snapshots. Before I rely on the change, I want to see what the source says about the specific record. JS2 gave me another reason to be careful. An HTTP 200 with an empty jobs list looked successful to the loop until I checked what it actually returned.

For JS5, I approved the December 11 board capture and the separate lookups for remembered Greenhouse postings. I want to see whether an exact posting endpoint returns a 404 and whether a listed control returns the matching ID. For Linear, the evidence I have planned is the dated board listing. I’ll keep any conclusion within what that source shows.

My JS4 Terminal checks are in `48d33602`. The R3 and R4 approval is in `5d399c86`. In the run record available for this entry, the pre-run prediction and live results are still pending.
