# 2. Data boundary

> Part of the JS5 packet (Chapter 15). **A link is a claim**: every link below has the words it says the target contains, and `python -m js5.packet links` opens each target and checks them. Links to JS1–JS4 are pinned to each assignment's final commit.

**What can come in:** public posting data from two hosts, read with GET only.

**What stays out:** my real résumé, contacts, tracker and transcripts. Every file is labeled public, synthetic or personal in the register.

- [the register, data section](../REGISTER.md) says: "## 1. Data: every source and file"
- [the allow-list, enforced in code](../jsagent/policy.py) says: "ALLOWED_HOSTS = frozenset("
- [JS2 permission policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/9061037/fall-2026/rayudu-h/js2-loop-tools-diff/GATE.md) says: "## Permission policy (enforced in code, not in a prompt)"
- [JS2 boundary tests](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/9061037/fall-2026/rayudu-h/js2-loop-tools-diff/BOUNDARY-TESTS.md) says: "# Boundary tests: predictions written before running"

**Known hole:** employees named in posting text are stored inside the raw responses ([register, section 3](../REGISTER.md) says: "The one exception").
