# The stranger run's report, as Shreyash shared it (2026-12-20)

**His message, unchanged (19:58:54 EST):**

> omkar has shared stranger report

With it he attached the report and its logs, from his Downloads folder. They are copied unchanged
into [../evidence/stranger-run/2026-12-20-omkar/](../evidence/stranger-run/2026-12-20-omkar/); each
copy's SHA-256 matches the file he attached.

**What the report says about itself:** it was written for Shreyash by an AI coding agent (Claude
Code, `claude-opus-5-5`) on the tester's Mac. The tester, Omkar Salian, made the permission
decisions; the agent ran the offline path from the README; Omkar typed every answer at the review
terminal himself. It names him with his leave: "You may use my name: Omkar Salian." It tested commit
`72dfbf22` (FP-CP52), the one pushed to Shreyash's fork for this run.

**What Claude Code did before writing it up:** compared the report's result tables with the saved
summaries, reproduced its human-gate finding on this Mac in a scratch run, and measured how soon
Shreyash's own answers came after their requests. All three are in
[../evidence/stranger-run/README.md](../evidence/stranger-run/README.md).

## His decision on the typed-ahead approval (L11), 2026-12-20

**The question Claude Code asked (20:14 EST), after writing up the stranger run:**

> Fix the typed-ahead approval now as v1.3, or keep it as known limit L11?

It offered two answers as buttons: "Fix it now (v1.3)", which was Claude Code's recommendation, and
"Keep it as L11". The message before the question said what fixing meant: one change in
`mcpfw/cli.py` that discards anything typed before each prompt, a test written first, the
reproduction script showing nothing approved, and one line from him about v1.3 for his sign-off,
which names v1.2.

**His answer, unchanged (20:15:11 EST):**

> Fix it now (v1.3)

It is the label of the first button, not words he typed himself.
