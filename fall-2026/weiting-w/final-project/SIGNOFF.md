# SIGNOFF

> **[Weiting: this is yours. Claude listed what the evidence supports; edit, then sign or
> withhold. Keep the "Not checked" lines real.]**

## Checked
- The tests pass on my machine: `python3 -m pytest -q` (result in `packet/07-evidence.md`).
- The evaluation numbers in `packet/07-evidence.md` come from `eval/results/*.json`.
- The controlled failure: the invented fix `Hurting` does not reach the suggested-fix
  column in `report.md`.
- Gate G2 refuses a wrong fingerprint and goes stale when the findings change.
- I read the G1 request before approving, and refused the first one (comments leaked the
  answer). I checked the five demo findings before approving G2.

## How
> **[Weiting: what you ran or read yourself, by command or file.]**

## Not checked
- Real Unity projects beyond two well-kept ones from Unity Technologies (Chop Chop, Boss
  Room). On those, 61 references were read and no real error was found, so the tool's
  recall on real (not planted) mistakes is unmeasured.
- Prefabs, scenes, constants from other files, Addressables: not parsed at all.
- `Animator.StringToHash` used for state names, and shaders or input actions defined in
  `Packages/` or built into Unity: known to give false errors (audit #2, #3), not fixed.
- Windows. Only macOS and Linux.
- Whether the Claude driver's choice of order helps on a project bigger than three scripts.
- Whether Claude would invent a name on cases harder than my 15 hard cases; it did not on
  the demo, held-out or hard cases.
- Whether a person at G2 actually reads each line.

## Not claiming
- That a clean report means a project has no string errors.
- That 37 + my own cases represent real Unity code.

## Signature
> **[Weiting: "Signed, Weiting Wang, <date>" or "Withheld, because …"]**
