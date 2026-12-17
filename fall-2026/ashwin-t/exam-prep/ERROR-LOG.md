# Error log

Add a row for every miss. Star (★) confident errors and retest them the next day.

| Date | Item (coach / bank id) | My answer | Confidence (sure / unsure / guess) | Correct answer | Deciding word or fact | One-line rule | Retested? |
|---|---|---|---|---|---|---|---|
| 2026-12-01 | Phase 2 MA, all 5 (ChatGPT practice set, not the bank) | Picked 1–2 options per question | — | 5 true options left unticked; 0 false options ticked | Under-selecting | MA: judge every statement alone; 0–5 can be true; no quota |
| 2026-12-01 | Phase 2 case Q1, three design problems | Context bloat only | — | + excess permission (deploy access it didn't need), + approval only in text, nothing enforces it | "unrestricted deploy tool", "textual instruction" | Every capability the task doesn't need is a defect; text is a request, not a gate |
| 2026-12-01 | Phase 2 case Q3, enforce approval | Blank | — | Hook/permission rule `ask`/deny on deploy, run by the harness, until a human approves | "enforce" | Enforcement lives outside the model: harness hook or permission rule, never a CLAUDE.md line (#43) |
| 2026-12-01 | Phase 2 case Q4, skill vs tool | Defined skill only | — | Tool = callable function with a schema; model proposes the call (tool_use), harness runs it | "distinguish" | Define BOTH sides of every pair |
| 2026-12-01 | Phase 2 case Q5, effort | Conclusion, no reason | — | Effort = how much work the model spends; it doesn't make output right or obey rules | "explain" | Say the mechanism, then the conclusion |
| 2026-12-01 | L1 check Q2 "model predicts next word" | True | — | FALSE | "word" | Always NEXT TOKEN (part-word, number, JSON) |
| 2026-12-01 | L2 check Q2 what of a skill is always loaded | "only the body" | — | name + description always; body on match; files when needed | "always" | Skill = ~100-token name+description always loaded |
| 2026-12-01 | L2 check Q3c exact invoice totals | skill | — | script / tool | "exactly" | Exact work (math, count, format) → script, never a skill |

## Pair list (terms I confused)

| Term A | Term B | Deciding question |
|---|---|---|
| CLAUDE.md rule ("never deploy") | Hook / permission rule | Request the model may ignore, or a check the harness runs? |
| Tests passed | Human approved | Did a person authorize this action? |
| Skill (know-how, loaded on match) | Tool (callable action) | Instructions to read, or a function to run? |
