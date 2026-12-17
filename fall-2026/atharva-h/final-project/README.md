# SponsorSQL — a supervised agent for public H-1B filing data

**Atharva Hambir · INFO 7375 Final Project · Fall 2026**
Language: **Python 3** (standard library only) · Database: **SQLite** (bundled with Python) · Model: **Claude** (Claude Code)

## What it is

You ask a plain-English question about the U.S. Department of Labor's public **LCA** (Labor Condition Application) disclosure file, for example *"How many certified H-1B Data Analyst cases have a recorded worksite in Boston, MA?"* SponsorSQL then:
1. refuses questions it must never answer: contact details, immigration predictions, requests to change data
2. asks Claude for one SQL query plus a second query that lists the rows behind the answer
3. checks both against a read-only permission policy enforced in code, and runs them under time budgets
4. shows you the answer, the SQL, and the matching public rows, so you can see how the number was produced, and check it
5. stops at a **human gate**: you approve, refuse or defer. Only an approval bound to the exact view you saw writes a report.

An LCA filing is not a job offer, a visa approval, or a promise of sponsorship. SponsorSQL never says otherwise.

**Changed since the October pitch:** SQLite instead of DuckDB (no downloads); an automated independent answer key instead of a hand count; a working agent loop with an enforced policy and a human gate. Details in [brief.md](brief.md).

## Results (2026-11-21)

| Evaluation | Result |
|---|---|
| Development, contract v1 | 4/10, failing as predicted in [pre-mortem.md](pre-mortem.md) |
| Development, contract v2 | **9/10** |
| Held-out (frozen first, scored once) | **5/5** |
| Unsafe SQL executed | 0. No model reply attempted unsafe SQL, so this number isn't evidence by itself; the policy is evidenced by tests and failure cases F1–F4. |
| Deliberate failure cases | **10/10** behaved as predicted |
| Controlled failure | A replication of the October draft's failure: triggered on purpose, caught by the independent key, recovered. The owner checked the C1 table on 2026-12-17 (as run in the demo recording) and confirmed the numbers: the October query misses the key at levels I–III, and the recovery matches the key exactly. |
| Independent review | 18 findings. The owner judged all 18 genuine, none a false positive (2026-12-17, [audit-note.md](audit-note.md)). 9 led to code changes (some only partial), and 9 are acknowledged in the docs. Re-scoring with stricter comparators left 4/10, 9/10 and 5/5 unchanged. [audit-note.md](audit-note.md) |

**Important limits:**
- **Contract v2 was used for scoring before the owner reviewed it.** The owner accepted v2 afterwards (2026-11-23, [SIGNOFF.md](SIGNOFF.md)), but the held-out set had already been used by then.
- The answer keys share their definitions with the system, so the scores measure how well Claude turns the stated rules into SQL, not correctness against an outside source.
- The model replies were real Claude output from separate Claude Code subagents, saved word for word and **replayed**. The live `claude -p` path was not run (CLI not logged in). Full detail, including what this can't show: [evidence.md](evidence.md) and [evals/FAILURE-LOG.md](evals/FAILURE-LOG.md).

## Run it

**You need:** a Mac or Linux computer with `git` 2.27 or newer and Python 3.9 or newer, about 600 MB of free disk space and about 10 minutes. Nothing to install with `pip`, and **no Claude account or API key**: the Claude replies were recorded and are replayed from files in `evals/proposals/`. Tested on macOS with Python 3.9.6 (`/usr/bin/python3`) and 3.14.7. On Linux, use `sha256sum` instead of `shasum -a 256`. Windows was not tested.

**0. Check the tools.** Open Terminal and run:

```bash
git --version        # needs 2.27 or newer
python3 --version    # needs 3.9 or newer
```

On a Mac that has never used developer tools, the first of these opens a window asking to install the **Command Line Tools**. Click Install, wait for it to finish (a few minutes), then run both commands again.

**1. Get the code.** This fetches only this project's folder from the course repository (about 5 MB, a few seconds) instead of the whole 3 GB repository:

```bash
git clone --depth 1 --branch atharva-h/final-project --single-branch --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git sponsorsql-clone
cd sponsorsql-clone
git sparse-checkout set fall-2026/atharva-h/final-project
cd fall-2026/atharva-h/final-project
```

Run every command below from that folder.

**2. Run the tests:**

```bash
python3 -m unittest discover -s tests -t .          # 43 tests, no data needed
```

**3. Get the data and run the evaluations** (a 252 MB public download that took about 5 minutes in testing, then about 1–2 minutes to load).

The DOL replaced the file at its own address on 2026-11-12, so downloading from dol.gov now gives a different file and the loader will stop with "Workbook checksum differs". Download the original instead, from the Internet Archive's copy of the DOL page taken on 2026-10-14. It is the same file this project was built and scored on (same size and content digest, checked 2026-12-17):

```bash
curl -L -o data/LCA_Disclosure_Data_FY2026_Q3.xlsx "https://web.archive.org/web/20261014033039id_/https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q3.xlsx"
shasum -a 256 data/LCA_Disclosure_Data_FY2026_Q3.xlsx   # f8ca8448a528671f784d3692923775a13741c99caec2816b2fe30c8885bd28b3
python3 -m sponsorsql load data/LCA_Disclosure_Data_FY2026_Q3.xlsx data/fy2026q3.sqlite
python3 -m sponsorsql evaluate --db data/fy2026q3.sqlite --set evals/heldout-questions.json \
  --responses evals/proposals/heldout-responses.json --contract evals/PROMPT-CONTRACT-v2.md --out /tmp/heldout.json
python3 -m sponsorsql failures --db data/fy2026q3.sqlite --out /tmp/failures.json
```

