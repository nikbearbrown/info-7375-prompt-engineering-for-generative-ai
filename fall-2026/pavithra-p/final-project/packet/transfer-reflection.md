# transfer-reflection

The three answers below are mine, written 2026-12-19 after the strict review. Claude Code set up the headings and the facts to look at on 2026-12-18.

## What I will hand to an agent more readily

I would delegate repetitive file comparisons and test execution because the results can be independently checked.

## What I will keep practicing myself

I want to keep improving my ability to understand shell commands and judge whether their effects actually match my intentions.

## My decision: ship, narrow, defer, or stop

Narrow: I would use DryRun only on synthetic folders with mandatory human review. Since incorrect commands reached the approval gate without a contract, I cannot rely on DryRun alone to protect real files.

### Facts to weigh (from the evidence, not a recommendation)

- Held-out with Claude: 24 of 30 runs reached the gate with the right change; 6 reached it with a change that did not match the label (H09, H10). Predictions were right 30 of 30 times. [evidence/18](../evidence/18-heldout-run-2026-12-18.md)
- H10: a wrong change reached the gate as READY, and only a person could have stopped it. A30 catches it now only when the request names the outside path. [audit-note](audit-note.md) section 3
- With qwen2.5, no run reached the gate in 54 tries. [evidence/19](../evidence/19-ollama-runs-2026-12-18.md)
- The controlled failure was caught by the compare step and recovered through my review and `apply`, with the independent check passing. [casebook](../evidence/controlled-failure/casebook.md)
- Everything ran on synthetic folders in a BusyBox container. Nothing was tested on a real folder, on macOS `find`, or by a second person. (Corrected 2026-12-20: Ashwin ran it from a fresh clone that day, [STRANGER-RUN.md](../STRANGER-RUN.md); no second person has approved a READY attempt.) [evidence](evidence.md), Not checked
