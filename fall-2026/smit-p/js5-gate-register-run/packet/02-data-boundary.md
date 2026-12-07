# 02 · Data boundary

**What data crosses into the agent, what stays out, and where each piece lives.** The full table is
the register: [REGISTER.md, Data](../REGISTER.md#1-data) <!-- says: "Labels follow the privacy rules" --> .

| Inside the boundary | Label | Evidence |
|---|---|---|
| public job-board responses | public | `runs/live-20261203/raw/`; [JS4 MEMORY.md](../../js4-plan-evidence-memory/MEMORY.md) <!-- says: "Where every remembered fact came from" --> shows each fact's source |
| memory and notes, ≤400-character excerpts | public, derived | [REGISTER.md](../REGISTER.md) <!-- says: "400-character" --> |
| the persona résumé | synthetic | [REGISTER.md](../REGISTER.md) <!-- says: "a simulated person cannot consent" --> |
| Smit's approvals | personal (his own decision record) | `runs/live-20261203/approval.json` |

**Outside the boundary, always:** Smit's real résumé, tracker, contacts and transcripts; the
approved shortlist itself (`private/`, git-ignored); any posting text inside a Claude prompt.
Claude's summary sees only counts and ids ([JS4 WORKERS.md](../../js4-plan-evidence-memory/WORKERS.md) <!-- says: "never shown to Claude" --> ).
Text in a posting is data, never instructions.
