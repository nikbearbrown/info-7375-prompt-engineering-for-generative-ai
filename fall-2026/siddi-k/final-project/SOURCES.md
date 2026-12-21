# Sources and AI assistance

Started 2026-12-17 (US Eastern, system clock). New sources are added as the
project uses them. Siddi's own statements are quoted word for word.

## Who helped draft Siddi's decisions

Siddi's decisions are saved in [DECISIONS.md](DECISIONS.md).

| Decision | Help with drafting, in Siddi's words |
|---|---|
| D1: which system to build, and why (18:27 ET) | At 18:32:59 ET: "D1 was initally made my chatgpt for an understanding however I typed it on my own" |
| D2–D6: the contract and the premortem (18:32 ET) | At 19:57:27 ET: "Yes, ChatGPT helped me draft answers 2–6. I reviewed them and agreed with the decisions." |
| D7: contract review, AI help, evaluation set (19:57 ET) | At 20:11:56 ET: "No not entirely no assistant helped me"; then, asked which was meant, at 20:18:42 ET: "An assistant is only helping me summarize our contents so that i stay in track, however every decision is made by me.." |
| D8: readings 8–10, two more scenarios, labelling (20:18 ET) | Same message, at 20:18:42 ET: "An assistant is only helping me summarize our contents so that i stay in track, however every decision is made by me.." |

For D9–D23, Siddi's standing statement of 2026-12-17, 20:18:42 ET applies. Each decision's provenance line in
DECISIONS.md says whether it was typed or pasted.

In [FRICTIONAL.md](FRICTIONAL.md "expects: AI assistance: ChatGPT helped me"), sent on 2026-12-20 at 18:44 ET,
Siddi describes the same help (verbatim):

> AI assistance: ChatGPT helped me initially with D1 where it helped me draft some answers, however those answers were included with my words, I needed AI assitance to draft it in a neat, concise way, so whenever I was checking with claude code I only used chatgpt to help me frame the message I intended to send.

ChatGPT, and the assistant Siddi mentions for D7–D8, were used by Siddi
outside this repository and this Claude Code session. Neither is part of the
agent, and nothing in this folder calls either one.

## Claude (Claude Code)

Claude Opus 5.5 (`claude-opus-5-5`), running in the Claude Code desktop app,
wrote these from Siddi's decisions:

- [CONTRACT.md](CONTRACT.md)
- the contract tests: `tests/test_contract_*.py` and `tests/contract_helpers.py`
- the saved test runs in `evidence/contract-tests/`
- the synthetic evaluation postings

