# Audit note

**Document 9 of 10.** Ashwin Thankachan · INFO 7375 · final project.

> **All six rulings recorded, 2026-12-19.** Claude Code drafted the findings in §2 from the project
> record; **the rulings on them are mine, not Claude's**, and F1 to F6 are now each ruled genuine or
> false positive in my own words, dated 2026-12-19. One thing in this document is still open: the Gap
> Account in §4 needs my sign-off on what I am claiming not to know.

---

## 1. Retrospective observations — NOT pre-registered predictions

**Read this heading carefully, because an earlier draft of this document got it wrong.**

The assignment asks for predictions written before the critique. **I do not have them.** No
pre-critique record exists in this repository: no dated file, no commit, nothing written down before
the findings in §2 came in.

An earlier draft of this file, drafted by Claude Code on 2026-12-16, presented the four items below
under the heading "Predictions, written before the critique," formatted as a predictions-versus-outcome
table. That framing was false. The items were composed *after* the findings were known, by a model that
had already read them. Caught by an independent reviewer before submission. Nothing has been backdated;
the original claim is described here rather than quietly deleted, because a corrected record is worth
more than a clean one.

So they are relabelled as what they are: observations made on 2026-12-16, with hindsight, about how the
project went. They carry no predictive weight and should not be credited as a premortem.

| # | Retrospective observation (2026-12-16, with hindsight) |
|---|---|
| O1 | The gate was the part I thought hardest about, and it was still where the contract contradicted itself (F1) |
| O2 | The evaluation is the weakest part of the project, because model access was unresolved until four days before the deadline |
| O3 | Nobody challenged the three-tool allow-list — including me, until I wrote Gap Account G4 |
| O4 | Documentation lagged the code badly: on 2026-12-16, four days out, there were 363 passing tests and `packet/` was empty |

The one genuine pre-registered prediction in this project is the controlled failure in
[premortem.md](premortem.md) §1 — approve fix A, let the evidence move, and the system must refuse.

*Traceability restated accurately, 2026-12-19.* This paragraph used to say only that the prediction
"was written into `contracts/CONTRACT.md` §6 before any module was implemented," and then that git
could not prove the ordering because the contract and the first code landed in one commit
(`59f58b24`). Both halves were about the wrong file. The prediction itself is in this repository in
two commits that contain no TraceCase code: `814c7d20` (**2026-10-13**, the film project brief §6)
and `c997c6ec` (**2026-11-23**, the film script B23, whose B24 says on camera that no TraceCase code
exists yet). `59f58b24` (2026-12-14) is the first commit to touch the project directory at all, so
git proves a **62-day** gap. What git still cannot prove is the ordering *inside* `59f58b24` — that
the contract file was written before the modules beside it. [premortem.md](premortem.md) §1 sets out
both halves and the three things the October evidence does not cover.

## 2. Findings, and my ruling on each

Findings came from the five build workstreams reviewing each other's interfaces, and from running the
system. Each needs my judgement, not Claude's.

