# 2. Data boundary

Ethan Gomes · INFO 7375 · 2026-12-12

**What it may touch, and how each item is labeled,** is in [REGISTER.md §1](../REGISTER.md) <!-- says: "the raw Greenhouse and Lever API responses" -->: job postings (public),
Evan (synthetic), my labels and approvals (personal), and git metadata (personal, and public once pushed).

**What never crosses the boundary:** my real résumé, credentials, and anyone's contact details. The never-list is in
[REGISTER.md §3](../REGISTER.md) <!-- says: "**store another person's data**" -->, and the refusal goes back to
[JS1](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js1-contract-and-watch/CONTRACT.md) <!-- says: "No real resume is considered for this." -->.

**The one place the boundary is thin:** the raw posting text names a few employees ("report to …"). It is kept only inside the raw
posting, for integrity, and never extracted ([REGISTER.md §4](../REGISTER.md) <!-- says: "this register deliberately does not repeat their names" -->).
