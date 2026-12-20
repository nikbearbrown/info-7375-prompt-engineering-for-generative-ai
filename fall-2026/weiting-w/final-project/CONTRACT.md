# CONTRACT — what Stringwatch must do, written before any checker code

Weiting Wang · INFO 7375, Fall 2026 · `fall-2026/weiting-w/final-project`

This file and the evaluation cases in `eval/cases/` are the gate for the implementation:
they say what correct behaviour is, and they were committed before any code in
`stringwatch/` existed. `git log --reverse --name-status -- .` for this folder must show
the cases first, this contract second, and checker code only after both. If it does not,
the claim in this paragraph is false.

Drafted with Claude; reviewed, edited and committed by me. What I changed from the draft
is listed in `SOURCES.md`.

## 1. What it is

A command-line agent that reads a Unity project, finds the names C# refers to only as
strings (animator parameters, shader properties, tags, layers, Input Actions), checks each
one against the names the project actually defines, and writes a report. It never edits
the Unity project. That is unchanged from the October pitch.

What changed since October: the pitch was a one-pass script. This version is a loop with
tools, a budget, a permission policy and two human gates, and it can optionally ask Claude
to suggest the intended name for a reference that does not resolve. Every suggestion,
from a rule or from Claude, is checked against the project's own index before it can
appear in a report.

## 2. Inputs and outputs

```
python3 -m stringwatch check <unity_project_dir> --out <out_dir> [--suggester rule|claude]
```

- Reads: `<project>/Assets/**/*.cs`, `*.controller`, `*.shader`, `*.shadergraph`,
  `*.inputactions`, and `<project>/ProjectSettings/TagManager.asset`.
- For a Shader Graph property, the name C# must use is its Reference name: the override
  name if one is set, otherwise the generated default name. Keywords are not properties.
- Writes: only inside `<out_dir>`: `report.json`, `report.md`, `trace.jsonl`.
- Default suggester is `rule`. It needs no network and no API key.

A finding has exactly the shape the evaluation cases use:

```json
{"kind": "animator_param", "name": "Jmup", "verdict": "error", "fix": "Jump"}
```

- `kind`: `animator_param | shader_prop | tag | layer | input_action`
- `verdict`: `error` (not defined anywhere) or `unverifiable` (built at runtime)
- `fix`: a name that exists in the index for that same kind, or `null`

A clean file produces no findings. Any finding on a clean file is a false positive.

## 3. What counts as a reference

| kind | C# calls whose string argument is checked |
|---|---|
| animator_param | `Animator.SetFloat/SetBool/SetInteger/SetTrigger/ResetTrigger/GetFloat/GetBool/GetInteger`, `Animator.StringToHash` |
| shader_prop | `Material.SetFloat/SetColor/SetTexture/SetVector/SetInt/GetFloat/GetColor/HasProperty`, `Shader.PropertyToID` |
| tag | `CompareTag`, `GameObject.FindWithTag/FindGameObjectsWithTag`, `.tag == "..."` |
| layer | `LayerMask.NameToLayer`, every argument of `LayerMask.GetMask` |
| input_action | `actions["..."]`, `actions.FindAction("...")` |

Rules:
1. Names are case-sensitive, as in Unity.
2. Strings in comments, and strings passed to anything not in the table (e.g. `Debug.Log`),
   are not references.
3. The kind comes from the call, not from the string. `"Jump"` is valid as an animator
   parameter only if the controller defines it, whatever the input actions say.
