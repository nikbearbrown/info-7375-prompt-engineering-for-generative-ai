# Data boundary — WorthLoop

**Date:** 2026-12-18

[Brief](brief.md) → Data boundary → [Action-surface map](action-surface-map.md)

## Classification

The classification follows [REGISTER.md](../REGISTER.md) §1 and its
definition of personal information, drawn from Northeastern's Policies
702 and 125. A source being public does not make the personal information
inside it non-personal. A committed file is publicly exposed regardless
of its data classification. Internal means working material intended for
the project, not a promise that a committed file is private.

| Source or file group | Label and contents | Storage |
|---|---|---|
| Greenhouse and Ashby board APIs; saved live response bodies | Public postings, potentially personal information within their text | Live bodies in `evidence/`, gitignored; committed hashes and fetch times |
| Frozen JS1/JS2 corpus, saved lookup responses and probes | Public postings; potentially personal portions | Sibling evidence folders and committed `evidence/` |
| `resume_persona.json` | Synthetic, Alex Rivera and his seven fields | Committed; never a real résumé |
| `config.json`, `.gitignore`, `agent/`, `tools/`, project Markdown contracts, README and packet documents | Internal project material, publicly exposed when committed; author attribution is personal | Repository |
| `state/`, `output/`, `notes.md`, evidence hash sidecars | Public derived data; quotes may include personal information; seeded records may be synthetic | Repository; raw live bodies excluded |
| `supervised/p1/`, real proposals and real packet | Public derived evidence with potential personal text; persona claims are synthetic | Repository subject to screening |
| `supervised/constructed/`, `eval/constructed/`, seeded fixtures, `tests/fixtures/`, `tests/expected/` and test scripts | Synthetic or constructed from public material; internal test definitions | Repository |
| `claims/`, constructed proposals and constructed packets | Synthetic claims and postings | Repository |
| `proposals/approved/`, `outbox/` packet copies | Synthetic for the three final handoffs; exact approved content | Repository |
| `approvals.tsv`, `outbox/receipts.tsv` | Personal where they name the reviewer or record a person's answers; mixed with public-derived/synthetic hashes and decisions | Repository |
| `vault/`, `eval/final/`, `eval/pair/` | Public derived manifests, labels, verdicts and reports; internal evaluation material before reveal; synthetic twin in pair | Repository; seal access rules apply |
| `eval/judge_prompt_v*.txt`, `eval/judge_replies/`, `transcripts/`, any locally created `requests/` | Internal prompts and tool requests; public-derived replies; potentially personal if they quote identifiable people | Committed evidence or local session files |
| `review/`, `PREDICTIONS.md`, `DECISIONS.md`, `FRICTIONAL.md`, `FRICTIONAL-RESPONSES.md`, `STRANGER-RUN.md` | Internal review material publicly exposed when committed; personal names, consent and judgments | Repository |
| Peer evidence | Personal: consented name and responses; usernames and computer names not required | `review/peer_answers_2026-12-18.txt`, `review/stranger_run_terminal_2026-12-18.txt` |
| Git metadata, local chats, Claude Code sessions, contest correspondence | Personal or internal, depending on content; provider-side retention after deletion unknown | Git history, local machine, account or mailbox |
| Real résumé, credentials, private applicant records | Personal or confidential; outside scope | Not collected by WorthLoop |

This inventory groups files with the same role instead of treating
each generated report or fixture as a distinct policy. The more
detailed inherited inventory is [REGISTER.md](../REGISTER.md) §1.
A new file with a different kind of data must be classified before
it is staged. Unknown content is not permission to publish it.

## Retention and deletion

Committed records remain in the course repository's history. Removing a
file in a later commit does not delete its earlier copies, and repository
history is not under the student's sole control. No promise of erasure
from GitHub is made.

Under REGISTER.md, uncommitted live bodies, throwaway run copies and
local session files are kept until the final project score is out,
then deleted locally. Chat deletion uses the provider's interface;
provider-side retention after deletion is not established here.
Contest correspondence stays in the mailbox and is deleted under the
register's retention rule. Test copies created by the verifier are
removed when the verification finishes.

## Controls and limits

- No real applicant data or credentials enter this prototype.
- Posting text is data, never instructions. Public text may still
  include names or addresses. The pre-commit screening rule in
  REGISTER.md applies to generated output and staged files.
- An email address in posting text triggers escalation at approval.
  The escalation record gives its position rather than the address.
  Constructed packet 6 was refused after a peer answered the question
  about its fictional recruitment address. See [gates](gates.md).
- The address check does not detect every kind of personal information.
  It is not a comprehensive privacy or anonymization guarantee.
- Held-out data is governed by [SEAL.md](../SEAL.md); normal agent and
  MCP paths must not expose sealed postings. The evaluation exception
  is limited to the procedure in [FINAL_CONTRACT.md](../FINAL_CONTRACT.md).
- The peer consented to being named; unnecessary device identifiers
  are excluded from the submitted evidence.

The data boundary is a prerequisite for the
[action-surface map](action-surface-map.md): permission to read a
file is not permission to transmit or publish its contents.
