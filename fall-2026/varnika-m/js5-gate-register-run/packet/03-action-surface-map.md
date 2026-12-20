# 03 · Action-surface map

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · **03 action-surface map** · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

**Capability** is what the code can do. **Authority** is who allowed it. JS1 chose the least autonomy that suffices
([../../js1-contract-and-watch/action-surface/ACTION-SURFACE.md](../../js1-contract-and-watch/action-surface/ACTION-SURFACE.md)):
Claude judges text with no tools, and my own Python does the fetching and writing.

| Action | Who or what can do it | Authority | External or irreversible? |
|---|---|---|---|
| **Read** the three public board APIs (HTTPS GET) | JS2's loop (`../agent/`) | me, per run: "go fetch" in chat, three times on 2026-12-13 | **external**: a request to an employer's server, in my name. Cannot be taken back |
| **Read** local files | the loop (policy: `config/`, `persona/`, `jobs/`, `fixtures/`); JS5 scripts (the run records and bodies) | APPROVAL.md; REGISTER.md | no |
| **Propose** a shortlist | `../js5/propose.py` | APPROVAL.md section 1 | no; a proposal is never rewritten |
| **Decide** on a proposal | **only me**, at a terminal (`gate decide`) | APPROVAL.md section 2, A1 | no, but my decisions are kept as evidence |
| **Write** the apply-later list | `gate apply`, only if A2–A9 hold, once | my decision + the re-check | no; local file |
| **Pause** | anyone with the folder (`gate pause`) | REGISTER.md section 2 | no |
| **Send, apply, email, message, log in, publish** | **nothing**: no code exists for any of it | — | (would be external) |
| **Push to GitHub** | me, by hand, after this packet | me | **external**, and Git history keeps it (02 data-boundary) |

**Where capability is wider than authority** (the seams):
- The JS5 scripts are not inside JS2's policy object. They could, in principle, read any file. Only my code review keeps them
  to the files above ([02-data-boundary.md](02-data-boundary.md)).
- Claude Code, which built this, has a general shell on my machine. The gate stops it from *deciding* (A1, recorded in
  [../gate-evidence/4-claude-shell-cannot-decide.txt](../gate-evidence/4-claude-shell-cannot-decide.txt)). But Claude Code
  could fake a terminal or edit files. It does not, because I review the diffs, not because it cannot.

The never-list, with what enforces each item, is in [../REGISTER.md](../REGISTER.md), section 3.