4. Unity's built-in tags (`Untagged, Respawn, Finish, EditorOnly, MainCamera, Player,
   GameController`) and built-in layers are valid even though `TagManager.asset` does not
   list them.
5. The kind of an `Animator`/`Material` call is known only when the object's type can be
   read from the same file: a field or variable declared as `Animator`/`Material`,
   `GetComponent<Animator>()`, or `.material` / `.sharedMaterial`. Otherwise the call is
   not guessed; it is listed in the report under "Calls not checked", so nothing is
   skipped silently.
6. `Animator.Play` / `CrossFade` take state names, not parameter names. Version 1 does
   not check them, and says so in the README.
7. If the argument is not a single string literal (concatenation, variable, interpolation),
   the verdict is `unverifiable` and `fix` is `null`. Never `error`.

## 4. Fix rule (rule suggester)

`fix` is the one defined name of the same kind that is closest to the written name, if it
is within 2 edits (case-insensitive; a swap of two adjacent letters counts as 1). If no
name is that close, or two or more are equally close, `fix` is `null`. Guessing between two
names is worse than saying there is no single answer.

## 5. The loop

Observe (list unchecked scripts, read the next one) → decide (which references to check,
which suggester to ask) → act (call a tool) → record (append to `trace.jsonl`) → stop.

Stops, and records which exit it took:
- `done`: every script has been checked. This is decided by the loop's own list of
  scripts, never by the model saying it is finished.
- `budget`: a limit in `config/budget.json` was reached. The report says it is partial.
- `refused`: the policy refused an action. The run stops; it does not try another way.
- `gate_refused` / `gate_deferred`: a person said no or not now.

Budget (version 1): 200 tool calls, 100 scripts, 10 model calls, 120 seconds.
There is no command-line flag that raises a limit. (Limits raised by Amendment A2, section 12.)

## 6. Tools and the permission policy (enforced in code)

| tool | may do | may never do |
|---|---|---|
| `list_scripts`, `read_file` | read the files listed in §2 | read anything outside the project, or any other file type |
| `build_index` | parse the definition files | |
| `suggest_rule` | propose a fix from the index | |
| `suggest_claude` | send snippets to `api.anthropic.com` | run before gate G1 approves the exact snippets |
| `write_report` | write inside `<out_dir>` | write inside the Unity project |

Every file access and network call goes through one `Policy` object. Tests show each
"may never" is refused.

## 7. Verifier (the independent check)

Every suggested fix, from either suggester, is looked up in the index for its kind before
it is used. A fix that is not defined there is dropped (`fix` becomes `null`) and the
rejection is written to the trace. The model never gets to decide that a name exists.

## 8. Human gates

- **G1, before sending code to Claude.** The person sees the exact snippets that would be
  sent. Their SHA-256 is recorded with the decision (approve / refuse / defer). If what is
  about to be sent does not match the approved fingerprint, nothing is sent.
- **G2, before the report is marked reviewed.** The person sees the findings and suggested
  fixes. Approval is bound to the SHA-256 of that exact list. If the findings change after
  approval, the report is not marked reviewed.

## 9. Evaluation

- Tune only on `eval/cases/dev.json`.
- `eval/cases/heldout.json` and `eval/cases/heldout_mine.json` are run once per version
  and the result is saved as it came out, including failures.
- A case passes only if the findings match exactly (kind, name, verdict, fix).
- Reported: cases passed, findings caught, false positives on clean cases, and failures
  listed by id. 37 + my own cases is a small sample: it can show the checker handles these
  patterns, not that it works on real projects.

## 10. Never

- Never write, rename or delete anything in the Unity project.
- Never send project code to a model without an approved G1 for those exact bytes.
- Never report a fix that is not in the project's index.
- Never edit an evaluation case to make the checker pass. A case changes only if the
  case itself is wrong, in its own commit, with the reason in `FRICTIONAL.md`.

## 11. Amendment A1 (2026-12-19): Claude may drive the loop

Added after the checker code was committed (`e0a2862d`), so it is an amendment, not part
of the original contract. Nothing in sections 1 to 10 changes; `--driver rule` stays the
default and behaves exactly as before.

- With `--driver claude`, the model chooses the next step. It chooses only from a list of
  legal moves the code builds from the agent's state (read one of the unread scripts, ask
  the suggester, write the report, stop), by number.
- A number not on the list is refused. `stop` is refused while the agent's own state says
  work remains. Both refusals are written to the trace. Three refusals in a row end the run
  with exit `refused`.
- Mechanical steps (checking each name in a script, the rule suggester) are not choices.
- The driver is sent relative script paths, counts and the move list. Never code. So it
  does not need G1; G1 still guards every call that sends code.
- Budget: at most 30 driver calls per run (`config/budget.json`, version 2).

## 12. Amendment A2 (2026-12-19): real projects

Added after running Stringwatch on two real, public Unity projects (`eval/real_project.py`,
results in `eval/results/real-project.json`). Sections 1 to 11 still hold except where
this section says otherwise.

- **Budget version 3.** Section 5 said 200 tool calls and 100 scripts. Both real projects
  stopped at exit `budget` after 100 scripts (Chop Chop has 311 scripts, Boss Room 204),
  so the report covered only a third to a half of the code. The limits are now 2000 tool
  calls and 500 scripts. The model, driver and time limits do not change. The two
  projects used 350 and 230 tool calls. There is still no command-line flag that raises a
  limit.
- **Definition files stored with Git LFS.** If a definition file is a Git LFS pointer
  (the file starts with `version https://git-lfs.github.com/spec/`), its real content is
  not on disk. The names of the kinds it defines (for `TagManager.asset`: tags and layers)
  are reported `unverifiable`, with the reason, never `error`. The report lists the file
  under "Index incomplete". Found on Boss Room, where it had caused 16 false errors.
