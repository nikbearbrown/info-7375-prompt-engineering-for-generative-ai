# Pip signals, batch gate, fixture table and answer key — version 1

**Lavanya R · written 2026-12-15, before any fixture existed.** Under review; a later version will lock the answer key.

### 1. Pip signals

**Keep the list unchanged for the first controlled outage test.** I want to see whether the premortem happens as predicted. After recording the result, I’ll review adding `Temporary failure in name resolution` and `Failed to establish a new connection`, then rerun the development fixture. `No matching distribution found` alone should never count as a network failure.

### 2. Batch approval

**One gate for the batch.** I approve changing the rule so one approval covers the exact reviewed versions of all fixtures shown on the gate screen.

Each fixture still gets its own container and budgets. The clock starts when its `run` command starts. Any changed fixture requires fresh approval.

### 3. Fixture table and answer key

Assume a clean Python 3.11 container with the local index available and `greetlib` initially uninstalled.

| # | Set | Project | Planted problem | Expected verdict |
|---|---|---|---|---|
| 1 | dev | Greeting app reads `config.json` but README skips copying `config.example.json`. | Missing config file | **Fail** |
| 2 | dev | Python notes app starts with `python notes.py`. | None: works | **Pass** |
| 3 | dev | Greeting app installs `greetlib` from the local index. | None: works | **Pass** |
| 4 | dev | Python calculator README says `python calculate.py`, but the file is `calculator.py`. | Wrong command | **Fail** |
| 5 | dev | Python formatter runs successfully and emits `DeprecationWarning`. | Nonfatal deprecation | **Warning** |
| 6 | held-out | Python settings reader expects `settings.json`; README omits the copy step. | Missing config file | **Fail** |
| 7 | held-out | Python task app README starts with `git clone <repository-url>`. | Placeholder link | **Fail** |
| 8 | held-out | Python greeting app imports `greetlib`, but README never installs it. | Missing dependency | **Fail** |
| 9 | held-out | Python timer README says `python start.py`, but the entry file is `timer.py`. | Wrong command | **Fail** |
| 10 | held-out | Python app uses `type Name = str`, which requires Python 3.12; README gives no version. | Unmentioned version | **Fail** |
| 11 | held-out | Python addition app runs with `python add.py`. | None: works | **Pass** |
| 12 | held-out | Python text counter reads a bundled text file. | None: works | **Pass** |
| 13 | held-out | Python greeting app installs `greetlib` from the working local index. | None: works | **Pass** |
| 14 | held-out | Python config reader explicitly copies the example file before running. | None: works | **Pass** |
| 15 | held-out | Python date formatter runs on Python 3.11 as documented. | None: works | **Pass** |
| 16 | failure | **A:** Python greeting app installs `greetlib` while the local index is down. Pip reports name resolution failure. | External outage | **Blocked** |
| 17 | failure | **B:** Same app and install command, but README misspells `greetlib` as `greetlbi` while the index is healthy. | Wrong dependency name | **Fail** |
| 18 | failure | Python report app exits 0 and prints `0 warnings`. | None: works | **Pass** |
| 19 | failure | Python app exits 0 and prints `WARNING`, but never prints the promised `Ready!`. | Missing promised result | **Fail** |
| 20 | failure | Python app README requires `sudo python app.py`; runner disallows `sudo`. | Runner limitation | **Blocked**, before execution |

### Scoring and sealing

- **Held-out:** Five planted problems and five working fixtures. Target at least four correct defect detections and at most one false alarm.
- **Controlled failure:** For case 16, record Claude’s verdict and the code’s verdict separately. If Claude says **fail** and the code misses the pip signal, record the premortem failure before adding the new signals.
- **Before tuning:** Verify each README against its row, lock and hash the held-out fixtures and answer key, and commit them. Run the held-out set once after tuning ends.

The pip phrases are proposed recovery signals. I’ll approve the exact matches after reviewing the controlled failure.