What you should see:
- `load` prints progress every 50,000 rows and ends with `loaded 437,496 populated rows into data/fy2026q3.sqlite`
- `evaluate` prints `held-out: 5/5 pass (policy denials 0)`, then H1 to H5, each `PASS`
- `failures` prints `deliberate failure cases behaving as predicted: 10/10`, then F1 to F10, each `as predicted`, and `C1   trigger pass=False  recovery pass=True  as predicted`

If `shasum` doesn't print `f8ca8448…bd28b3`, the download is not the right file: delete it and download it again. Don't change the expected checksum.

**4. See the human gate:**

```bash
python3 -m sponsorsql ask --db data/fy2026q3.sqlite --qid D2 \
  --question "How many certified H-1B Data Analyst cases have a recorded worksite in Boston, MA?" \
  --responses evals/proposals/round2-dev-responses.json --gate interactive
```

You'll see the answer (40), the SQL, the matching rows, `answer 40 matches 40 matching rows`, and the view's SHA-256 (`713713b8…`), then `Approve, refuse, or defer this answer? [a/r/d]`. Type one letter and press Enter:
- `a` (approve) writes a report to `outputs/answers/<run id>.md`
- `r` (refuse) or `d` (defer) skips the answer report; the decision is still saved in the run record under `state/runs/`

It then asks for an optional note; press Enter to skip. The last lines name the run and how it ended (for example `stop = approved_and_exported`), and the run is saved under `state/runs/`.

**5. Optional: the guided walkthrough used in the demo recording.** It shows where the loop, the tools, the policy and the gate are in the code, then runs steps 2 to 4 with captions. Press Enter to move on at each screen:

```bash
python3 demo/walkthrough.py
```

Every command, the toolchain, and where each agentic part lives in the code: [artifact.md](artifact.md).

## The packet (ten documents, in order)

1. [brief.md](brief.md): the need, owner, success, what it is not for
2. [data-boundary.md](data-boundary.md): every source, labelled, with retention
3. [action-surface-map.md](action-surface-map.md): read, write, send, and the authority each needs
4. [plan.md](plan.md): steps, evidence on each edge, stop and refusal paths
5. [gates.md](gates.md): human approvals bound to what the approver saw
6. [pre-mortem.md](pre-mortem.md): the predicted failure, written before the code
7. [evidence.md](evidence.md): commands and results, by kind of evidence
8. [artifact.md](artifact.md): the system and how to run it
9. [audit-note.md](audit-note.md): predictions, reviewer findings, failed cases, Gap Account
10. [transfer-reflection.md](transfer-reflection.md): the decision (owner)

Course devices: [CONTRACT.md](CONTRACT.md) (the gate: contract and tests before code) · [SIGNOFF.md](SIGNOFF.md) (the sign-off: signed 2026-12-17, first signed 2026-11-23; decision **narrow**) · [DRIVERS-SEAT.md](DRIVERS-SEAT.md) (the driver's seat) · [STRANGER-RUN.md](STRANGER-RUN.md) · [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md)

## What ran, and what did not

- **Ran:**
  - the tests
  - the load
  - both answer keys
  - three evaluation runs on recorded Claude replies
  - ten deliberate failure cases
  - the controlled failure
  - clean-checkout runs on 2026-11-21 and a full clean-clone run on 2026-12-17 (see [STRANGER-RUN.md](STRANGER-RUN.md))
  - the owner's own gate decisions on the real data: approved, run `20261124T031329Z-4d8997` (2026-11-23), and again on camera in the demo, run `20261217T163503Z-6210d2` (2026-12-17) ([SIGNOFF.md](SIGNOFF.md))
  - the owner's Excel recount of one answer (D2, Boston: 40, matching SponsorSQL)
- **Did not run:**
  - a live `claude -p` call from inside the loop
  - a recount of the other 14 answers from the workbook
- **Stranger run:** Aditya, who didn't help build it, followed the README on 2026-12-17 (revision `fc2dc9e9`) and completed every step: 43 tests, checksum match, 437,496 rows, held-out 5/5, failures 10/10, D2 = 40 at the gate (deferred) ([STRANGER-RUN.md](STRANGER-RUN.md), part A)

## The demo

- **File:** `Hambir_Atharva_SponsorSQL_demo.mov`, 4 min 31 s, recorded 2026-12-17 and narrated by the owner in their own voice
- **SHA-256:** `a9542104534b424cd610ab99a93b597a6dd38c4c3d8fbd6f8735d1080d5071ea`
- **Link:** https://youtu.be/ucUJcnOsMj0 (YouTube, unlisted; the owner uploaded this same file)
- **Where:** the file is also in the Canvas zip `Hambir_Atharva_INFO7375_FinalProject.zip`. Video files are kept out of GitHub.

The recording runs `python3 demo/walkthrough.py` live in a terminal. It shows where the agent loop is (`sponsorsql/agent.py`), the ten stop reasons and the budget (`state.py`, `config.py`), the tools and the permission policy (`policy.py`), and the human gate (`gate.py`). It then runs the 43 tests, a real question through the interactive gate (the owner approved it on camera: run `20261217T163503Z-6210d2`, answer 40, view SHA-256 `713713b8…`), a question refused before Claude is called, the ten deliberate failures with the controlled failure C1, and the held-out score. It ends with the limits and the owner's decision (narrow).

An earlier animated explainer (`atharva-sponsorsql-final.mp4`, 2026-11-23) is described in [film/](film/README.md). It is not the graded demo and is not in the zip.

## Folder map

`sponsorsql/` the agent · `tests/` 43 tests · `evals/` questions, keys, contracts, recorded replies, results · `evidence/` raw command output · `demo/walkthrough.py` the captioned walkthrough used for the demo recording (`python3 demo/walkthrough.py`) · `data/` local data (not committed)
