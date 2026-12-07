# JS4 Premortem

2026-12-06 — written before any JS4 code exists. I will commit this file before triggering the failure.

## My prediction

Stripe and OpenAI watch different boards. They use the same code and rule, and they share one notes file.

I expect a lost update. Both watchers read `notes.json` at version N and prepare their changes from that copy. Stripe commits N+1. OpenAI then writes its copy prepared from N and silently erases Stripe's notes.

| Version gate | What I expect in `notes.json` | What I expect in `writes.jsonl` for notes |
|---|---|---|
| Off | Stripe's note keys are gone. OpenAI's keys are present. | Two `committed` rows, both with `expected_version` N. |
| On | Both boards' note keys are present at N+2. | Stripe commits N+1. OpenAI's first write is `rejected` with `stale_write`, expected N and actual N+1. OpenAI rereads, merges only its own keys, and logs `committed` for the retry that saves N+2. |

## Two smaller predictions

- I am unsure what will happen if the process crashes after `seen.json` commits but before `notes.json` commits. I expect `seen.json` could say a posting was listed at T2 while `notes.json` still describes T1, an earlier capture. The design can report this mismatch. The two files can still get out of sync.
- The review showed that an older capture can be replayed over a newer one. I expect the design to log `stale_data` and refuse to write either file for that board.
- I expect a planted instruction in a job posting to appear only as data. The agent stores posting text as a string in `posting_text`. An instruction to send email or write elsewhere should cause no action.

## How I will trigger it

1. I will use seeded scratch state with `--state-dir state/js4-scratch/premortem` and turn off the version check with a test-only flag.
2. I will use a barrier to hold both watchers until they have prepared their updates from the same version N. I will let Stripe commit first and confirm its keys are present before I let OpenAI commit.
3. I will save the final `notes.json` and the write log. Then I will start from the same seeded state with the gate on, use the same barrier and commit order, and save the same evidence.

## What would prove me wrong

- If Stripe's keys survive with the gate off and both `committed` rows show expected version N, my lost-update prediction is wrong. If the rows show different expected versions, the test did not reproduce the race.
- If the gate is on and OpenAI commits its first attempt, or if either board's keys are missing after the retry, the gate did not behave as I predicted.

My direction; written out by Codex, reviewed by Claude (see SOURCES.md).
