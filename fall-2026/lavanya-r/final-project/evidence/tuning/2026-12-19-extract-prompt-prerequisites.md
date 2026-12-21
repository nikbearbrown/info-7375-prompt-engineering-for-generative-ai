# Tuning 1: prerequisites are not steps (dev set only)

- **When:** 2026-12-19, after the held-out set was sealed in commit `f272798e` (`python -m checker.seal check` still reports it unchanged).
- **Why:** Lavanya R refused the first dev gate screen (`out/dev-2026-12-19/`, code `80db0a4a`) because Claude listed prerequisite lines such as `Python 3.11` as steps, giving every fixture an extra "unclear" step ([decision](../../notes/2026-12-19-answer-key-decisions-2.md), item 4).
- **Change** (written by Claude to that decision), in `checker/prompts/extract.txt`:

```diff
@@ -4,2 +4,4 @@ A step is any actionable setup instruction, whether it is a command in a code bl
 
+A prerequisite is not a step. A line that only names something the project needs, such as a language version ("Python 3.11") or a tool or package listed under Requirements, describes the environment; it does not tell the reader to do anything. List such a line only when the README tells the reader to act, for example "Install Python 3.11 first".
+
 For each step, in README order, give:
```

- **Result on the dev and failure fixtures** (model output, one extraction call each): the new screen, `out/dev-2026-12-19-b/gate.md` (code `24a2fa2b`), lists only the command lines; every step sits on the README line the answer key names. Before: 10 extra unclear steps. After: 0.
- **Not checked:** no dev fixture contains a vague prose instruction (like "set up your database"), so this run cannot show that the new rule still keeps such steps. The held-out set has none either. That limit belongs in the audit note.
