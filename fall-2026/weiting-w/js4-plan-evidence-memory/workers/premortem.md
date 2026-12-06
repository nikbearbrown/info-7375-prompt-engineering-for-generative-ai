# premortem.md — how I expect this to fail, written before it ran

Weiting W. · JS4

**Committed before any code in this folder exists.** `PLAN.md` is the commit
before this one; the first file under `workers/`, `plan/`, `memory/` or
`tests/` arrives in the commit *after* this one. So:

```
git log --oneline --name-status -- fall-2026/weiting-w/js4-plan-evidence-memory
```

shows `PLAN.md`, then this file, then code. That ordering is the only thing
that makes a premortem worth anything — `PLAN.md` §1 rule 4 and §14's P-W3.
A premortem written after the failure is a postmortem wearing a costume.

Each item below is a **prediction**, a **trigger** (the specific thing I will
do to find out), and what I will accept as the answer. After the run, each
item gets a verdict in `FRICTIONAL.md`: reproduced, did not reproduce, or
not tried. An item I quietly delete would be the dishonest outcome, so the
numbering is fixed here and every number gets an answer.

---

## P1 — `PLAN.md` §7 rule 1 is vacuous, and will catch nothing

**Prediction.** §7 rule 1 says "every node is reachable from a root (a node
with no incoming edges)". In a finite directed acyclic graph **every** node is
reachable from some zero-indegree node — a node with no incoming edges is
itself a root, so it satisfies the rule trivially. The exact failure the rule
was written to catch — a step I wrote and forgot to wire up — produces a node
with no incoming edges, which is to say a *root*, which passes.

So rule 1 as frozen is a check that cannot fail. That is `PLAN.md` §14's P-W2
in the plan's own executability section, which is an uncomfortable place to
find it.

**Trigger.** Implement rule 1 exactly as §7 words it. Then add a node
`Z1` with no incoming and no outgoing edges and run the shape check. If it
passes, the rule is vacuous and I have reproduced P1.

**What I will accept.** If `Z1` passes, the plan needs an amendment, and the
amendment follows JS3's protocol: `PLAN.md` plus a predicted effect first,
then the code. The fix I expect to need is an explicit `roots` list in
`plan/plan.json`, with the rule becoming "every node is reachable from a
**declared** root" — so a forgotten step is no longer a root by accident.

**If it does not reproduce** I have misread Kahn's algorithm and I will say so.

---

## P2 — the socket guard will not fire, and I will not be able to tell

**Prediction.** `PLAN.md` §3 says no step may open a socket and the runner
installs a guard for the whole run. Nothing in JS4 wants a socket. So a guard
that is correctly installed and a guard that is a no-op produce byte-identical
runs, and `reports/run.md` will say "network connections: 0 / 0" either way.

**Trigger.** A test that calls the guard-installed step body and tries
`socket.socket().connect(("127.0.0.1", 9))`, asserting it raises. And a
second test that asserts the guard is installed *before* the first step runs,
not inside it.

**What I will accept.** The guard is only evidence if I have seen it refuse
something. If I cannot make it refuse, `reports/run.md` says the count is
zero and that the zero is unverified.

---

## P3 — the unlocked workers will not tear a line, because short appends do not tear

**Prediction.** `PLAN.md` §6 edge `W2→R1` wants at least one torn line from
two workers appending to one file without a lock. I expect the naive version
**not** to tear. On Linux, a single `write(2)` to a file opened `O_APPEND` is
atomic with respect to other appenders, and each notes line will be a few
hundred bytes — far under the page-sized threshold where that stops holding.
Two processes each issuing one short `write` per finding should interleave
cleanly at line granularity and produce a file where every line parses.

To tear a line I expect to need one of:

- a line long enough to exceed the atomic-append size (order of a page, so
  several kilobytes), or
- two `write` calls per record — write the JSON, then write the newline —
  which is what a buffered text-mode file object does when the buffer fills
  mid-record, or
- `open(..., "a")` in text mode with a small buffer and explicit `flush()`
  in the wrong place, or
- a read-modify-write append (read the file, add a line, write it back),
  which is the pattern that loses whole records rather than tearing them.

**Trigger.** Run `W2` with the simplest unlocked append first — one
`write` of a short line, `O_APPEND`. Record whether it tore. If it did not,
run it again with records padded past the page threshold, and record that the
tearing required a record size I had to engineer.

**What I will accept.** Either answer is a result, and the second is the more
interesting one: "two processes appending without a lock" is widely treated as
obviously broken, and on this platform, at this record size, it may well not
be. `PLAN.md` §6.1 already commits me to recording a non-reproduction rather
than looping until it tears. What I will **not** do is report an engineered
record size as though the default size had torn.

