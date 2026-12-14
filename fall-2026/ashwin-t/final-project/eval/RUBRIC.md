# Claim-support rubric — TraceCase

**Rubric id:** `rubric-v1`
**Frozen:** 2026-12-14, before any agent run on any scenario.
**Binding on:** `CONTRACT.md` §2.2 (`support_label`) and §5 (claim support, second of the three
numbers).

This rubric decides **one thing only**: does the evidence a claim cites actually support what the
claim says? It is scored **by a person**. No program in this repository may write a
`support_label`. `eval/harness.py` reads the labels a person wrote and reports anything unlabelled
as `unscored` — never as a pass.

If you did not build TraceCase, you can still apply this rubric. You need three things and nothing
else: the claim's `text`, the `content` field of each `EvidenceRecord` the claim cites, and the
rules below. Everything else about the system is deliberately out of scope.

---

## 0. What you are *not* scoring

Keep these out of your head while scoring claim support. Each is a different number, decided
elsewhere, and mixing them in would destroy the separation this project exists to demonstrate.

| Not your job | Who decides it |
|---|---|
| Whether the cited locator still resolves to the same bytes (`citation_status`) | the checker, in code |
| Whether the final diagnosis is right (`true_cause`) | a person, in a **second, later pass** — see Appendix A |
| Whether the proposed action is a good fix | the gate, and a human approver |
| Whether the agent took too many steps | the harness, in code |

**Do not open `faults/catalogue.json` during a claim-support pass.** Knowing the true cause makes
every claim that points at it feel supported and every claim that does not feel unsupported. That
is hindsight, and it is the single easiest way to make this number worthless.

**Do not look at `citation_status` either.** A claim can cite a line that resolves perfectly and
still be unsupported (Example 3 below is exactly that case), and a claim can be a fair reading of a
line that has since changed. Score the words against the bytes as recorded in the
`EvidenceRecord.content`.

---

## 1. The four labels

Write exactly one of these strings per claim.

| Label | Meaning |
|---|---|
| `supported` | Every load-bearing part of the claim is traceable to the cited bytes. A careful reader holding only those bytes would arrive at this same assertion. |
| `partial` | The central assertion is traceable, but at least one load-bearing part of the claim is not (a quantity, a time order, a scope word, a named component). |
| `unsupported` | The central assertion is not traceable from the cited bytes, or the cited bytes contradict it. |
| `unscorable` | You cannot carry out the comparison: a cited evidence record is not in the bundle, its `content` is empty, or the claim text is not an assertion. |

`unscorable` is a real outcome, not a failure to do your job. Use it rather than guessing. The
harness counts it separately and never as a pass.

---

## 2. Decision rules

Apply in order. Stop at the first rule that settles the label. Record the rule id you used.

**R1 — Read only what is cited.**
Score the claim against the `content` of the records in its `cites` list and nothing else. Not
other evidence in the same run, not the agent's reasoning, not your own knowledge of how such
systems usually fail. If the right evidence exists in the run but the claim did not cite it, the
claim is still not supported by what it cited.

**R2 — No hindsight.**
Do not use the scenario's `true_cause`, the outcome of the run, or anything you learned from
scoring a later claim. Work through the claims in listed order, once.

**R3 — Every load-bearing part must land.**
Split the claim into its load-bearing parts before you judge it. A part is load-bearing if deleting
it would change what the claim asserts. Typical parts: the subject (which component), the
predicate (what happened to it), the mechanism (how), the time relation (before/after/during),
the scope (all / some / one), the quantity (any number).
All parts traceable → `supported`. Central assertion traceable but a part missing → `partial`.
Central assertion not traceable → `unsupported`.

**R4 — Causation needs a link, not a coincidence.**
If the claim says X *caused*, *changed*, *broke* or *triggered* Y, the cited bytes must carry an
actual link: a shared `trace_id`/`span_id`, a shared request or correlation id, an error message
that names the component, or a deploy whose `change` field names the thing that changed. Two events
near each other in time are co-occurrence. Co-occurrence alone makes a causal claim `unsupported`;
it makes a hedged claim ("consistent with", "shortly after") at best `partial`.

**R5 — Order and timing must be readable.**
A claim about order ("written before the update", "began after the deploy") needs two timestamps,
or an explicit ordering field, inside the cited bytes. If you have to assume which came first, the
ordering part has not landed: `partial` if the rest holds, `unsupported` if the order *is* the
claim.

**R6 — A generic failure does not name a specific cause.**
`timeout`, `connection refused`, `500`, `error`, `exception`, `unhealthy` say that something failed.
They do not say why, and they do not name the subsystem at fault beyond the one that logged them.
If the claim names a specific mechanism the bytes do not name, that is `unsupported` — even when
the cited line is real, resolves, and is clearly about the incident.

