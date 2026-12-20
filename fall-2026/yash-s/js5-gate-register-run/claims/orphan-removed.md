# The orphan claim I removed

*Plan G11 and the brief: "show one orphan claim you removed." Drafted by Claude Code on 2026-12-13. The orphan was included **on purpose**, in a draft, so the check could be shown catching it.*

## Before

The draft sentence ([`before/evidence-excerpt.before.md`](before/evidence-excerpt.before.md)):

> The gate added both postings I approved to my shortlist [C14], and every shortlisted job is live [C99].

In the draft graph ([`before/claim-graph.before.json`](before/claim-graph.before.json)), C99 "Every shortlisted job is live" is marked `supported`, with **no record**.

The checker on the draft ([`check-before-orphan.txt`](../checks/claim-graph-2026-12-13/check-before-orphan.txt)):

```text
FAIL  C99  ORPHAN: marked supported but no record supports it: Every shortlisted job is live.
39 claims (35 supported, 4 marked unsupported), 2 citations in 1 documents, 1 FAIL
exit code: 1
```

## Why no record can support it

- **The only liveness record is from the moment of adding.** The gate checked each posting once, at 19:50 ET on December 12, and found both in their boards' fresh listings ([`shortlist/approved.v1.json`](../shortlist/approved.v1.json), `p7`).
- **No later check exists.** "Is live" is a claim about now, and postings disappear: the same run found 52 Anthropic postings gone from the listing since December 6 [C04].
- **Rewording would not fix it.** No record in this project says the two postings are live at any later time.

## After

- **C99 is removed** from the graph and from the report.
- **The narrower claim the record does support is C16:** *"Both shortlisted postings were in their boards' fresh listings when the gate added them (2026-12-13T00:50:48Z, 19:50 ET on December 12). Nothing has checked them since."*
- **The checker on the final graph and report:** [`check-after.txt`](../checks/claim-graph-2026-12-13/check-after.txt), 0 FAIL.
