# Premortem version gate

`reports/js4_premortem_trigger.py --gate off|on --state-dir <scratch>` forces the Stripe and OpenAI
watchers to prepare memory updates from the same version, then lets Stripe commit first. Without the
version gate OpenAI's write erases Stripe's notes; with it the stale write is rejected and a merged
retry keeps both. Source: README.md "What ran" ("Premortem, gate off: OpenAI's write erased Stripe's
notes and seen records." / "gate on: The gate rejected stale writes. The merged retry preserved both
boards.") and PREMORTEM.md.

## Sub-features

- `gate-off-loss`: with `--gate off`, Stripe's notes are gone after OpenAI commits.
- `gate-on-merge`: with `--gate on`, OpenAI's stale writes are rejected, then committed as `merged`; both boards keep their notes.

## How to get to it (user POV)

- `python reports/js4_premortem_trigger.py --gate off --state-dir state/js4-scratch/replay-gate-off` (and `--gate on`)
  (here: `python3 docs/skills/verify-job-search-agent/scripts/js4-verify premortem <run> off|on`, which calls the same
  `job_agent.js4.demos.premortem` with state `state/js4-scratch/premortem-gate-<off|on>` inside `<run>/out`).

## Driving it with js4-verify

Preconditions:

- Setup and a fresh run as in `docs/skills/verify-job-search-agent/SKILL.md` `## Launch`, `doctor <run>` ok.
  Each gate can run once per run folder (it needs a fresh scratch state).

- **Gate off.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify premortem <run> off`.
  `exit_code` 0; `stdout` is JSON with `"gate": "off"`, a non-empty `stripe_keys_after_first_commit`
  (16 keys, observed, not agreed), `final_notes_keys.stripe` equal to `[]`, and every `writes` row
  `"status": "committed"` with `"reason": "gate_disabled"`.
- **Gate on.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify premortem <run> on`.
  `exit_code` 0; `"gate": "on"`, `final_notes_keys.stripe` equal to `stripe_keys_after_first_commit`
  (the same 16 keys), `final_notes_keys.openai` non-empty (45 keys, observed, not agreed); `writes`
  has two openai rows `"status": "rejected"`, `"reason": "stale_write"` (seen.json and notes.json),
  each followed by a `"committed"` / `"merged"` row.
- **Proof.** `cat <run>/evidence/actions.jsonl`: two `premortem` lines with that JSON; the runs named
  in `"run"` keep their `trace.jsonl` with the `write` rows.

## Gotchas

- A second `premortem <run> on` in the same run folder fails: `premortem requires a fresh scratch state directory` (exit 1). Launch a new run folder.
- The order is forced with a barrier (5 s timeout); on a very slow machine it can end with `premortem did not finish` (not seen).

## Code

- `reports/js4_premortem_trigger.py`, `job_agent/js4/demos.py` (`premortem`), `job_agent/js4/watchers.py`, `job_agent/js4/memory.py`.