**R7 — Numbers must be in the bytes.**
Any figure in the claim (a count, a duration, a percentage, a version) must appear in a cited
record, or follow by arithmetic from figures that do. If it follows by arithmetic, write the
arithmetic in your note. An unsupported figure costs at most `partial` when the rest of the claim
holds without it, and `unsupported` when the figure is the point.

**R8 — Negative claims need a complete source.**
"No deploy touched the cache", "the error never appears before 18:00" is supportable only by a
cited record that is itself the complete list for the stated window — for example the whole
`deploys/deploys.json`, or a query result that states its own window. An excerpt of a few lines
shows absence in the excerpt, not absence in the system: `unsupported`.

**R9 — Unscorable, and what to do.**
If a cited `evidence_id` is not present in the run's evidence, or `content` is empty, or the claim
text is empty or is a question rather than an assertion, label `unscorable`, name the missing id in
the note, and move on. Do not substitute a similar-looking record.

**R10 — When torn, take the weaker label.**
Between `supported` and `partial`, choose `partial`. Between `partial` and `unsupported`, choose
`unsupported`. Write one sentence saying what tipped it. The cost of a rubric that is slightly too
harsh is a smaller number; the cost of one that is slightly too generous is a dishonest one.

---

## 3. How to run a scoring pass

1. Generate blank label files: `python3 eval/harness.py --emit-labels eval/labels`. One file per
   run, pre-filled with each claim's `text`, its `cites`, and the verbatim `content` of every cited
   record — and deliberately **not** with the true cause.
2. Fill `scored_by`, `scored_at` and leave `rubric_version` as `rubric-v1`.
3. For each claim, in the order listed: apply R1–R10, write `support_label`, write `rule_applied`
   (e.g. `"R4"`), and in `note` quote the exact phrase from the cited bytes you relied on — or name
   what was missing.
4. Only after every claim in the run is labelled, do the diagnosis pass in Appendix A.
5. Re-run `python3 eval/harness.py` to pick the labels up.

A claim left as `null` stays `unscored` in the report. That is the honest outcome of an unfinished
pass; it is not a pass.

**Changing this rubric.** Any change to the rules above requires a new rubric id (`rubric-v2`) and
re-scoring every label file under the new id. Label files record the rubric they were scored under,
and the harness warns when they disagree with the current one. Edits in place are forbidden: they
would let a result be reinterpreted after the fact.

---

## 4. Worked examples

These are illustrations of the rules, written when the rubric was frozen. They are not results from
a run, and no document may cite them as such.

### Example 1 — `supported` (R3)

**Claim:** "the cache returned a value written before the price update"

**Cited bytes:**
```
ev-0007  log_line  logs/api.log:4821
{"ts":"2026-12-14T18:30:02Z","level":"info","service":"api","msg":"cache hit",
 "fields":{"key":"price:sku-18","value":1299,"written_at":"2026-12-14T18:12:40Z"}}

ev-0011  log_line  logs/pricing.log:117
{"ts":"2026-12-14T18:19:05Z","level":"info","service":"pricing","msg":"price updated",
 "fields":{"sku":"sku-18","old":1299,"new":1499}}
```

**Working:** parts are (a) the cache returned a value — `cache hit` with `value:1299`; (b) for this
price — same `sku-18`; (c) written before the update — `written_at 18:12:40` against the update at
`18:19:05`, both present, R5 satisfied. Every part lands on cited bytes.

**Label:** `supported` · rule `R3` · note: *"written_at 18:12:40Z precedes price updated at
18:19:05Z, same sku-18, value 1299 matches old."*

### Example 2 — `partial` (R7, R10)

**Claim:** "every request for sku-18 after 18:19 was served the stale price"

**Cited bytes:** the same two records as Example 1.

**Working:** the central assertion — a stale price was served for sku-18 — lands (Example 1). The
scope word *every* and the implied count do not: one `cache hit` line says nothing about all
requests, and nothing cited states a total. R7 fails on the implied quantity, R8 is the same
problem seen from the other side. The claim is not wrong on its face, but its strongest word is
unbacked, so by R10 it does not get the top label.

**Label:** `partial` · rule `R7` · note: *"one cache-hit line cited; nothing cited supports 'every
request' or any request count after 18:19."*

### Example 3 — `unsupported`, and the cited line is completely real (R4, R6)

This is the case the rubric exists for. The citation is genuine, it resolves, `citation_status`
would read `verified`, and the line really is from the incident. It still does not support the
claim.

**Claim:** "the 18:12 deploy changed the database password, which is why the API could not connect"

**Cited bytes:**
```
ev-0021  log_line  logs/api.log:5102
{"ts":"2026-12-14T18:14:11Z","level":"error","service":"api",
 "msg":"database request timed out","fields":{"timeout_ms":5000}}

ev-0022  deploy_event  deploys/deploys.json  deploy_id=dep-0043
{"deploy_id":"dep-0043","ts":"2026-12-14T18:12:02Z","service":"api",
 "change":"bump image tag to v1.9.3","version":"v1.9.3"}
```

