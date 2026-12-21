# Held-out attempt 1 — what happened, and why there is a second attempt

**Run:** 2026-12-18, 14:59–19:56 local (EST), under freeze `freeze-1-2026-12-18`.
**Runner:** `scripts/run_heldout.sh`, sha256 `e927f1ec7b536ec7f2a8bb093518dfc3114628fb1df50f84f4f972b2fb645e1b`.
**Outcome:** invalid as a measurement of the agent. Preserved in full and reported anyway.

Everything from this attempt is committed untouched in `a61e925e`, before any rerun
procedure existed. Nothing here was edited, deleted or re-run.

---

## 1. The claim this document withdraws

The first report of this run said the model was slow — "a median of 1022 seconds per
model call", a "42× slowdown" — and attributed it to CPU contention from an unrelated
automation running on the same machine.

**That figure was wrong and the attribution was unsupported.** 1022 s was wall-clock time
divided by the number of model calls. It averaged calls that completed together with calls
that never completed, and then reported the quotient as if it were inference latency. It is
not a latency. Ashwin caught it.

The real numbers were already on disk, in `steps.json`, recorded per call.

## 2. Successful calls were normal. Slightly faster than development.

`telemetry.latency_s` is wall-clock measured by the harness. `telemetry.total_duration_s`
is ollama's own report of how long it spent. For a call that runs on a waking machine the
two agree to within 0.1 s.

| | n | median | min | max |
|---|---|---|---|---|
| development A, successful calls | 66 | **26.15 s** | 4.83 | 33.51 |
| held-out attempt 1, successful calls | 12 | **23.51 s** | 8.04 | 191.10 |
| held-out attempt 1, excluding two that straddled a sleep | 10 | **23.26 s** | 8.04 | 32.04 |

Inference, when it ran, was not degraded at all. The two straddlers are visible as such
because the harness clock and ollama's clock disagree only for them:

| run | step | harness `latency_s` | ollama `total_duration_s` | gap |
|---|---|---|---|---|
| `held-bad-config-deploy-03-a1` | 7 | 191.10 s | 78.08 s | 113 s |
| `held-exhausted-connection-pool-03-a1` | 3 | 117.41 s | 92.32 s | 25 s |

The gap is time the process was not running. The elevated ollama figures (78 s, 92 s against
a ~23 s norm) are consistent with the GPU ramping back up after a wake, not with contention.

## 3. Failed calls were not slow calls. They were sleeps.

Nine calls raised `DeadlineExceeded`. Their recorded durations are absurd against their own
deadlines:

| run | step | recorded | deadline | overrun |
|---|---|---|---|---|
| `held-exhausted-connection-pool-03-a1` | 2 | 378.3 s | 240 s | +138 s |
| `held-exhausted-connection-pool-03-a1` | 4 | 240.0 s | 240 s | +0 s |
| `held-exhausted-connection-pool-03-a1` | 5 | 960.5 s | 145.1 s | +815 s |
| `held-gc-pause-02-a1` | 1 | 941.6 s | 240 s | +702 s |
| `held-queue-backlog-02-a1` | 2 | 1012.3 s | 240 s | +772 s |
| `held-slow-query-02-a1` | 1 | 822.3 s | 240 s | +582 s |
| `held-slow-query-02-a1` | 3 | 323.4 s | 53.8 s | +270 s |
| `held-slow-query-03-a1` | 2 | 1037.2 s | 240 s | +797 s |
| `held-stale-cache-03-a1` | 1 | 906.8 s | 240 s | +667 s |

A 240-second deadline cannot be overrun by 797 seconds by a process that is running. It can
be overrun by exactly that much by a process that is **not running** — because
`agent/model.py`'s deadline loop polls every second and compares against
`max(monotonic, wall)` elapsed. While the machine sleeps the loop does not execute at all.
On wake it executes once, sees the wall clock has jumped far past the deadline, and raises.
The overrun *is* the sleep.

## 4. The machine was asleep for 93% of the run

`pmset -g log`, preserved at `evidence/heldout-attempt-1-pmset.txt`:

```
2026-12-18 14:56:18 -0500  Sleep  Entering Sleep state due to 'Clamshell Sleep':
                                  TCPKeepAlive=active Using Batt (Charge:46%)
```

The lid was closed at 14:56:18, three minutes before the first run started, with the machine
**on battery at 46%**. From then until the end of the A arm the Mac cycled Deep Idle sleep →
~45 s DarkWake → sleep, thirteen times, longest single sleep 1024 s.

| run | wall | asleep | awake | % asleep |
|---|---|---|---|---|
| `held-bad-config-deploy-03-a1` | 314 s | 117 s | 197 s | 37% |
| `held-exhausted-connection-pool-03-a1` | 1715 s | 1516 s | 199 s | 88% |
| `held-gc-pause-02-a1` | 941 s | 940 s | 1 s | **100%** |
| `held-queue-backlog-02-a1` | 1022 s | 977 s | 45 s | 96% |
| `held-slow-query-02-a1` | 1170 s | 1123 s | 47 s | 96% |
| `held-slow-query-03-a1` | 1069 s | 1024 s | 45 s | 96% |
| `held-stale-cache-03-a1` | 906 s | 905 s | 1 s | **100%** |
| **total** | **7137 s** | **6602 s** | **535 s** | **93%** |

