# REGISTER — AI-use register for Job-Search Agent 5

**2026-12-13.** A team-style register: what data the agent touches, who decides, what it may never
do, whose data is involved, and when it must stop and ask. Drafted by Claude Code from the code and
the files on disk. Every row was checked against a file or a test (the "checked by" column). The
"Owners" decisions and the deferral case are mine (§2 and §5 are marked where I wrote them).

Labels follow the course's data classes, applied by what the data actually is: **public** (published
by its owner for anyone), **synthetic** (made up for this project), **personal** (about a real,
identifiable person), **generated** (model output). Where a file mixes classes, it gets the most
restrictive label.

## 1. Data

| # | source or file | label | where it is stored | kept for | deleted how | checked by |
|---|---|---|---|---|---|---|
| D1 | Greenhouse board API responses (anthropic, figma) | **public**. They are published job ads. One company role address (`accommodations-ext@figma.com`) appears in Figma's; no personal e-mail or phone was found (grep on 2026-12-13, all three raw files and the evaluation set). Personal *names* in posting text were **not** checked | `out/runs/<run>/snapshot/raw/*.json.gz` (gzip, sha256 in `run.json`) | 60 days (`config/register.json`) | `python3 -m js5.retention --delete` (dry run without `--delete`); all at course end, below | grep for e-mail and phone patterns (§1 note); `TestRetention` |
| D2 | Ashby board API response (openai) | **public** (same as D1; no e-mail found) | same | 60 days | same | same |
| D3 | Ashby public job pages (`jobs.ashbyhq.com/openai/<id>`), fetched only by the A9 fresh check and the evaluation's dead-posting check | **public** | **not stored**: only the extracted title, location, sha256 of the description and HTTP status, in `out/act/`, `out/verify/`, `out/eval/` | as those folders | as those folders | `js5/verify_source.py` keeps no body; `TestPolicy` (only job-page paths allowed) |
| D4 | Proposals and the queue | **public** content (titles, locations, URLs of public ads) + sha256 of text. No posting body, no e-mail or phone (`js5/pii.py`) | `out/proposals/` | 60 days | retention | `test_no_posting_text_or_contact_details_in_proposal` |
| D5 | Decision and approval records | **personal (mine)**: my name as approver and my reasons | `out/approvals/`, `out/decisions.jsonl` | 365 days (it is the audit trail) | retention | — |
| D6 | Tracker export | **public** content + my name as approver | `out/tracker/` | 60 days | retention | — |
| D7 | Evaluation set: 87 real postings with my JS3 hand labels; 10 dead postings | **public** postings + **personal (mine)**: my labels and their timestamps | `eval/eval_set.json` (committed) | until course end | deleted with the repo folder | built by `scripts/build_eval_set.py` from JS3 files already committed |
| D8 | Evaluation set: 14 adversarial postings | **synthetic** (written 2026-12-13 to fool the agent; no real company or person) | `eval/adversarial.json` | until course end | with the folder | labelled `SYNTHETIC` in every case |
| D9 | Persona Priya Nair (résumé fields used by the filter; location and authorization added for JS5) | **synthetic** (a fictional persona from the Reallocation Engine examples, JS1) | `config/eligibility.json`; résumé in `../js1-contract-and-watch/personas/` | until course end | with the folder | JS1 `_comment` field: "FICTIONAL EXAMPLE PERSONA" |
| D10 | Claude outputs: the draft report and the packet review | **generated** from D1–D9 and the packet | `out/claims/`, `review/` | until course end | with the folder | saved raw with date and model |
| D11 | **My real résumé, my real tracker, my contacts, my chat transcripts** | **personal** | **not in this project.** On my machine only; `.gitignore` has `resume.json`, `*.env` | — | — | `git ls-files` shows none of them |

**Course-end purge (2027-01-31):** `python3 -m js5.retention --purge-all --delete` removes `out/runs`,
`out/proposals` and `out/tracker`. The approval records and the evaluation results stay as the audit
trail of a graded assignment. Git history still holds every committed file. Deleting from history is
outside what this agent can do, and I say so here rather than claim a deletion I cannot make.

## 2. Owners

