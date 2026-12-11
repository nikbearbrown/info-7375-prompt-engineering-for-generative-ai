## `FRICTIONAL.md` · Entry 1 · 11 December 2026

In Assignment 9, I ran the count checker on the November 8 and November 24 captures and checked both final state files with `shasum`. The checker found 271 posting keys missing from the later lists, and the state hashes matched the receipts. I could stand behind both checks. I still couldn’t tell which jobs had actually closed. The only closure I could point to came from the seeded fixture.

That distinction is familiar from my data-quality work. A reconciliation tells me what changed between two snapshots. Before I rely on the change, I want to see what the source says about the specific record. JS2 gave me another reason to be careful. An HTTP 200 with an empty jobs list looked successful to the loop until I checked what it actually returned.

For JS5, I approved the December 11 board capture and the separate lookups for remembered Greenhouse postings. I want to see whether an exact posting endpoint returns a 404 and whether a listed control returns the matching ID. For Linear, the evidence I have planned is the dated board listing. I’ll keep any conclusion within what that source shows.

My JS4 Terminal checks are in `48d33602`. The R3 and R4 approval is in `5d399c86`. In the run record available for this entry, the pre-run prediction and live results are still pending.

## Entry 2 · The postings that looked relevant at first · 11 December 2026

I kept the Security Data Engineer and RL Research Engineer roles because the descriptions showed actual pipeline or ML systems work. I skipped the molecular design and chip design roles because I couldn’t map their core work to the persona’s profile. The filter kept both of those skips, and the later checks escalated them on sponsorship. The difficult part was reading the eval result correctly. It showed zero false keeps and zero false skips, but four postings were still escalated. I had put two on each side. I need to see what happened to those four before I decide how well the shortlist worked. Evidence in `cc489cd7` and `c5e3ac19`.

## Entry 3 · Cutting the first batch down to one · 11 December 2026

I approved the first batch of eight and got `ESCALATED` back. Seven postings had qualified sponsorship wording, so my approval didn’t clear the batch. I asked for a smaller proposal and approved the one Databricks role after acknowledging that its sponsorship status was unknown. I then tried the refusal command with the same decision ID. It rejected the reuse. That made the sequence clear to me. The receipt belongs to one decision on one proposal, and I can trace exactly which decision produced the list. Evidence in `46f7898e`.

## Entry 4 · Finding the wrong posting inside the right file · 11 December 2026

The filename and request URL both included `8546367002`. The mismatch only became clear when I looked inside the saved response and saw `8324875002`. I kept the planted batch on hold. For the recovery, I checked the genuine R5 response against the expected ID, checked the new fingerprint, and recorded a fresh approval. I’ll carry forward the habit of checking the ID inside the response whenever I rely on a lookup. Evidence in `da8f6260`, `63ef166f`, and `2fc886d6`.

## Entry 5 · Getting the wording right in the report · 11 December 2026

The phrase I got stuck on was “live when it was approved.” The report had a successful lookup at 11:27:45 a.m. and my approval at 11:37:09 a.m. Both timestamps were correct. The wording implied we observed the posting at the moment I approved it. I put that in my audit predictions because I want the reviewer to check what each source supports in context, even when the numbers match. I’d write it as a successful lookup within the approval window and give both times. Evidence in `c19b2361`.
