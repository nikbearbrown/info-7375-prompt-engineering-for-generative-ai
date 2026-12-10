# decisions/: Aditya's decision records (APPROVAL.md §7)

- **What belongs here:** one JSON file per decision (`schema: "js5-decision/1"`).
- **Who may write them:** only Aditya Raj, or Claude Code transcribing one of his messages **verbatim**. A transcription is labeled in `recorded_by`, with the date of his message.
- **What never belongs here:**
  - a synthetic decision. Those live in `evidence/controlled_failure/formal/decisions_synthetic/` and in the tests.
  - a template. `python3 -m js5 decision-template` prints one to the screen, and a blank template is `INVALID_DECISION`.
- **How the gate reads this folder:**
  - The gate only **reads** these files. Nothing in `js5/` writes here.
  - `revoke` records in this folder are applied at G6.
