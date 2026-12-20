# Data boundary

*Drafted by Claude Code from the repository and its records, for Ethan to check. Checked by Ethan on 2026-12-19; changes: none. Rows on the independent review added 2026-12-20 and checked by Ethan on 2026-12-20. Rows on the stranger run added 2026-12-20 and checked by Ethan on 2026-12-20.*

Every source and file DataSentry touches, labelled **public, synthetic, internal, personal or unknown** by the policy
that actually governs it, with where it lives, whether it is committed, and how long it is kept. Nothing is labelled
unknown.

## Sources and files

| Item | Label | Governing policy | Where | Committed? | Retention and deletion |
|---|---|---|---|---|---|
| NYC TLC monthly trip files: yellow 2026-09, 2026-10, 2025-02, 2026-06; green 2026-09, 2026-10 | **public** | [NYC.gov Terms of Use](https://www.nyc.gov/html/data/terms.html) (the licence the [AWS open-data registry](https://registry.opendata.aws/nyc-tlc-trip-records-pds/) lists for these records) | `data/raw/`, `data/heldout/<set>/`, `data/heldout-v2/<set>/` | No. Only their sha256, in the manifests and `results/*/data.json`. | Kept on Ethan's machine for the project. Delete `data/`; `setup_data.py` downloads and rebuilds them. |
| Clean samples: development, held-out and the controlled failure's copy | **public** (derived: rows filtered and sampled from the files above) | as above | `data/clean.parquet`, `data/green/`, `data/v2/`, `data/controlled-failure/`, `data/heldout*/<set>/clean.parquet` | No (sha256 only) | As above; rebuilt identically by `setup_data.py` |
| Planted copies | **synthetic** (public rows with defects planted by code) | made by DataSentry's own code | `data/heldout*/<set>/planted/`, `runs/<run>/exam/planted-*/*.parquet` | No (sha256 only) | As above; rebuilt by the planters from their recorded seeds |
| Plans and answer keys | **synthetic** | made by the planner and code | `runs/<run>/exam/plan.json`, `plan-check.json`, `planted-*/answer_key.json`; held-out keys in `data/heldout*/<set>/planted/` | Run plans and keys: yes. Held-out keys: no (sha256 only). | In git history, permanently once pushed |
| TLC documentation PDFs: yellow and green data dictionaries, trip record user guide | **public** | NYC.gov Terms of Use | `docs_source/` (downloaded by hand in a browser, 2026-12-17) | No (URLs and sha256 in `docs_index/MANIFEST.json`) | Local; delete `docs_source/` |
| Documentation passages the agents search | **public** (derived from the PDFs, plus pandera 0.29.0's docstrings, MIT) | NYC.gov Terms of Use; MIT | `docs_index/` | Yes | In git history |
| Run records: state, trace, prompts, each agent's session output, checks, scores, citations | **internal** (made by the project: model output about public data) | the project's own; this machine's home folder replaced by `~` before writing | `runs/<run>/` | Yes, interrupted runs too | In git history, permanently once pushed |
| Gate and scoring records: decisions, Ethan's reasons, the views shown, results after approval | **internal**; the reasons are Ethan's own words, published by him | the project's own | `approved/`, `runs/<run>/gate/` | Yes | In git history |
| Ethan's documents: contract, decisions, predictions, notes, packet | **internal**, authored by Ethan and published by him | the project's own | `CONTRACT.md`, `packet/`, top-level `.md` files | Yes | In git history |
| Ethan's conversations with Claude Code while building this | **personal** | the course's privacy rule: transcripts stay on his machine | Claude Code's local history on Ethan's machine | **No, never** (tests/test_must_never.py checks for transcripts) | Ethan's to keep or delete |
| Commit metadata: Ethan's name and university email | **personal** (his own) | disclosed by Ethan as his course submission identity | git history | Yes, by his choice | Permanent once pushed |
| The demo recording: Ethan's voice and screen | **personal** (his own) | shared by Ethan for grading | Ethan's machine and the Canvas zip | No (`*.mp4` is in `.gitignore`); link, filename and SHA-256 in the README | Ethan's to keep or delete |
| Claude Code login credentials | **personal**, secret | Claude Code's own credential store | Claude Code's store on Ethan's machine | **No, never**: no code reads them (tests/test_must_never.py checks for credentials) | Managed by Claude Code |
| The reviewer's copy of the repository (added 2026-12-20) | **internal** (a copy of the committed files at `b31b84aa`, without the audit note or git history), plus **public** data rebuilt by the reviewer's own `setup_data.py` run | the project's own; the TLC files under NYC.gov Terms of Use | `Prompt_Engineering/DataSentry_Review_Copy_b31b84aa/` on Ethan's machine, outside the repository (about 966 MB, with the data and a `.venv`) | **No** | Ethan deletes it after submission |
| The review record (added 2026-12-20) | **internal**: the reviewer's prompt, the exact command, start and end times, and its findings as returned | the project's own | `Prompt_Engineering/DataSentry_Review_Record/` on Ethan's machine, outside the repository | **No**; the prompt and every finding are quoted in [the audit note](09-audit-note.md) | Ethan's to keep or delete |
| The stranger's name and his run report (added 2026-12-20) | **personal** (Akshit's, a classmate): his first name, his machine and versions, and his account of the run; his Windows user folder appears only as `...` | his agreement to be named, given to Ethan | [STRANGER-RUN.md](../STRANGER-RUN.md), including his report in full | Yes | Permanent once pushed; changed if he asks (see "Other people's data") |

## What leaves the machine

| Flow | What is sent | Label | When |
|---|---|---|---|
| Model calls, through Claude Code to Anthropic | Prompts and tool results: column names and types, column profiles (counts, minimum, maximum, quantiles and the five most frequent values of a column), documentation passages, the checks, and clean-copy counts. Never whole rows, and never a held-out set in any form. | public-derived and internal | Each live run (1 planner call and up to 3 writer calls) |
| Building this with Claude Code, and the independent review (added 2026-12-20) | Through Claude Code to Anthropic: the files Claude read and the output of the commands it ran, and, while building, Ethan's conversation with it. This can include the code, the records, rows of the public data and planted answer keys; the reviewer read June 2026's answer key in a scratch copy (audit note, finding 1). It is not part of DataSentry's own runs, so the never-held-out rule for the agents doesn't apply to it. | public, internal and personal (Ethan's conversation) | Throughout the build, and once for the review (2026-12-20, 00:07–00:17) |
| Downloads from the TLC's public file host (`d37ci6vzurychx.cloudfront.net`) | Requests for six public monthly files | public | `setup_data.py` and the data scripts, once per file |
| `git push` to GitHub | The committed files above | public and internal | Only when Ethan says so |

Nothing else is sent. DataSentry itself sends no messages and posts nothing, and the system's only subprocesses are
`claude` and read-only `git` (tests/test_must_never.py).

## Other people's data

- **Whose it is:** the trip records describe taxi trips, so they're about drivers' and passengers' journeys. The TLC
  collects them and publishes them as open data.
- **What the five columns contain:** pick-up and drop-off times, passenger count, trip distance and fare. That means no
  names, no licence or medallion numbers, no locations and no payment details.
- **Consent:** no individual's consent was sought. The data is published by the City for public use, and this project
  uses it as published.
- **Contesting a result:** DataSentry makes no decision about any person, driver or trip. Its results are about checks
  (did a set of rules catch planted defects?). Anyone who believes a trip record is wrong would contest it with the
  TLC, which publishes it. No row is changed, flagged to anyone, or published by this project.

**The stranger run (added 2026-12-20).** [STRANGER-RUN.md](../STRANGER-RUN.md) names the classmate who ran the project
and includes his report.

- **Whose it is:** Akshit's: his first name, the machine and versions he used, and his own account of the run. No
  surname, contact details or account names; his Windows user folder appears only as `...`.
- **Consent:** he agreed to be named in the submission.
- **Changing it:** if he asks, his name is replaced with "a classmate" throughout, including in his report, in a new
  commit. Earlier commits stay in the git history once pushed.
