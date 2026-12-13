# 2. Data boundary

**The full answer is the register:** [REGISTER.md, section 1](../REGISTER.md) — says: "Saved public board responses"

**In one table:**

| Data | Comes in from | Kept where | Public? |
|---|---|---|---|
| Public board responses | three allow-listed board APIs | `runs/*/raw/`, committed | yes |
| Riley, the persona | written for the course | JS1 `persona/` | yes, and fictional |
| Evaluation cases | JS4's saved responses (real) and seven constructed cases | `eval/` | yes; the constructed ones are marked CONSTRUCTED |
| Atharva's decisions, names, review times | Atharva's sittings | `state/`, `config/approver.json`, `sitting.json` | **no: local only** |
| A redacted decision summary | `redact.py` | `runs/*_redacted/` | yes |
| A real résumé, contacts, job history | — | never in this project | — |

**What crosses the boundary, and how it's enforced:**
- **Only three hosts, GET only, HTTPS only:** [policy.py](../policy.py) — says: "ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com", "api.lever.co"})"
- **Personal records never reach GitHub:** [.gitignore](../.gitignore) — says: "state/approvals.jsonl"
- **The redacted summary leaves out the personal fields:** [REGISTER.md](../REGISTER.md) — says: "What it leaves out: the name, the typed prefix, the time of day, the review seconds, and the identity note."
- **Recruiter identifiers inside posting text:** [REGISTER.md](../REGISTER.md) — says: "111 tags, 30 distinct"
- **The persona boundary began in JS1:** [JS1 CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md) — says: "Showing a real résumé on screen or putting one on GitHub."

**What went to Claude:** repository files and public posting text, during development. At run time, the JS5 agent makes no Claude call: [REGISTER.md](../REGISTER.md) — says: "At run time: the JS5 agent makes no Claude call."
