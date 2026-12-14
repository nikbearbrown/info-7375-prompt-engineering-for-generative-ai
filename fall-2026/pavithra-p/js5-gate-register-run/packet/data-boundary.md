# data-boundary

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

The full register is [REGISTER.md](../REGISTER.md). In short:

- Public: the board responses in evidence/raw/, the memory built from them, the released shortlists in out/.
- Synthetic: the persona (data/rohan-mehta.resume.json, "FICTIONAL EXAMPLE PERSONA") and the PLANTED evaluation cases in evalset/cases.json.
- Personal: my name in the approval records (approvals/decisions.jsonl) and the reviews of my plan (review/). My transcripts, chats, real résumé and any credentials never enter this folder.

What leaves my machine:
- posting text and the persona go to Anthropic through `claude -p` during a live run (prompts/ and runs/*/claude/);
- everything tracked in git is public on GitHub once I approve a push.

What crosses the boundary on purpose and what never does is the same list in the register's "Who can read and write" part: the agent writes only where its code allows; Claude Code, as my tool, could write any file here, which is why approvals rest on a trust assumption ([APPROVAL.md](../APPROVAL.md) section 11).

A stop at the boundary: REGISTER.md section 7 says that if a new kind of data appears that the register cannot label, every run and release stops until I add a row. No code detects this. It is a rule I follow, not a check (audit finding 10).