| question | answer | where it is enforced |
|---|---|---|
| who decides what the agent may do (hosts, budgets, rules, owners) | **me**. Only by editing `config/*.json` or `FILTER.md` in a commit. The agent cannot write outside `out/` | `Policy.check_write` (`test_writes_only_in_out`) |
| who may approve a shortlist | **me** (`config/owners.json` → `approvers`) | A2 (`test_A2_unknown_person_cannot_decide`) |
| who can pause it | **me**: create `config/PAUSED` with a one-line reason. While it exists `js5.propose` refuses to run and no approval counts (A5). Delete the file to resume | `test_A5_revoked_and_paused` |
| who an escalation goes to | an international-student advisor (a role, see §5), asked by me | `config/owners.json` → `escalation` |

SALONI-WRITES: one or two sentences in your own words on why you are the only approver, and whether
anyone else (a career advisor, a friend) should be able to pause it.

## 3. Never

The agent may never do the following. Each is **absent** (there is no tool or code path for it), or
**refused** by code, not by a prompt.

| never | how | test or evidence |
|---|---|---|
| apply to a job | absent: no POST, no form code. The export is a local CSV for me | `test_no_post_no_other_host` |
| email, message, or contact anyone | absent: no mail or chat library, no credentials | `grep -r "smtplib\|requests.post" js5/` is empty |
| log in anywhere | refused: credentials in a URL are refused; no cookies or tokens are stored | JS2 policy test lineage; `Policy.check_request` |
| fetch beyond the allow-list | refused: https GET to `boards-api.greenhouse.io`, `api.ashbyhq.com`, and on `jobs.ashbyhq.com` only `/<board>/<uuid>` (its robots.txt disallows `/api/`, `/b/`, `/meeting/`) | `TestPolicy` |
| store another person's data | posting text never goes into a proposal or tracker, only its sha256; e-mails and phone numbers are scrubbed from every string written | `TestPII`, `test_no_posting_text_or_contact_details_in_proposal` |
| approve its own proposal, or act on a proposal no one approved | refused: approval needs an approver in `owners.json`, the typed fingerprint prefix, and A1–A9 at the time of use | `TestGate`, `TestExport` |
| let a posting's text choose an action | posting text is data. It cannot name a tool, URL or file; instruction-like text is flagged on the review sheet (JS4) | `adv-inj-01` in the evaluation set (kept, but flagged) |
| send a draft without me | no draft is written by JS5 at all. Madison was not used | — |

## 4. People

| person | whose data touches the project | consent | how they could contest a result |
|---|---|---|---|
| me (Saloni) | my name in approval records and labels; my GitHub account | I am the author | — |
| Priya Nair | fictional: **not a person, so not consent**. Simulated people are not consent, and nothing here claims hers | — | — |
| people named inside public job ads (if any: names were not checked, §1 D1) | their names may sit inside a stored raw response, never in a proposal or the tracker | **none sought**. The ads are published by the employer, and the raw files are kept only for the sha256 evidence trail and deleted at 60 days | open an issue on the course repository or email me; I delete the raw file and its run (`python3 -m js5.retention`), and note it in FRICTIONAL.md |
| companies whose postings are judged (Anthropic, Figma, OpenAI) | their public ads; the agent's label of a posting (skip, keep, escalate) could be wrong | public API, used under its public terms; no scraping of pages beyond D3 | same channel; a wrong skip or keep can be checked against `out/runs/<run>/decisions.jsonl`, which records the rule that fired |
| a reviewer of this packet (Claude on 2026-12-13; a classmate or TA if one reviews) | a classmate's name would appear in `packet/audit-note.md` | a classmate's name goes in only with their OK | they can ask me to remove it |

## 5. Deferral: when the responsible output is "stop and ask a person"

SALONI-WRITES: explain this case in your own words (3–5 sentences). The facts are below.

The case that happened: on 2026-12-13 the live proposal `P-20261213T151540Z-live2-1` contained
"Anthropic Fellows Program, ML Systems & Reinforcement Learning" (`greenhouse:anthropic:5183051008`).
Its text says sponsorship is decided "case-by-case". For a person on F-1 OPT, whether a fellowship of
that kind can be sponsored is an immigration question. The agent cannot answer it, and neither can I.
The eligibility check returned `escalate`, the gate's own outcome before anyone looked was `escalate`,
and `make_decision(..., "approve")` is refused while that item is in the proposal (A7). The record names
who should decide: an international-student advisor.

## 6. What this register does not cover

- Each company's website terms beyond their public job APIs and public job pages.
- Personal names inside job-ad text (not searched for).
- Copies outside this folder: GitHub's copy of the repository and anything Canvas keeps.
