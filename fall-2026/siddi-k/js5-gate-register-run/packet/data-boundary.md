# data-boundary

*Index page compiled by Claude on 2026-12-13 from the documents it links. The register itself is Siddi's.*

- Every source and file, labelled public, synthetic or personal, with storage, retention and deletion:
  [REGISTER.md §1](../REGISTER.md "expects: ## 1. Data and sources"), with
  [Siddi's corrections to that table](../REGISTER.md "expects: ### Corrections to the table above (Siddi, about 06:24 ET)").
- What leaves the machine to Anthropic on every judgment (persona fields plus the posting's title, location and
  requirements text): [REGISTER.md](../REGISTER.md "expects: What goes to Anthropic").
- What the agent must never collect: [REGISTER.md §3](../REGISTER.md "expects: collect private information about other people").
- Enforced in code, not only in prose: reads and writes outside the folder are refused
  ([js4/policy.py](../js4/policy.py "expects: writes are allowed only under")). The real résumé and conversation
  transcripts are kept out of the repository ([.gitignore](../.gitignore "expects: private/")); only the fictional
  persona is here.
- **Committed although personal or possibly personal** (corrected 10:16 ET after reviewer finding 10): the approval
  records, which REGISTER classes as personal, hold Siddi's name, times and notes and ARE committed
  (`evidence/approvals/`); raw board responses under `data/collections/` and `runs/` may name recruiters or hiring
  managers (REGISTER §4). REGISTER's retention and deletion answers give no period or method; open.

The data boundary constrains the action surface: [action-surface-map.md](action-surface-map.md "expects: ALLOWED_HOSTS").
