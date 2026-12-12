# Records saved on 2026-12-12, before submission

A strict review before upload found claims in the past tense with no saved output. Three of them could be run again,
so each was run again on 2026-12-12 and saved what it printed, word for word. Each file's first lines give the
command, when it ran (UTC) and on which commit.

| File | Command | What it shows | What it does not show |
|---|---|---|---|
| [gate-status.txt](gate-status.txt) | `python3 -m job_agent gate-status` | the gate's counts now: 2 proposals; outcomes approve 5, refuse 1, defer 2, escalate 0; 4 postings in the queue; 1 posting approved but expired unused (live day 3's), as js5/LIVE-DAY-3.md says | the counts on earlier days: live day 2's status (2026-12-09, 2:13 AM) was copied into LIVE-DAY-2.md, and its output was not saved |
| [validate-packet.txt](validate-packet.txt) | the course's chapter 15 `validate_packet`, on `packet/` | all ten documents present, none too short | whether they are right: the validator itself says evidence, authority and understanding must still be assessed |
| [mutants-js5-1.3.txt](mutants-js5-1.3.txt) | `python3 tools/mutants.py --only="JS5 1.3"` | the 3 planted mistakes added with APPROVAL.md 1.3 (rule 5's new limit, in the gate and in the independent checker), each caught by a failing test | the other 179 on this commit: the full run of 2026-12-08 ([../MUTANTS-2026-12-08.md](../MUTANTS-2026-12-08.md)) is their record, and the gate's code has changed since only for rule 5 |