---

## P4 — the plant-catching check will pass for the wrong reason

**Prediction.** The planted tool server will differ from the honest one in
more than the planted way. If I copy `toolserver/server.py` and edit it, the
copy's module name, its `scorer_version` string, or a stray field will differ
too. A check that compares whole result objects will then "catch the plant"
on a version string rather than on the arithmetic, and I will have evidence
that a check fires without evidence that it fires *for the stated reason*.

**Trigger.** Diff the two transcripts field by field and assert that the only
field that ever differs between honest and planted responses is `total`.
Every other field — `scorer_version`, `threshold`, `per_signal`, `evidence` —
must be byte-identical.

**What I will accept.** If anything else differs, the plant is not minimal and
I fix the planted server until it is. A non-minimal plant makes the whole
evidence matrix unreadable, because no row's result can be attributed to
anything.

---

## P5 — the stale-write test will exercise the easy direction

**Prediction.** `PLAN.md` §10.3 wants a write with a stale
`expected_version` rejected. The tempting test is to pass a version that
does not match the head — and the easiest non-matching version to reach for
is one that is *ahead* (head is 7, pass 9). Every plausible implementation
rejects that, including one that only checks `expected != head` and has no
concept of staleness, so the test would pass without touching the case that
matters: two writers, both reading head 7, the first winning and the second
arriving with a legitimately-obtained-but-now-stale 7.

**Trigger.** The demonstration in `M2` must be: read head, write once
successfully (head moves), then write again with the *old* head value. Assert
rejection, assert the head did not move, and assert no line was appended to
`facts.jsonl`. All three, because a store that rejects the call and appends
anyway would pass a test that only read the return value.

**What I will accept.** Nothing less than all three assertions.

---

## P6 — the two-day diff will be a tautology I present as a finding

**Prediction.** `PLAN.md` §10.5 labels each changed key `rules-changed` or
`source-changed` by asking whether the capture bytes moved. There is exactly
one capture in this repository. The bytes cannot move. So every label will be
`rules-changed`, necessarily, and the "finding" that all changes are
rules-changes carries no information — it is implied by the inputs, not
discovered from them.

**Trigger.** Write the label computation, run it, and then ask whether the
report distinguishes "I checked and the bytes were identical" from "there was
only one possible answer".

**What I will accept.** The diff report has to say outright that with a single
capture the label is determined in advance, and that the computation is there
so that the label stops being free the day a second capture exists. The
machinery is worth keeping; the result is not worth reporting as a discovery.

---

## P7 — the per-step budget will measure the wrong interval

**Prediction.** `T1` and `T2` start a tool server as a subprocess. If the step
uses `Popen` and returns before the child is reaped, the wall clock measured
around the step function excludes most of the child's life, and the step will
come in comfortably under its 180 s budget while actually having taken longer.
The budget then enforces nothing on the two slowest steps in the plan.

**Trigger.** Assert that the step's measured duration is at least the
subprocess's own lifetime, measured independently from the child's start and
exit timestamps in the transcript.

**What I will accept.** If the measured step time is shorter than the child's
lifetime, the budget line for that step is wrong and I say so in
`reports/run.md` rather than printing a reassuring number.

---

## P8 — the "no bare file access" test will have false negatives

**Prediction.** `PLAN.md` §3 backs its permission claim with
`tests/test_steps_use_caps.py`, asserting no step module contains a bare
`open(`, `os.remove`, `shutil` or `subprocess` call. A grep for those four
misses `pathlib.Path(...).read_text()`, `.write_text()`, `.read_bytes()`,
`.write_bytes()`, `.unlink()`, `.mkdir()`, `os.replace`, and `os.system` —
and `pathlib` is what I actually reach for by habit, so the test will pass
while the thing it claims to prevent is present on nearly every line.

**Trigger.** Write the test with the four patterns from §3, run it, then
re-read the step modules by hand and count how many filesystem accesses it
missed.

**What I will accept.** The honest outcome is to widen the pattern list until
the test fails, fix the steps, and record in `FRICTIONAL.md` how many
accesses the first version of the test let through. A test whose first run
passes is a test I have no reason to trust yet.

---

## What this premortem does not cover

- Anything about the **quality** of the filter's decisions. That was settled
  in JS3 and the answer was unflattering (`PLAN.md` §13.2). JS4 adds a plan, a
  matrix and a memory store around a filter that is barely distinguishable
  from "reject everything", and no amount of machinery here changes that.
- Correctness of JS3's inherited code. JS4 treats `jobfilter/` as given.
- Anything that needs a network or a model, since neither is reachable.

Eight items. Each one gets a verdict in `FRICTIONAL.md` after the run.
