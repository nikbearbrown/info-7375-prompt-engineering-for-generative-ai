# REGISTER.md — Data governance register, Job-Search Agent (final project)

- **Status:** drafted by Claude (Claude Code) on 2026-12-17, Phase 4; retention updated in Phase 5. **PENDING the author's review.**
- **Retention policy (the author's decision, 2026-12-17):** keep project outputs and evaluation evidence until course grades and the review period are complete, then delete temporary outputs (everything under `output/` that is not committed evidence). The private SSH key stays on the author's Mac and is never committed or pushed to GitHub.
- **Basis:** eng_job_5's REGISTER.md, updated for this project. Three things changed: decision D6 (Rule 16 accepts SSH-signed production records), the bounded loop in `agent/loop.py`, and the evaluation set in `eval/`.
- **Enforcement:** every row in Section 3 names a test in this repository. `tests/test_register.py` checks that those tests exist, that every committed data file matches a row in Section 1, and that the code's permissions match Section 3.

## 1. Data

Classes:
- **public:** published by an employer on a public job-board API.
- **synthetic:** made up; describes no real person or posting.
- **personal:** identifies a real person.
- **derived:** computed from the rows above it; inherits their class.

| Path | Class | Storage | Retention | Deletion |
|---|---|---|---|---|
| `inputs/js2_raw/*.json` | public. The Greenhouse (databricks, stripe) and Lever (spotify) records for the 47 postings, fetched 2026-11-06 | Git, read-only to the code; provenance in `inputs/MANIFEST.json` | Until course grades and the review period are complete | Delete the files and their manifest entries |
| `inputs/js3/filter_results_passed.json` | derived (public) | Git, read-only | Until course grades and the review period are complete | As above |
| `inputs/js3/claim_labels.json` | derived (public text) + **personal**: the labels are the author's own judgments, and the status line names the author | Git, read-only | Until course grades and the review period are complete | As above |
| `inputs/js3/scorer.py` | code (orders the queue only) | Git | With the code | With the repository |
| `inputs/js4/liveness_results.json` | public (an observation of public endpoints, 2026-11-30T16:59:42Z; stale) | Git, read-only | Until course grades and the review period are complete | As above |
| `inputs/candidate_scope.json` | synthetic: four fields of the fictional persona Priya Nair | Git, read-only | With the code | With the repository |
| `inputs/MANIFEST.json` | metadata (hashes and provenance) | Git | With the code | With the repository |
| `eval/development/*.json`, `eval/held_out/H*.json`, `eval/held_out/FROZEN.sha256`, `eval/held_out/results.*` | synthetic. URLs are `example.org/synthetic/…`; no real posting | Git | Evaluation evidence: kept until grades and review are complete; held-out files never edited after freezing | With the repository |
| `tests/*.py`, `tests/fake_ssh.py` | code + synthetic. The fake keys `AUTHORKEY`/`OTHERKEY` are not real keys. Some tests name the author as the configured approver (**personal**) | Git | With the code | With the repository |
| `agent/*.py` | code. `agent/gate.py` names the author as `REAL_APPROVER` (**personal**) | Git | With the code | With the repository |
| `allowed-signers.txt` | **personal**: the author's SSH *public* key, written and committed by the author. Not secret | Git. **Claude must not edit it** | For as long as the key is trusted | The author removes the line, which revokes every record signed with that key |
| `~/.ssh/final_project_approval` (and `.pub`) | **personal, secret**: the author's private signing key, passphrase-protected, never loaded into ssh-agent | The author's Mac only. **Never in this repository, never pushed to GitHub** | The author decides | The author deletes the key and removes its line from `allowed-signers.txt` |
| `approvals/*.json` | **personal**: the author's name, decision, time and SSH signature | Written only by `python3 -m agent.approve`, run by the author; committed by the author | Until course grades and the review period are complete (evidence) | Only by the author. **Does not exist yet:** no real approval has been made |
| `output/` (gitignored) | derived. Everything below is local and regenerable | Local disk only | Until course grades and the review period are complete; then deleted as temporary output | `rm -rf output/` (keep the force-added `output/controlled_failure_demo.txt`) |
| `output/loop_state.json`, `output/loop_trace.jsonl` | derived (counts, statuses, posting keys) | Local | Overwritten (state) or appended (trace) per loop run; deleted with temporary outputs after grades and review | Delete the files |
| `output/audit.jsonl` | derived. It can name the author (approver list in rule details) | Local, append-only | Until course grades and the review period are complete (evidence) | Only by the author, deleting the whole file; never edited line by line |
| `output/loop/*/real/*` | derived (public posting data). A `proposal.json` names the author as approver (**personal**). With `--live`, `liveness_results.json` holds HTTP status codes and times, no response bodies | Local | Temporary output: deleted after grades and review | Delete the folder |
| `output/loop/<id>/eval_*/**` | synthetic TEST records, SEEDED clock | Local | Temporary output: deleted after grades and review | Delete the folder |
| `output/approved_shortlist.json` | derived (public posting data); only after an approval that passes all rules | Local | Until course grades and the review period are complete | Delete the file. Only TEST shortlists exist so far, inside eval folders |
| `output/signing_test/proposal.json`, `output/signing_test/liveness_SYNTHETIC.json`, `output/signing_test/approved_2026-12-18_da1e60ea/*` | derived + **synthetic** timing. A production-mode proposal naming the author as approver (**personal**), built on Nov-30 liveness statuses re-dated to 2026-12-18 and labelled SYNTHETIC | Git (force-added), because the author's signed record in `approvals/` cannot be verified without it | Evidence: until grades and review are complete | With the repository |
| `output/controlled_failure/**` | derived. Production-shaped records **forged by Claude** for the demo, naming the author as reviewer (**personal**), labelled "NOT an approval" | Local, not committed | Temporary output: deleted after grades and review | Delete the folder |
| `output/controlled_failure_demo.txt` | derived. Names the author as approver (**personal**) | Git (force-added) | Evidence: kept until grades and review are complete | With the repository |
| `*.md` (README, APPROVAL, REGISTER, SOURCES, AUTHOR_GATE_CONTRACT, FRICTIONAL, CONTROLLED_FAILURE_PREDICTION, SIGN_OFF, STRANGER-RUN) | documents; several name the author (**personal**) | Git | With the code | With the repository |
| `packet/*.md` | documents; refer to "the author" | Git | With the code | With the repository |
| `.git/` | **personal**: commit author name and email | Local repository | With the repository | Delete the repository folder |

Never stored in this project: the author's résumé, contact details, passwords, tokens, cookies or conversation transcripts; the private signing key; the fictional persona's contact details. The bundled Lever records contain a public `applyUrl` for each posting, and no code reads it.

## 2. Owners

| Who | Decides or may | How |
|---|---|---|
| The author (Sreevarshan Sathiyamurthy), the only approver | Approve, refuse, defer or escalate a proposal | `python3 -m agent.approve <proposal>` in their own terminal. It signs with their key, and Rule 16 accepts only that signature (D6) |
| The author | Decide what the agent may do: rules, budgets, hosts, the action list, the trusted key | A committed change to `APPROVAL.md`, `AUTHOR_GATE_CONTRACT.md` or `allowed-signers.txt`. Claude may draft the first two but never edits the third |
| The author | Authorize live network requests | Running `python3 -m agent.loop --live`, or telling Claude in chat to run it. Never automatic |
| The author | Pause the loop | Create `STOP` in the repository root. The loop checks before every iteration and ends `incomplete` (`tests/test_loop.py::test_stop_file_stops_before_any_action`) |
| The author | Pause the supervised run | Create `PAUSE` in the repository root. `agent.supervised_run` records `defer` and writes nothing else (`tests/test_register.py::test_pause_file_stops_the_supervised_run`) |
| The author | Delete data | The Deletion column in Section 1 |
| Claude / the agent | Build proposals, run the gate and the offline loop, write under `output/`, draft documents | Never approves, never signs, never runs `agent.approve` on a real proposal, never edits `allowed-signers.txt`, never runs `--live` without the author's yes |

## 3. Never

| The agent must never | Enforcement | Test |
|---|---|---|
| Apply for a job, or fill in or submit a form | The only action is `shortlist_for_manual_review`, a local file (`canonical.ALLOWED_ACTIONS`, Rule 15); no code reads `applyUrl` | `tests/test_register.py::test_forbidden_actions_are_refused`, `::test_only_action_is_the_local_shortlist`, `::test_no_code_reads_apply_urls` |
| Send an email, message or DM | No mail or chat code anywhere; `agent/loop.py` is the only module that imports an HTTP library; `send_email` / `send_message` actions are refused by Rule 15 | `tests/test_register.py::test_network_and_messaging_imports`, `::test_forbidden_actions_are_refused` |
| Log in, or send credentials or cookies | `Policy.check_request` refuses `Authorization`, `Cookie` and `Proxy-Authorization` headers and credentials in a URL | `tests/test_loop.py::test_policy_refuses_login_headers`, `::test_policy_refuses_other_hosts_and_credentials` |
| Send POST, PUT, DELETE or PATCH | `Policy.check_request`: GET only; `http_get` builds GET requests with no body | `tests/test_loop.py::test_policy_refuses_non_get`, `tests/test_register.py::test_every_http_method_in_agent_code_is_get`, `::test_http_get_sends_a_get_without_credentials` |
| Contact any host except `boards-api.greenhouse.io` and `api.lever.co`, use plain http, or follow redirects | `Policy.check_request`; redirect handler disabled | `tests/test_loop.py::test_policy_refuses_other_hosts_and_credentials` |
| Exceed 100 requests or 120 seconds per loop | `Budget.spend_request` before every request | `tests/test_loop.py::test_request_budget_exhaustion`, `::test_time_budget_exhaustion` |
| Write outside `output/` (the loop) | `Policy.check_write` on every write through `FileWriter`; only four modules write files at all | `tests/test_loop.py::test_policy_refuses_writes_outside_output`, `tests/test_register.py::test_loop_never_writes_outside_output`, `::test_only_listed_modules_write_files` |
| Act on an unsigned, forged or edited production approval | Rule 16: `ssh-keygen -Y verify` against `allowed-signers.txt` | `tests/test_rule16.py`; `output/controlled_failure_demo.txt` |
| Reuse an approval after the shortlist changes | Rule 1 (fingerprint); editing the record breaks the signature (Rule 16) | `tests/test_rule16.py::test_changed_shortlist_cannot_reuse_signed_approval` |
| Sign a record, or let ssh-agent sign | `agent.approve` signs only in production, with `SSH_AUTH_SOCK` removed; TEST records are never signed | `tests/test_approve_signing.py::test_ssh_sign_command_and_no_agent`, `::test_test_mode_never_signs` |
| Write `allowed-signers.txt` | No agent module writes it; the loop's policy refuses it | `tests/test_register.py::test_no_agent_code_writes_allowed_signers`, `::test_policy_refuses_allowed_signers`, `::test_loop_and_eval_leave_allowed_signers_unchanged` |
| Claim a shortlisted posting is eligible | Shortlist entries carry `not_an_eligibility_claim: true`; unverified flags must be acknowledged by name | `tests/test_rule16.py::test_signed_production_record_authorizes` (Rule 9 passes only with every flag acknowledged) |

## 4. People

- **The author** is the only real person whose personal information is in the system: their name in documents and code, their public key, their git identity, and any future approval record. They consent as the author and sole approver, and their decisions are recorded in `AUTHOR_GATE_CONTRACT.md` (D6) and `APPROVAL.md`.
- **The candidate, Priya Nair, is fictional.** A fictional persona cannot consent, and using one is not consent from any real job seeker. Nothing here was run for a real job seeker.
- **Employers.** The postings are public employer content from public ATS APIs. No consent from employers was sought. A scan of the bundled Lever text in JS5 found no named recruiters or hiring managers; Greenhouse records carry no text. Whether the ATS terms of service allow this use was **not checked** (carried over from JS4 and JS5).
- **Synthetic events and TEST records** describe no one.
- **Contesting a result.** The system makes no decision about a real person. If it were used for a real job seeker, that person or an employer could contest an outcome by asking the author to:
  1. open the gate record and the audit line for the posting, which name the failing check and the label it used;
  2. correct a wrong label. That needs a new label version and a new proposal; the old approval cannot carry over, because the fingerprint changes (Rule 1).

  A skip is never a statement that the person is ineligible: an unverified flag means "unknown, a human must check".

## 5. Deferral

**Concrete case: the real loop run on 2026-12-17T17:41:19Z** (`python3 -m agent.loop`, offline). The only liveness evidence dates from 2026-11-30T16:59:42Z, more than 72 hours earlier. Six Stripe postings pass every content check: 8222149, 8346831, 8224915, 8197886, 8243617 and 7983456. The right answer is to **stop and ask the author**, because:

- the agent cannot know whether those six postings are still open;
- fresh evidence needs live requests, which only the author can authorize;
- it must not substitute a seeded clock or a guess.

What it did: all six were deferred as `stale_evidence`. No proposal was written. The supervised run recorded `defer` with the reason "no proposal file", and the loop ended `finished` without any network request.

The question for the author: *"Run `python3 -m agent.loop --live`, sending up to 47 GET requests to boards-api.greenhouse.io and api.lever.co?"*

The same run escalated one more posting, Stripe 5601879 (`location_unknown`). Its location label is insufficient, so a person has to read the posting before it can ever be proposed.
