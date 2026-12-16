# 01 — Brief

**What the agent is for.** Reading job boards is a task that is mechanical in the
middle and judgement at both ends. Choosing what counts as a relevant posting is
judgement. Deciding to apply is judgement. Fetching 452 postings, stripping their HTML,
matching them against a list of signal words and keeping a count is not, and doing it by
hand costs an evening a week and gets worse the more tired you are. The agent does the
middle.

**What it is not for.** It does not apply, write to anyone, or decide anything. Its
entire output is a list for a person to open. The one artifact an approval authorises is
`out/apply_later.md`, which is a markdown table of links.

**What JS5 adds.** Up to JS4 the shortlist was the end of the line — written to a file
that nothing read. JS5 makes it a proposal that is inert until a named person approves
that exact proposal, and then asks whether the proposal deserved approval. The answer
turned out to be no, and [10 — transfer reflection](10-transfer-reflection.md) is where
that lands.

**The one-sentence version of what went wrong.** The filter has a location gate. For
every posting in the proposal, the location gate never ran.

## Where this came from

| assignment | what it contributed | the file |
|---|---|---|
| JS1 | the contract: what the agent may claim, and a watch that captured a real board on 2026-10-31 | [`../../js1-contract-and-watch/CONTRACT.md`](../../js1-contract-and-watch/CONTRACT.md) |
| JS2 | the loop and the diff: a second capture on 2026-11-11, and the rule that a change must be shown, not asserted | [`../../js2-loop-tools-diff/GATE.md`](../../js2-loop-tools-diff/GATE.md) |
| JS3 | the filter, the gates G1–G4, the scoring scheme, and amendment A1, which is where this assignment's defect was introduced | [`../../js3-filter-tool-score/FILTER.md`](../../js3-filter-tool-score/FILTER.md) |
| JS4 | the plan as data, typed claims with a mandatory basis, abstention as a value, and the shortlist this proposal is made of | [`../../js4-plan-evidence-memory/PLAN.md`](../../js4-plan-evidence-memory/PLAN.md) |
| JS5 | the approval gate, the register, the controlled failure, and the decision | [`../APPROVAL.md`](../APPROVAL.md) |

## Links out of this document

Checked by `python3 -m packet.linkcheck`, which opens each target and confirms it
contains the text this document says it contains. A link is a claim.

- `../../js3-filter-tool-score/inherited/rule.py` — contains `GATE_ORDER`, the ordered
  tuple that makes the short-circuit possible
- `../../js3-filter-tool-score/jobfilter/pipeline.py` — contains
  `!= "G3_job_family"`, the override that lets a G3 failure through
- `../APPROVAL.md` — contains `The agent proposes a shortlist of job postings for a
  person to read. It proposes nothing else.`
