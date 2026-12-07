# 02 · Data boundary

The full inventory, with labels, storage, retention and deletion, is [REGISTER.md section 1](../REGISTER.md#1-data) <!-- says: "My real résumé, contacts, application tracker" -->. In short:

- **In:** public board responses from two allow-listed hosts ([policy.py](../agent/policy.py) <!-- says: "ALLOWED_HOSTS = frozenset" -->), a synthetic persona, and my own hand labels.
- **Out of bounds:** my real résumé, contacts, tracker and conversation transcripts. They are not in the repository, and `.gitignore` blocks `resume.json` ([.gitignore](../.gitignore) <!-- says: "resume.json" -->).
- **Writes:** `out/`, `state/`, `notes/`, `approved/`. Never `approvals/`, which only the human's command writes ([tests/test_js5.py](../tests/test_js5.py) <!-- says: "test_agent_cannot_write_approvals_but_can_write_approved" -->).
- **Boundary tests carried from JS2:** host lookalikes, POST, path traversal and symlink escape are all blocked ([JS2 BOUNDARY_TABLE](../../js2-loop-tools-diff/BOUNDARY_TABLE.md) <!-- says: "boards-api.greenhouse.io.evil.com" -->).
- **People in the data:** no email addresses in any saved run. Names were not scanned ([REGISTER.md section 1](../REGISTER.md#1-data) <!-- says: "I did **not** scan for personal names" -->).
