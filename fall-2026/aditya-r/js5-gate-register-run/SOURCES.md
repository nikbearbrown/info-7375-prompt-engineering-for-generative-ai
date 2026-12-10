# SOURCES: where everything came from, and who did what

## 1. Inherited code and data (all unchanged; hashes in [MANIFEST.sha256](MANIFEST.sha256))

- **How the copies were made:** with `git show <rev>:<path>` from a fresh clone of the course repository, not from the old local folder, whose Git worktree pointer is broken ([FRICTIONAL entry 1](FRICTIONAL.md#1-the-old-course-checkout-could-not-be-used-as-a-git-repository-claude--2026-12-10-034x-utc)).
- **What was compared:** the old local JS1–JS4 folders were compared with the posted trees and found identical.

| Source (folder at revision) | Files in JS5 | Use |
|---|---|---|
| my JS3 `fall-2026/aditya-r/js3-filter-tool-score/` at `a87097d7` (tree `46d8511f`) | `js3/{__init__,filter,text,boilerplate,corpus}.py`, `filters/v1.1.json`, `filters/boilerplate_segments.json`, `inherited/{__init__,rules,board,providers}.py`, `resume/priya-nair.resume.example.json` | the frozen filter, the text rendering, the parsers, the persona. `corpus.py` is present only because `boilerplate.py` imports it; JS5 never calls it. |
| my JS3 label files at `a87097d7` (`labels/dev_labels.csv`, `audit_a4_labels.csv`, `heldout2_labels.csv`) | `config/prior_labels.json` (**derived**: verbatim rows for 15 keys) | prior human evidence shown to the reviewer; three eval expectations |
| my JS4 `fall-2026/aditya-r/js4-plan-evidence-memory/` at `936294af` (tree `6a84a0a2`) | `raw/live/…` (3 board captures, 2 per-job 404s, sidecars), `config/boards.json`, `config/watchlist.json` | the scope; the allow-list; the 15 carried-forward JS3 ids |
| my JS1 (`693b7d3b`) and JS2 (`2927a321`) | **no files copied.** Cited by path in [packet/plan.md](packet/plan.md). | the record/judgment split, the refusal list, the approval-binds-to-content rule, the endpoint allow-list |

Each artifact's role in the run is in [packet/plan.md, "What each earlier assignment contributes"](packet/plan.md#what-each-earlier-assignment-contributes-to-this-run).

## 2. External sources

| Source | Revision / date read | Used for |
|---|---|---|
| Course repo `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md`, `relative-quartile.md` | `origin/main` `d0cac55c` (2026-12-10); last changed `a8629ce1` | the policy, the frictional rubric, posting rules, quality criteria |
| Course `chapters/13-…`, `14-…`, `15-supervised-capstone.md`; `lessons/15-supervised-capstone/code/main.py` (`validate_packet`); `docs/instructor-decisions.md` | `d0cac55c` | gate, register and packet design; the ten artifact names (stem `pre-mortem`) |
| The JS5 assignment PDF (Canvas, printed 2026-12-09 22:30) | local; **not in the submission** | the source of truth. Its last sentence is cut off ([FRICTIONAL entry 2](FRICTIONAL.md#2-guidance-i-could-not-read-in-full-claude--2026-12-10)). |
| Greenhouse Job Board API documentation, `docs.greenhouse.io/job-board.html` | read 2026-12-10 (UTC) by a web-fetch agent | [REGISTER §1, endpoint terms](REGISTER.md#endpoint-terms) |
| Ashby public job posting API documentation, `developers.ashbyhq.com/docs/public-job-posting-api` (`updatedAt` 2026-10-23) | same | same |
| **Not used** | — | the Reallocation Engine; Madison (no link was given); the AI-policy video (only its summary page was read) |

## 3. Claude Code: what it contributed

- **Tool:** Claude Code 2.1.310 (`claude --version` on this machine), running in the VS Code extension, model `claude-opus-5-5`.
- **When:** one session, beginning on the evening of 2026-12-09 ET (2026-12-10 UTC).
- **How it worked:** Aditya gave one detailed instruction message at the start and reserved his judgments for one consolidated review. **Everything below was done by Claude Code**, at his instruction:
  - **Investigation:** read the PDF, the course guidance and JS1–JS4; made a fresh clone; verified the hashes; scanned the captures for authorization sentences and contact details; read S50's raw record.
  - **Specification:** wrote APPROVAL.md, the frozen evaluation set (13 real, 6 planted), the persona supplement (synthetic, pending Aditya), and REGISTER.md.
  - **Code:**
    - all of `js5/`: the screen, the proposal, the fingerprint, the gate, the independent checker, the planted defect and the CLI;
    - `scripts/check_claims.py`;
    - `scripts/clean_extract_check.sh` and `scripts/package.sh`;
    - **all tests in `tests/`.** **None of these tests were written by Aditya.**
  - **Runs:** the production run, the eval run and the controlled failure.
    - The first checker FAIL and its root cause were Claude Code's.
    - So was the order slip (FRICTIONAL entries 10, 11).
  - **Documents:** all ten packet documents, the claim graph, the README, this file, and the [Claude]-labeled FRICTIONAL entries. Aditya's own words are added only from his reply, and are labeled.
  - **Commits:** made under Aditya's git identity, with a `Co-Authored-By: Claude` trailer. Commit timestamps are real.

## 4. The audit reviewer

A separate Claude Code review agent, run on 2026-12-10, read-only, over the frozen candidate commit. Its prompt, scope, date and verbatim report are in [`review/`](review/). It is **another instance of the same model family**, which is a limitation stated in the [audit-note](packet/audit-note.md). No human reviewer other than Aditya was involved, and none is claimed.

## 5. Aditya Raj: what he actually contributed

**From earlier assignments, carried into this run (dated, his):**
- the JS3 blind labels, the v1.1 filter decision and the freeze (2026-11-25);
- the JS4 decisions: S50 kept as "conflicting" with Boston eligibility left unresolved; K6/K8 counted as independent (2026-12-06).

**In JS5 (2026-12-09/10):**
- He wrote the instruction message that set the scope, the constraints and the review protocol.
- He set this rule: "Approval is solely for my personal review of the exact shortlist. It grants no authority to contact anyone or apply."
- **His review judgments, decisions, checks and sign-off:** *pending his reply.* They are added here verbatim, with the date, when he gives them.
- **Nothing in this packet claims that he ran a command or checked a result until he says so.**
