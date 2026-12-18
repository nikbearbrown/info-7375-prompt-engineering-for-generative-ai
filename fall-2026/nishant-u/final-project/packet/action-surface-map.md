# action-surface-map — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Capability is
what the code can do. Authority is who may make it happen.

| Action | Kind | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|---|
| GET three board lists, plus per-job GETs on Greenhouse | read, external | `agent4/policy.py` `ALLOWED` ([PLAN: Permissions](../PLAN.md#permissions-23)); budgets 10 requests, 60 s, 6 per-job checks ([PLAN](../PLAN.md#budgets-per-run-5-8-22)) | Nishant U starts `python -m agent5 run --live`; PAUSE blocks it ([REGISTER](../REGISTER.md#owner-and-purpose)) | External traffic to employers' APIs. A request cannot be taken back. |
| Write `runs/<run_id>/`, `memory/memory.json`, `notes/notes.jsonl` | write, local | P7/P8 with a version check in a lock ([PLAN: Steps](../PLAN.md#steps-inputs--outputs-permissions)) | the run, under PLAN.md | Versioned. A stale write is rejected, not merged ([PREMORTEM: lost update](../PREMORTEM.md#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay)). |
| Write `approved/proposals/*.json` | propose | `python -m agent5 propose` | anyone running it. A proposal authorizes nothing. | No |
| Write `approved/decisions/<id>.json` | record a decision | `python -m agent5 approve` accepts any name and records it | **Nishant U only**. Enforced at apply, not at approve: the gate refuses any other approver name ([gates.md](gates.md)). | No; revocable |
| Write `approved/outcomes.jsonl` (revoke) | record | `python -m agent5 revoke` | Nishant U only (`--by`) | No |
| Judge postings | compute, local | `python -m agent5 evaluate` (prints only; also the only command that runs the authorization check) | anyone running it | No |
| Write `packet/LINK-CHECK.md` | write, local | `python -m agent5.linkcheck --out` | anyone running it. This is outside the folders REGISTER's Never list allows the agent; it is a documentation tool, not part of the agent's run. | No |
| **Claude Code's shell** in this folder | anything the user's shell can do | run every command above, including `approve` with the typed name; edit `outcomes.jsonl`, `memory.json` or code; `git commit` and `git push` | **none of its own.** Nishant U's standing instructions forbid approving, applying and pushing. They are enforced by instruction and permission prompts, not by code. | Yes: push publishes |
| Write `approved/<id>.md` (the approved shortlist) | write, the effect | `python -m agent5 apply` → `gate.write_approved` | the gate, only for a matching decision by Nishant U ([APPROVAL](../APPROVAL.md#the-approval-predicate)) | Single use (exclusive create). It can be revoked, but the file stays as a record. |
| Append to `approved/outcomes.jsonl` | write, local log | refuse / defer / escalate / revoke / apply | Nishant U (`--by`, only that name); apply logs itself | Append-only by convention, not enforced against hand edits |
| Apply to a job, email, message, log in, POST | send | **none**: no code path ([REGISTER](../REGISTER.md#never)) | Nishant U, by hand, outside the agent | External |
| Publish (git push, Canvas) | publish | none in the agent | Nishant U only | External |

## Capability without authority (flagged)
- **The approver name is typed.** `--approver "Nishant U"` is a string. Anyone at the keyboard can type it,
  and the gate cannot tell. The control is the typed fingerprint prefix plus who has the laptop, not
  identity.
- **`outcomes.jsonl` and `memory.json` are plain files.** The gate trusts their contents. A hand edit
  would change what the next proposal excludes.
- **The earlier JS2 policy** set the pattern of approval as a boolean, never a string
  ([GATE: Permission policy](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt),
  [POLICY](../POLICY.md#boundary-tests)).

The only external effect of the agent's code is GET requests, and that rests on the allow-list and the
absence of any POST or send path in code, not on the data classes ([data-boundary.md](data-boundary.md)).
No network capture of a live run has confirmed it.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C6.** Added rows for `revoke`, `evaluate`, `linkcheck` and Claude Code's shell. The approve row now says the command accepts any name and the name is enforced at apply.
- **C5 / A12.** Before: "The data boundary limits this map. The only external writes are GET requests, because the only external data is public and read-only." That was circular. GETs are not writes, and no network capture exists.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

New actions in the final project:

| Action | Kind | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|---|
| Re-check the approved batch at apply | read, external | `agent5/recheck.py`: a per-job GET for each Greenhouse posting, one list GET per Ashby board; `agent4.policy` (default purpose); `config/budgets.json` | runs only inside `apply --live`, which Nishant U starts; a gate refusal sends nothing | External GETs; at most 8 for an 8-entry batch of 6 Greenhouse + 2 Ashby postings (6 per-job, 1 Ashby list, 1 retry). *(Revised 2026-12-18 (final audit B8, Nishant U's verdict: genuine, revise) B8. Before: "at most 7")* |
| Serve the review page | local HTTP server | `agent5/review_page.py`: binds 127.0.0.1 only, checks Host and a per-session token, body limit 64 KB | Nishant U starts it; records one decision per session | No external traffic |
| Record a decision from the page | record | `gate.record_approval` with `shown_on`, `page_fingerprint`, `views`, `opened_keys` | Nishant U (typed name, as before) | No; revocable |
| Capture held-out lists | read, external | `python -m heldout.capture --live`; `purpose="heldout-transfer"` allows Stitch Fix and Rent the Runway | run once by Claude Code on 2026-12-17 in Nishant U's session, on Nishant U's instruction ([heldout/LOG.md](../heldout/LOG.md)) | External GETs (5) |
| Build a SIMULATED replay | write, local | `python -m agent5.replay_fallback`; never overwrites; labels files SIMULATED | anyone; the closed key must be named on the command line | No |
| Unseal and evaluate | read the sealed mapping, write the result | `python -m heldout.evaluate_final`; refuses a second run | ran once, 2026-12-18 | No |

- The **no-send** guarantee is unchanged: no POST or send path in `agent4`/`agent5`/`heldout`. Still no network
  capture of a live run.
- **Claude Code's shell** row above still holds: in the final project, Claude Code ran the live held-out
  capture on Nishant U's instruction. It never approved or applied in the real root and never pushed. It
  **did** approve and apply outside the real root, each time labelled SIMULATED or a fixture: a typed
  approval and two applies in the deleted dry-run copy; the SIMULATED `apply` runs in the snapshot
  `runs/scratch-cf-fallback/` (04:49:30Z refusal, 04:59:51Z recovery, on decisions Nishant U made on the page);
  and the fixture approval of DELIBERATE-FAILURES F10. So the typed-name control has been exercised by
  something other than Nishant U, in sanctioned simulations. *(Revised 2026-12-18 (final audit A1, Nishant U's verdict: genuine, revise) A1. Before: "It did not approve, apply
  or push.")*
