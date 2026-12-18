# data-boundary — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The inventory
of record is the REGISTER data table ([REGISTER: Data](../REGISTER.md#data)). This page summarizes it and
adds what JS5 created.

## Sources and classes (by the project's real policy)
| Source or file | Class | Provenance | Access | Kept / deleted |
|---|---|---|---|---|
| Verbatim board responses: `runs/**/raw/*.body`, `out/**/raw/*.body`, `runs/2026-10-2*/raw.json`, and the `seeded/` copies | public | GET from three allow-listed URLs, with sha256 and `fetched_at` in each `*.meta.json` | laptop and GitHub fork | until the final grade, then the run folders, the branch on the fork and the local clone are deleted ([REGISTER](../REGISTER.md#data)); copies in git history and any fork clones by others are not reached by that |
| A Faire employee's email inside Faire's posting text | public, but another person's data | inside 10 verbatim raw files, listed in [REGISTER: Amendments](../REGISTER.md#amendments); republished on the GitHub fork | not extracted, indexed or used | with the bodies ([REGISTER: "It is never extracted, indexed, copied into memory or notes"](../REGISTER.md#data)) |
| `memory/memory.json`, `notes/notes.jsonl`, snapshots, diffs, claims, verify files, reports, `out3/`, `audit/postings/*.txt` | public-derived | written by the agent from the bodies; notes quote posting text, with provenance and with email addresses removed (since 2544fb32) | laptop and fork | as above |
| `audit/audit.csv`, `experiment/labeling/labels.csv` | personal (Nishant U's judgments), published by choice | written by Nishant U | laptop and fork | as above |
| `approved/` (proposals, decisions, outcomes, approved files) | personal (Nishant U's decisions), published by choice | proposals: written by `propose`, run by Claude (c89a63d6 at 15:13Z, e278d802 at 15:26Z, f915046f at 15:34Z on 2026-12-12); decisions, refusal, revoke and the approved file: written by commands Nishant U ran | laptop and fork | as above |
| Priya Nair's résumé | synthetic | the course example persona | laptop and fork | as above |
| E5 and other constructed fixtures | synthetic, labeled CONSTRUCTED | written by hand or by tests ([EVALUATION: "E5 is CONSTRUCTED."](../EVALUATION.md#what-ran)) | laptop and fork | as above |
| Claude outputs (reviews, judges, MCP transcripts) | model output | redacted of local paths | laptop and fork; unredacted originals local only | as above |
| Real résumé, contacts, tracker, transcripts | personal | — | **laptop only, never in this folder** | never committed ([REGISTER: "never committed"](../REGISTER.md#data)) |

## Exclusions
- Anything behind a login, any POST, any host or path off the allow-list
  ([PLAN: Permissions](../PLAN.md#permissions-23)).
- No data about any other real person beyond the verbatim public responses ([REGISTER](../REGISTER.md#never)).
- The agent's runtime path calls no model: the filter and the claim checks are rule code. Claude did read
  posting text while building this project (for example, comparing descriptions for C16) and drafted most
  documents, so posting text has gone to a model provider outside the agent's own path.

## How the boundary relates to the action map
The data classes don't limit what code can do. The no-send guarantee rests on code: the allow-list in
`agent4/policy.py`, and no POST or send path in `agent4`/`agent5` ([action-surface-map.md](action-surface-map.md)).
What the boundary adds is which data may be written where. The `approved/` records hold decisions, not
data about people.

## Open items
- notes.jsonl stores full posting text, quoted. Some of it contains company boilerplate about named
  programs. It is public, but it is copied, which the REGISTER allows only as "derived" files. Nishant U
  should confirm this reading of the REGISTER.
- Retention is until the final grade ("expected January 2027"). Nobody has scheduled the deletion yet.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C3.** Before: `approved/` was "written by `agent5` commands that Nishant U ran". Claude ran all three `propose` commands.
- **C4.** Before: the inventory listed only `runs/**/raw/*.body`, the derived files and `approved/`. It now adds `out/**/raw`, `runs/2026-10-2*`, `seeded/`, `out3/`, `audit/` and the label files, and the full deletion rule from REGISTER, and it says git history is not reached by deletion.
- **A13.** Before: "no posting text goes to a model provider in the JS4/JS5 path". That is true of the runtime path only.
- **C5.** Before: "Because the only external data is public and read-only, the action map has no 'send' or 'publish' column the agent can reach." That was circular with the action map. The guarantee rests on code.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

New data in the final project, by the same policy:

| Source or file | Class | Provenance | Access | Kept / deleted |
|---|---|---|---|---|
| `runs/2026-12-17-heldout-c1/`, `-c2/` raw list bodies | public | 5 list GETs on 2026-12-17 ([heldout/LOG.md](../heldout/LOG.md)); 20 addresses in the Stitch Fix list replaced by `[email removed]` before saving, original bytes not kept | laptop; fork once pushed | as above |
| `heldout/kit-20/KIT.md` | public-derived | built from those bodies; ids and URLs hidden | laptop; fork once pushed | as above |
| `heldout/kit-20/answers.csv` | personal (Nishant U's labels), published by choice | written by Nishant U, commit `37d9ce5c` | laptop; fork once pushed | as above |
| `heldout/sealed/mapping-20.json` (and the superseded `mapping.json`) | internal | written by `heldout.kit build` | committed 2026-12-18 after the evaluation (`80c905c0`); sha256 equal to SEAL.json; fork once pushed | as above *(Revised 2026-12-18, final audit D6. Before: "laptop only (git-ignored); only its sha256 is committed" / "delete with the local clone")* |
| `EVALUATION-FINAL.md`, `heldout/evaluation-final.json` | public-derived plus Nishant U's labels | `python -m heldout.evaluate_final`, run once | laptop; fork once pushed | as above |
| Review-page decision records (`views`, `opened_keys`) | personal (what Nishant U opened, and for how long) | written by `agent5/review_page.py`: the refusal of 6 (in `approved/outcomes.jsonl`, `35ef599d`), `d-2026-12-17-01` (`78008ab6`), and `d-2026-12-18-01-SIMULATED` (snapshot; copy committed `7d5f4304`); all with empty `views` and `opened_keys` | laptop; fork once pushed | as above *(Revised 2026-12-18 (final audit B4, Nishant U's verdict: genuine, revise). Before: "none exists yet" / "laptop")* |
| `runs/scratch-*/` | copies of the above | README and controlled-failure commands | laptop only (git-ignored) | delete after use |

- **Redaction.** The Faire employee's address was replaced in the 10 raw files that held it. Before and after
  hashes are in [REDACTION.md](../REDACTION.md). JS5's row above ("inside 10 verbatim raw files") describes the
  state before 2026-12-17. The address is still in the history of the js1–js5 branches, which are on the fork.
- **Retention:** "Keep the repo; delete only the raw job bodies after grades." (Nishant U, 2026-12-18)
- **Open item carried over:** the notes.jsonl reading of the REGISTER (above) was not confirmed in the final
  project; it stays open.