**F1 — The contract contradicted itself on invalidation.**
§2.4 required a new deploy to invalidate an approval; §2.3 defined the fingerprint over cited evidence
only, so an uncited deploy could never move it. Raised by the gate workstream while implementing.
Fixed in [docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-001 by versioning the deploy list
separately. The design of hashing every backing file was considered and rejected: a live service appends
log lines constantly, so every approval would expire on grant and people would learn to bypass the gate.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** The original fingerprint only covered cited evidence, so a new deployment could change the environment without invalidating an existing approval. I agree with tracking the deployment list separately because hashing every log file would unnecessarily invalidate approvals during normal operation. Configuration changes outside the deployment history remain a limitation.

**F2 — Run folders were not self-contained.**
Citations resolved relative to the run folder, but the loop left the source files where it had read
them. Every citation in every run would have resolved to nothing and the gate would have refused every
proposal. Found by a cross-module test, not by inspection.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** The contract already required a self-contained run folder, but the implementation failed to preserve the source files needed for independent verification. Both modules could pass their own tests while failing when connected. This is an integration failure, and it demonstrates why I cannot rely on isolated passing tests as proof that the complete system works.

**F3 — `python3 -m unittest` ran zero tests and printed `OK`.**
`tests/__init__.py` was missing, so the bare command documented in the contract discovered nothing and
exited 0. Every workstream was truthfully reporting a green suite; the command a grader types checked
nothing. Fixed, plus `tests/test_suite_is_discoverable.py` so it fails loudly if it recurs.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** A successful exit code is meaningless if the documented command discovers zero tests. The original guard had the same dependency on test discovery as the suite it was intended to protect. I consider the external verifier necessary because it independently checks whether meaningful verification actually occurred.

**F4 — A test that passed on 2026-12-14 failed on 2026-12-16.**
`gate.main()` was the one entry point of four without an injectable clock, so a fixture with fixed
timestamps ran against the real wall clock. It would have been red on the grading date. Fixed, and the
whole suite is now verified clean at +4, +90 and +1825 days.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** The test depended on the actual calendar date despite using a fixed fixture. This compromised reproducibility because the same implementation could pass on my machine and fail on the grader's machine without any code changes. Injecting the clock through the CLI and testing across multiple simulated dates addresses the original defect. However, passing those dates does not prove every future date-dependent failure is impossible.

**F5 — `canonical_json` was implemented twice, unenforced.**
Two modules independently needed the same JSON-to-bytes spelling and happened to agree. A drift in
either would have failed every trace and deploy citation system-wide, and would have looked exactly like
the agent fabricating references. Pinned by `tests/test_canon.py`, which was mutation-checked against
three plausible drifts.
*Described precisely, 2026-12-19, after Claude overstated it:* the implementations have **not** been
consolidated. `agent/canon.py`, `agent/fingerprint.py` and `agent/tools/__init__.py` each still call
`json.dumps` themselves; `agent/canon.py` is the written-down reference and the tests are what hold the
three together. This is **consistency enforcement through tests**, not a single shared helper.
Consolidation is recorded as future work in `docs/CONTRACT-CHANGES.md` C-024 — all three files are
inside `freeze-1-2026-12-18` and the evaluation is already frozen.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** The three implementations currently produce identical output, but their consistency depends on developers maintaining the same serialization rules independently. A formatting change could incorrectly invalidate genuine evidence and undermine confidence in the verification system.

**F6 — `datetime.utcnow()` is deprecated and returns a naive datetime.**
Raised during a clock sweep — the sweep that F4 prompted, landed in the same commit (`c1dc56d7`,
2026-12-16). Not a live failure; it breaks on a future Python and conflicts with the contract's
UTC-with-Z requirement.
`RULING: [x] genuine  [ ] false positive`  —  **Ashwin, 2026-12-19:** The original implementation used a deprecated method that returned a timezone-naive datetime. Although it had not caused an observed failure, relying on it introduced an avoidable compatibility and timestamp-handling risk. I agree with using timezone-aware UTC values and converting non-UTC timestamps before applying the Z suffix. Classify this as a preventive correction rather than an observed production failure.

*Classification, per that ruling:* **a preventive correction, not an observed production failure.**
F6 is the only one of the six findings that never broke anything that was run. F1–F5 each had a
demonstrated or demonstrable failure behind them; F6 is a risk that was removed before it could
produce one, and it should not be counted alongside them as evidence that the system failed in use.

## 3. Failed cases

**~~The evaluation has not been run against a live model.~~** *Overtaken by events, 2026-12-19. The
original paragraph is kept below because it was true when written and the Gap Account is worthless if
it is quietly updated to flatter the project.*

> *Written 2026-12-16:* The evaluation has not been run against a live model. The agent's decision
> step currently replays `evidence/transcripts/stale-cache-01.json`, which is **hand-written, not a
> recording of a model**; the file says so in its own `note` field. Eighteen scenarios scored against
> one hand-written script would measure the script, not the agent. No accuracy number is reported
> anywhere in this packet, and `eval/harness.py` has a test that fails the build if a headline
> percentage appears in its output.

**As of 2026-12-19:** every development scenario has been run against `qwen2.5:7b` through ollama, in
both experiment arms, and the results are in [../eval/DEV-RESULTS.md](../eval/DEV-RESULTS.md). The
replay transcript is still the offline default and is still hand-written; it is no longer what the
reported numbers come from. Accuracy **is** now reported — as counts per arm, never as a single
figure, and the test that fails the build on a headline percentage still passes. The held-out seven
were run after the freeze; the first attempt was lost to system sleep and is preserved and reported
alongside the second ([../eval/HELD-OUT-ATTEMPT-1.md](../eval/HELD-OUT-ATTEMPT-1.md)).

**~~Large parts of the service have never run.~~** *Overtaken by events, 2026-12-19.*

> *Written 2026-12-16:* Large parts of the service have never run. The Docker daemon was down on
> the build machine and there is no Redis on it. Every Redis path — cache hit, fill, invalidate —
> and the worker role have never executed. [service/README.md](../service/README.md) carries a
> verified / not-verified table.

**As of 2026-12-19:** the whole stack was started for the first time — Postgres and Redis in Docker
(`postgres:16-alpine`, `redis:7-alpine`), the API and the worker on the host, all five faults
exercised. Every Redis path ran: cache miss, fill, hit, and the invalidation the stale-cache fault
removes. The worker ran, drained the queue and applied price updates. The 23 shape checks in
`tests/test_service_shapes.py` passed against bytes a running service produced rather than against
the committed samples. What happened is in
[../docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md).

**This one closed badly, which is the interesting part.** The live run found three defects that no
amount of reading the code had found: the worker logged an ERROR every two seconds against a
healthy Redis, the exhausted-pool fault could not fire at all, and the bad-config deploy record was
written twice under two different ids. All three are fixed, and all three are now pinned by Java
integration tests that start Postgres and Redis and assert the behaviour, not the source text
(`service/src/test/java/.../LiveDefectRegressionTest.java`, added 2026-12-19).

**What is still not verified about the service:** it has run once, on one Mac, with one set of
containers; only the three seeded SKUs exist; and the agent has never read evidence this service
produced — the 18 evaluation scenarios are generated, not recorded from it.

**~~No human has yet approved or refused a real proposal.~~** *Overtaken by events, 2026-12-18.*

> *Written 2026-12-16:* No human has yet approved or refused a real proposal. One `gate show` is
> recorded in `evidence/approvals/gate-log.jsonl`. A fixture approval was exercised interactively but
> against test data, not a real investigation.

**Closed 2026-12-17/18:** Ashwin completed a live gate sequence himself on a real investigation. The
approval on `dev-stale-cache-01-live-06` was granted at **2026-12-17T17:10:24Z**, the world was then
changed underneath it, and release was refused `fingerprint_changed` at 17:11:38Z and then
`approval_spent` at 2026-12-18T01:38:11Z — the second refusal standing even after the original
evidence was restored. That sequence is the project's central claim exercised by a person rather
than by a test, and it is the one failed case in this section that has genuinely closed.

*Counts corrected 2026-12-19.* This paragraph said the log held "13 `show`, 1 `approve` and 9
`refused` entries," which was true of a 23-entry log on 2026-12-18. It now holds **30 entries — 15
`show`, 1 `approve`, 14 `refused`** — the seven added being a tool's walkthrough on 2026-12-19,
disclosed in [gates.md](gates.md) §9 and in `evidence/approvals/gate-log-provenance.json`. The
`approve` count has not moved and structurally cannot: `agent/gate.py` refuses with `not_a_tty` when
stdin is not a terminal, and two of the seven new entries are exactly that refusal.

## 4. Gap Account — what a reviewer of this kind could never reach

The reviewers here were other instances of the same model, reading each other's code against a shared
contract. That catches a specific and limited class of thing.

**G1 — Everything downstream of a wrong contract.** Five workstreams built faithfully against
`CONTRACT.md`. Where the contract was wrong they implemented the error correctly. A contract that is
wrong but *self-consistent* would have passed every review here untouched.

*Corrected 2026-12-19 on Ashwin's ruling below.* This item used to read *"the only two contract
errors found (F1, F2) were caught because a module could not satisfy two clauses at once."*
**F2 was not a contract error**, and saying so contradicted his own F2 ruling two sections above,
which calls it an integration failure against a requirement the contract already stated. **F1 is the
only contract contradiction in the record** — §2.3 against §2.4 — and it is the only finding this
sentence can honestly rest on. One instance is a thinner basis than two, which makes the gap wider
than the original wording implied, not narrower.

**G2 — Whether the diagnoses are any good.** Every check in this project verifies that a citation
resolves, never that the evidence supports the conclusion. That split is deliberate and is the project's
central claim, but it means no automated part of this system can tell a good diagnosis from a confident
wrong one. Only the human scoring pass against [eval/RUBRIC.md](../eval/RUBRIC.md) can.

*Updated 2026-12-19: the closing words of this item used to be "and it has not been run." It has now.
Ashwin scored **35 of 35 claims** against the rubric and **30 of 30 diagnoses** against ground truth,
in two separate passes, with the ground truth hidden during the first. (An earlier version of this
note said 24 and 21; those were the development pass alone, before the held-out labels closed.) The
gap it describes is unchanged — the system still cannot do this for itself, and the scoring is a
single rater with no inter-rater agreement, which is recorded as its own limitation in
[../eval/DEV-RESULTS.md](../eval/DEV-RESULTS.md) and [../eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md).
What changed is that the numbers exist, and they say the two things are not the same thing: **18 of 18
citations verified in experiment A, and 5 of those 18 claims judged unsupported**; across the held-out
set, **every citation resolved and 0 of 14 diagnoses were correct**. A machine check that passes
everything and a human who finds most of it unsupported or wrong is this item made concrete.*

**G3 — Shared blind spots.** Reviewers drawn from one model share its habits. Three of the six findings
above (F2, F3, F4) are of one kind — *a success report that was not earned*. Ashwin's ruling on F6
asked for a sharper distinction here, between a defect stumbled into and a defect gone looking for, and
for the discovery history to be checked before that distinction is stated as fact. Checked against
`FRICTIONAL.md`, `docs/CONTRACT-CHANGES.md` and the git log, the record is:

| finding | how it was actually found | source |
|---|---|---|
| F1 | raised while implementing §2.3, when two contract clauses could not both be satisfied | C-001, *Raised by* |
| F2 | a cross-module test written to prove something else | `FRICTIONAL.md`, 2026-12-14 |
| F3 | **not recorded** | — |
| F4 | the defect announced itself: a test written on 2026-12-14 turned the suite red on 2026-12-16 | `FRICTIONAL.md`, 2026-12-16 |
| F5 | **not recorded** | — |
| F6 | a deliberate clock sweep, in the same commit as F4's fix | §2 above; `c1dc56d7` |

*Correction, 2026-12-19:* Claude previously told Ashwin that F4 was found by the clock sweep. It was
not. F4 fired on its own; the sweep is what F4 prompted, and F6 is what the sweep found. The sentence
that used to stand here — that F2, F3 and F4 were "all three found by accident" — was wrong about F4
for the same reason, and claimed a route for F3 that nothing in the record establishes.

With that corrected, Ashwin's distinction holds in the form he gave it. **F2 and F3 exposed gaps that
individual component checks missed** — each module was passing its own tests while the system as a
whole was broken, so no amount of component-level diligence would have surfaced them. **F4 and F6
demonstrate the value of systematically investigating a particular failure category** — once one
clock defect was visible, sweeping for the rest of its kind found another. **Neither approach
establishes that every remaining defect has been found.** A gap that no component check crosses and
no sweep is aimed at is still invisible, and two of the six discovery routes above are not even
written down.

**G4 — Whether three read-only tools are the right surface.** Nobody challenged the tool set. An agent
limited to logs, traces and deploys cannot see configuration, metrics, or the state of the database, and
a whole class of real incidents is therefore invisible to it by construction.

*Reconciled with §1, 2026-12-19.* This item used to end: *"I predicted this objection (P3) and then
did not raise it against myself until writing this document."* That sentence contradicted §1 of this
same document, which says the four items once numbered P1–P4 were **not** predictions — they were
composed on 2026-12-16 after the findings were already known, and are relabelled O1–O4 for exactly
that reason. An item cannot be withdrawn as a prediction in §1 and then cited as one in §4. There is
no `P3` anywhere in this repository; the item meant is **O3**, and O3 is a retrospective observation.

Stated accurately: **nobody challenged the three-tool surface, including me.** The first time it was
written down as a limitation is this document, on 2026-12-16 — the same day as the observation that
notices it. The observation and the gap it describes are the same event, not a prediction and its
outcome, and nothing in the record gives this item any predictive credit. The one genuine
pre-registered prediction in this project is the controlled failure in [premortem.md](premortem.md)
§1, and §1 above already says so.

**G5 — The fingerprint's remaining blindness.** It covers the cited evidence and the deploy list, and
nothing else. A configuration change made outside the deploy log — a feature flag flipped, an
environment variable edited in place — moves neither version and passes unnoticed. C-001 narrowed this
gap; it did not close it. Stated in the fingerprint docstring so it cannot be quietly forgotten.

**G6 — Fresh-clone behaviour on a machine that is not mine.** Everything here was run on one Mac with a
Homebrew Python and a Homebrew Postgres. The stranger run in
[../STRANGER-RUN.md](../STRANGER-RUN.md) is the only thing that can speak to this, and at the time of
writing it has not happened.

> **G6 updated 2026-12-20 — the stranger run happened, and the gap was real.**
> The paragraph above stands as written; this is what is known now.
>
> Pavithra Prasad ran the project from the README on **her own Mac** (macOS 26.5.2, Apple silicon,
> Python 3.13.1, Node 22.23.5) on 2026-12-20, from a zip of commit `f6673363` — the first
> execution of this project on hardware that is not the build machine.
>
> **The gap was not theoretical.** Three things that work on the build machine did not work for
> her, and one of them was a defect, not a difference:
>
> | | |
> |---|---|
> | `python3 -m unittest` | **stopped and waited for her input.** Every run on the build machine had been piped, so `sys.stdin` was never a terminal and the defect was invisible here. Fixed, with a source ratchet, in `162f529e` |
> | `./scripts/dev-ui.sh` | `zsh: operation not permitted` on her machine. The executable bit is correct in git and survives the archive; the cause is environmental and **remains undiagnosed**, which is itself a G6 finding |
> | the README | told her to start in `final-project/`; her folder was `tracecase` |
>
> **What G6 still covers.** One stranger, one macOS version, one afternoon, and only the offline
> half: she did not attempt Docker, the live service, Ollama or the gate. Those parts have still
> run on exactly one machine. A second stranger would find different things, and the honest
> reading of this run is that it *narrowed* G6 rather than closing it.
>
> *Written by Claude Code from her report on 2026-12-20. Ashwin's own ruling on G6 is below and
> was written on 2026-12-19, before this run; it has not been edited.*

---

## 5. Ashwin's sign-off on the Gap Account, 2026-12-19

Recorded in his own words, unedited. The six gaps above are **not** rewritten to match; his ruling
sits beside each, in the same shape as his F1–F6 rulings in §2.

> R3 — I accept the six identified gaps, with the following refinements and one additional gap.
>
> **G1 — Accepted with correction.** F1 was a genuine contract contradiction, whereas F2 was an
> implementation and integration failure against an existing requirement. A self-consistent but
> incorrect contract could survive these checks. I cannot claim that passing the contract establishes
> that the contract itself is correct.
>
> **G2 — Accepted.** Citation validity, claim support and diagnosis accuracy must remain separate.
> All 11 held-out claims had verified citations, but only two were fully supported. Across fourteen
> held-out agent runs, there were zero correct diagnoses. Single-rater assessment also limits the
> generalizability of these findings.
>
> **G3 — Accepted.** Multiple reviewers using the same underlying model do not establish independent
> coverage. The clock sweep demonstrated the value of systematic testing, but I cannot claim that all
> remaining failure categories have been identified.
>
> **G4 — Accepted.** I deliberately retain the restricted three-tool surface because expanding access
> introduces additional data and permission risks. I acknowledge that incidents requiring
> configuration, metrics or database inspection may remain unresolved.
>
> **G5 — Accepted.** The fingerprint protects the state represented by its inputs. Configuration
> changes outside those inputs remain an unresolved limitation.
>
> **G6 — Accepted with qualification.** Testing a fresh clone under a different project root and HOME
> directory establishes some portability, but independent execution on another person's machine
> remains unverified.
>
*Not his words — a dated note, 2026-12-20.* The last clause of his G6 ruling was **correct and is
now out of date**: independent execution on another person's machine happened the next day and
found a blocking defect. What he wrote is left exactly as he wrote it; the update is in the G6
entry above and in [../STRANGER-RUN.md](../STRANGER-RUN.md) §4. Whether this changes his
qualification is his to say.
>
> **G7 — Human identity and approval provenance.**
>
> An interactive terminal check alone cannot establish that a particular human personally made a
> decision. The eleven flagged audit events demonstrated that automated activity can enter the same
> audit history as genuine reviewer activity. The remaining nineteen unflagged events cannot
> automatically be treated as nineteen human interactions.
>
> My approval was performed personally at the terminal, but the system does not independently
> authenticate the reviewer or prove their identity. Stronger authentication and independently
> attributable audit records would be necessary before considering production use.
>
> I accept these seven limitations as the boundaries of what this review establishes. My sign-off on
> the Gap Account does not authorize production deployment or autonomous remediation.

### G7 — the gap he added, stated against the record

It is the seventh gap and it is the one the project discovered about itself on its last working day.
The numbers in his ruling are the ones in the repository:

| | entries | how it is known |
|---|---:|---|
| flagged — a fixed-clock test run (C-012) | 4 | their timestamps run **backwards** relative to the entry before, which is a property of the bytes |
| flagged — a tool in real time (C-025) | 7 | **nothing in the bytes says so.** Claude Code ran the README's gate walkthrough against the real evidence tree on 2026-12-19 and listed the seven by hand |
| **flagged, total** | **11** | [evidence/approvals/gate-log-provenance.json](../evidence/approvals/gate-log-provenance.json) |
| unflagged | 19 | **nothing is known against them**, which is not the same as nineteen human reviews |
| **the log** | **30** | [gate-log.jsonl](../evidence/approvals/gate-log.jsonl), append-only, nothing deleted |

The one structural exception is narrow and is worth stating exactly, because it is the only place the
mechanism does the work instead of an assertion: **no `approve` can be produced by anything but a
terminal.** `agent/gate.py` refuses `not_a_tty` when stdin is not one, and entry 21 — 2026-12-17T17:10:24Z
— is the only `approve` the log has ever held. That establishes *a terminal*, not *a person*, and not
*which* person. His ruling is the correct reading of it.

**What this means for the rest of the packet.** Any sentence anywhere that treats the unflagged 19 as
nineteen human reviews is wrong, and the console was corrected on 2026-12-19 to stop calling them
*genuine* for exactly this reason — the word asserted a person was at the keyboard and the bytes
cannot establish that. [packet/gates.md](gates.md) §"Who wrote the 30" states the same conclusion in
the same terms.

**G7 is not fixable inside this submission.** `agent/gate.py` is one of the nineteen files inside
`freeze-1-2026-12-18`, so it cannot be taught to record an authenticated actor without changing the
fingerprint every report in this packet shares. The annotation lives in data beside the log, where a
reader can dispute it. What he names as the remedy — stronger authentication and independently
attributable audit records — is future work and is not claimed here.

**G8 — A demonstration can write into preserved evidence, and one did.** *Added 2026-12-20 by
Claude Code, from an independent review of the repository. Not his words, and not part of the
six findings he ruled on in R3; the Gap Account is the right home for it because it is a gap of
exactly the kind the other seven describe.*

On 2026-12-20 an independent review found that
[../evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl](../evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl)
had grown from two entries to four: a `planted` at 20:16:12Z and a `restored` at 20:16:15Z,
written by `change-demo`. Placing them *in the recording session* is an inference from two clocks
-- the entries fall 66 and 69 seconds after a fingerprint the recording displays -- and not an
attribution: `history.jsonl` records no user, host or terminal, which is **G7**'s limitation
applied to a second file. The evidence itself is byte-identical to
the approved state, the gate log is untouched at 30 entries, and no evaluation number moved --
the full account is in
[../docs/EVIDENCE-APPEND-2026-12-20.md](../docs/EVIDENCE-APPEND-2026-12-20.md).

The gap is not the two entries, which are truthful and have been kept. It is that
`scripts/gate_sandbox.py` exists to stop a demonstration writing into submitted evidence and
covers only the **gate**; `change-demo` has no equivalent, and the demonstration protocol relies
on the operator typing `--status`. Both the recording checklist and the rehearsal step verify the
gate log and the run count, and both pass -- nothing was watching this file. **Not fixed**, for
the same reason as G7 and G5: the remedy is a code change on the demonstration path with no time
left to test it.

### The scope of this sign-off

His closing sentence is the operative one and it is consistent with his R1 confirmation: **this
sign-off does not authorize production deployment or autonomous remediation.** It is a statement of
what the review establishes and what it does not. The ship / narrow / defer / stop decision is
separate; it was taken later the same day and agrees — **NARROW**,
[transfer-reflection.md](transfer-reflection.md) §3.
