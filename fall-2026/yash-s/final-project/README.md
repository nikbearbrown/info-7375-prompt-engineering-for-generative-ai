# Final Project — A Job-Search Agent with an Evidence-Bound Human Gate

INFO 7375 · Yash Saraf · Final Project (250 points). Due Sunday 2026-12-20, 23:59 ET; **my target is 2026-12-17.**

> **Status on 2026-12-14: preparation only. This folder has no agent, gate or frontend code yet.** Its only Python files are ten test skeletons and their support module. The skeletons fail until I write their expected outcomes. Nothing described below has been built or run. Every feature is a plan, written in the future tense. I will rewrite this README as each part is built, and only then describe it in the past tense.

## What it will be

A local job-search agent for **Priya Nair, a fictional persona**. It will read public job listings from two job boards, **Anthropic and OpenAI**. It will filter and score them, then propose postings for a shortlist. **It will never add anything to the shortlist by itself.** A person (me) approves, refuses or defers each proposal at a human gate.

Anthropic and OpenAI appear here **only as job boards**, read through their public listing endpoints. The running system will call **no model API**: not Claude, not OpenAI. Claude Code helps me write the code; the agent itself makes no model calls.

### The new part: an evidence-bound human gate

In JS5, an approval was bound to a fingerprint of the whole proposal. That proved *which file* I approved, but not *what I was shown*. In this project, each decision will be tied to **the exact review card on my screen**:

