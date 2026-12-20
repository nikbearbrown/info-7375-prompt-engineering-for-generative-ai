# 02 · Data boundary

Every source and file the system reads or writes. Labels:
- **public**: published by its owner for anyone;
- **synthetic**: invented for this project;
- **internal**: mine, about my project, contains no one's personal data;
- **personal**: identifies or belongs to a person;
- **unknown**.

## Sources and files

| Source / file | Label | Read or written by | Submitted? | Retention and deletion |
|---|---|---|---|---|
| Greenhouse boards `pinterest`, `databricks`; Ashby `ramp`; Lever `palantir` (public posting APIs, no login) | public | `agent/final.py` OBSERVE (GET only, allow-listed hosts) | raw responses are **not** submitted (`runs/*/evidence/` ignored) | raw kept locally until the course ends, then deleted; the posting text of proposed items is kept inside `proposal.json` |
| `runs/<run>/proposal.json`, `REVIEW-SHEET.md`, `loop.jsonl` | public text + internal metadata | written by the loop | yes | kept as evidence |
| `runs/final-live-20261219/FULL-TEXT.md` | public (posting text, unchanged) | written for my review | yes | kept |
| `persona/resume.json` (Mira) | synthetic | rules | yes | — |
| `fixtures/demo/`, `fixtures/controlled-failure/`, `eval/final-fixtures.jsonl` | synthetic (one real public posting in the controlled-failure board, labelled) | tests, demo, evaluation | yes | — |
| `eval/labelled.jsonl` (71 rows: my labels plus public posting text) | internal labels on public text | evaluation | yes | — |
| `runs/approvals/*.json` (my decisions: name "yudan", time, note, passphrase id) | internal | written by `decide` | yes | kept; a decision is never edited, only superseded |
| `runs/final-state/memory.json` (first-seen dates, my rejections) | internal | loop and `decide` | yes | kept; deleting it makes the agent forget my rejections |
| `config/approver-secret.json` (salted PBKDF2 hash of my passphrase) | personal (a credential) | `set-passphrase`, `decide`, `check` | **never** (git-ignored, left out of the zip) | deleted after the course |
| Claude review: prompt and answer (`review/`) | internal (model output about my documents) | the separate review session | yes | kept; sent to Anthropic when run |
| My conversations with Claude | personal | — | **never** | stay on my machine |
| My real résumé, contacts, tracker | personal | **not used anywhere** | never | — |

**Unknown:** whether each board's terms of use allow republishing posting text in a course repository. I read only public APIs meant for job widgets, made at most 4 listing requests and 15 lookups per run, and did not check each company's terms (review finding 20). If a company objects, its text is removed.

No other file is of unknown status. Every file under `runs/` is listed in `runs/LARGE-FILES.md` or is small enough to read.

## Other people's data

- The postings are company documents, not personal data. Some name a recruiter or a hiring manager. Those names **are** kept, inside the stored full text (`proposal.json`, `FULL-TEXT.md`, `eval/labelled.jsonl`), and are submitted with it. The agent does not extract them or act on them (review finding 20).
- Nobody's consent is needed for a public posting. If a company asked, deleting its evidence files and the items in `proposal.json` removes it.
- **Contesting a result:** a skipped posting always carries its reason, with the quoted sentence (`proposal.json` → `skipped`). Anyone affected can point to the sentence and show it was misread. The rule is in `agent/rules5.py`.

## Links

- [the git-ignore list keeps the secret out](../.gitignore) — "config/approver-secret.json"
- [the policy that limits hosts and writes](../agent/policy.py) — "is not on the allow-list"
- [the allow-list of hosts](../config/allowlist.json) — "boards-api.greenhouse.io"
- [what the system can do with these files](03-action-surface.md#read-write-send) — "never"