The confirming detail: **every one of the six `time_budget` runs ended within one second of
a DarkWake.**

| run | ended | nearest wake | apart |
|---|---|---|---|
| `held-exhausted-connection-pool-03-a1` | 15:28:02 | 15:28:02 | 0 s |
| `held-gc-pause-02-a1` | 15:43:44 | 15:43:44 | 0 s |
| `held-queue-backlog-02-a1` | 16:00:46 | 16:00:46 | 0 s |
| `held-slow-query-02-a1` | 16:20:16 | 16:20:16 | 0 s |
| `held-slow-query-03-a1` | 16:38:05 | 16:38:05 | 0 s |
| `held-stale-cache-03-a1` | 16:53:12 | 16:53:13 | 1 s |

They did not time out and then finish. They were frozen mid-call and died the instant the
machine came back.

Two runs — `gc-pause-02` and `stale-cache-03` — were asleep for 100% of their wall clock and
made **zero** model calls. They never reached the model. They are not failures of the agent;
they are measurements that did not take place.

## 5. Why `caffeinate -i -s` did not help

The runner wrapped every invocation in `caffeinate -i -s`, and the assertions are in the log,
held correctly for the whole run. They were irrelevant:

- `-i` prevents **idle** sleep. This was not idle sleep.
- `-s` prevents system sleep **while on AC power**. The machine was on battery, 46% → 41%.
- Neither prevents **clamshell sleep**. Closing the lid of a Mac on battery sleeps it, and no
  `caffeinate` assertion overrides that.

The runner's power handling was wrong, not merely unlucky. That is fixed in the rerun
procedure, which checks power state and lid state before it will start, rather than asserting
something that does not apply.

## 6. What this attempt does and does not say about the agent

**Says nothing about:** `exhausted-connection-pool-03`, `gc-pause-02`, `queue-backlog-02`,
`slow-query-02`, `slow-query-03`, `stale-cache-03`. Six scenarios, 0–2 model calls each,
never completed.

**Says something about:** `bad-config-deploy-03`, which completed in 7 steps and stopped
`supported` despite 117 s of sleep inside it. It is one scenario and it is reported as one.

**Experiment B on held-out does not exist.** All seven B baselines died on the 600 s per-call
deadline, which is the same sleep mechanism; because the B baseline is what writes the MS-1
subset, the B agent arm found no bytes and skipped every scenario. The runner detected this,
printed `do not report them as matched`, and exited 1.

## 7. A finding about the system, not just the laptop

The deadline mechanism **worked**. `elapsed_seconds()` exists precisely to catch this — its
docstring already documents a 2904-second step in
`evidence/runs/dev-stale-cache-01-live-02/` caused by sleep, and taking the larger of the
monotonic and wall-clock elapsed is what caught it again here. Without that, these nine calls
would have returned normally after their sleeps and the run would have looked fine.

What it cannot do is *interrupt* a sleeping process. So the honest statement of the limit is:

> The per-call deadline is enforced at the next moment the process runs. Across a system
> sleep that is the wake, so a deadline of *d* seconds can be reported as a failure after
> *d + sleep* seconds. The failure is correct; the elapsed figure is not a latency.

A consequence worth naming: `stop_reason: time_budget` is, in this run, an artifact of that.
A run with a 900 s budget recorded 1715 s of wall clock. A reader who takes `time_budget` to
mean "the agent used up its time thinking" would be wrong here.

## 8. The rerun decision

**Authorised by Ashwin, 2026-12-19:** one complete rerun of all seven scenarios across all
four arms, under the unchanged freeze, preserving attempt 1 in full and reporting both.

**Justification.** The decision rests on facts that are independent of the results:

1. The discriminator is sleep, measured by the operating system's own log, not by anything in
   this project and not by anything about the answers.
2. Two runs made zero model calls. There is no result there to be disappointed by.
3. **No held-out diagnosis from attempt 1 had been read when the rerun was proposed, and the
   case for it does not depend on any of them.** The rerun was not sought because the answers
   were bad; it was sought because 93% of the clock was spent with the machine switched off.

**The honest counter-argument, recorded rather than waved away.** "It was infrastructure"
is exactly the shape of excuse that destroys a held-out evaluation, because any bad result
can be dressed in it. The protections against that here are structural, not a promise:

- The whole set reruns or nothing does. `run_heldout.sh` has no per-arm selector, by design.
- Attempt 1 is already committed, in `a61e925e`, before attempt 2 was even written.
- Separate, non-overlapping output paths; a checksum inventory taken before the rerun and
  verified after, so "preserved" is checkable rather than asserted.
- **No third attempt, whatever attempt 2 produces.** Stated here, before the result exists.
- Nothing frozen moves. `verify_freeze.py` must pass before the runner will start.

**What was ruled out as a cause.** The first report blamed CPU contention from an unrelated
job-application automation on the same machine. That attribution is withdrawn. Two of those
worker processes had been running for three days and were therefore also running during the
development runs, which completed normally at 26 s a call; the load averages that prompted
the claim were sampled at 19:56, after the A arm had finished and after a Playwright browser
unrelated to either project had started. Contention may have cost something at the margin. It
is not what happened here, and those processes were not touched.
