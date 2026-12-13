# data-boundary

*Index page compiled by Claude on 2026-12-13 from the documents it links. The register itself is Siddi's.*

- Every source and file, labelled public, synthetic or personal, with storage, retention and deletion:
  [REGISTER.md §1](../REGISTER.md "expects: ## 1. Data and sources"), with
  [Siddi's corrections to that table](../REGISTER.md "expects: ### Corrections to the table above (Siddi, about 06:24 ET)").
- What leaves the machine to Anthropic on every judgment (persona fields plus the posting's title, location and
  requirements text): [REGISTER.md](../REGISTER.md "expects: What goes to Anthropic").
- What the agent must never collect: [REGISTER.md §3](../REGISTER.md "expects: collect private information about other people").
- Enforced in code, not only in prose: reads and writes outside the folder are refused
  ([js4/policy.py](../js4/policy.py "expects: writes are allowed only under")), and anything personal is kept in an
  ignored folder that is never committed ([.gitignore](../.gitignore "expects: private/")).
- The real résumé and conversation transcripts are not in this folder; only the fictional persona is.

The data boundary constrains the action surface: [action-surface-map.md](action-surface-map.md "expects: ALLOWED_HOSTS").
