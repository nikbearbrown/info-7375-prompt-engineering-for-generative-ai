# SOURCES (JS5)

## What this was built from

- **Shreyash's own JS4 agent:** `fall-2026/shreyash-y/js4-plan-evidence-memory` at `90b5991` (its final
  commit, PR 74), copied unchanged in `3a60d88`.
  - It brought the JS2 loop and policy (`jsagent/`), JS3's filter v1.1 (`js3/`), and JS4's watchers,
    claims, independent checks and notes store (`js4/`).
  - It also brought the persona, the boards, the budgets, JS4's 274 tests and the runs of Days 1–3.
  - JS4's own SOURCES file is [`JS4-SOURCES.md`](JS4-SOURCES.md). It lists what JS1–JS4 were built from.
- **Used from JS4 without change** in JS5's code:
  - `js4/sourcetext.py`: posting text read the way JS4's checks read it, for `posting_sha256`;
  - `js4/checks.py`: sentences, the pay sentence, the EEO and work-authorization terms, for S3;
  - `js4/lookup.py`: the own-page allow-list and fetcher, for the effect boundary;
  - `js3/filtering.py`: filter v1.1, for the evaluation set and the proposal.
- **The course:**
  - the JS5 brief;
  - Chapter 13: the six-field proposal, the canonical fingerprint, the approval predicate and its
    three wrong versions;
  - Chapter 14: the register's seven fields, retention as a lifecycle, consent and the contest route,
    and "simulated people are not consent";
  - Chapter 15: `validate_packet` and its ten names, the casebook's eight parts, the claim-to-evidence
    graph, auditing the reviewer, the Gap Account and the sign-off template.
  - The chapters were read from the course repository. Claude Code saved working copies outside this
    folder and read them directly. No helper agent summarized them.
- **Not used:** the Reallocation Engine, and the instructor's personal-brand tool. This work makes no
  claim about Shreyash himself apart from what he decided and typed.

## Data

- **Public:** the Day 4 LIVE run (`runs/20261213-day4-LIVE/`), fetched 2026-12-13 03:32 EST from three
  public job-board APIs, GET only. Day 3's saved bytes (`runs/20261206-day3-LIVE/`) are the real half
  of the evaluation set.
- **Synthetic:** Alex Morgan (fictional, JS1); the four planted evaluation postings (`evalset/planted/`,
  each a real Day 3 posting with one change written in the file); test fixtures
  (`tests/js5_fixtures.py`, with every approver SIMULATED).
- **Personal:** Shreyash's answers (`inputs/`) and his decision records (`gate/`). See
  [REGISTER.md](REGISTER.md).

## Claude

- **Claude Code**, the desktop app (`claude-opus-5-5`), on 2026-12-13. It wrote the code, tests and
  documents. It ran the commands and the LIVE run on Shreyash's go-ahead. It asked Shreyash every
  question whose answer had to be his.
- **The packet review** was a separate, read-only Claude session. Its date, interface and model label
  are recorded with its output in [`review/`](review/).
