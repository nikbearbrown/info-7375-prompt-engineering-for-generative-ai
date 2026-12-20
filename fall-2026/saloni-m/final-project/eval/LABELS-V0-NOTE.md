# Note on eval/labels-v0-snapshot-derived.csv

(Drafted by Claude from what happened on 2026-12-20; Saloni confirmed the choice to re-label.)

The first labels file (saved 2026-12-20 ~5:10 pm ET) was **not** labelled by hand from the live pages,
as eval/LABELING-RULE.md requires. Its notes repeat the evidence snapshot and the agent's own rule text
("Proposed: evidence snapshot API status 404", "Decision proposal: ... required 15-day slack"), and it
marks ginkgobioworks:5152834007 as not refusing sponsorship, although the live page says "We are unable
to sponsor or take over sponsorship of H-1B visas" (the same miss as the v1.0 extractor in the first
snapshot). Scored against the agent, it would mostly measure the agent against itself.

Claude noticed this when the dev evaluation ran, before any held-out run. I chose to re-label by hand.
The file is kept unchanged as a record. **It is not used by any evaluation.** Its dev result (PASS, 0 unsafe, open 20/20,
refuses 19/20) is in `evidence/raw/02-dev-evaluation-v0-labels-snapshot-derived.txt` and is not reported as a result.
The held-out set was not run on these labels.
