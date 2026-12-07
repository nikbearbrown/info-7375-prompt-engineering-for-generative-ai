# PREMORTEM: how the shared memory will fail

**Written:** 2026-11-30, before the deliberate trigger (`python3 -m agent4 premortem-trigger`). The git history
shows the order: this file and the trigger code are committed first, and the trigger's output in a later commit.

**Authorship:** the prediction is the one in PLAN.md v2 §5, which Ashwin accepted on 2026-11-30 (quoted in PLAN.md's
header) and which was committed at `eda60a46`. Claude Code wrote the detailed predictions below at Ashwin's request
("Save the premortem before triggering the failure"). Ashwin did not write them.

**Disclosure:** the offline fixture tests in `b5afabb5` (`tests/test_notes.py`) already raced two watcher processes
in throwaway folders, on invented postings. That happened after PLAN v2 recorded the prediction, but before this file
existed. The trigger below is the first one on real saved responses, and it is the one this premortem is about.

## The failure predicted (PLAN.md v2 §5)

> "predicting lost updates in the shared notes if both watchers overwrite a snapshot from the same revision"

The two watchers (klaviyo and hubspotjobs) share one notes file, `shared/notes.json`. Each one reads the file,
replaces its own board's entries in memory, and writes the whole file back. If both read revision *r* before
either writes, the second write replaces the first. One board's update disappears, and nothing reports an error.

## The trigger (SEEDED, offline, saved real responses)

- **Revision 1:** klaviyo notes from JS1's saved response of 2026-10-31 (156 postings).
- **The race:** two OS processes add JS2's saved 2026-11-09 responses (klaviyo and hubspotjobs). Each reads
  revision 1, then waits at a file barrier until the other has read it too. Then both write at once.
- **It runs twice, from identical copies:**
  - `wrong-version/`: a labeled wrong version (`race.unsafe_submit`) with no lock and no revision check.
  - `design/`: the agent's real protocol (`watcher.submit`), with expected revision and hash, lock, reread and
    one rebase.

## Predictions, written before the trigger

| # | Prediction | How it is checked |
|---|---|---|
| P1 | **Wrong version:** both processes exit 0 and both write "revision 2". The final file is at revision 2 with only one board's 2026-11-09 notes. The other board's update is lost silently. Which board wins depends on timing, so I do not predict it | `wrong-version/race-result.json`: `revision_after` 2 and `both_updates_kept` false |
| P2 | **Design:** one write commits revision 2. The other is turned away, either as a stale write (if it reaches the lock after the first commit) or as lock-busy (if it arrives during it). It rereads, rebases its own board onto revision 2 and commits revision 3. Both boards' 2026-11-09 notes are present, and exactly one rejection is logged | `design/race-result.json`, the `worker_events`, `shared/notes.json.events.jsonl` |
| P3 | **Not caught by this design:** if both watchers share a parser bug, the notes are consistently wrong, and the revision rule cannot see it. S3 reparses the same bytes with the same producer parser, so reconciliation is blind to it too. Only S4's separate raw reader, for counts and shortlisted claims, fails differently | Not triggered here; recorded as a limit |
| P4 | **Not triggered:** a second conflict (a third writer, or a lock held longer than the 0.2 s wait) would end that board as partial for the run rather than retrying without limit | `tests/test_store.py` covers lock-busy; no three-writer test exists |

## Results (trigger run 2026-11-30 23:09:59–23:10:00 UTC, commit after `0c534970`)

Command: `python3 -m agent4 premortem-trigger`. Output: `premortem/trigger-2026-11-30/` (`console.txt`,
`trigger-result.json`, each copy's `shared/notes.json`, its events log and the `worker-*.jsonl` logs).

| # | Predicted | Observed | Held? |
|---|---|---|---|
| P1 | Wrong version: revision 2, one board's update silently lost | Both processes exited 0, and both wrote "revision 2" from revision 1. The final notes hold only klaviyo (2026-11-09). hubspotjobs' 126-posting update is gone, and its board note does not exist at all. No error was raised | Yes |
| P2 | Design: one commit, one rejection, one rebase, revision 3 with both boards | klaviyo committed revision 2. hubspotjobs got `stale-write-rejected` (expected 1, current 2), rebased and committed revision 3. Both boards' 2026-11-09 notes are present. The rejection was a stale write, not lock-busy | Yes |
| P3 | Shared parser bug not caught | Not triggered (a limit, not a result) | — |
| P4 | Second conflict ends the board as partial | Not triggered | — |

What the design did: it turned the silent lost update into a logged rejection followed by a rebase. It did
**not** prevent the conflict itself, and it says nothing about whether the notes are true (P3).
