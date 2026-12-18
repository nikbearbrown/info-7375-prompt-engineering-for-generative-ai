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

The implementation that follows will be Claude's too. Every commit Claude made
ends with a `Co-Authored-By: Claude Opus 5.5` line.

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
- **Job postings:** public postings that the agent collected from the public
  job-board APIs of three companies on 2026-12-13
  (`data/collections/2026-12-13T11-29-30Z`, inherited from JS5).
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

## To add before submission

- The independent review session.
- Every Claude response shown in the packet or the demo, each with the date it
  was received.
- Any outside documentation consulted later.