The same Claude session (updated 2026-12-20) also wrote the implementation against those tests, every fix after
the independent review with its regression tests, `README.md`, `data/js3-day1/PROVENANCE.md`,
`CONTROLLED-FAILURE.md` (apart from Siddi's quoted prediction and assessment), `evidence/implementation/ISSUES.md`,
`packet/audit-note.md` (apart from Siddi's quoted predictions and judgments) and the saved runs in
`evidence/`. Every commit Claude made ends with a `Co-Authored-By: Claude Opus 5.5` line.

Inside the agent, the only model is Claude, called through the `claude` command
line in `js4/claude_cli.py` with its tools turned off (inherited from JS4/JS5).

## Code inherited from earlier assignments

The JS5 agent (`js4/`, `js5/`, `check/`, `tools/`, `tests/`, `config/`,
`prompts/`, `state/`, `notes/`, `data/`) was copied unchanged from
`fall-2026/siddi-k/js5-gate-register-run` at commit `b227f46b`. The copy is
commit `ad56ef0f`.

## Data

- **Persona:** `data/persona_resume.json`, the fictional Jordan Lee (inherited
  from JS4/JS5). No real person's résumé is used.
- **Job postings:** public postings from the public job-board APIs of three companies (Greenhouse for Stripe, Ashby
  for Notion, SmartRecruiters for Canva):
  - `data/js3-day1/2026-11-26T02-59-56Z`: JS3's collection of 2026-11-26, the agent's first memory. Copied into this
    folder on 2026-12-20 from JS3's commit `40f9ea3e`, byte for byte (`data/js3-day1/PROVENANCE.md`).
  - `data/collections/2026-12-13T11-26-29Z` and `2026-12-13T11-29-30Z`: JS5's two runs, inherited from JS5 (the first
    crashed and is kept).
  - `data/collections/2026-12-20T02-52-00Z` and `2026-12-20T04-34-57Z`: this project's supervised runs A and B.
- **Evaluation set:** real public postings taken from that collection, plus
  synthetic postings that Claude wrote on 2026-12-17. Every synthetic posting
  starts with "SYNTHETIC POSTING" and names no real company. The count and
  origin of each posting are in `eval/`.

## Tools

- **OpenSSH `ssh-keygen`** (OpenSSH 9.8p1, as installed with Git for Windows)
  signs and verifies approvals. Claude checked its behaviour by running it on
  2026-12-17:
  - `-Y sign` and `-Y verify` work.
  - A tampered message fails verification.
  - Running `-y -P ""` on a key reveals whether it has a passphrase.

  No external documentation is cited yet.
- **Python 3.13.2,** standard library only.

## The independent review

A separate Claude Code process (Claude Code 2.1.353, model `claude-opus-5-5`), started by Claude at Siddi's request
(D20), ran from 2026-12-20 00:44:45 to 00:51:44 EST. It had read-only tools (Glob, Grep, Read) and reviewed an
export of commit `c62ff99a`, without Siddi's predictions or the audit note. Its brief, its findings (verbatim) and its
tool log are in `evidence/audit/`.

## Claude output inside the agent, and where it is saved

The agent's Claude judgments (model `claude-sonnet-5-5`, tools off) are saved unmodified, with the run they belong
to:
- `runs/<run>/worker_b_claude.jsonl` and `runs/<run>/js5/claude/`: the supervised runs (2026-12-13, 2026-12-20).
- `evidence/evalset/`: the development runs (live 2026-12-19 19:18 and 21:22 ET) and the held-out run (21:40 ET).
- `evidence/controlled-failure/R3-claude-judge-stripe-8144196.json`: the live judgment of the changed posting
  (2026-12-19).

## The demo recording

- **File:** `Final_Project_Agent.mp4`, recorded and narrated by Siddi on 2026-12-20; kept on Siddi's machine, not in
  this folder or on GitHub.
- **SHA-256:** `F3885AE3D304BE1D4275A9DB22ABB1796FF39CC1B6209A27F9A442709DA781E3` (458,365,388 bytes; 6:34.8).
  Computed by Claude with `Get-FileHash -Algorithm SHA256` at 2026-12-20 15:59:16 ET; length read with `ffprobe`.
- **Link:** <https://drive.google.com/file/d/1UzVwzRHAQR-6U1AUymCCQckCVOnsMIZl/view?usp=sharing> (given by Siddi
  at 15:58 ET; Claude has not opened it).
- **Claude output in it:** Claude has not watched the recording, so this file does not say what it shows. Every
  command in the demo plan Claude gave Siddi runs offline and makes no Claude call; Claude output those commands
  print is saved output already listed above.
- **Length:** the brief asks for five minutes or less. Siddi's words on keeping this one are D27 in
  [DECISIONS.md](DECISIONS.md "expects: D27").

## Outside documentation

None is cited. The behaviour of `ssh-keygen` that the code relies on was established by running it (above, and the
tests in `tests/`).

## Licenses

- No third-party code or packages are included: the agent uses Python's standard library only.
- Python (PSF License) and OpenSSH's `ssh-keygen` (BSD-style licence) are used as installed tools and are not
  redistributed here.
- The job postings are public listings served by the companies' public board APIs. They are kept in this repository
  as evidence for this coursework. No record here shows that each board's terms of use were checked for keeping such
  copies.
- The course repository's own `LICENSE` (MIT) and `ATTRIBUTION.md` are at the repository root and are unchanged.
