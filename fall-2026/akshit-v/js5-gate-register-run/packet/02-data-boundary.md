# 02 · Data boundary

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**What crosses into the agent:** public job-board responses (Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`), fetched read-only over HTTPS from three allow-listed hosts ([agent5/policy.py](../agent5/policy.py) <!-- says: "ALLOWED_HOSTS = frozenset" -->), and one synthetic résumé ([data/resume_jack_spencer.json](../data/resume_jack_spencer.json) <!-- says: "jack.spencer@example.com" -->).

**What leaves the agent:** files under `out/` only (the permission policy refuses writes anywhere else, [GATE.md section 6](../../js2-loop-tools-diff/GATE.md) <!-- says: "**Writes:** only inside the output folder" -->), and the text of postings sent to Claude in tool-less sessions.

**What never crosses:** my real résumé, any credential, any message to an employer.

Every source and file, labeled public, synthetic or personal, with where it is kept, for how long and how it is deleted: [REGISTER.md](../REGISTER.md) <!-- says: "## Data" -->.