- **`LayerMask.GetMask(new[] { "A", "B" })`.** The names inside an inline array are read
  like separate arguments.

## 13. Amendment A3 (2026-12-20): after the audit

Added after an independent review of the code (`packet/09-audit-note.md`,
`evidence/review.md`). Each change has a test and, where it changes findings, a case in
`eval/cases/audit.json`. Sections 1 to 12 still hold except where this section says
otherwise.

- **Rule 1 was wrong for input actions.** Unity's Input System compares action names
  without case ("name comparisons are case-insensitive", `InputActionAsset` docs), so
  `actions["jump"]` finds `Jump` and is not an error. Input action names are now compared
  without case. Tags, layers, animator parameters and shader properties keep case. The
  held-out case that expected the opposite (`input-01`) was itself wrong and was
  corrected in its own commit, with the reason in `FRICTIONAL.md`.
- **Rule 7, variables.** The code used to drop a variable argument without a trace, which
  broke rule 7 and rule 5's "nothing is skipped silently". Now: a `const string` or
  `static readonly string` declared in the same file is read as its literal and checked.
  Any other plain name (a variable, a hash id, `Tags.Player`) is listed under "Calls not
  checked" with the reason; it is not a finding, because most such arguments are hash ids
  that are correct.
- **A hash call inside a call** (`SetBool(Animator.StringToHash("Run"), true)`) is checked
  once, through the inner call. The outer call no longer adds a false `unverifiable`.
- **More calls read:** `GameObject.FindGameObjectWithTag`, `Material.SetInteger` and
  `Material.GetInteger`.
- **G2 is bound to the run, not only the findings.** The G2 fingerprint now covers the
  project folder's name, the exit, whether the run was partial, the scripts checked and
  not checked, the calls not checked, the unreadable definition files, and the findings.
  Before, an empty list of findings had the same fingerprint in every project, so an
  approval of one clean run could mark another, partial run as reviewed.
- **Fixes from a model are labelled** in `report.md` ("from claude; check it"). The
  verifier still only checks that the name exists; a model's pick has no distance limit.
- **Redirects are refused** on every model request, so the API key is never sent to a
  host the Policy did not check.
- **Any other error ends the run with exit `error`**, and the trace and a partial report
  are still written.
- **Exits, complete list:** `done`, `budget`, `refused`, `gate_pending`, `gate_refused`,
  `gate_deferred`, `gate_stale`, `model_unavailable`, `error`.
- **Known and not fixed** (listed in the audit note): `StringToHash` used for state names
  gives false errors; shaders and input actions defined in `Packages/` or built into
  Unity are not indexed; names are pooled across the whole project; with `--driver
  claude` at most 30 scripts are read (one driver call each); the gates stop accidents,
  not someone who can write to the output folder; G1 is checked by the caller, not inside
  the Policy.
