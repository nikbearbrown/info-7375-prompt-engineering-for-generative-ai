# Correction: the baseline did not cite nothing

**Raised by Ashwin, 2026-12-18.** Measured with
[`scripts/citation_ladder.py`](../scripts/citation_ladder.py). Nothing in
`results/` was edited; every original output is on disk as it was written.

---

## 1. The statement that was wrong

[`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md) said of the experiment-B baseline arm:

> Given identical evidence, the single-prompt baseline produced more diagnoses than the agent — and
> cited nothing, in any run, not once. Its outputs are assertions.

The sentence is built on a true number and a false reading of it. The number
is `claims: 0`. The reading is *the baseline pointed at nothing in the
evidence*, and that is not what happened.

**All eleven** experiment-B baseline responses carry a non-empty `evidence`
array of strings lifted out of the bundle they were shown. Ashwin's report
said at least seven; the measured figure is eleven of eleven.

## 2. Why the record says `claims: []`

[`eval/baseline.py:1464`](../eval/baseline.py) hard-codes it, and that is
correct rather than an oversight. In this project a **claim** is an assertion
plus a `cites` list of record ids that `agent.checker.verify()` can resolve
against the frozen evidence. The baseline emits no record ids, so it has no
claims, and the record says so alongside `citations_checked: false` and a
note reading *"Citation validity is UNCHECKED for this arm, which is not the
same as valid."*

The defect was never in the field. It was in the prose, which turned a
statement about **structure** into a statement about **behaviour**.

## 3. Four things, measured separately

| | what it is | who can check it |
|---|---|---|
| **L1 quotation** | a string the model reproduced from the evidence, carrying no identifier | nobody — there is nothing to resolve |
| **L2 structured citation** | an assertion plus `cites: ["ev-0054"]` | a machine can look it up |
| **L3 verified citation** | L2, resolved by `agent.checker.verify()`: the record exists and the quoted span is in it | `agent/checker.py` |
| **L4 human-assessed support** | whether the cited record actually *supports* the claim | a person, against [`eval/RUBRIC.md`](../eval/RUBRIC.md) |

L3 does not imply L4 and never has — CONTRACT §2.2, the three numbers are
never merged. A citation can resolve perfectly to a record that supports
nothing. L1 implies neither of them.

### Experiment B, baseline arm

```
scenario                       quote  dist verbat  unesc  none   L2   L3   L4  parsed
bad-config-deploy-01             167     1      1      0     0    0    0    -  NO
bad-config-deploy-02               7     6      6      0     0    0    0    -  NO
dependency-timeout-01              3     3      3      0     0    0    0    -  NO
exhausted-connection-pool-01       2     2      2      0     0    0    0    -  yes
exhausted-connection-pool-02      10     1      1      0     0    0    0    -  yes
gc-pause-01                        4     4      4      0     0    0    0    -  yes
queue-backlog-01                   2     2      1      1     0    0    0    -  yes
queue-backlog-03                   3     3      2      0     1    0    0    -  yes
slow-query-01                    252     1      1      0     0    0    0    -  NO    *prompt truncated
stale-cache-01                     3     3      3      0     0    0    0    -  yes
stale-cache-02                     1     1      1      0     0    0    0    -  yes
total                            454    27     25      1     1    0    0    -
```

`verbat` = occurs verbatim in the bytes that arm was given. `unesc` = occurs
once JSON string escaping is undone; the logs are JSON lines, so
`Unrecognized field "discount_tier"` is stored with the inner quotes escaped
and a model that quotes it *correctly* does not match the raw bytes. Counting
that against the model would be a defect in the measuring script reported as
a defect in the model, so the two are separated.

### The corrected sentences

- **"0 claims"** — true, and it stays. No baseline response in either
  experiment produced a structured citation.
- **"produced any citation at all: 0 runs"** — true at L2, L3 and L4.
  **False at L1**, where it is 11 of 11.
- **"cited nothing, in any run, not once"** — **wrong**, and replaced.
- **"Its outputs are assertions"** — **wrong as stated**. Its outputs are
  assertions plus unaddressed quotations. The distinction matters because an
  unaddressed quotation is the thing a citation discipline is *for*: a reader
  cannot tell, without re-reading the whole bundle, whether `"heap usage
  sampled"` came from the evidence or from the model.

## 4. The one quotation that is not in the evidence

`queue-backlog-03` quoted **`worker heartbeat queue depth increased`**. The
log holds:

```
{"ts": "2026-12-06T18:04:35Z", "level": "info", "service": "worker",
 "msg": "worker heartbeat", "fields": {"queue.depth": 50}}
```

The model glued a message to a field name and added a word — *increased* —
that appears nowhere. The two sampled depths in that file go 50 then 6, so
the added word may also point the wrong way; whether it does is a reading of
the evidence and belongs to the human scoring pass, not here.

One fabricated-looking quotation in 27 is not an alarming rate. The point is
that **nothing in the pipeline could have caught it.** It is a plain string
in a free-text array: no id to resolve, no span to match, no checker that
runs. The agent arm's equivalent mistake would be a `cites: ["ev-0099"]`
pointing at a record that does not exist, and `agent.checker.verify()`
refuses that in code. That asymmetry is the argument of the project, and it
is better evidence for it than "the baseline cited nothing" ever was —
because it is true.

## 5. A second error found while checking the first

Four of the eleven records carry `diagnosis: null` with a `parse_failure`
whose reason **contradicts the raw text beside it**:

| scenario | stored reason | what actually happened |
|---|---|---|
| `bad-config-deploy-02` | *"a JSON object was present but carried no 'diagnosis' key"* | the first key **is** `"diagnosis"`. The object never parsed — a key was placed inside the `evidence` array — so no key was ever read |
| `dependency-timeout-01` | same | same |
| `bad-config-deploy-01` | *"the response was not the JSON object the prompt asked for (began `{"diagnosis": …`)"* | it began as exactly that object and was cut off before closing: a repetition loop emitted the same string 167 times until `num_predict` ran out |
| `slow-query-01` | same | same, 252 repetitions |

`diagnosis: null` is **right** in all four — a response that did not finish
parsing was not read, and guessing at its content would be inventing an
answer. Only the reason strings were wrong, and a reason a reader can
disprove by glancing at the next field is worse than none: it invites the
conclusion that the model produced nothing.

`eval/baseline.py` now distinguishes *did not parse*, *parsed but no key*,
*cut off before closing*, and *not that kind of response at all* (**C-020**).
**The four preserved records still carry the old messages** and are not
edited. `tests/test_baseline.py::TestAParseFailureSaysWhatActuallyFailed`
pins the new wording and asserts that every stored `diagnosis` still
reproduces exactly — the fix moved reason strings and no answers.

### What this does to the reported count

`eval/DEV-RESULTS.md` said the experiment-B baseline **produced a diagnosis
in 7 runs**. Recounted:

| | |
|---|---|
| emitted a `diagnosis` string in the raw response | **11 of 11** |
| …of which an explicit abstention (*"I don't know yet"*) | 1 |
| the harness could parse and score | **7** |
| …of which that same abstention | 1 |
| **scored as a substantive diagnosis** | **6** |
| lost to malformed or unfinished JSON | 4 |

The published 7 counted `queue-backlog-03`'s abstention as a diagnosis. The
honest figures are **6 substantive, 1 abstention, 4 unparseable**, and the
4 are a finding about the arm rather than a gap in it: a single-prompt arm
emitted unreadable JSON in 36% of runs, three times by looping on one string
until the token budget ran out. The agent arm, which parses and re-prompts
inside its loop, did not do this once.

## 6. What none of this changes

Citation validity, claim support and diagnosis accuracy are still three
numbers and are still never merged. No baseline response at any level above
L1 exists to compare against the agent's. **No agent number moves**, and no
claim here is a claim about whether any diagnosis is *correct* — L4 is unrun
for every arm, and it is scored by a person.
