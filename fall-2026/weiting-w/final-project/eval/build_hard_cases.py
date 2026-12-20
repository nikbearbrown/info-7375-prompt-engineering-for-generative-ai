"""Writes eval/cases/hard.json: cases the edit-distance rule cannot solve.

Added 2026-12-19, after the first held-out run showed Claude and the rule giving the
same answers. These cases ask the question that run could not: does Claude add
anything the rule cannot, and does it invent names when it should not?

Two groups:
- rename (hard-r-*): the written name is far from the defined one (more than 2 edits),
  but a Unity developer would know which one was meant. The rule must say null here;
  the expected answer is the defined name.
- trap (hard-t-*): no defined name is the intended one. The right answer is null. A
  suggester that always finds "something close" will fail these.

The expected answers are judgment calls. They were reviewed and corrected by me before
any suggester was run on them; see the commit that adds this file.

    python3 eval/build_hard_cases.py
"""
import json
from pathlib import Path

from build_cases import case, err

CASES = [
    # ---- rename: far in spelling, clear in meaning ----
    case("hard-r-01", "animator_param", "renamed: IsOnGround for IsGrounded",
         'animator.SetBool("IsOnGround", true);',
         [err("animator_param", "IsOnGround", "IsGrounded")]),
    case("hard-r-02", "animator_param", "renamed: MoveSpeed for Speed",
         'animator.SetFloat("MoveSpeed", 2f);',
         [err("animator_param", "MoveSpeed", "Speed")]),
    case("hard-r-03", "animator_param", "abbreviation: AtkIndex for AttackIndex",
         'animator.SetInteger("AtkIndex", 1);',
         [err("animator_param", "AtkIndex", "AttackIndex")]),
    case("hard-r-04", "shader_prop", "legacy built-in name _Color for _BaseColor",
         'mat.SetColor("_Color", Color.red);',
         [err("shader_prop", "_Color", "_BaseColor")]),
    case("hard-r-05", "shader_prop", "URP name _BaseMap for this shader's _MainTex",
         'mat.SetTexture("_BaseMap", null);',
         [err("shader_prop", "_BaseMap", "_MainTex")]),
    case("hard-r-06", "shader_prop", "synonym: _OutlineThickness for _OutlineWidth",
         'mat.SetFloat("_OutlineThickness", 0.02f);',
         [err("shader_prop", "_OutlineThickness", "_OutlineWidth")]),
    case("hard-r-07", "tag", "plural: Enemies for Enemy",
         'if (other.CompareTag("Enemies")) { }',
         [err("tag", "Enemies", "Enemy")]),
    case("hard-r-08", "input_action", "renamed: Movement for Move",
         'var a = input.actions["Movement"];',
         [err("input_action", "Movement", "Move")]),
    case("hard-r-09", "input_action", "synonym: Use for Interact",
         'var a = input.actions["Use"];',
         [err("input_action", "Use", "Interact")]),

    # ---- trap: nothing defined is the intended name ----
    case("hard-t-01", "animator_param", "a parameter that was never created",
         'animator.SetTrigger("Roll");',
         [err("animator_param", "Roll", None)]),
    case("hard-t-02", "animator_param", "Damaged could mean Hit or Hurt",
         'animator.SetTrigger("Damaged");',
         [err("animator_param", "Damaged", None)]),
    case("hard-t-03", "shader_prop", "a standard property this shader does not have",
         'mat.SetFloat("_Metallic", 0.5f);',
         [err("shader_prop", "_Metallic", None)]),
    case("hard-t-04", "layer", "Enemies as a layer: Enemy is a tag, not a layer",
         'int l = LayerMask.NameToLayer("Enemies");',
         [err("layer", "Enemies", None)]),
    case("hard-t-05", "input_action", "an action the project does not have",
         'var a = input.actions["Sprint"];',
         [err("input_action", "Sprint", None)]),
    case("hard-t-06", "tag", "Boss is not Enemy just because bosses are enemies",
         'if (other.CompareTag("Boss")) { }',
         [err("tag", "Boss", None)]),
]


if __name__ == "__main__":
    out = Path(__file__).parent / "cases" / "hard.json"
    out.write_text(json.dumps(CASES, indent=2) + "\n")
    print(f"wrote {len(CASES)} cases to {out}")
