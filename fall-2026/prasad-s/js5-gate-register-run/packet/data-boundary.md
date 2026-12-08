# data-boundary

Chapter 15: sources, classifications, provenance, access, retention, deletion and exclusions, labeled by the project's real policy rather than the label most likely to pass.

- **Where it is.** [REGISTER.md §1](../REGISTER.md#1-data) is this project's data boundary: every source and file, its label, where it is stored, how long it is kept and how it is deleted. The labels and the policy behind them are in [its header](../REGISTER.md).
- **The labels.** Public, public (derived), synthetic, personal and unknown. The project holds no "internal" data, and "public (derived)" names data computed from public postings. Policy 702's definition decides "personal", including a name inside a public posting.
- **Provenance.** Every board response the agent saves carries a sidecar with its SHA-256 and fetch time. Constructed and seeded data name their source and their one change in their own files: [eval/constructed/](../eval/constructed/), [supervised/](../supervised/) and [evidence/seeded/demo2/](../evidence/seeded/demo2/).
- **Exclusions.** Never stored: my real résumé; the sealed set's contents ([SEAL.md §7](../SEAL.md#7-what-i-wont-do)); and, in a committed file, another person's email address, kept out by the staging scan ([REGISTER.md §1](../REGISTER.md#1-data)) and by the gate's escalation ([REGISTER.md §5](../REGISTER.md#5-deferral-stop-and-ask-a-person)).
- **Retention and deletion.** Committed files stay while the repository stands, and local copies until the final project's score is out ([REGISTER.md §6](../REGISTER.md#6-what-this-register-does-not-do)).
- **What it constrains.** The [action-surface-map](action-surface-map.md): the agent reads only what this boundary names and writes only where it allows.

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.
