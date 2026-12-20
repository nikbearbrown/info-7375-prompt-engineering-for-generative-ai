# Artifact — WorthLoop

**Date:** 2026-12-18

[Evidence](evidence.md) → Artifact → [Audit note](audit-note.md)

The working Python system is this final-project folder. Its
entry points, setup and saved demonstrations are described in
[README.md](../README.md). Python 3.11 or newer is required;
there are no third-party Python dependencies.

## Run from a clean clone

```sh
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
python3 --version
python3 -B tools/verify.py
```

With the full sibling corpus, the recorded expected summary is
`summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.`
A failed check exits 1. Python older than 3.11 exits 2 without
writing anything. On macOS, check the interpreter rather than
assuming the system Python is recent enough.

For the standalone ZIP, extract it and run the last two commands
in the extracted folder. Without both sibling corpus folders the
verification is partial: ten checks pass and two are skipped
if everything else succeeds. Skipped checks are not passes.
The verifier needs neither Git nor internet access in that case.
Its test suite runs in a temporary copy and the verifier checks
that the original project tree did not change.

## Inspect the agent and controls

```sh
python3 -B -m agent --help
python3 -B tools/approve.py --help
python3 -B tools/verify.py --help
python3 -B tools/eval_final.py rebuild
python3 -B tools/pair.py rebuild
```

The executable loop lives in [agent/](../agent/), and independent
operator tools in [tools/](../tools/). The test cases and expected
outcomes are under [tests/](../tests/).

## Mutating operations — use a disposable copy

A live run, as distinct from verification, uses the public job
board APIs and writes its own next state and evidence:

```sh
python3 -B -m agent
```

Operator-controlled commands are separate:

```sh
python3 -B tools/packet.py proposals/proposal-constructed-1.md --board constructed:packet-demo --id C-0001 --claims claims/controlled_failure_corrected.tsv
python3 -B tools/approve.py approve "packets/REPLACE_WITH_NEW_PACKET_FILENAME.md"
python3 -B tools/handoff.py "packets/REPLACE_WITH_NEW_PACKET_FILENAME.md"
python3 -B tools/mcp_server.py
```

Replace `REPLACE_WITH_NEW_PACKET_FILENAME.md` with the actual file name
reported by the packet command. These illustrate
the command forms, not a promise that
historical approvals still count today. The packet command requires
valid source and claim inputs and creates a new file. Review the
filename it reports rather than assuming it will be packet 4.
An old constructed clock can make approval expire. The MCP server
expects JSON-RPC messages over stdio; starting it alone is not a
live Claude-client demonstration.

For a repeatable demonstration of the historical results without
changing any records, use the saved
[constructed approval](../review/approve_packet_constructed_1_2026-12-16.txt),
[held changed-field handoff](../review/k6_changed_field_console_2026-12-16.txt),
[deferral](../review/defer_packet_constructed_5_2026-12-17.txt)
and [escalation](../review/escalate_packet_constructed_6_2026-12-17.txt)
transcripts. The no-write verifier and rebuild commands are the
recommended checks for submitted evidence.

The artifact is a local human-supervised prototype. Its outbox
is a folder, not a connection to an ATS or mail service.
The [audit note](audit-note.md) assesses the strength and limits
of its evidence.
