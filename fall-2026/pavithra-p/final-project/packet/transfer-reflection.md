# transfer-reflection

The three sections below are mine. Claude Code set up the headings and the facts to look at on 2026-12-18; the answers are empty until I write them.

## What I will hand to an agent more readily

> (mine)

## What I will keep practicing myself

> (mine)

## My decision: ship, narrow, defer, or stop

> (mine: the decision, and my reasons)

### Facts to weigh (from the evidence, not a recommendation)

- Held-out with Claude: 24 of 30 runs reached the gate with the right change; 6 reached it with a change that did not match the label (H09, H10). Predictions were right 30 of 30 times. [evidence/18](../evidence/18-heldout-run-2026-12-18.md)
- H10: a wrong change reached the gate as READY, and only a person could have stopped it. A30 catches it now only when the request names the outside path. [audit-note](audit-note.md) section 3
- With qwen2.5, no run reached the gate in 54 tries. [evidence/19](../evidence/19-ollama-runs-2026-12-18.md)
- The controlled failure was caught by the compare step and recovered through my review and `apply`, with the independent check passing. [casebook](../evidence/controlled-failure/casebook.md)
- Everything ran on synthetic folders in a BusyBox container. Nothing was tested on a real folder, on macOS `find`, or by a second person. [evidence](evidence.md), Not checked
