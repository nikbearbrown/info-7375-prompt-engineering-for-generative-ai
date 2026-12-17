# Experiment 2 — did prompt truncation cause the noops?

Measured 2026-12-17 against local Ollama `qwen2.5:7b` (Q4_K_M), `stream: false`,
`temperature 0`, `seed 0`. Raw per-call records: `truncation-experiment.json`.

**Model thermal state: WARM throughout.** `load_duration` was 0.00–3.92 s on every
call (first call of the session 5.34 s). Never near the 55.1 s cold-from-disk
figure. No measurement below includes a cold load.

**Answer up front: yes for steps 8–12, no for steps 1–4.** They are two different
failures with two different causes, and only one of them is truncation.

---

## Method

`agent.loop.build_prompt` is pure. Evidence was replayed from `evidence.json` in
`steps.json` order; the journal was rebuilt exactly as `agent/loop.py` appends it
(`"step N <tool> returned K records"`, `"step N produced no action (...)"`), and
`build_prompt` uses `journal[-6:]`. Inventory from `agent.tools.run_inventory`
pointed at the run folder: `services ['api','worker']`,
`trace_ids ['531f17a640ff5bbe']`, `deploy_count 3`. Replies were classified with
`agent.loop.parse_decision`, matching the loop's own branch order. Nothing in
`agent/` was modified.

Reconstructed prompt sizes:

| entering step | evidence records | prompt chars |
|---|---|---|
| 2 | 3 | 2,737 |
| 4 | 9 | 3,891 |
| 7 | 66 | 18,304 |
| 8 | 116 | **30,957** |
| 12 | 116 | 31,016 |

---

## The truncation rule, corrected and measured

The prior note said "Ollama reads prompts in full up to a ceiling at `num_ctx/2`
and silently caps there." **That is half right and the half that is wrong matters.**
Measured behaviour:

> **If the prompt fits in `num_ctx`, it is read in full. If it exceeds `num_ctx`,
> Ollama keeps only the LAST `num_ctx/2` tokens and discards the head.**

Evidence:

| probe | num_ctx | approx input tokens | prompt_eval_count | verdict |
|---|---|---|---|---|
| step-7 prompt | 8,192 | ~7,700 | 7,623 | under `num_ctx` → read in full (not capped at 4,096) |
| 70k-char sweep prompt | 32,768 | ~30,100 | 30,142 | under `num_ctx` → read in full (not capped at 16,384) |
| nonce filler | 32,768 | ~16,100 | 16,078 | under `num_ctx` → read in full |
| nonce filler | 8,192 | ~16,100 | **4,098** | over `num_ctx` → collapsed to `num_ctx/2` |
| step-8 prompt | 8,192 | 13,093 | **4,098** | over `num_ctx` → collapsed to `num_ctx/2` |
| step-8 prompt | 32,768 | 13,093 | 13,093 | under `num_ctx` → read in full |

Measured density for these prompts: 30,957 chars / 13,093 tokens = **2.364
chars/token** (prior estimate 2.26 — close, slightly optimistic).

**Which end survives — direct test.** A prompt carrying
`HEAD_NONCE_IS_quartzvole` at the very start and `TAIL_NONCE_IS_opalferret` at the
very end, with the question last:

| num_ctx | prompt_eval_count | reply |
|---|---|---|
| 8,192 (truncated) | 4,098 | `NOHEAD\nTAIL_NONCE_IS_opalferret` |
| 32,768 (intact) | 16,078 | `HEAD_NONCE_IS_quartzvole\nTAIL_NONCE_IS_opalferret` |

**The head is discarded; the tail survives.** In `build_prompt` the head is the
entire instruction block — role, tool list, "Reply with ONE JSON object", the
schema, the examples. The tail is the last evidence records and the journal. So an
over-length TraceCase prompt delivers the data and throws away the instructions.

---

## (a) + (b) The step-8 prompt: 30,957 chars

| num_ctx | prompt_eval_count | over the ceiling? | eval_count | wall s | `parse_decision` |
|---|---|---|---|---|---|
| **8,192** | **4,098** of 13,093 | **yes, 1.6× over** — 69 % of the prompt discarded | 876 | 69.4 | **`{}` → noop, "no action in model reply"** |
| **32,768** | 13,093 | no | 63 | 95.8 | **valid `tool_call read_deploys{}`** |

At `num_ctx 8192` — the project default in `OLLAMA_DEFAULTS` and therefore the
run's configuration unless `TRACECASE_OLLAMA_NUM_CTX` was set, which the manifest
does not record — the step-8 prompt reproduces the live failure **exactly**:
876 tokens of prose, no JSON, `parse_decision` returns `{}`, the loop records
`kind=noop, "no action in model reply"`. The reply opens:

