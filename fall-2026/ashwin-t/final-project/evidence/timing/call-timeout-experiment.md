# Experiment 1 — does the 300 s timeout bound a single blocking model call?

Measured 2026-12-17 against a local Ollama (`qwen2.5:7b`, Q4_K_M) on this Mac
(Darwin 25.6.0, Apple silicon), Python 3.15.3, stdlib only, `stream: false`,
`temperature 0`, `seed 0`. Raw per-call records: `call-timeout-experiment.json`.

**Model thermal state.** Every call below ran against a **warm** model.
`load_duration` was 5.34 s on the first call of the session and 0.00–3.92 s on
every call after it. It never approached the 55.1 s cold-from-disk figure, so no
number here is inflated by a cold load. Where a sweep entry shows a few seconds of
`load_duration`, that is a warm re-attach, not a disk read.

---

## 0. Two corrections to the premise, before anything else

### 0.1 The 2904 s belongs to step 7, and step 7 SUCCEEDED

`agent/loop.py` stamps `step_record["at"] = now()` at the **start** of a step,
before `build_prompt`. `manifest.json` stamps each `tool_calls[i]["at"]` **after**
the model reply has been parsed. The two bracket the model call.

| | |
|---|---|
| step 7 started (`steps.json`) | `2026-12-16T23:54:08Z` |
| step 7's tool call stamped (`manifest.json`) | `2026-12-17T00:42:32Z` |
| ⇒ step 7's model call | **2904 s** |

