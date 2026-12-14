# Action-surface map

Packet document 03 of 10. Drafted with Claude (claude.ai, 2026-12-13); every link below was opened by tools/check_links.py, which checks the quoted text is in the target.

| Surface | What the agent can do | Who acts |
|---|---|---|
| Read | GET to two allow-listed job-board hosts only | agent |
| Write | local files under out/ and evidence/ | agent |
| Approve | write an approval record bound to a fingerprint, with --confirm | a person (rithika-s) |
| Never | apply, email, message, log in, send a draft | nobody, by design |

## Links

- [Only GET is allowed](../agent/policy.py) - says: "ALLOWED_METHODS = frozenset({"GET"})"
- [Approval needs the fingerprint prefix](../js5/approve.py) - says: "--confirm"
- [No apply, email, message or login](../REGISTER.md) - says: "Apply to a job, email, message, or log in"
