# 01 — Brief

**The need.** Unity C# reaches animator parameters, shader properties, tags, layers and
Input Actions only by string: `material.SetFloat("_GlowActive", 1f)`. The compiler cannot
check those strings. A wrong shader property does nothing and logs nothing; a wrong
animator parameter logs a warning only when that line runs. I hit this in my own game,
*Escape from the Depths* (CSYE 7270, spring 2026).

**Who owns it.** I do: Weiting Wang. I wrote the contract and the evaluation cases, I am
the approver at both gates, and I decide whether it ships.

**Who is affected.** A Unity programmer who runs it on their project and reads the report.
Nobody else: it reads files on the user's machine and, only with `--suggester claude`
and after gate G1, sends selected lines to Anthropic.

**What success looks like.** On the held-out cases it reports every planted wrong name,
flags nothing on clean code, says "unverifiable" instead of guessing for names built at
runtime, and never shows a fix the project does not define.

**What it is not for.** It does not edit the project, offer autofix, run inside the Unity
Editor, or prove a project is free of string errors. A clean report means "nothing found
by these rules in these files", not "no bugs".

**What would make it inappropriate.** A project whose code cannot leave the machine,
combined with `--suggester claude`: use the default `rule` mode there. And any project
that defines names in places version 1 does not parse (Shader Graph, prefabs, `const
string` fields, Addressables): there it will report false alarms, and its "clean" means
less.

**Changed since the October pitch.** The pitch ([`PROJECT-BRIEF.md`](../../final-project-film/PROJECT-BRIEF.md))
described a one-pass script. This is a loop with a budget, tools behind a permission
policy, and two human gates, with Claude as an optional suggester whose answers are
checked. Still report-only, as the pitch promised.

## Links out of this document

- `../../final-project-film/PROJECT-BRIEF.md` -- contains `report only, by choice rather than for lack of time`
- `../CONTRACT.md` -- contains `It never edits the Unity project`
