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
- Any real Unity project. Only the synthetic fixtures.
- Shader Graph, prefabs, `const string` fields, Addressables: not parsed at all.
- Windows. Only macOS and Linux.
- Whether the Claude driver's choice of order helps on a project bigger than three scripts.
- Whether Claude would invent a name on harder cases than these; it did not on the demo or
  held-out.
- Whether a person at G2 actually reads each line.

## Not claiming
- That a clean report means a project has no string errors.
- That 37 + my own cases represent real Unity code.

## Signature
> **[Weiting: "Signed, Weiting Wang, <date>" or "Withheld, because …"]**
