# data-boundary

*Compiled by Claude on 2026-12-20. The classifications in Siddi's words are JS5's
[REGISTER.md §1 and its corrections](../inherited/REGISTER.md "expects: ## 1. Data and sources"). Five rows apply
those same rules to sources that did not exist in JS5. Claude classified them first; Siddi confirmed each one, two with
clarifications, on 2026-12-20 ([D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")), and they now carry Siddi's classification.*

## Every source and file

| Source or file | Classification | Where it is kept | Retention |
|---|---|---|---|
| Job postings: Stripe (Greenhouse), Notion (Ashby), Canva (SmartRecruiters), collected 2026-12-13 and 2026-12-20 (`data/collections/`) | Public (Siddi, REGISTER §1) | this folder | "retain for the course audit period" (REGISTER §1) |
| JS3's collection of 2026-11-26 (`data/js3-day1/`), the agent's first memory | Public: the same publicly accessible boards; the terms-of-use limitation below applies (Siddi confirmed, [D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")) | this folder, copied byte for byte ([PROVENANCE](../data/js3-day1/PROVENANCE.md "expects: Where it came from")) | as above |
| Jordan Lee persona (`data/persona_resume.json`) | Synthetic (REGISTER §1) | this folder | for the assignment |
| Evaluation sets (`eval/`): real postings and synthetic ones | Real ones public, synthetic ones synthetic (REGISTER correction 2) | this folder, frozen ([FROZEN.json](../eval/FROZEN.json "expects: sha256")) | for grading |
| Rules-filter and Claude verdicts (`runs/`, `evidence/evalset/`) | Generated project data (REGISTER §1) | with each run | for reproducibility and audit |
| Approval records and decided snapshots (`evidence/approvals/`) | Personal and audit data: Siddi's name, time, decision, fingerprint, note (REGISTER correction 3) | this folder, append-only | for grading and verification |
| Seeded controlled-failure records (`evidence/controlled-failure/`) | Synthetic experimental and audit data, every record labelled SEEDED; Siddi's two signed approvals are also personal data (Siddi, [D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")). The released seeded file has no top-level seeded label, a limitation kept in the audit note | this folder, apart from the real register (D17) | for grading |
| Siddi's public key (`config/allowed_signers`) | Personal and audit data: it names Siddi's signing principal. The private key and passphrase stay outside the repository and the submission (Siddi confirmed, [D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")) | this folder | for verification |
| Refusal log (`evidence/refusals.jsonl`, written when an action is refused) | Internal audit data: no key folder, no home path (review finding 7). Personal information in any future entry is personal data, redacted before publication (Siddi, [D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")) | this folder, append-only | for grading |
| The independent review (`evidence/audit/`) | Internally generated project and audit data; the redaction of the account name in its tool log stays (Siddi confirmed, [D32](../DECISIONS.md "expects: ## D32 · 2026-12-20, 20:40 ET")) | this folder | for grading |
| Text sent to Anthropic: posting text and the persona, with every Claude judgment | External data recipient (REGISTER correction 1) | Anthropic's service | "depends on the service's policies and settings" (REGISTER correction 1) |

**Terms of use** (checked 2026-12-20, D30): Greenhouse's and Ashby's published terms do not address this use.
SmartRecruiters' API policy may restrict how the Canva postings were collected and kept here, and compliance could
not be established ([SOURCES.md](../SOURCES.md "expects: ## The job boards' terms of use and API documentation")).
Siddi decided to keep the Canva postings here with that limitation documented: "Keep it, documented"
([DECISIONS.md D31](../DECISIONS.md "expects: ## D31 · 2026-12-20, 20:36 ET")).

## Never in this folder or the submission

- Siddi's private signing key: in Siddi's `~/.ssh/`. The agent never reads it; policy refuses key-like names
  ([js4/policy.py](../js4/policy.py "expects: SECRET_RE")). Only Siddi's own `ssh-keygen` opens it.
- The unredacted backup bundle from the history cleanup and `refs/original/`: on Siddi's machine only
  ([HISTORY-SANITIZED.md](../evidence/HISTORY-SANITIZED.md "expects: backup")).
- Siddi's real résumé and chat transcripts: "My real résumé and private chat transcripts will remain outside the JS5
  repository" (REGISTER correction 5). The session log Claude keeps for FRICTIONAL is outside this folder and ignored
  by git.
- The demo recording (MP4): kept out of GitHub, on Siddi's machine. `Final_Project_Agent.mp4`, SHA-256
  `F3885AE3D304BE1D4275A9DB22ABB1796FF39CC1B6209A27F9A442709DA781E3`; its link is in
  [README.md](../README.md "expects: ## The demo recording").

## Contesting a result

Siddi ([DECISIONS.md D29](../DECISIONS.md "expects: ## D29 · 2026-12-20, 19:34 ET"), verbatim):

> Anyone affected by an inaccurate result can report it directly to me using the posting ID and supporting evidence. I'll review the original evidence, investigate the discrepancy, and correct the result through a fresh supervised evaluation while preserving the original record for accountability.

## Retention and deletion

- **Siddi (REGISTER correction 4):** "For files committed to GitHub, I understand that deleting them from the latest
  version does not erase Git history or existing clones, so sensitive information will not be committed in the first
  place."
- **The agent** never deletes or overwrites history. Records are created once and logs are only appended to
  ([js4/policy.py](../js4/policy.py "expects: HISTORY_ROOTS")); D5: "prevent it from ... modifying historical
  evidence".

Next: [action-surface-map.md](action-surface-map.md "expects: # action-surface map").
