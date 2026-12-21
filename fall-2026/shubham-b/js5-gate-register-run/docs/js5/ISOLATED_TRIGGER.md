# JS5 Isolated Trigger Experiment

**Date:** December 13, 2026

## Purpose

Run the controlled stale-posting failure with the planted Ramp posting placed inside the proposal itself.

## Reason

The original controlled-failure run showed that the agent retained the stale Ramp posting as eligible but placed it in the `NOT REVIEWED` queue. The independent checker detected that it was missing, but the overall result remained `ok` because the posting was outside the proposal.

This isolated experiment tests the distinct case where the stale posting is included directly in the proposal.

## Evaluation integrity

This is a separate diagnostic experiment. Its result will be reported independently and will not replace or retroactively alter the original pre-registered prediction or outcome.

No changes will be made to `FAILURE_PREDICTION.md`.