- the **SHA-256 of the card's content**: title, company, location, the full posting text, and the agent's outcome, reasons and evidence;
- the **full posting text**, never cut short (JS5's `show` once cut it at 6,000 characters);
- a **reason I write myself**, required for every decision.

If the card changes after I see it, my decision stops counting and the item goes back for review. The rules are in [CONTRACT.md](CONTRACT.md), which I complete and commit before any gate code is written.

## What changed since my October pitch

- **The pitch:** in October I pitched *actions-docs-qa* ([../final-project-film/](../final-project-film/)). On 2026-11-23 I changed the project to the job-search agent from JS1–JS5, because the pitch was not agentic in the way this brief requires ([../final-project-film-2/](../final-project-film-2/)).
- **The boards:** the film ([../final-project-film-2/SCRIPT.md](../final-project-film-2/SCRIPT.md)) promised three boards: Databricks, Anthropic and OpenAI. **This project uses Anthropic and OpenAI only. I dropped Databricks to save time.**
- **Kept from the film:**
  - a held-out set labeled before any tuning, including relevant jobs;
  - measuring misses, wrong keeps, and whether every decision has a reason;
  - five deliberate failures: a nonexistent board, a removed posting, a non-US job, too much experience, and a keyword-only match;
  - no paid API.

## Planned scope

| Brief requirement | Where it will live (planned) | Starting point |
|---|---|---|
| A loop that observes, decides, acts, records and stops, with exits and a budget | The agent loop. Request budget: at most 14 GETs per run | JS5 `run_js5.py`, `js5_worker.py`; JS4 `watcher.py` |
| Tools with a permission policy enforced in code | HTTPS GET to two allow-listed hosts only; writes only to listed folders | JS2 `policy.py`; JS4 `config/watch.json` |
| Memory or state | Seen postings and their changes; proposals; decisions; shortlist versions | JS4 `shared_memory.py`; JS5 records |
| A stop condition that is not "the model said done" | Budget spent, every board fetched or failed, the batch limit reached, or a pause | JS5 |
| A human gate bound to what I saw | Review cards with card hashes, full text and my reasons | **New**, from [CONTRACT.md](CONTRACT.md) |
| A local web frontend | Python standard library `http.server`, bound to 127.0.0.1. Pages: a job discovery dashboard, review cards, the shortlist, the run timeline, and the evaluation evidence | **New** |
| Evaluation that can say no | Development and held-out sets, blind labels, at least 5 deliberate failure cases, authorization rewording tests | [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md) |
| A controlled failure | Predicted first, triggered on purpose, caught by an independent check, recovered with review | JS5 `independent_check.py` |
| The packet | The ten documents in `packet/` | JS5 `packet/` |
| The three devices | The gate (my contract and tests), the sign-off, the driver's seat | — |
| The stranger run, the demo, sources, the log | `STRANGER-RUN.md`; a recording of at most 5 minutes (the MP4 stays out of GitHub); `SOURCES.md`; [FRICTIONAL.md](FRICTIONAL.md) | — |

Reused code is **copied into this folder** and traced to its source commit in [REUSE-MAP.md](REUSE-MAP.md). The project will not import anything from the JS1–JS5 folders, and those folders will not be changed.

## What it will never do

- Apply for a job, contact an employer or any person, send a message or an email, or log in anywhere.
- Send any request other than an HTTPS GET to the two allow-listed board hosts, within a fixed budget.
- Load anything from outside this computer into the web pages. The local server binds to 127.0.0.1 only.
- Call a model API at runtime.
- Read or show a real résumé or any real personal data. Only the fictional persona is used.
- Approve anything by itself, or count a decision whose card has changed.

## Files in this preparation milestone

| File | What it is | Who writes what |
|---|---|---|
| [README.md](README.md) | This file: the planned scope | Claude Code drafted it; I check it |
| [FRICTIONAL.md](FRICTIONAL.md) | My log, with prompts for my predictions | Claude Code wrote the prompts only. **The answers are mine** |
| [CONTRACT.md](CONTRACT.md) | The human-gate contract: a final draft for my approval, built from my 12 decisions and Claude Code's defaults (each rule tagged with its source) | **Approval and signature are mine** |
| [tests/test_essential_gate.py](tests/test_essential_gate.py), [tests/gate_test_support.py](tests/gate_test_support.py) | Ten essential gate tests, G01–G10, as skeletons, and their shared support (the planned harness interface). They fail until I fill in my table | Claude Code wrote the scenarios and code. They contain no expected values |
| [tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv) | The table of expected outcomes for G01–G10 | **The 40 expected values are mine** |
| [tests/test_my_gate.py](tests/test_my_gate.py) | My three executable gate tests, Y01–Y03 | **I selected and approved the scenarios and expected outcomes (2026-12-16).** Claude Code wrote the test implementation, at my request |
| [tests/my-cases/README.md](tests/my-cases/README.md), [tests/my-cases/gate-cases.csv](tests/my-cases/gate-cases.csv) | The test guide, the 48-row coverage checklist, and an empty case file | **The cases are mine.** Claude Code writes none |
| [REUSE-MAP.md](REUSE-MAP.md) | Each reused JS1–JS5 file, with its commit and hash, and the plan for it | Claude Code drafted it; I check it |
| [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md) | The development and held-out split, and the blind labeling workflow | Claude Code drafted it. **The sizes, the seed and every label are mine** |

## The order of work

Each step waits for the one before it. The commit order in git is the evidence.

1. **Commit this preparation milestone.**
2. **I write my predictions** ([FRICTIONAL.md](FRICTIONAL.md)), **approve and sign the contract** ([CONTRACT.md](CONTRACT.md)), **fill in the expected outcomes of the ten essential tests** ([tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv)), **approve my three test scenarios and review their implementation** ([tests/test_my_gate.py](tests/test_my_gate.py)) and **make my evaluation decisions** ([evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)), then commit them. **No gate or frontend code is written before this commit.**
3. I confirm the split sizes and the seed. The blind labeling tool is built and the samples are drawn. The held-out sample is **enriched** using the JS5 agent's earlier outcomes, so it does not represent the natural job distribution ([EVALUATION-DESIGN.md §3.2](evaluation/EVALUATION-DESIGN.md)). **I label it blind and seal the labels before any tuning.** They are unsealed only after the tuning is committed, and only then does this project compute any agent outcome for those postings.
4. The reused code is copied and checked. The review cards, the gate (written to my contract), the web UI and the evaluation are built. Claude Code encodes my test cases, and I review each encoding.
5. One supervised live run (only with my approval), then my review at the gate.
6. The controlled failure, the evaluation on the held-out set, and the packet.
7. The stranger run, the audit, the sign-off, the demo, then the push and the Canvas upload.

## Running it from a fresh clone (planned: these commands do not work yet)

**Toolchain (planned):** Python 3.9 or later, standard library only (to be tested on 3.9.6 and 3.13.5); git 2.25 or later; any web browser. No `pip install`, no API keys and no network access for the offline path.

**The minimum files for a fresh-clone run (planned names):**

| Needed for | Files |
|---|---|
| Running the agent offline | `agent.py`, `policy.py`, `postings.py`, `job_filter.py`, `claims.py`, `memory.py`, `proposal.py`, `fingerprint.py`, `review_card.py`, `pause.py`, `config/`, `rules/`, `persona/priya-nair.resume.example.json`, `fixtures/` (a small extract of saved public listings, plus synthetic cases labeled as such) |
| The gate and the web UI | `gate.py`, `app.py`, `web/` (local HTML and CSS only; nothing loaded from outside) |
| The tests | `tests/` (including `tests/my-cases/gate-cases.csv` and the network guard) |
| The evaluation | `evaluation/` (the cases, my labels and the results) |
| Checking the reuse | `check_reuse.py`, `reuse/PINS.json` |
| Not needed, and not included | JS1–JS5 folders, the full 26 MB raw listings, caches, credentials, anything under `local-only/` |

**The commands (planned).** The sparse clone downloads only this folder, which also shows that the project does not depend on its sibling folders:

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
cd fall-2026/yash-s/final-project
python3 -B -m unittest discover -s tests -v
python3 -B check_reuse.py
python3 -B agent.py --offline
python3 -B app.py
```

Then open `http://127.0.0.1:8765/` in a browser. The offline path is **SIMULATED**: it uses saved listings, every page says so, and nothing it adds is treated as live or written to the real shortlist ([CONTRACT.md C10.4](CONTRACT.md)). A live run (`python3 -B agent.py --live`) will be optional. It will need network access to the two board hosts and my recorded approval before it runs.
