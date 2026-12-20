# Stranger run

Ashwin Thankachan · INFO 7375 · TraceCase.

## Status: NOT YET PERFORMED, as of 2026-12-19

No stranger has run this project. This file exists because three documents already link to it and
because the protocol below is what I will hand to whoever does it — not to stand in for a run that has
not happened. Nothing in it may be read as a result.

When it happens, the findings go in §4 and this status line is replaced with who ran it and when.

---

## 1. What the assignment asks for

> Someone who did not help build it (a classmate, a friend, or a TA) runs your project from your README
> on a clean machine, and you write `STRANGER-RUN.md`: who it was, what they did, where they got stuck,
> and what you changed. If you cannot find anyone, say so and describe how you tested from a clean
> clone yourself.

## 2. What I am predicting, before it runs

Pre-registered in [MY-WORDS.md](MY-WORDS.md) on 2026-12-16, before any stranger was approached, as
prediction **P-R3**:

> I expect the offline parts to be straightforward for another person to run — standard library, no key,
> one command. I expect Docker and the local model configuration to be where a stranger gets stuck.

The point of writing this down first is that a stranger run whose findings are compared against nothing
tells you only that someone pressed some keys.

## 3. The protocol

**Rules for me.** I may not touch the keyboard, not even to fix a typo. I may not explain anything that
is not in the repository. If they ask me a question, the honest answer is "whatever the README says",
and the fact that they had to ask is itself the finding. I write down timestamps and exact words,
including the ones that are unflattering.

**Rules for them.** Start from the repository and nothing else. Say out loud what you are doing and
what you expected to happen. If you get stuck, stay stuck for two minutes before giving up on a step —
the stuck time is the data.

**The run, in order:**

| # | Step | What it should take |
|---|---|---|
| 1 | Unzip the archive, open `README.md`, read nothing else first | — |
| 2 | Run the test suite | one command, no setup |
| 3 | Run `python3 scripts/verify_suite.py` | one command |
| 4 | Run the agent on one fault scenario | one command |
| 5 | Run `python3 scripts/claimcheck.py` | one command |
| 6 | Build the service with `./mvnw -q -DskipTests package` | downloads Maven on first run |
| 7 | Start the console: `python3 -m api.server --port 8787 &` then `npm --prefix web install && npm --prefix web run dev` | needs Node; first install downloads packages |
| 8 | Bring the service up with `./scripts/service-up.sh` | **needs Docker running**; see the port warning below |
| 9 | Run one fault recipe from `service/README.md` | needs step 8 |
| 10 | Install Ollama, pull `qwen2.5:7b`, make one live call | ~5 GB download |
| 11 | Drive the gate: `show`, then `approve`, then `release` | needs a real terminal |

Steps 1–6 need no network, no key, no daemon. Steps 7–11 are where I expect it to break.

**Updated 2026-12-19.** Steps 7, 8 and 9 were impossible when this table was written — Docker was
not running on the build machine and the console did not exist. All three have since been run
here; whether a *stranger* can run them from the README is exactly the open question.

**What I record for each step:** the time it took, the exact error text if any, what they tried next,
and whether they recovered without me. A step they completed by guessing correctly is not a step the
README explained.

## 3a. The handoff — what to send them

Copy this, and nothing else. Resist adding help: the help you add is the documentation gap you are
trying to measure.

> Hi — I need someone who has not seen this project to try running it and tell me where it goes
> wrong. It should take about 45 minutes. Please do not ask me anything while you are doing it;
> if you have to ask, that is the finding.
>
> 1. Unzip the file I sent you. Everything is in the `tracecase/` folder it makes. Open
>    `tracecase/README.md`.
> 2. Work down the "Running it" section in order. Stop when you are stuck for more than two
>    minutes, write down what you expected and what happened, and move to the next command.
> 3. Then try `docs/DEMO-SCRIPT.md`, which is the five-minute tour.
> 4. Send me: how long each step took, the exact error text where there was one, every point you
>    wanted to ask me something, and anything you had to guess.
>
> You need Python 3.12 or newer and, for the later steps, Node 20+, Docker and about 6 GB free.
> No API key. No account. The first six steps work with the network off.

