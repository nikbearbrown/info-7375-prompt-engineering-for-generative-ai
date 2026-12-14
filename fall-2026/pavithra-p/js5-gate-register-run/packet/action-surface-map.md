# action-surface-map

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

What each actor can do (capability) against what it is allowed to do (authority). The JS1 version compared three ways of running one judgment: [Action-surface comparison](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/f7b22a6/fall-2026/pavithra-p/js1-contract-and-watch/ACTION-SURFACES.md).

| Surface | The agent (JS4 code + agent5) | Claude Code (my tool) | Me |
|---|---|---|---|
| Read | the three allow-listed API hosts (config/hosts.json); its own files | any file in this folder; the web if asked | everything |
| Propose | builds proposals/<fingerprint>.json from a run | may only propose (config/approvers.json: "propose") | |
| Approve, refuse, defer | none | none by authority; it could write approvals/decisions.jsonl by capability (APPROVAL.md section 11) | yes, only at my own terminal (/dev/tty) |
| Write | runs/, evidence/, memory/ (JS4 write policy); proposals/, approvals/, out/, drills/ (agent5/paths.py guard); evalset/results.* | any file in this folder | everything |
| Send | `claude -p` prompts to Anthropic during a live run | the same, when it runs the agent | |
| Publish | never | commits only with my OK; it never pushes without my OK | I approve each commit and the push |
| Apply, email, message, log in | never (no code path exists) | never (REGISTER.md never-list) | outside this project |

The gap between capability and authority is in the Claude Code column: it can write the decisions file and the approvers list, and nothing in the design can prove a person typed a decision. That is stated, not solved.
