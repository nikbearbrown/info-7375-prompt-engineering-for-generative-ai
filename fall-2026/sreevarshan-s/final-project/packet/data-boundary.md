# Data boundary

This document summarizes what may cross the boundary of the system. [`REGISTER.md`](../REGISTER.md) Section 1 is the authoritative row-by-row register, and [`tests/test_register.py`](../tests/test_register.py) checks that every committed data file matches one of its rows (`test_every_committed_data_file_has_a_register_row`).

**Labels.** Labels here use the five classes requested for the packet. REGISTER.md uses public / synthetic / personal / derived, where "derived" maps to **internal** below.

| Label | Meaning here |
|---|---|
| **public** | Published by an employer on a public job-board API |
| **synthetic** | Made up; describes no real person or posting |
| **internal** | Produced by this project (code, specifications, derived outputs) and containing no personal data |
| **personal** | Identifies a real person: in this project, only the author |
| **unknown** | Status not established |

## Sources and files

| File | Label | Retention | Deletion |
|---|---|---|---|
| [`inputs/js2_raw/*.json`](../inputs/js2_raw/) (3 files) | public. Greenhouse and Lever records fetched 2026-11-06. Lever text has not been fully re-scanned for named people in this project | Until course grades and the review period are complete | Delete the files and their entries in [`inputs/MANIFEST.json`](../inputs/MANIFEST.json) |
| [`inputs/js3/filter_results_passed.json`](../inputs/js3/filter_results_passed.json) | internal (derived from public) | As above | As above |
| [`inputs/js3/claim_labels.json`](../inputs/js3/claim_labels.json) | public text + **personal** (the labels are the author's judgments; the status line names the author) | As above | As above |
| [`inputs/js3/scorer.py`](../inputs/js3/scorer.py) | internal (code) | With the code | With the repository |
| [`inputs/js4/liveness_results.json`](../inputs/js4/liveness_results.json) | public (observation of public endpoints, 2026-11-30T16:59:42Z) | Until grades and review | As above |
| [`inputs/candidate_scope.json`](../inputs/candidate_scope.json) | synthetic (the fictional persona: four fields only) | With the code | With the repository |
| [`inputs/MANIFEST.json`](../inputs/MANIFEST.json) | internal (hashes and provenance) | With the code | With the repository |
| [`eval/development/`](../eval/development/), [`eval/held_out/`](../eval/held_out/) | synthetic (`example.org/synthetic/` URLs) | Evaluation evidence: until grades and review | With the repository; held-out cases are never edited |
| [`APPROVAL.md`](../APPROVAL.md), [`AUTHOR_GATE_CONTRACT.md`](../AUTHOR_GATE_CONTRACT.md), [`FRICTIONAL.md`](../FRICTIONAL.md), [`REGISTER.md`](../REGISTER.md) | internal + **personal** (name the author) | With the code | With the repository |
| [`allowed-signers.txt`](../allowed-signers.txt) | **personal** (the author's SSH *public* key; not secret) | For as long as the key is trusted | The author removes the line, which revokes every signature made with that key |
| `~/.ssh/final_project_approval` | **personal, secret** (the private signing key) | On the author's Mac only. **Never in the repository, never on GitHub** ([`tests/test_register.py`](../tests/test_register.py) `test_no_private_data_or_private_key_in_tracked_files`) | The author deletes it and revokes it in `allowed-signers.txt` |
| `approvals/*.json` | **personal** (the author's name, decision, time, signature). **None exists yet** | Until grades and review | Only by the author |
| `output/` (gitignored): loop state, trace, audit log, run folders, TEST eval folders, Phase 3 forged records | internal; `audit.jsonl` and any production `proposal.json` name the author (**personal**) | Until grades and review, then deleted as temporary output | `rm -rf output/` (keep [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt), which is committed) |
| Responses from a future `--live` run | public (HTTP status codes and times; the loop stores no response bodies) | Until grades and review | Delete the run folder |
| Whether the Greenhouse and Lever terms of service allow this use | **unknown** (not checked in JS4, JS5 or here) | — | — |
| Employers' consent to evaluation of their public postings | **unknown** (not sought) | — | — |

## What crosses the boundary

| Direction | What | Control |
|---|---|---|
| **In** | Bundled `inputs/`, `APPROVAL.md`, `allowed-signers.txt` (read by Rule 16), eval events | Read-only; source hashes are bound into every proposal (Rule 2) |
| **In, with `--live` only** | HTTP status and the posting id from `boards-api.greenhouse.io` and `api.lever.co` | `Policy.check_request` in [`agent/loop.py`](../agent/loop.py): GET, https, two hosts, no redirects, no credentials; 100 requests / 120 s |
| **Out, to disk** | Files under `output/` (the loop); `approvals/` (only `agent.approve`, run by the author) | `Policy.check_write`; [`tests/test_register.py`](../tests/test_register.py) `test_loop_never_writes_outside_output` |
| **Out, to the network** | Nothing except the GET requests above. No email, messages, form posts or uploads | `test_network_and_messaging_imports`, `test_every_http_method_in_agent_code_is_get` |

**Never inside the boundary:** the author's résumé, contact details, passwords, tokens or cookies; the private key; the persona's contact details; the `applyUrl` values in the Lever records, which no code reads (`test_no_code_reads_apply_urls`).

**Retention (the author's decision, 2026-12-17):** keep project outputs and evaluation evidence until course grades and the review period are complete, then delete temporary outputs. The private SSH key stays on the author's Mac, never on GitHub.
