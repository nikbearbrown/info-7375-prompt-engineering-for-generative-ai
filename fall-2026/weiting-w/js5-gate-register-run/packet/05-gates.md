# 05 — Gates

Every gate in the chain, from the first assignment to this one, and what each is
actually doing. The point of collecting them in one table is that they look like a
defence in depth and are not.

| gate | from | what it checks | where it lives | does it run for the proposal's postings? |
|---|---|---|---|---|
| `G1_title_block` | JS2's R-v3 | the title contains no blocked seniority word | `../../js3-filter-tool-score/inherited/rule.py` | yes — 302 of 452 postings stopped here |
| `G2_discipline` | JS2's R-v3 | the posting is in a technical discipline | same | yes — 113 stopped here |
| `G3_job_family` | JS3's A1 | the family is not on the denylist | `../../js3-filter-tool-score/jobfilter/gates.py` | yes |
| `G4_location` | JS2's R-v3 | a phrase from `locations_ok` occurs in the location | `../../js3-filter-tool-score/inherited/rule.py` | **no. Never, for any of the four** |
| the score threshold | JS3's S-v5 | the body scores at or above the shortlist threshold | `../../js3-filter-tool-score/jobfilter/score.py` | yes |
| the human gate | JS4 | a person read the run report before the run continued | `../../js4-plan-evidence-memory/plan/runner.py` | yes, at step `H1` |
| P1–P8 | JS5 | an approval is well-formed, from an allowed name, bound to this exact proposal, unexpired, unspent, and inside the attention budget | `../approval/gate.py` | yes |

## The row that is a hole

`G4_location` is implemented, correct, and tested. `tests/test_findings.py::test_the_location_gate_does_work_when_it_is_actually_asked` shows it refusing Berlin when it is
asked. It is never asked, for any posting whose job family fails `G3`, because the
inherited rule stops at the first failing gate and JS3's amendment A1 overrides the whole
verdict in exactly that case:

```python
verdict = inherited_rule.judge(posting.for_rule(), persona)
if verdict["verdict"] != "relevant" and verdict["gate_failed"] != "G3_job_family":
    return Decision(..., bucket=GATED, ...)
```

A1 was written to stop an allow-list of three job families from dropping good postings.
It did that. It also, silently, stopped the location check from running for every
posting it rescued. Nothing in JS3's amendment record predicted that, and nothing in
JS3's tests caught it, because the tests checked that A1's intended postings got through
and not what else came with them.

## What the gates do and do not add up to

Seven gates, and the property a reader would take from the table — *a posting the
persona cannot work in cannot be shortlisted* — does not hold.

An earlier version of this paragraph said "three of the seven never ran", which the
table two paragraphs above contradicts: it marks exactly **one**, `G4_location`, as not
running. A read-only review (finding 13) caught the disagreement. One is the number,
and one is enough: it is the only gate in the chain that reads the location, and the
property above is entirely about location.

The row for P1–P8 in that table says "yes" and that was also wrong when written: the
gate had not been run against any approval at that point. It is accurate once the
supervised run has happened and `approval/spent.jsonl` exists; until then read it as
"yes, for the proposal, once the run has happened".

What actually stopped the Berlin posting in my fool-the-agent run was the score
threshold, which is not a gate at all and was never designed to carry that weight.

A chain of checks is only as strong as the weakest reachable one, and reachability is
not visible in a list of checks. This is the part of the packet I would show someone
before showing them the gate.

## Links out of this document

- `../../js3-filter-tool-score/jobfilter/pipeline.py` — contains `!= "G3_job_family"`
- `../../js3-filter-tool-score/inherited/rule.py` — contains `GATE_ORDER`
- `../tests/test_findings.py` — contains
  `test_the_location_gate_does_work_when_it_is_actually_asked`
- `../../js4-plan-evidence-memory/plan/runner.py` — the runner that halts at the human gate
