# 08 — Artifact

What an approval actually produces, and why it is so small.

## The artifact

`out/apply_later.md`. A markdown table: score, title, the location **as the board states
it**, and a link. Nothing else. It is written by `approval/gate.py` inside the
`APPROVED` branch and by nothing else in this folder.

```
| score | title | location as the board states it | link |
```

## Why it is a list of links and not an application

Because every step past "a person opens this link" is judgement, and because the
agent's own evidence says it is not qualified to take those steps. For each of the four
postings in the proposal, the agent reports `pay: insufficient`,
`still_live: insufficient` and `work_authorization: insufficient`. An agent that does
not know what a job pays, whether it still exists, or whether the candidate may legally
hold it has no business writing to anyone about it.

## Why the location column says "as the board states it"

Because that is all the column is. It is a string the board returned. It is not a claim
that the posting is in a place the persona can work, and after the evaluation set it
cannot be read as one: the gate that would have made it such a claim never ran. The
wording was chosen for the review sheet first, then carried into the artifact, because
"location" with no qualifier is the kind of column header that quietly becomes a claim.

## What is deliberately absent

| absent | why |
|---|---|
| a "recommended" or "best match" marker | the score is an arithmetic sum over signal words. Ranking is already more than it supports |
| a deadline or "posted N days ago" | the corpus is a snapshot of 2026-11-11. Any freshness figure would be computed against the wrong clock |
| pay | `insufficient` for every item. JS4's amendment A12 exists because the previous version reported `$275` from a sentence about $275 billion in spend |
| a draft cover letter or message | the never-list, and nothing in this folder can send one anyway. A draft that exists is a draft that can be sent by accident |
| anything about the people who wrote the postings | [`02 — data boundary`](02-data-boundary.md) |

## The honest limit of the artifact

A person who opens `out/apply_later.md` sees four plausible links and has no way, from
that file, to know that two of them were in Stockholm and London before the proposal was
narrowed, or that the check which should have caught them never ran. The artifact carries
no provenance. Everything in this packet is what stands in for it, which only works for a
reader who has the repository — and the artifact is the thing most likely to be read
alone.

That is the strongest argument in this packet for narrowing the proposal rather than
annotating it. A caveat in a document nobody opens is not a control.

## Links out of this document

- `../approval/gate.py` — contains `location as the board states it`
- `02-data-boundary.md` — contains `What is outside, and stays outside`
- `../REGISTER.md` — contains `never apply to a posting`
