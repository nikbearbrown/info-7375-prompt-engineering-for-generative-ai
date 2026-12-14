# The tool evidence matrix

Four checks, run over two transcripts of the same tool server: the
honest one and one with a single planted error. PLAN.md 9.1 is why
there are two columns.

```
passes on both                      -> blind to this plant
fails on both                       -> broken
passes on honest, fails on planted  -> evidence
```

## The plant

planted/server.py wraps JS3's own result builder and adds 5 to the reported `total` and leaves the evidence trace untouched, so the claim no longer follows from the trace. Every other field is produced by JS3's code and is identical between the two transcripts.

## The matrix

| check | honest | planted | separates | examined | what it checks |
|---|---|---|---|---|---|
| `K1_recomputed_locally` | pass | fail | **yes** | 24 | the server's total equals this process's own score for the same text |
| `K2_trace_sums_to_claim` | pass | fail | **yes** | 24 | sum(evidence[].points) == total, and sum(per_signal.values()) == total |
| `K3_spans_are_quotable` | pass | pass | no | 24 | every evidence sentence is a verbatim substring of the posting, and contains the word it is offered for |
| `K4_refuses_what_it_should` | pass | pass | no | 5 | an extra argument, an empty body, a missing body, an unknown tool and an unimplemented method are each refused, with the reason the server claims |

**Verdict.** 2 of 4 checks separate the honest server from the planted one. The other 2 pass on both and are blind to this plant.

### What the blind checks tell you, and what they do not

These checks pass on both transcripts:

- `K3_spans_are_quotable` — every evidence sentence is a verbatim substring of the posting, and contains the word it is offered for
- `K4_refuses_what_it_should` — an extra argument, an empty body, a missing body, an unknown tool and an unimplemented method are each refused, with the reason the server claims

That is not a defect. A check that quotes spans back has nothing to
say about arithmetic, and a check on refusals has nothing to say
about either. What would be a defect is reporting four green rows
and calling it four checks on the number.

### Where a check is weaker than it reads

- `K3_spans_are_quotable` — JS3's server returns the sentence but not the character offsets, so containment is checkable only to sentence granularity. An offset check would be stronger and the wire format does not carry one.

### What the separating check actually saw

`K1_recomputed_locally` failed on 24 of 24 responses from the planted server. The first few:

```
{"posting": "ashby:f564dcf9-9390-4a3f-896f-8047a5086040", "server_total": 8, "local_total": 3}
{"posting": "ashby:4859cd5e-f2a9-44d7-81f7-8bfc0e62369f", "server_total": 8, "local_total": 3}
{"posting": "ashby:d1183b00-6590-4fe4-a585-28d84e578fe3", "server_total": 5, "local_total": 0}
{"posting": "ashby:f5b60cf1-c0ec-42c1-89db-ece853e998ab", "server_total": -1, "local_total": -6}
{"posting": "ashby:8fa367de-71ba-409e-befd-175a163acb1b", "server_total": 3, "local_total": -2}
```

`K2_trace_sums_to_claim` failed on 24 of 24 responses from the planted server. The first few:

```
{"posting": "ashby:f564dcf9-9390-4a3f-896f-8047a5086040", "claim": 8, "trace_sum": 3, "per_signal_sum": 3}
{"posting": "ashby:4859cd5e-f2a9-44d7-81f7-8bfc0e62369f", "claim": 8, "trace_sum": 3, "per_signal_sum": 3}
{"posting": "ashby:d1183b00-6590-4fe4-a585-28d84e578fe3", "claim": 5, "trace_sum": 0, "per_signal_sum": 0}
{"posting": "ashby:f5b60cf1-c0ec-42c1-89db-ece853e998ab", "claim": -1, "trace_sum": -6, "per_signal_sum": -6}
{"posting": "ashby:8fa367de-71ba-409e-befd-175a163acb1b", "claim": 3, "trace_sum": -2, "per_signal_sum": -2}
```

### The assignment's numbers, on a hand-written fixture

JS3's scorer runs from -6 to 8, so no real posting can produce a trace
of 42 against a claim of 99. `evidence/fixtures/handwritten-42-99.json` is a fixture I wrote by hand
to carry those literal numbers, and it says so in its own first field.

- trace sums to **42**, claim says **99**
- `K2_trace_sums_to_claim` over it: **fail** — the check catches it

This is a fixture, not a run. The planted server's real mismatch is at
this scorer's scale and is the one in the matrix above.

