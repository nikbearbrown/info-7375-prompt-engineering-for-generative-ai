# 03 · Action-surface map

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

| Can do | How it is limited | Where |
|---|---|---|
| GET three public board APIs and per-posting URLs | allow-listed hosts, HTTPS, GET only; request, time and liveness budgets | [policy.py](../agent5/policy.py) <!-- says: "def check_request" --> |
| write files | only inside `out/` | [policy.py](../agent5/policy.py) <!-- says: "def check_write" --> |
| ask Claude to read a posting or write nothing else | fresh sessions with no tools (`--tools ""`), at most 15 per run | [claude.py](../agent5/claude.py) <!-- says: "--tools" --> |
| record an approval, refusal or deferral | **only from an interactive terminal, typed by me**; a process without a terminal (a script, Claude Code) is refused | [gate.py](../agent5/gate.py) <!-- says: "a decision must be typed by the approver in an interactive terminal" --> |

| Cannot do | Why |
|---|---|
| apply, email, message, log in, POST | no such code exists; any method other than GET is refused ([GATE.md section 6](../../js2-loop-tools-diff/GATE.md) <!-- says: "**Never:** apply, email, message, or log in." -->) |
| act on a shortlist I have not approved, or one that changed after my yes | the gate recomputes the fingerprint ([CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md) <!-- says: "**My prediction held:**" -->) |

The first action-surface comparison, and why the least autonomy that suffices was chosen: [JS1 ACTION_SURFACE.md](../../js1-contract-and-watch/ACTION_SURFACE.md) <!-- says: "## Choice: the least autonomy that suffices" -->. The tool server's own surface: [JS3 mcp/EVALUATION.md](../../js3-filter-tool-score/mcp/EVALUATION.md) <!-- says: "### What a compatible client is not entitled to" -->.