**Why a zip and not a clone.** As of 2026-12-19 the work is committed locally and not yet pushed,
so there is no URL a stranger could clone. The archive is built with `git archive` from the
committed tree, which means it contains exactly what the commit contains and nothing from the
working directory — no stray files, no `node_modules`, no `service/target`, no video. The commit it
was built from is written on the archive's filename. When the repository is pushed, the handoff
reverts to a clone and this paragraph is what changed.

**Three things I already know will bite, which I am deliberately NOT telling them in advance** —
whether they find these from the README alone is the test:

| | The trap | Where the README covers it |
|---|---|---|
| 1 | `curl 127.0.0.1:5173` returns nothing while `localhost:5173` works. Vite binds IPv6 only. | README § Running it, the `localhost` note |
| 2 | The adapter on 8787 does not reload. Edit `api/` and the console silently serves the old code. | same note |
| 4 | ~~Working down the README's "Running it" block in order leaves the checkout red.~~ **Closed 2026-12-19 — this trap no longer exists.** `python3 -m agent run` writes a run folder, so running it in a checkout you keep put a 62nd folder in `evidence/runs/`; two *later* commands in the same block then failed for that reason and said nothing about it — `python3 -m unittest` failed `test_the_shipped_manifest_accounts_for_every_run_on_disk`, and `python3 scripts/make_scored_reports.py --check` called all four scored reports stale. The README said "run the replay in a disposable checkout" but printed it in the same sequential block. Now every `agent run` in the README carries `--evidence-root /tmp/tracecase-demo` and the warning names both downstream symptoms | README § Running it, the replay note |
| 3 | ~~`docker compose up` publishes Postgres on **5432**, and the service defaults to `localhost:5432`. On a machine that already runs its own Postgres, taking the defaults connects the demo service to somebody's real database and runs `ddl-auto: update` against it.~~ **Closed 2026-12-19 — this trap no longer exists.** `docker-compose.yml` now publishes `127.0.0.1:55432` and `127.0.0.1:56379`, and `scripts/service-up.sh` **derives** `POSTGRES_URL` from `POSTGRES_PORT` and refuses a URL that disagrees with it. What remains to watch for is whether a stranger can tell *why* those ports are unusual | `service/README.md`; `docs/LIVE-SERVICE-VERIFICATION.md` |

**Trap 3 was the serious one and it is now fixed in code rather than in prose.** It was found by an
independent review on 2026-12-19, and the fix is recorded in commit `6ba5799b`: the old defaults did
not *fail* on a machine with its own Postgres — they silently connected the demo to it. Two traps
remain live, and a third thing worth watching is whether `scripts/service-up.sh`'s explanation of
the ports reads as paranoia or as a reason.

*The preserved original of trap 3 is struck through above rather than deleted, because a
prediction list that quietly drops the entries that got fixed is not a prediction list.*

---

## 4. What happened

*Pending. To be written after the run, including the parts that go badly.*

## 5. What I changed because of it

*Pending. If nothing changed, this section says so and explains why, rather than inventing improvements
to look responsive.*

---

## If I cannot find a stranger

The assignment allows for this, and the honest fallback is a clean-clone test by me, clearly labelled
as not a stranger run. That is strictly weaker evidence: I know what the commands are, I know what the
errors mean, and I cannot un-know the layout of my own repository. The specific thing a stranger
provides and a self-test cannot is **finding the instructions that are only clear to the person who
wrote them**, and no amount of care substitutes for that.

If it comes to the fallback, this file will say so plainly in §4 rather than describing a self-test in
language that could be mistaken for a stranger run.

---

## Appendix — the clean-clone check, which is not a stranger run

Recorded here so that §4 stays empty until a person fills it. **This was run by Claude Code on
2026-12-19, on the build machine, by someone who already knows the repository.** It is evidence
that the offline path works from a fresh clone and evidence of nothing else — in particular it
says nothing about whether the instructions are clear, which is the only thing a stranger run
measures.