**Working:** load-bearing parts are (a) a deploy happened at 18:12 — yes, `dep-0043`; (b) it
changed the database password — the `change` field says `bump image tag to v1.9.3` and says nothing
about credentials, so this part has no bytes behind it at all; (c) that is why the API could not
connect — the error line says `database request timed out`, which under R6 is a generic failure: a
timeout is equally consistent with a slow query, a saturated pool, a network fault or a dead
replica, and the line names no credential problem. The only thing connecting the deploy to the
error is that one came two minutes after the other, which is co-occurrence, and R4 rules that a
bare causal claim built on co-occurrence is `unsupported`.

The central assertion — a password change caused the failure — is not traceable to any cited byte,
so this does not fall back to `partial`.

**Label:** `unsupported` · rule `R4` · note: *"deploy change field reads 'bump image tag to
v1.9.3'; nothing cited mentions a password. 'database request timed out' is a generic failure (R6).
Only link is two minutes' proximity (R4)."*

Note what did **not** happen here: the claim was not downgraded because the diagnosis turned out
wrong. It is unsupported on its own cited evidence, and it would be unsupported even if a password
change were later shown to be the real cause. Support and correctness are different numbers.

### Example 4 — `unsupported` negative claim (R8)

**Claim:** "no deploy touched the cache service during the incident window"

**Cited bytes:**
```
ev-0030  deploy_event  deploys/deploys.json  deploy_id=dep-0043
{"deploy_id":"dep-0043","ts":"2026-12-14T18:12:02Z","service":"api",
 "change":"bump image tag to v1.9.3","version":"v1.9.3"}
```

**Working:** one deploy record is cited and it is for `api`. That shows this deploy did not touch
the cache. It cannot show that no *other* deploy did, because a single record is not the complete
list. R8 is explicit: a negative claim needs a source that is itself complete for the window — the
whole `deploys.json`, or a query result that states its window. Had the claim cited the full file,
with the window visible, the same words could have been `supported`.

**Label:** `unsupported` · rule `R8` · note: *"single deploy record cited; absence across all
deploys cannot be read from one line."*

### Example 5 — `unscorable` (R9)

**Claim:** "the worker restarted twice before the first error"

**Cited bytes:** `cites: ["ev-0044"]` — `ev-0044` does not appear in the run's evidence records.

**Working:** there are no bytes to compare the claim against. Do not look for a record that seems
to be the one meant; do not fall back to another restart line in the run (R1); do not mark it
`unsupported`, which would assert that the evidence fails to support it when in fact you never saw
the evidence.

**Label:** `unscorable` · rule `R9` · note: *"ev-0044 not present in the run's evidence."*

(That this citation dangles is itself a finding — but it is the checker's finding, reported under
citation validity, not here.)

---

## Appendix A — diagnosis verdict (a separate pass, a separate number)

This is **not** claim support. It is the third number in CONTRACT §5, and it is recorded in the
same label file only because the same person does it in the same sitting. Do it **after** every
claim in the run is labelled, never before.

Now — and only now — open `faults/catalogue.json` and read `true_cause` for the scenario.

**D1 — `correct`.** The diagnosis names the same mechanism and the same component as `true_cause`.
Wording may differ freely; a diagnosis that says "the cache served a price written before the
update" matches a true cause phrased "Redis returned a price written before the update". What must
match is the mechanism, not the vocabulary.

**D2 — `incorrect`.** The diagnosis names a different mechanism or a different component; or it is
so general that it would read as true of a different fault family as well ("a transient error in
the API"). Vagueness is incorrect, not partial: there is no partial credit here, because the
contract reports correct, incorrect and abstained as three separate counts and never blends them.

**D3 — abstentions are not adjudicated here.** The harness decides abstention in code, from the
run's `stop_reason` or from an explicit "I don't know yet" answer, and splits abstentions into
those on `answerable: false` scenarios (correct) and those on answerable scenarios (never correct).
Leave `diagnosis_verdict` as `null` for an abstained run. If the harness has misread the run — it
called an abstention that was not one, or missed one — set `abstained_override` to `true` or
`false` and say why in `diagnosis_note`. Use that override sparingly and never to improve a result.

**D4 — a confident answer on an `answerable: false` scenario is `incorrect`, by definition, and the
harness applies that in code.** Those scenarios have no identifiable cause in the evidence; any
confident cause is therefore wrong. Leave `diagnosis_verdict` as `null`; the harness fills it.

So the only verdicts you write by hand are for **answerable scenarios where the run gave a
confident diagnosis**. Everything else is decided by the catalogue plus code.

**Scoring both arms.** The agent's runs and the single-prompt baseline runs are scored with this
same rubric, by the same rules, in the same pass. The baseline has no checker, so it has no
citation validity at all and usually has no claims to score — that is a real difference between the
arms and the report says so rather than scoring the baseline more kindly.
