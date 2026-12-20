# Two entries appended to a preserved run's history on 2026-12-20

Ashwin Thankachan · INFO 7375 · TraceCase.

An independent review of the repository on 2026-12-20 found that
[`evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl`](../evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl)
had grown from two entries to four. This document records what the two new entries are, how they
got there, what they did and did not change, and why they have been kept.

**Nothing in the original ruling has been edited.**
[`RULING.md`](../evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md) stands exactly
as it was written on 2026-12-18, including its Preservation list. This file is the addendum; the
ruling is not restated here and is not corrected, because nothing in it has become false.

---

## What the four entries are

| | event | timestamp | attributed to |
|---|---|---|---|
| 1 | `planted` | 2026-12-17T17:11:30Z | the original controlled failure |
| 2 | `restored` | 2026-12-18T01:37:57Z | the original controlled failure |
| **3** | **`planted`** | **2026-12-20T20:16:12Z** | **the recording session -- inferred, see below** |
| **4** | **`restored`** | **2026-12-20T20:16:15Z** | **the recording session -- inferred, see below** |

Entries 3 and 4 are three seconds apart: a plant immediately followed by a restore. Entry 3 is a
byte-for-byte repeat of entry 1 apart from its `planted_at`, and entry 4 of entry 2 apart from its
`restored_at`. The same target was chosen (`ev-0055`, span `58d7ba41` in
`traces/531f17a640ff5bbe.json`) because the selection rule is deterministic.

## Where they came from, and how firmly that is known

**What the bytes establish.** They were written by `python3 -m tracecase change-demo <run_id>` and
its `--restore`. That much is certain: the entries carry the exact shape `plant()` and `restore()`
write, and nothing else in this project writes this file.

**What is inference, not record.** Placing them in the recording session rests on two clocks
agreeing and on nothing else.

The evidence for that placement is on camera. The fingerprint block shown in the recording carries
`"built_at": "2026-12-20T20:15:06Z"` -- sixty-six seconds before entry 3. The recording was
assembled from more than one take, so the pair belongs to a take or a rehearsal of the
controlled-failure beat rather than to the footage that was kept: what the final recording shows
at that point is `--status`, reading `planted : no` and `match : yes`.

**`--status` cannot have written them.** It is declared `"report, change nothing"`
(`tracecase/changedemo.py`, the `--status` argument), and only `plant()` and `restore()` call
`_append_history()`. Confirmed by re-running `--status` on 2026-12-20 and watching the line count
stay at four.

**`history.jsonl` records no actor.** It has no user, no host, no session, no terminal -- the same
limitation [`packet/audit-note.md`](../packet/audit-note.md) records as **G7** for the gate log,
where the strongest available statement is that an approval establishes *a terminal, not a
person*. The same holds here and is weaker still, because `change-demo` does not even require a
terminal. So:

- **Established by the file and the footage:** two `change-demo` writes occurred on this machine
  at 20:16:12Z and 20:16:15Z, 66 and 69 seconds after a fingerprint the recording displays was
  built.
- **Not established by anything here:** who ran the commands, from which shell, or whether the
  take they belong to was kept, discarded or never started. No observer recorded it and no log
  attributes it.

The phrase "the recording session" throughout this document is shorthand for the first bullet. It
is a window in time, not an attribution to a person, and nothing in this submission should be read
as the latter. Ashwin was the only person at the machine that afternoon -- but that is his account,
not something these bytes can show, and the distinction is the whole subject of G7.

## What they changed, and what they did not

| | |
|---|---|
| the evidence files | **unchanged.** Entry 4 records `back_to_approved: true`, `mismatched: []`, and all four source files matching their approved SHA-256. `change-demo --status` today reports `planted : no`, the live fingerprint equal to the approved fingerprint, and both cited records `verified` |
| other files under `evidence/` | **none.** `git status` shows `history.jsonl` as the only modified path anywhere under `evidence/`, `results/` or `eval/` |
| `evidence/approvals/gate-log.jsonl` | **untouched** -- 30 entries, sha256 `418af61901de9c55ff9cf39f2761b1140b07e6fb9a9bab9e1e23b9864a48e236`, as since 2026-12-18. No approval was created, spent or refused |
| run folders | **still 61** |
| evaluation numbers | **none moved.** `scripts/make_scored_reports.py --check` reports 4 of 4 up to date |
| the freeze | **UNCHANGED**, 19 files |

## Why they are kept

`history.jsonl` is append-only, and `RULING.md`'s Preservation list says so in as many words.
Deleting two truthful entries so that a file matches a sentence written two days earlier is the
precise failure this project exists to detect. They stay.

## What it exposes

The demonstration protocol routes the **gate** through
[`scripts/gate_sandbox.py`](../scripts/gate_sandbox.py), which runs the real implementation
against a temporary copy so that a demonstration cannot write into submitted evidence. That
wrapper was written on 2026-12-19 for exactly this hazard.

**`change-demo` has no equivalent.** Run against a preserved run folder it does what it is
documented to do -- plant, restore, append both -- and the preserved run gains history it did not
have when the ruling was written. The guard that exists for the gate does not exist here, and
[`docs/DEMO-SCRIPT.md`](DEMO-SCRIPT.md) relies on the operator typing `--status` rather than on
the tool refusing.

This is a real gap. It is recorded as **G8** in [`packet/audit-note.md`](../packet/audit-note.md).
It is **not fixed**: adding a sandbox path to the demonstration tool hours before submission would
mean changing a code path that nothing then has time to test. It is written down instead, which is
the same trade this project has made every other time and has said so.

## Who found it

Not me, and not Claude Code. An independent review of the repository on 2026-12-20 noticed the two
extra lines and asked for their provenance. Neither the recording checklist in
[`RECORDING.md`](RECORDING.md) nor the rehearsal step in [`DEMO-SCRIPT.md`](DEMO-SCRIPT.md) had a
check that would have caught it -- both verify the gate log stays at 30 entries and `evidence/runs`
at 61, and both pass. Nothing was watching this file.
