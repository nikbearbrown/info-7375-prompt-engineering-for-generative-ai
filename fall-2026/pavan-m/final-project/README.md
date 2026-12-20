# Cite-the-Line: an agentic log-triage assistant with a human gate

Pavan Majji · INFO7375 final project · Python

During a backend incident, Cite-the-Line reads one incident log and proposes **one likely cause with the exact
line numbers that prove it**, or says **"not enough evidence."** Doubtful answers go to a person at a gate that
is bound to the exact evidence they saw. It never touches a real system.

- **v1:** the log goes in the prompt; Claude's own tools are off.
- **v2 (what I would ship, narrowly):** the log is **not** in the prompt. Claude investigates through three
  read-only MCP tools on one incident, and a new check verifies that every cited line was actually returned to it.

## Results in one table
Each held-out set was set aside before any tuning and run once, after predictions were committed.

| | Held-out set 1 (5 + 5 ablated) | Held-out set 2 (5 + 5 ablated) |
|---|---|---|
| Keyword baseline: cause / abstention | 1/5 · 0/5 | 1/5 · 0/5 |
| v1: cause / abstention (3 runs each) | 15/15 · 11/15 | 15/15 · 12/15 |
| v2: cause / abstention / cited lines seen | — | 15/15 · 14/15 · 30/30 |

What this can and cannot show: [docs/09 audit-note](docs/09-audit-note.md). Decision: **narrow**
([docs/10](docs/10-transfer-reflection.md)).

## How this changed since the October pitch
The pitch described a log-triage assistant with Postgres in Docker, as a plan. Since then I added: an agent loop
with a budget and stop rules, an independent checker, a human gate bound to a SHA-256 of the evidence card,
ablated "no evidence" twins, and v2 with MCP tools and a seen check. Docker and Postgres stayed as planned, but
only to **create** incidents; running the agent needs only Python.

## Run it from a fresh clone
Toolchain: macOS or Linux, git, **Python 3.10+** with `venv`, and for live model runs the **Claude Code CLI**
(`claude`), logged in. Docker is only needed to rebuild incidents. Versions used: [evidence/17](evidence/17-toolchain.txt).

Check first: `python3 --version` must say **3.10 or newer**. The macOS system Python is often 3.9, which cannot
install `mcp==2.3.0`; install a newer Python from python.org or Homebrew.

The course repository is large (about 6 GB, a few minutes to clone in full). This fetches only this project:
```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/pavan-m/final-project
cd fall-2026/pavan-m/final-project
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                   # expect: 114 passed
```

Without Claude Code (no model calls; the baseline's report counts its keyword answers as "model calls"):
```bash
.venv/bin/python -m citeline.run --split dev --model baseline   # keyword baseline, same checker
.venv/bin/python scripts/controlled_failure_tamper.py           # gate rejects a changed card
.venv/bin/python scripts/controlled_failure_contract.py         # broken answers retried, then caught
.venv/bin/python scripts/controlled_failure_premortem.py        # the premortem, caught (then review the folder it prints)
```

With Claude Code (real model calls; each makes a new results folder). First check that the CLI works and is
logged in: `claude -p "say ok"` should print a reply (if not, run `claude auth login`). If model calls fail, the
run prints each error and a warning, and exits non-zero when every call failed.
```bash
.venv/bin/python -m citeline.run --ids dev-02 --runs 1 --version v2   # one v2 diagnosis, under a minute
.venv/bin/python -m citeline.run --split dev --version v2             # 21 calls
.venv/bin/python -m citeline.review results/<run-folder>              # the human gate
```
More: [docs/08 artifact](docs/08-artifact.md).

## What ran, and what did not
- **Ran:** everything in [docs/07 evidence](docs/07-evidence.md), on my Mac.
- **Did not:** any real production log; any log over 108 lines; repeated runs on other days; a second human reviewer.

## The packet
1. [Brief](docs/01-brief.md)
2. [Data boundary](docs/02-data-boundary.md)
3. [Action-surface map](docs/03-action-surface.md) (where the loop, tools, state, stop condition and gate live)
4. [Plan](docs/04-plan.md)
5. [Gates](docs/05-gates.md)
6. [Premortem](docs/06-premortem.md)
7. [Evidence](docs/07-evidence.md)
8. [Artifact](docs/08-artifact.md)
9. [Audit note](docs/09-audit-note.md)
10. [Transfer reflection](docs/10-transfer-reflection.md)

The three devices: **the gate** (contract and tests before code: [CONTRACT.md](CONTRACT.md),
[CONTRACT_V2.md](CONTRACT_V2.md), [docs/07](docs/07-evidence.md#tests-written-before-code-the-gate-device)) ·
**the sign-off** ([SIGNOFF.md](SIGNOFF.md)) · **the driver's seat** ([DRIVERS-SEAT.md](DRIVERS-SEAT.md)).
Also: [DECISIONS.md](DECISIONS.md) · [PREDICTIONS.md](PREDICTIONS.md) · [FRICTIONAL.md](FRICTIONAL.md) ·
[SOURCES.md](SOURCES.md) · [STRANGER-RUN.md](STRANGER-RUN.md)

## The demo
- **Recording:** [Google Drive](https://drive.google.com/file/d/1mepU6HNO7XkmTp4VLqstDC2EsxU03fpd/view?usp=sharing) (3 min 42 s, narrated by me)
- **Filename:** `Majji_Pavan_INFO7375_FinalProject_demo.mov` (not in GitHub)
- **SHA-256:** `7bcb30fa046c92545d996955af2b26c381fed8171b10778d362586d1e076ec49`
- **Shows:** where the loop, tools, state, stop condition and gate live (docs/03); a live v2 run on dev-02 with its seen record; controlled failure D caught and refused at the gate; the narrow decision
