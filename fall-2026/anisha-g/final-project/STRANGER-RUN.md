# Stranger run
*Written by Anisha.*


## Who ran it

Claude Code assisted with running the final project from a fresh project copy. I personally ran the four approval, failure and recovery commands in Terminal afterward.

An independent stranger has not yet run the project. Therefore, I cannot claim that someone unfamiliar with the project successfully reproduced the complete workflow.

## What they did (or what I did from a clean clone)

The final project reused the existing JS5 implementation in a fresh project folder. During the December 21 run, Claude Code attempted to execute the workflow and generate the required evidence.

I later ran the narrowed approval, controlled failure, recovery and fresh approval commands myself.

The final sequence returned APPROVE, REFUSE, REFUSE and APPROVE, as expected.

However, this was not a complete end-to-end run from a verified clean Git clone.

## Where they got stuck

The fresh project copy encountered two setup problems:

- The logs directory was missing, causing a FileNotFoundError when the worker attempted to write its event log.
- The required memory version, state/versions/seen.v0004.json, was missing and had to be copied manually.

The independent reviewer also identified outdated evaluation paths and time-dependent recovery checks that could affect reproducibility.

These problems showed that the project depended on files and directories that were already available in the previous working environment.

## What I changed

The missing logs directory was created, and the required memory file was copied into the final project folder.

Following the independent review, I also requested two priority fixes: displaying the proposal before human confirmation and enforcing approval revocation after a failure.

I personally verified the corrected approval and recovery sequence through the Terminal commands.

I documented the remaining reproducibility limitations instead of claiming that a complete clean-clone run had passed.

A fully independent stranger run or verified clean-clone run remains pending. I would require this verification before expanding the agent beyond its current limited scope.