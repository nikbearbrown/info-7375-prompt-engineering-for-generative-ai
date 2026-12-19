# Gates

*Packet document 5 of 10 (Chapter 15). Each gate binds a consequential step to exact content and to a responsible decision. **[CONTRACT.md](../CONTRACT.md) is authoritative for the decision gate**; this file lists every gate in the workflow and must not contradict it. Drafted by Claude Code on 2026-12-18.*

| # | Gate | What the approver sees | What the approval is bound to | Who | Enforced by | Status (dated) |
|---|---|---|---|---|---|---|
| **G1** | The contract and my tests, before any gate code | [CONTRACT.md](../CONTRACT.md), the G01–G10 expected outcomes ([tests/my-cases/](../tests/my-cases/)) and Y01–Y03 | The commit `7c1e2cd2`; the gate code came later (`6255d355`) | Me | Git order | Passed 2026-12-16 |
| **G2** | A decision on one card: `approve`, `refuse`, `defer`, `needs_advice` | The review card: the full posting text, score, reasons, evidence, authorization notes and the first 12 characters of the card hash ([C2.1](../CONTRACT.md)) | The SHA-256 of that card, recomputed from disk when I submit and again when the item is added; the proposal fingerprint; my written reason ([C3.4](../CONTRACT.md), [C4.3](../CONTRACT.md)) | Me, through the review page: a POST that passes the Host, Origin and token checks ([A10](../CONTRACT.md)). The approver is a typed name; nothing authenticates the person (audit F5) | [gate.py](../gate.py), [app.py](../app.py); tests G01–G10, Y01–Y03 and the regressions | Built. No real (LIVE) decision yet. In the SIMULATED controlled failure (2026-12-19): an approval sent by Claude Code was refused (`card_changed`); I then recorded `needs_advice` |
| **G3** | Revoking an entry | The shortlist page, with each entry's card hash | The decision file and its SHA-256; my reason ([C9.1](../CONTRACT.md)) | Me | [gate.py](../gate.py) | Built |
| **G4** | Resuming after a pause | The pause state on every page | A logged command with my reason of at least 20 characters ([C11.4](../CONTRACT.md)) | Me, command line only | [pause.py](../pause.py) | Built |
| **G5** | A supervised live run | The run ID and its request budget | `config/live-approval.json` for that run ID, signed by an approver; refused before unsealing | Me | [agent.py](../agent.py) preflight | Not used yet |
| **G6** | Each tuning change | The development case or variant behind it, and the diff | One commit per change, naming the case or variant ([§3.3](../evaluation/EVALUATION-DESIGN.md), step 4) | Me | Git order; the held-out seals | Done 2026-12-18 in one commit (`04610dd0`), not one per change: the commit message and a comment at each added alternative name the variant (RD01–RD05, RD08, RD09) |
| **G7** | Unsealing and the held-out evaluation | The seal check results | The committed SHA-256 values; the held-out results written once ([§3.3](../evaluation/EVALUATION-DESIGN.md), steps 5–7) | Me | [seal.py](../evaluation/seal.py), [evaluate.py](../evaluation/evaluate.py), [rewording.py](../evaluation/rewording.py) | Passed 2026-12-18: every seal matched; the held-out results were written once (`heldout.json`, `rewording-heldout.json`) |
| **G8** | The sign-off | The packet, the evidence and the "Not checked" list ([CONTRACT.md §13](../CONTRACT.md)) | My signature, or my reasons for withholding it | Me | — | Drafted by Claude Code on 2026-12-19 and corrected after the audit; not signed yet |

## What no gate can prove

[CONTRACT.md §13](../CONTRACT.md): who typed a decision, whether I read the full text, whether my reason is true or careful, and whether a posting means what it says. These go in the sign-off as "Not checked".
