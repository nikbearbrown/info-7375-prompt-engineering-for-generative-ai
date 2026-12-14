# action-surface-map

Packet document 3 of 10 (Ch15 L122). It shows what the workflow **can** do (capability), separated from what it **may** do (authority). It is constrained by the [data boundary](data-boundary.md): only public and synthetic data enters any action, and nothing personal is sent anywhere.

| Surface | Capability (code) | Authority (who allows it) | External? | Reversible? | Enforced by |
|---|---|---|---|---|---|
| Read two job-board APIs | `jsa/net.fetch`: HTTPS GET to `boards-api.greenhouse.io` and `api.ashbyhq.com` only, no redirects | Mayank (G9) | reads an external public API | n/a | `policy.check_url`; `tests/test_rules.py::PolicyTests::test_allow_list` |
| Read saved JS3/JS4 runs | file reads under the two named run folders | Mayank (G1, F1) | no | n/a | they are absent from `policy.WRITE_ROOTS`, so they cannot be written |
| Propose a shortlist | `js5.py propose`: writes `runs/<id>/`, `proposals/<id>.json` and `.review.md` | standing: proposing is not acting | no | yes (delete) | `policy.write_path` |
| Record a decision | `js5.py decide`: writes `decisions/<id>.json` with O_EXCL | an approval counts only if its approver field reads exactly "Mayank Bhadrasen". Anyone can write a file, and the code checks the name, not the person. Mayank typed both real approve commands himself ([f1-chat](../notes/f1-chat-2026-12-10.txt)) | no | the file can be revoked (`js5.py revoke`) | `gate.predicate` condition 2 |
| **Write the shortlist: the one consequential effect** | `js5.py execute`: `shortlist/approved-<date>.json` with O_EXCL | a valid approval: all 7 predicate conditions at the effect boundary | no | **partial**: the file can be deleted; what Mayank read cannot be unread | [gates.md](gates.md), [APPROVAL.md §2](../APPROVAL.md) |
| Apply, email, message, log in | **none**: no code path exists | nobody | — | — | absence. Checked by inspection ([CLAIMS.md row 11](../CLAIMS.md)) |
| Contact OGS / TA / an employer | **none**: an "escalate" record only | nobody | — | — | absence |
| Call Claude | **none in `js5.py`**; the audit review (`claude -p`) is run separately, read-only, by Claude Code at Mayank's request | Mayank (A1) | yes: Anthropic | no | outside the agent; prompt and response saved in `review/` |
| Publish | `git push` by Mayank | Mayank | yes: GitHub | no (history) | outside the agent |

**Compared with JS2.** JS2's permission policy ([GATE.md §6](../../js2-loop-tools-diff/GATE.md)) had one consequential write, `state/seen-ids.json`, allowed only through a human approve. JS5 keeps that shape and adds content binding, expiry and single use.
