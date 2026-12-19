# SIGNOFF

> **[Weiting: this is yours. Claude listed what the evidence supports; edit, then sign or
> withhold. Keep the "Not checked" lines real.]**

## Checked
- The tests pass on my machine: `python3 -m pytest -q` (result in `packet/07-evidence.md`).
- The evaluation numbers in `packet/07-evidence.md` come from `eval/results/*.json`.
- The controlled failure: the invented fix `Hurting` does not reach the suggested-fix
  column in `report.md`.
- Gate G2 refuses a wrong fingerprint and goes stale when the findings change.

## How
> **[Weiting: what you ran or read yourself, by command or file.]**

## Not checked
- Any real Unity project. Only the synthetic fixtures.
- Shader Graph, prefabs, `const string` fields, Addressables: not parsed at all.
- Windows. Only macOS and Linux.
- Whether the live Claude suggester is better than the rule suggester on held-out cases
  (unless 07-evidence shows a live run).
- Whether a person at G2 actually reads each line.

## Not claiming
- That a clean report means a project has no string errors.
- That 37 + my own cases represent real Unity code.

## Signature
> **[Weiting: "Signed, Weiting Wang, <date>" or "Withheld, because …"]**
