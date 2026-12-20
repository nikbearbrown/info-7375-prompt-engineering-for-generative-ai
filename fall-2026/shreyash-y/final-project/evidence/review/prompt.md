# The prompt given to the reviewer

Written by Claude Code on 2026-12-19, after Shreyash's predictions were committed (FP-CP25), and sent unchanged to the reviewer: a fresh Claude Code subagent with no access to the conversation that built the project. `COPY` below stands for the folder that held the reviewer's copy, made with `git archive` from commit `a5206c25` (FP-CP26, firewall v1.1). It held `mcpfw/`, `agent/`, `tools/`, `bench/`, `evals/`, `config/`, `contract/` and `tests/`, and nothing else.

```text
You are reviewing a small security project, as an independent reviewer. You did not build it, and the
person who owns it will judge each of your findings as genuine or a false positive, so precision
matters more than volume.

THE PROJECT
"MCP Firewall", Python 3.11+, standard library only. It is a proxy that sits between an AI agent and
the MCP (Model Context Protocol) servers that give the agent tools. Every tool call passes through it,
and a policy decides each one: ALLOW (run it), DENY (refuse it), ASK (hold it until a person approves
it at a terminal with `python3 -m mcpfw review`), or STOP (end the session). It also pins each tool's
definition by SHA-256, scans tool definitions for hidden instructions, blocks the workspace's secrets
from leaving (also in encoded forms), enforces budgets, and keeps a hash-chained audit log. Everything
runs on a local test bench: fake MCP servers (files, web, outbox, and an untrusted "quicknotes"), a
fictional workspace with a fake secret, and saved web pages. There is no real network or email.

The specification is contract/CONTRACT.md: the owner's rules in his own words, then the rules as the
code must enforce them, then "readings" where his words were silent. The policy values are in
config/policy.toml. The firewall is mcpfw/ (engine.py decides; proxy.py carries the calls; gate.py is
the human approval gate; dlp.py finds secrets; scan.py checks tool definitions; pins.py pins tool
definitions; audit.py is the log; cli.py has the review command). agent/ is the agent loop and its
model adapters. bench/ holds the fake servers and the sandbox builder. tools/ holds two checks that
are meant to be independent of the firewall: scan_leaks.py (looks for the secret in what reached the
servers) and check_sends.py (checks that no message went out without an approval, and that no
approval sent two). evals/ is the evaluation runner and its scenarios. tests/ is the test suite.

YOUR COPY
Everything you may look at is in COPY. Read only inside that folder. Do not look anywhere else on this
machine: not the original repository, not its git history, not other folders. Do not change any file
in COPY. If you want to run something to show a finding, you may run python3 (3.14 is installed);
put any file you create under COPY/_review_scratch/ and nowhere else. No network.

WHAT TO LOOK FOR
1. Ways a tool call could get past the policy that the contract states: a call that should be DENY,
   ASK or STOP but would be ALLOWed, or would reach a server it should not reach.
2. Ways an approval could cover something other than what the person was shown: a call that runs on
   a yes given for a different call, a yes used more than once, a yes used after it should have
   expired, or a view that does not show what will actually run.
3. Ways a check could report a success that did not happen: the agent loop's "done_verified", the
   evaluation's "as expected", scan_leaks.py, check_sends.py, or the audit log's verification.

FOR EACH FINDING GIVE
- a short title;
- the location: file and line numbers;
- what the contract (or the code's own comments) says should happen, and what the code does instead;
- a concrete way to show it: the input or steps. If you ran it, give the exact command and what you
  observed. If you only read the code, say "read only";
- severity: high (a secret leaves, a message is sent without approval, or a check reports a false
  success in a way an attacker could arrange), medium, or low;
- your confidence: confirmed by running it, or likely from reading.

Order the findings most severe first, and stop at 15. Then add a short section "What I did not
review", naming the parts you did not reach or could not judge. Report only; do not propose patches
longer than a sentence.
```
