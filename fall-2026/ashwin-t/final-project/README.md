# TraceCase

**Ashwin Thankachan** · INFO 7375, Prompt Engineering for Generative AI · Northeastern University ·
Fall 2026 · final project

TraceCase is an agent that investigates a failure in a small demo service using that service's logs,
traces and deploy history, and proposes exactly one fix. It releases nothing: a person must approve
that specific proposal, and if any byte underneath the approval changes before release, the release
is refused and a fresh approval is required.

The packet is in **[packet/](packet/README.md)** — ten documents indexed, eight of them written.

---

## Read in this order — ten minutes

| # | Minutes | Open | Why this one |
|---|---|---|---|
| 1 | 1 | this page, to the end | What runs, what does not, and who built it |
| 2 | 2 | [contracts/CONTRACT.md](contracts/CONTRACT.md) §0 and §5 | The five non-negotiables, and the three numbers that are measured separately and never merged |
| 3 | 1 | run `python3 -m unittest` and `python3 scripts/claimcheck.py` | The suite, and the tool that re-resolves every link in every document |
| 4 | 2 | [packet/gates.md](packet/gates.md) §0 and §7 | The one human gate, and the invalidation rule that is the project's controlled failure |
| 5 | 2 | [service/README.md](service/README.md#what-is-verified-and-what-is-not) | The table of what was actually executed against what was only written down |
| 6 | 1 | [docs/CONTRACT-CHANGES.md](docs/CONTRACT-CHANGES.md) C-001 | A place the pre-written contract was found wrong, and the cost of the fix stated plainly |
| 7 | 1 | [packet/audit-note.md](packet/audit-note.md) §4 | The Gap Account: what this review could not reach |

If you only have two minutes, read item 5. It is the honest part.

---

## What it is

Two sentences, as plainly as they go:

1. **The agent** (`agent/`) reads a run folder — `logs/`, `traces/`, `deploys/` — through exactly
   three read-only tools, writes down every byte it read as an `EvidenceRecord` with a locator, and
   proposes one diagnosis and one action, with each claim citing the evidence it rests on.
2. **The gate** (`agent/gate.py`) fingerprints that proposal over its action and over the live bytes
   its claims cite, asks a person to approve that fingerprint at a terminal, and on release
   recomputes the fingerprint from live state — refusing if it moved.

Everything else in the repository exists to make those two sentences checkable: a fault catalogue to
run against (`faults/`), an evaluation that keeps code's verdicts and a human's verdicts apart
(`eval/`), a demo service that can be broken on purpose (`service/`), and a link checker for the
documents (`scripts/claimcheck.py`).

---

## Language and toolchain

The agent, the checker, the gate, the evaluation and the tooling are **Python 3, standard library
only** — no third-party runtime dependency, no network, no API key required. The demo service is
separate and has its own stack.

| Part | Tool | Version | Note |
|---|---|---|---|
| agent, gate, eval, scripts | Python | **3.9.6** (`/usr/bin/python3`) and **3.15.3** (`/opt/homebrew/bin/python3`) | the full suite was run under both on 2026-12-16; both passed |
| demo service | Java | OpenJDK **17.0.19** (Homebrew) | `java -version` on this machine |
| demo service | Maven | **3.9.9**, via the Maven Wrapper only | there is no Maven and no Gradle installed; `./mvnw` fetches it into `~/.m2/wrapper` |
| demo service | Spring Boot | **3.3.5** | pinned in `service/pom.xml` |
| demo service | OpenTelemetry SDK | **1.43.0** | real tracer, real spans; the on-disk shape is the contract's, not OTel's |
| dependencies | PostgreSQL / Redis | 16-alpine / 7-alpine in `service/docker-compose.yml` | **never started — see below** |
| dependencies | Docker | client **29.2.1** | **daemon not running on this machine** |

---

## Running it

All commands are run from this directory (`final-project/`), with no API key and no network.

```bash
# the whole test suite
python3 -m unittest

# the document checker: opens every relative link in every .md file
python3 scripts/claimcheck.py

# the agent, on a checked-in fixture run folder
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01

# the tool allow-list, and the refusal (a name not on the list exits 2)
python3 -m agent tools
python3 -m agent tools --call rm_rf --args '{}'

# the human gate, against an existing run folder under evidence/runs/
python3 -m agent.gate show demo-integration
python3 -m agent.gate approve demo-integration      # refuses without a terminal
python3 -m agent.gate release demo-integration

# the fault catalogue
python3 faults/generate.py --list
python3 faults/generate.py --all --check            # prove determinism, write nothing

# the evaluation
python3 eval/harness.py --split held-out --out results/eval-held-out.json
```

Exit codes are the same everywhere (CONTRACT.md §3.5): `0` success · `1` partial · `2` refused ·
`3` not ready · `4` check failed. `claimcheck` uses only `0` and `1`.

**What I ran on 2026-12-16, and what came back:**

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 580 tests` · `OK` · under Python 3.9.6 and 3.15.3 both |
| `python3 scripts/claimcheck.py` | exit `1`: 6 broken links, 13 contract paths expected, 0 missing. The link total is deliberately not quoted here — it changed between two runs five minutes apart |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 …` | exit `0`, manifest written, 8 evidence records, `proposal_id: pr-0001` |
| `python3 -m agent tools` | the three read-only tools, and nothing else |
| `python3 -m agent tools --call rm_rf --args '{}'` | `REFUSED: tool 'rm_rf' refused: not in the v1 allow-list`, exit `2` |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds`, exit `0` |
| `python3 eval/harness.py --split held-out …` | ran; **0 runs found for 7 scenarios** — no evaluation has been performed yet |

**Do not quote that table.** Both counts moved repeatedly on the day it was written, as documents
and tests were still landing: the suite went 363 → 459 → 539 → 580 inside an hour, and the link
count went 18 → 200 → 415 alongside it. The table records one run at one moment; it is not a
property of the repository. Run the two commands yourself — that is what they are for, and
`claimcheck` exists precisely because a number written into prose goes stale while the prose goes
on asserting it.

`claimcheck` reported six broken links when this section was first written: the two packet documents
that had no owner and a `STRANGER-RUN.md` that did not exist. All three were written on 2026-12-16
and the current run reports **427 links checked, 0 broken**. They were left broken rather than
unlinked while the gap was real, so a tool's output showed it instead of an omission hiding it.

**The gate is driven by a person, not by this page.** `approve` refuses when stdin is not a terminal,
on purpose — a script piping the word APPROVE is exactly the failure the gate exists to prevent, so
the check is on the channel rather than on who claims to be using it. The approval records in
`evidence/approvals/` were typed by a person at a real terminal; nothing on this page produced them.
`tests/test_gate.py` covers the mechanism.

---

## What runs and what does not

**The Docker daemon was not running on the machine this was built on, and there is no Redis on it at
all.** Neither of those was worked around, and nothing in this repository pretends otherwise.

Everything below is a summary. The authority is the two tables in
[service/README.md § What is verified and what is not](service/README.md#what-is-verified-and-what-is-not).

**Runs, and has been seen to run:**

- The whole Python side: agent, tools, checker, fingerprint, gate, loop, fault generator, evaluation
  harness, baseline, and `claimcheck`. Offline, deterministic, standard library only.
- The service's Maven build (`cd service && ./mvnw -q -DskipTests package` → a 56 MB jar), the Maven Wrapper with no Maven
  installed, and the evidence emitters writing CONTRACT §2.6 shapes.
- The Spring app starting for real against a local PostgreSQL 14 on a scratch data directory,
  seeding products, serving a request that produced a real trace file, appending deploy records, and
  answering `GET`/`POST /admin/faults`.
- `scripts/service-up.sh` refusing cleanly with the daemon down, and `scripts/service-down.sh` being
  safe with it down.

**Does not run here, and is therefore unverified:**

- **Every Redis path** — cache hit, cache fill, invalidation, queue push, queue pop. There is no
  Redis on this machine.
- **The worker role in its entirety.** `PriceWorker` has never been started. It needs Redis.
- **`docker compose up`**, and therefore `scripts/service-up.sh` past its daemon check.
- **Four of the five faults** (stale cache, slow query, exhausted pool, queue backlog) producing the
  evidence the service README describes. Only the bad-config deploy record and the admin endpoint
  were actually exercised. Where a fault's evidence is described, that description is read off the
  code, not off a run.
- **`GET /price/{id}` ever returning 200.** It needs Redis.

Three more limits that matter as much as the Docker one:

- **The fault scenarios are synthetic.** Everything under `faults/scenarios/` was written by
  `faults/generate.py`, not emitted by a running service. The shapes are the real shapes and the
  ground truth is genuinely ground truth, but synthetic evidence contains only the noise its author
  thought to write. See [faults/README.md](faults/README.md#synthetic-and-why-that-is-fine).
- **No evaluation has been run and nothing has been scored.** `eval/harness.py` works and reports
  `0 runs found`; `eval/labels/` holds a template and a how-to and no filled-in label file. There is
  no accuracy number anywhere in this repository, and any that appears later must carry its counts
  and the 7-scenario caveat with it (see
  [eval/README.md § Honest limits](eval/README.md#honest-limits--read-this-before-quoting-any-number)).
- **No approval has ever been granted.** `evidence/approvals/gate-log.jsonl` holds one `show` event
  and no `approve`.

---

## Layout

```
agent/        the investigating agent: policy, model seam, loop, tools/, checker, fingerprint, gate
contracts/    CONTRACT.md — written 2026-12-14, before implementation
docs/         CONTRACT-CHANGES.md — every amendment to the contract, with the reason
eval/         RUBRIC.md, harness.py, baseline.py, labels/ — the three numbers, kept apart
evidence/     run folders, saved transcripts, the approval log
faults/       catalogue.json, generate.py, scenarios/ — 18 scenarios, 5 traps, 3 unanswerable
packet/       the ten documents
results/      computed results a document cites (empty: nothing has been computed yet)
scripts/      claimcheck.py, service-up.sh, service-down.sh
service/      the demo service that breaks (Java, own stack)
tests/        the test suite
sandbox/      scratch; never cited by a document
```

`python3 scripts/claimcheck.py` checks that every directory CONTRACT.md §1 names is actually here,
so this list cannot quietly drift from the contract.

---

## `scripts/claimcheck.py`

A link between documents is a claim, so something has to open the target. `claimcheck` is the same
idea as `agent/checker.py` turned on the prose: the checker re-reads a log locator and compares
bytes; `claimcheck` re-reads a markdown link and compares it against the filesystem. It:

- resolves every relative link in every `.md` file (`sandbox/` excluded), reporting each broken one
  with its source file and line number;
- resolves every `#anchor` against the headings of the document it points into, so a link to a real
  file at a renamed section is still caught, and names the nearest real heading when one is close
  (`#toolchain` → `#2-toolchain`);
- checks that every path named in CONTRACT.md §1 exists;
- re-checks every code citation written as `path.py:28-47` in a link's text: that the text names the
  file the link points at, and that the file really is that long;
- **collects** every "N tests" claim and every command-tagged code block across all documents and
  prints them together, so two documents disagreeing about the same number is visible at a glance;
- exits `0` when everything resolves and `1` otherwise, after a summary line of the form
  `links: N checked, M broken; files: N expected, M missing`.

It runs nothing. It does not execute a command it finds and it does not run the test suite — whether
two numbers describe the same suite is a human's call, and a tool that guessed would be inventing a
verdict. Those findings are printed under an `ADVISORY` heading and do not move the exit code unless
you pass `--strict`. Standard library only, offline, and deterministic: two runs on the same tree
produce byte-identical output.

Its own tests are `tests/test_claimcheck.py`, which build every tree they check in a temporary
directory.

---

## Honesty notes

- The contract writes the entry point as `python3 -m tracecase`; this build's package is `agent/`,
  because CONTRACT.md §1 names that directory. The discrepancy is flagged in `agent/__main__.py`
  rather than resolved by renaming something the contract fixed.
- Two documents in `packet/` (`premortem.md`, `audit-note.md`) are marked as drafts needing Ashwin's
  own rulings before submission. They say so at the top of themselves.
- Two of the ten packet documents do not exist: the brief and the transfer reflection.
  [packet/README.md](packet/README.md) says which, and links to them anyway so that `claimcheck`
  reports the gap instead of hiding it.
- `claimcheck` exits `1` on this repository today, and that is the correct answer. A checker that
  was made to pass by deleting the links it could not resolve would be worth nothing.
