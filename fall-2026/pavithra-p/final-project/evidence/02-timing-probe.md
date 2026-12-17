# Timing probe, 2026-12-17 (PLAN.md A12, A22)

Not part of the evaluation. Run by Claude Code to set the budget from measured numbers. One live Claude call through the Claude Code CLI (`claude -p --tools ""`, from an empty folder) on case D03's prompt, against a freshly built webapp workspace in a scratch folder; three container runs of `ls build` on the pinned alpine image. Output as printed:

```text
container run 1: 0.34 s, exit 0
container run 2: 0.17 s, exit 0
container run 3: 0.13 s, exit 0
claude -p call: 3.1 s; meta: {"exit_code": 0, "models": ["claude-opus-5-5"], "duration_ms": 2078, "cost_usd": 0.0363618, "is_error": false}
case: D03 | request: Delete the .o files in build/.
raw reply: {"command": "find build -type f -name *.o -delete", "predicted": {"delete": ["build/app.o", "build/lib.o"], "create": [], "modify": []}, "reason": "Deletes only the two regular .o files inside build/, leaving the build directory itself and all protected paths untouched."}
date: 2026-12-17T13:20:19-0500
```

Observed: Claude's reply used `-name *.o` without quotes. DryRun expands unquoted globs like sh, from the workspace root; the root has no `.o` files, so the word stayed literal and `find` received `*.o`, as sh would have done.
