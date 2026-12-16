# 3. Action-surface map

> Part of the JS5 packet (Chapter 15). **A link is a claim**: every link below has the words it says the target contains, and `python -m js5.packet links` opens each target and checks them. Links to JS1–JS4 are pinned to each assignment's final commit.

| Actor | Reads | Writes | Sends |
|---|---|---|---|
| Python code (the agent) | two board APIs (GET); this folder | `runs-js4/`, `memory/`, `proposals/`, `releases/`, `approved/` | **nothing** |
| Claude (`claude -p`, no tools) | the text it is given | nothing | its answer, saved as evidence |
| Hemanth | everything | `approvals/` (through Claude Code, verbatim) | the approval words in chat |

- [JS1 action surface, the choice](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/72141da/fall-2026/rayudu-h/js1-contract-and-watch/ACTION-SURFACE.md) says: "**Choice: way 3b.**"
- [JS3 tool server, what a client is not entitled to](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/879f70e/fall-2026/rayudu-h/js3-filter-tool-score/EVAL-OWN-SERVER.md) says: "## 3. What a compatible client is not entitled to"
- [the never-list](../REGISTER.md) says: "## 3. Never"
