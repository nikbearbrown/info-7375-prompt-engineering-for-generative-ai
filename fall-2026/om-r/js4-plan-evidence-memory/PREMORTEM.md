# PREMORTEM.md — how the shared notes file will fail

**Written 2026-11-30T09:25Z (UTC). This is committed on its own, before
any code for the notes file or for the trigger exists.** At this commit
there is no `js4/notes.py`, no worker code, and no trigger script. The
commit history is the proof: this file's commit comes before the first
commit that adds any of them. The assignment's rule applies: "A
premortem written after the failure is not a premortem."

## What will exist (the design under test)

- **One shared file**, `state/notes.json`, written through the same
  `VersionedStore` as memory: a version number, stale writes rejected,
  and read/compare/replace inside one exclusive `flock` (PLAN.md R2).
- **Two workers**, each a separate OS process, both writing conclusions
  about the *same* postings (the relevant and rejected postings of the
  latest run):
  - **Worker A:** JS3's rule-based filter, `js3.filter_v110` (a record:
    bucket + reasons).
  - **Worker B:** JS3's shortlist judge, `js3.shortlist.judge` (a
    judgment). With no API key tonight, Worker B writes a
    `blocked_on_key` conclusion per posting. That is still a real write by
    a real second process, which is what the race needs.
- **Per-posting slots:** `notes["<board>:<id>"]["A"]` and `["B"]`. Each
  worker writes only its own slot.
- **On a stale-write rejection** (PLAN.md section 4, S6), the worker does
  something different from what just failed. It re-reads the newer
  version, re-applies only its own slot entries onto it, and writes once
  more (`MAX_NOTES_STALE_RETRIES = 1`). If the second attempt is also
  rejected, the worker stops and reports it.

## The prediction (one specific failure)

**Silent lost update under a real two-process race.** Workers A and B are
released at the same instant and both read version N of
`state/notes.json`. Each builds its new content from that read, and each
writes. The file ends up holding **only one worker's conclusions**: the
second `os.replace` replaces the first worker's file wholesale. **No
process reports an error.** The surviving file has a valid, higher
version number. It looks like a clean write, and the other worker's notes
for every shared posting are gone.

The mechanism is the window between "read the version" and "replace the
file". In-process unit tests (`tests/test_store.py`) construct that window
deterministically. Two real processes may or may not hit it, depending on
scheduling.

## How I will trigger it, and what counts as confirmed or refuted

The trigger releases both workers from a barrier: both processes block
until a start file appears, then go. It runs repeated trials against two
configurations:

1. **Naive:** the same workers, but writing through a store with no lock
   and no re-apply (`js4/wrong_stub_store.NoLockStore`, the PLAN.md first
   draft's rule taken literally). This is the failure **built on purpose**.
2. **Real:** the design above.

A trial is a **silent lost update** if, after both processes exit 0, the
file is missing either worker's slot for any shared posting, and neither
process reported a rejection.

**Predictions, written down now:**
- **P1 (the failure is real).** In the naive configuration, at least one
  trial ends in a silent lost update. If 0 of the trials lose anything,
  P1 is refuted, and I'll report that instead of rerunning until it
  happens.
- **P2 (what the design does).** In the real configuration, 0 trials lose
  either worker's notes. Every collision shows up as a logged
  `stale_write_rejected` event followed by a successful re-applied write.
  So I expect "caught", not "silently corrupted". If any real trial loses
  a note, P2 is refuted, and that is the headline finding.

**What I am unsure about, said before the run.**
- Whether two processes started by a barrier actually collide often
  enough to show anything in a small number of trials. Python start-up
  jitter may serialize them.
- Whether `flock` on macOS behaves as expected across processes on this
  filesystem.

Neither has been measured yet.

## Not this premortem's subject

The prompt-injection test (a posting whose text reads like an
instruction) is a separate Step 4 item. It is not the predicted failure
of the notes file, and it is not written up here.

---

## Outcome — appended 2026-11-30T09:35Z, AFTER the trigger ran

*Everything above this line is unchanged from commit `92553dc`. This
section was written after the run.*

- **P1 confirmed.** With the naive store, 36 of 40 two-process trials
  lost a worker's notes **silently**: both processes exited 0, both
  reported "written", and both wrote "version 1". Another 2 were loud
  losses, where a rejection was reported and the worker did not re-apply.
- **P2 confirmed.** With the real store, 40 of 40 trials kept both
  workers' notes. Each had exactly one logged `stale_write_rejected`
  followed by a re-applied write. The same happened once on the real
  `state/notes.json` (`logs/26_...`).
- **Uncertainties, resolved.** The processes did collide. `flock` held
  across processes on this machine.
- Full table and caveats: NOTES-INDEPENDENCE.md section 3. Logs:
  `logs/24_notes_race_two_processes.txt`, `logs/notes_race/`.