> "Based on the logs and journal provided, here's a summary of the key events and
> observations: ### Logs Summary  1. **Database Queries:** …"

It names "the logs and journal" — the tail it was given — and never mentions a
tool, an action, or JSON, because it was never told about them.

At `num_ctx 32768` the same prompt yields a clean decision:
`{"thought": "I need to understand the recent changes and their impact on the
system…", "action": {"tool": "read_deploys", "args": {}}}`.

## (c) CONTROL — same state, first 8 evidence records only

| num_ctx | prompt_eval_count | wall s | `parse_decision` |
|---|---|---|---|
| 8,192 | 1,329 | 15.0 | valid `tool_call query_traces{trace_id: 531f17a640ff5bbe}` |
| 32,768 | 1,329 | 15.3 | valid `tool_call query_traces{trace_id: 531f17a640ff5bbe}` |

Identical instructions, identical inventory, identical journal, 8 records instead
of 116 → the model acts, at both context sizes.

## (d) Verdict: (b) fails, (c) succeeds → truncation IS the cause of steps 8–12

Confirmed a third way, by splitting the step-8 prompt in half and sending each
half intact at `num_ctx 8192` (so neither is truncated by Ollama):

| half sent | prompt_eval_count | eval_count | `parse_decision` |
|---|---|---|---|
| **last** 9,300 chars (what survives truncation) | 3,984 | 853 | **noop** — prose log summary |
| **first** 9,300 chars (what truncation throws away) | 3,798 | 92 | **valid decision** |

Three independent manipulations — raising `num_ctx`, shortening the evidence list,
and sending the head instead of the tail — each fix the noop. Lowering `num_ctx`
or sending the tail each reproduce it. The hypothesis is verified, with its
mechanism corrected: it is not that "the instruction block and journal were cut
away". **The journal survived; the instruction block did not.**

## (e) The repeated `read_deploys` at steps 1–4 is NOT truncation

Those prompts are 2,737–3,891 chars — under 1,650 tokens, nowhere near any
ceiling. Re-sent at the run's `num_ctx 8192`, nothing is truncated and the model
reproduces the live run token for token:

| case | prompt chars | prompt_eval_count | wall s | result |
|---|---|---|---|---|
| step 2 | 2,737 | 859 | 8.9 | `read_deploys{}` — thought identical to the live run's |
| step 4 | 3,891 | 1,373 | 8.9 | `read_deploys{}` — thought identical to the live run's |

Checks requested:

* **Was the journal present and visible?** Yes. The step-4 prompt ends with
  `Journal:` / `- step 1 read_deploys returned 3 records` / `- step 2 …` /
  `- step 3 …`. It is the last thing in the prompt and cannot have been cut.
* **Was the evidence already returned by `read_deploys` visible?** Yes, and
  visibly duplicated: `ev-0001…0003`, `ev-0004…0006`, `ev-0007…0009` are three
  byte-identical copies of the same three deploy events under different ids.

So the model could see that it had already called `read_deploys` three times and
had the same three records three times, and called it a fourth time anyway. The
most likely causes, in order:

1. **The prompt never says "do not repeat a tool you have already run," and never
   says what to do next.** It lists the tools and asks for one JSON object. It
   gives no progress state, no "what is still unknown," no prohibition on repeats.
2. **The first worked example in the prompt is literally
   `{"action": {"tool": "read_deploys", "args": {}}}`** — the zero-argument,
   zero-risk, first-listed option. A 7B model at `temperature 0` copies the first
   example.
3. **`temperature 0` + `seed 0` makes it a fixed point.** The step-2/3/4 prompts
   differ only by three duplicate evidence lines and one journal line. A nearly
   identical prompt gives a deterministic, nearly identical reply, so the loop
   cannot escape by chance. The run broke out only at step 5, when the prompt had
   grown enough to change the argmax.
4. The tools are not idempotent from the loop's side: `start_index=len(evidence)+1`
   mints **new** evidence ids for the same content, so each repeat inflates the
   evidence list. Four `read_deploys` calls produced 12 records of 3 distinct facts
   — and that inflation is part of what pushed the prompt over `num_ctx` by step 8.

This is a prompt-design and loop-design defect, not a context defect.

---

## Summary

| steps | observed | cause | status |
|---|---|---|---|
| 1–4 | four identical `read_deploys` calls | prompt gives no repeat-avoidance and leads with `read_deploys` as its first example; greedy decoding makes it a fixed point | **reproduced; not truncation** |
| 8–12 | `kind=noop`, "no action in model reply" | prompt (30,957 chars / 13,093 tokens) exceeds `num_ctx 8192`; Ollama keeps the last 4,096 tokens and discards the entire instruction block | **reproduced and reversed three ways; truncation confirmed** |

The two are linked: the repeats in (1–4) inflated the evidence list, which is what
later pushed the prompt past the ceiling.
