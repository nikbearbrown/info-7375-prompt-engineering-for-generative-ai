Written by Tushar, Dec 9, 2026, before TestControlledFailureP2 was ever run. Committed at da7b94f.

My prediction is informed by the November 11 incident, the 117 of 128 saved traces that showed at least one open probe while Start was still waiting, and the recent [open, open, blocked] sequence. With the wait disabled, I expect the first trigger pod’s first probe after Start returns to show open. My estimate is one or two open probes before the first blocked probe, with egress closing within roughly one second. With the wait enabled, I expect every probe after Start returns to show blocked.

## Scoring (written by Tushar after the run, Dec 9, 2026)

I got all four claims right for this run. With the wait disabled, the first probe showed `open` at +0.00s. It was the only open probe, and the next probe showed `blocked` at +0.60s, within the one second I predicted. With the wait enabled, all four probes after `Start` returned were blocked. The `deny-all-egress` policy was already 22 days old when the trigger pod briefly showed open egress. P2 reproduced on the first attempt. The 117 of 128 saved traces give more context for how often an initial probe saw open egress in these runs.
