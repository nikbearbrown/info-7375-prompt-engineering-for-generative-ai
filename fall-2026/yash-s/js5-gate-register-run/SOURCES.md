# Sources and AI use

*Drafted by Claude Code on 2026-12-13. The "What is mine" section restates decisions I made in this project; Claude did not make them.*

## What I started from

My own JS1–JS4, read in place and never changed. The commits are JS1 `73260d28` (2026-10-31), JS2 `77f570f2` (2026-11-09), JS3 `545c4cbb` (2026-11-25) and JS4 `afc7b424` (2026-12-06), all before JS5 began on 2026-12-10. JS5 pins the JS4 files it loads by sha256 ([`reuse.py`](reuse.py)), and JS4's own `pins.py` pins the JS2 and JS3 files in turn. A run stops if any pinned file differs.

| Reused | From | What JS5 uses it for |
|---|---|---|
| The contract and the never-list ([CONTRACT.md](../js1-contract-and-watch/CONTRACT.md)) | JS1 | The never-list in [REGISTER.md](REGISTER.md) and the [action-surface map](packet/action-surface-map.md) |
| [`policy.py`](../js2-loop-tools-diff/policy.py) (GET only, allowed hosts, no redirects) and [`providers.py`](../js2-loop-tools-diff/providers.py) | JS2 | Every live request passes JS2's policy after JS4's path allow-list |
| The fictional persona [`priya-nair.resume.example.json`](../js2-loop-tools-diff/persona/priya-nair.resume.example.json) | JS2 | The skills JS3 matches, and my batch-1 review |
| [`job_filter.py`](../js3-filter-tool-score/job_filter.py), its `rules/` and [FILTER.md](../js3-filter-tool-score/FILTER.md) (v1.2) | JS3 | Every posting's first decision (`confirmed`, `review` or `rejected`) in `proposal.py` |
| [`pins.py`](../js4-plan-evidence-memory/pins.py), [`watcher.py`](../js4-plan-evidence-memory/watcher.py), [`claims.py`](../js4-plan-evidence-memory/claims.py), [`shared_memory.py`](../js4-plan-evidence-memory/shared_memory.py), [`s12_checks.py`](../js4-plan-evidence-memory/s12_checks.py), `config/watch.json` | JS4 | The two workers, the path allow-list and request budget, the claim statuses, the shared memory with its stale-write check, and the S12 independent checks, all run on JS5's own folders |
| JS4's final memory, version 5 | JS4, 2026-12-06 | JS5's memory started as a verified copy ([`checks/memory-import.json`](checks/memory-import.json)) |
| JS4's Day 1 and Day 2 saved listings and lookups, and JS2's 2026-11-10 listing | JS4, JS2 | The HISTORICAL evaluation cases, and the text of the 8 LIVE dead cases |

## Live sources

Public endpoints, no login, GET only, on the allow-list:

| URL | What it is | Requested |
|---|---|---|
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | Anthropic's public job-board listing (Greenhouse) | The live run, 2026-12-12 19:24 ET; the gate's P7 check, 2026-12-12 19:50 ET |
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/<id>` | Single-posting lookups | The live run: 10 (8 answered 404, 2 controls answered 200) |
| `https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true` | OpenAI's public job-board listing (Ashby) | The live run, 2026-12-12 19:24 ET; the gate's P7 check, 2026-12-12 19:50 ET |

**Totals:** 12 requests in the live run and 2 for the gate ([evidence.md](packet/evidence.md) §2 and §4). Every other check, test and demonstration was offline, in a sandbox that denies outbound network.

## Course and reference material

- The assignment brief: [Job-Search Agent 5 — The Gate, the Register, and the Supervised Run](../../../assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md). It covers Chapters 13–15: evaluation and approval gates, governance and ethics, and the supervised capstone with its ten-document packet.
- **Python standard library documentation**, for `hashlib`, `json`, `urllib`, `unittest`, and the audit hooks (`sys.addaudithook`) used by the passive request observer: <https://docs.python.org/3/library/audit_events.html>.
- **macOS `sandbox-exec`** (its local manual page), for the network-denying sandbox.

## AI use: what Claude contributed

Claude Code (Anthropic), in VS Code, worked with me from 2026-12-10 to 2026-12-13. The model in the final session was Claude Opus 5.5 (`claude-opus-5-5`).

**Written by Claude, from my decisions:**
- **All the Python code and all the tests:**
  - the gate (`gate.py`, `approve.py`, `fingerprint.py`, `pause.py`, `proposal.py`);
  - the run (`run_js5.py`, `js5_worker.py`, `reuse.py`);
  - the evaluation (`evaluation_set.py`);
  - the controlled failure (`pm1_demo.py`, `independent_check.py`);
  - the checks (`claim_graph_check.py`, `link_check.py`, `wrong_versions.py`, and the verification scripts under `checks/`).
- **Drafts of the documents:** APPROVAL.md from my decisions 1–11, REGISTER.md and the packet documents. Each says in its header that Claude drafted it.
- **The claim-to-evidence graph** and the orphan claim's before-and-after record.
- **The evaluation cases.** Claude built them but labeled none.
- **The draft of the pre-mortem's Results,** labeled as Claude's.
- **Reviews in the session that are not saved here:**
  - the batch-1 review comparing each posting's full text with Priya's fictional résumé, before my decisions (it recommended the same 2 approvals I made);
  - the read-only checks around each step.
- **Running things:**
  - Claude ran the gate's live apply, the PM1 trigger and recovery, and the evaluation scoring, each after my explicit approval.
  - I ran the live run myself.
  - Claude ran no git command that changes the repository; I made every commit.

**No Claude response is shown in this folder yet.** The independent review will be the first. It will be committed verbatim with its date, model and cost ([audit-note.md](packet/audit-note.md)). **The agent itself calls no model.**

## What is mine

- **The setup decisions** (2026-12-10):
  - the fictional persona;
  - Anthropic and OpenAI only;
  - one supervised live run, plus at most one more;
  - I am the only approver;
  - 24-hour expiry, bound to the fingerprint, scope and date;
  - a 10-posting attention budget;
  - approval only adds to a local shortlist;
  - escalation without contacting anyone.
- **The governance decisions in REGISTER.md** (2026-12-12): retention and deletion dates, the pause, the incomplete contest route, and the review date.
- **My predictions:**
  - FRICTIONAL (`66c5656b`);
  - the controlled-failure scenario and prediction (`ca35be66`);
  - my audit predictions, still to come.
- **All 53 evaluation labels and reasons** (`035431a8`, `1b8a5ecd`), and the choice of the LIVE selection rule (option B, plus the dead stratum).
- **My batch-1 decisions** (approval 1, `63f58ebe`) and **my recovery decision** in the PM1 copy.
- **Still to come, and mine:** the verdict on each review finding, the Gap Account, the decision (ship, narrow, defer or stop), the transfer reflection and the sign-off.