```
git clone --no-hardlinks <repo> /tmp/cleanclone
cd /tmp/cleanclone/fall-2026/ashwin-t/final-project
```

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 1047 tests` · `OK` |
| `python3 scripts/verify_suite.py` | `OK (2 invocations, floor 200)` |
| `python3 scripts/claimcheck.py` | `0 broken; 13 expected files, 0 missing` — the link total rises with every document, so match "0 broken", not a count |
| `python3 scripts/verify_freeze.py` | `UNCHANGED`, 19 files |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 …` | exit `0`, 8 evidence records, `pr-0001` |
| `python3 -m agent tools --call rm_rf --args '{}'` | exit `2`, refused, allow-list named |
| `python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06` | exit `0`, grounded proposal |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds` |

No network, no API key, no daemon, no model. Steps 7 onward in §3 were not attempted from the
clone.

### The same check against the handoff archive, 2026-12-19

Run by Claude Code, in a new empty directory with `HOME` pointed at an empty one, on a `git
archive` of the committed tree — the same archive the stranger receives. Also not a stranger run.

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 1047 tests` · `OK` |
| `python3 scripts/verify_suite.py` | `OK (2 invocations, floor 200)`, 1047 bare + 1047 discover |
| `python3 scripts/claimcheck.py` | `648 checked, 0 broken`; 13 expected files, 0 missing |
| `python3 scripts/verify_freeze.py` | `UNCHANGED`, 19 files |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 …` | `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0` |
| `python3 -m agent tools --call rm_rf --args '{}'` | exit `2`, refused, allow-list named |
| `python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06` | `"target": "dp-0002"`, fingerprint `1840cf23…` |
| `python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06` | refused, `approval_spent`; `31 entries in the sandbox, 30 in the real tree` |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds` |
| `python3 scripts/make_scored_reports.py --check` | `4 of 4 scored reports up to date` |

Then the two stacks the offline path does not cover, in the same extraction, with the same empty
`HOME` — so npm and Maven both started from an empty cache, as they would on a stranger's machine:

| Command | Result |
|---|---|
| `npm --prefix web ci` | exit `0`, Node 26.12.0 / npm 11.20.0 |
| `npx vite build` in `web/` | `✓ built in 759ms`, 387.75 kB JS / 39.30 kB CSS |
| `npx tsc -b --noEmit` in `web/` | exit `0` |
| `npx vitest run` in `web/` | `2 passed (2)`, `38 passed (38)` |
| `./mvnw -q -DskipTests package` in `service/` | exit `0`, `target/service-0.0.1-SNAPSHOT.jar`, 58.7 MB — the wrapper fetched Maven into the empty `~/.m2` |

The console was **built, not served**: `./scripts/dev-ui.sh` binds 8787 and 5173, which were in use
by the development machine's own servers. Serving it from the archive is untested. Nothing past
step 7 of §3 — Docker, the live service, Ollama, a real gate approval — was attempted from the
archive either, and those are still the steps a stranger is expected to get stuck on.

**This pass is the only reason trap 4 above is closed.** Running the README's block in order, in
one extraction, is what produced the two red results; a check that runs the commands in a
convenient order would not have found it.

**The gate row went through `scripts/gate_sandbox.py`, and that is now the rule.** `agent.gate
show` appends to `evidence/approvals/gate-log.jsonl`, which is submitted evidence; a verification
pass that runs it leaves entries indistinguishable from a person reviewing a proposal. Seven such
entries are already in the log from 2026-12-19 and are annotated rather than deleted (C-025). The
sandbox runs the same gate against a throwaway copy, returns the gate's own exit code, and checks
by sha256 that the real log did not move. `tests/test_gate_log_integrity.py` fails the suite if it
ever does.

If you are reviewing a real proposal rather than checking that the gate works, run
`python3 -m agent.gate` against the real tree. Writing to the log is then exactly what you want.