Step 7's reply was a **valid** `read_logs{service: api, since: …09:02:00Z, until:
…09:04:00Z}` and it added 50 evidence records. The first noop, step 8, took
**884 s**. The per-step durations are therefore 9, 6, 8, 9, 11, 16, **2904**,
**884**, 64, 71, 62 s — the 2904 s sits on a *successful* step.

### 0.2 The timeout did not fail. The clock stopped.

The hypothesis under test was "a socket timeout applies per blocking read, so an
early trickle of bytes defeats it." **Both halves are false here**, measured below.
The real mechanism is that the machine was asleep.

---

## Q1 — does `urlopen(..., timeout=T)` abort a longer Ollama call? **Yes.**

First established the baseline: short prompt, `num_ctx 8192`, `num_predict 1024`
→ **30.683 s** wall, `prompt_eval_count` 43, `eval_count` 601, `done_reason` stop.

Then the same call with `timeout=15`:

| | |
|---|---|
| wall clock | **15.016 s** |
| exception | **`TimeoutError: timed out`** |

The timeout fires, on time, to the millisecond. `agent/model.py`'s
`_classify_transport_error` maps this to `kind="timeout"`. A genuine 2904 s
blocking call under a 300 s timeout is therefore **impossible** — it would have
raised at 300 s.

## Q2 — when does the first response byte arrive? **At the very end.**

Raw `socket` POST to `/api/generate`, logging the arrival time of every chunk:

| | |
|---|---|
| time to first response byte | **30.828 s** |
| total wall | **30.828 s** |
| chunks received | 2 (both at t=30.828) |
| max inter-chunk gap | 0.000 s |
| bytes | 6279 |

First bytes on the wire: `HTTP/1.1 200 OK … Transfer-Encoding: chunked` followed
immediately by the complete JSON body. **Ollama with `stream: false` sends nothing
at all — not even response headers — until generation is finished.** There is no
trickle. The per-operation socket timeout is therefore *not* defeated; it covers
the whole call in practice, because the whole call is one blocking `recv`.

## The actual cause: system sleep freezes the clock the timeout is measured against

Two independent measurements.

**(a) Python's monotonic clock does not advance during sleep on this Mac.**

| | |
|---|---|
| wall clock elapsed since `kern.boottime` | 4,835,362.4 s |
| `time.monotonic()` | 1,878,047.2 s |
| **monotonic behind wall clock** | **2,957,315 s (821.5 h)** |

Python enforces socket timeouts against this clock. While the system sleeps it does
not tick, so no amount of wall-clock time can expire a socket deadline.

**(b) The machine was asleep during exactly the two slow steps.** `pmset -g log`
over the run window (18:53:09–20:01:29 EST = 23:53:09Z–01:01:29Z), on **battery at
22–24 %**:

```
19:05:04  DarkWake from Deep Idle   (BATT 24%)   <- inside step 7's 2904 s
19:05:52  DarkWake from Deep Idle   (BATT 23%)
19:24:24  DarkWake from Deep Idle   (BATT 23%)
19:42:19  DarkWake from Deep Idle   (BATT 23%)   <- step 7 returns 13 s later, 19:42:32
19:42:31  DarkWake from Deep Idle   (BATT 23%)   <- inside step 8's 884 s
19:54:45  DarkWake from Deep Idle   (BATT 23%)
19:55:38  DarkWake from Deep Idle   (BATT 22%)
19:56:27  DarkWake from Deep Idle   (BATT 22%)
19:57:04  Wake: DarkWake to FullWake ... due to UserActivity  <- step 8 returns 12 s later, 19:57:16
```

Each slow step ends within ~13 s of a wake event. Steps 9–12, after the user woke
the machine at 19:57:04, took 64, 71, 62 s — ordinary. The pattern is unambiguous.

## Q3 — wall clock as a function of input size (`num_ctx 32768`, `num_predict 1024`, temp 0, seed 0)

Prompts are real `build_prompt` output padded with real evidence lines.

| input chars | wall s | prompt_eval_count | eval_count | load s | prompt_eval s | eval s |
|---|---|---|---|---|---|---|
| 5,000 | 14.2 | 1,896 | 65 | 2.89 | 8.05 | 3.18 |
| 20,000 | 43.7 | 8,440 | 66 | 0.02 | 40.23 | 3.33 |
| 40,000 | 108.0 | 17,116 | 66 | 0.01 | 103.48 | 4.26 |
| 70,000 | 131.1 | 30,142 | 83 | 0.01 | 125.29 | 5.63 |

Observations:

* **Prompt evaluation dominates**: 96 % of wall time at 70k chars. Rate degrades
  from 235 tok/s at 1.9k tokens to 165 tok/s at 17k tokens.
* **`eval_count` never exceeds 83.** No call came near `num_predict=1024`.
  A degenerate run-to-the-limit generation did **not** happen in this prompt family.
  (A free-form prose prompt at `num_predict 1024` generates 601 tokens in 30.6 s,
  i.e. ~19.6 tok/s; reaching 2904 s by generation alone would need ~57,000 output
  tokens, which `num_predict` makes impossible.)
* **The real step-7 prompt, re-sent**: 18,304 chars, `num_ctx 8192`,
  `prompt_eval_count` 7,623, `eval_count` 119 → **45.8 s wall**, and it produced
  byte-for-byte the same decision as the live run
  (`read_logs{api, 2026-11-03T09:02:00Z … 09:04:00Z}`).

**So: 2904 s is not explicable by input size, by model reload, or by a runaway
generation. The call needed ~46 s of compute; the remaining ~2858 s was the
machine asleep.** Same for step 8: ~69 s of compute measured, 884 s observed.

## Q4 — what timeout value would be needed, and is a wall-clock deadline required?

* **A socket timeout is not the right instrument, at any value.** It is enforced
  against `time.monotonic()`, which this measurement shows is frozen across system
  sleep. No value of `OLLAMA_DEFAULT_TIMEOUT_S` — 300, 600, 60 — would have fired
  during steps 7 and 8, because zero monotonic seconds elapsed while the Mac slept.
* **A wall-clock deadline enforced by the caller is required** if the goal is
  "no step may consume more than N minutes of wall clock." It must be computed from
  `time.time()` (or `CLOCK_REALTIME`), not `time.monotonic()`, and checked by the
  caller — not handed to `urlopen`. The loop's existing `time_budget_s` has the same
  defect: `clock()` at `agent/loop.py:434` must be audited for the same reason.
* **For compute alone, 300 s is roughly right but tight.** The largest prompt
  measured (70k chars / 30k tokens) took 131 s warm. Add a 55 s cold load and a
  fuller generation and a single legitimate call can plausibly reach ~200 s. A
  compute-side ceiling of **600 s** leaves headroom without hiding a hang.
* **Not implemented here.** This is a measurement note only.
