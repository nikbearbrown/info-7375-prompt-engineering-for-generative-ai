"""Writes the evaluation cases to eval/cases/all_cases.json.

Each case is one C# file that gets dropped into a copy of
fixtures/base_project at Assets/Scripts/CaseUnderTest.cs.

expected: the findings a correct checker should report for that file.
  kind:    animator_param | shader_prop | tag | layer | input_action
  name:    the string literal as written in the C# file
  verdict: "error"         -> the name is not defined anywhere in the project
           "unverifiable"  -> the name is built at runtime, cannot be checked statically
  fix:     the defined name it should be (null if there is no single right answer)

An empty expected list means the file is clean: any finding is a false positive.

failure_case: true marks the deliberate failure cases, written to break a
naive checker on purpose.
"""
import json
from pathlib import Path


def wrap(body: str) -> str:
    return (
        "using UnityEngine;\n"
        "using UnityEngine.InputSystem;\n\n"
        "public class CaseUnderTest : MonoBehaviour\n{\n"
        "    Animator animator; Material mat; PlayerInput input;\n"
        "    void Run(Collider other)\n    {\n"
        f"        {body}\n"
        "    }\n}\n"
    )


def case(cid, category, description, body, expected, failure_case=False):
    return {
        "id": cid,
        "category": category,
        "description": description,
        "csharp": wrap(body),
        "expected": expected,
        "failure_case": failure_case,
    }


def err(kind, name, fix):
    return {"kind": kind, "name": name, "verdict": "error", "fix": fix}


CASES = [
    # ---- Animator parameters ----
    case("anim-01", "animator_param", "transposed letters", 'animator.SetTrigger("Jmup");',
         [err("animator_param", "Jmup", "Jump")]),
    case("anim-02", "animator_param", "wrong case", 'animator.SetFloat("speed", 1f);',
         [err("animator_param", "speed", "Speed")]),
    case("anim-03", "animator_param", "missing letter", 'animator.SetBool("IsGrouned", true);',
         [err("animator_param", "IsGrouned", "IsGrounded")]),
    case("anim-04", "animator_param", "correct name, clean", 'animator.SetTrigger("Attack");', []),
    case("anim-05", "animator_param", "typo inside StringToHash",
         'int h = Animator.StringToHash("Atack"); animator.SetTrigger(h);',
         [err("animator_param", "Atack", "Attack")]),
    case("anim-06", "animator_param", "extra word", 'animator.SetInteger("AttackIndexes", 2);',
         [err("animator_param", "AttackIndexes", "AttackIndex")]),
    case("anim-07", "animator_param", "GetBool with a correct name, clean",
         'bool g = animator.GetBool("IsGrounded");', []),
    case("anim-08", "animator_param", "parameter that was never created, no close match",
         'animator.SetTrigger("Dance");',
         [err("animator_param", "Dance", None)]),

    # ---- Shader properties ----
    case("shader-01", "shader_prop", "missing underscore", 'mat.SetColor("BaseColor", Color.red);',
         [err("shader_prop", "BaseColor", "_BaseColor")]),
    case("shader-02", "shader_prop", "wrong case", 'mat.SetFloat("_rimPower", 2f);',
         [err("shader_prop", "_rimPower", "_RimPower")]),
    case("shader-03", "shader_prop", "correct, clean", 'mat.SetTexture("_MainTex", null);', []),
    case("shader-04", "shader_prop", "typo in PropertyToID",
         'int id = Shader.PropertyToID("_OutlineWidht"); mat.SetFloat(id, 0.01f);',
         [err("shader_prop", "_OutlineWidht", "_OutlineWidth")]),
    case("shader-05", "shader_prop", "URP name from a different shader, no close match",
         'mat.SetFloat("_Smoothness", 0.5f);',
         [err("shader_prop", "_Smoothness", None)]),
    case("shader-06", "shader_prop", "correct PropertyToID, clean",
         'int id = Shader.PropertyToID("_BaseColor");', []),

    # ---- Tags ----
    case("tag-01", "tag", "typo", 'if (other.CompareTag("Enemey")) { }',
         [err("tag", "Enemey", "Enemy")]),
    case("tag-02", "tag", "plural", 'if (other.CompareTag("Pickups")) { }',
         [err("tag", "Pickups", "Pickup")]),
    case("tag-03", "tag", "correct custom tag, clean", 'if (other.CompareTag("Checkpoint")) { }', []),
    case("tag-04", "tag", "gameObject.tag comparison with typo", 'if (other.gameObject.tag == "Checkpiont") { }',
         [err("tag", "Checkpiont", "Checkpoint")]),
    case("tag-05", "tag", "FindWithTag with wrong case", 'var e = GameObject.FindWithTag("enemy");',
         [err("tag", "enemy", "Enemy")]),

    # ---- Layers ----
    case("layer-01", "layer", "typo in NameToLayer", 'int l = LayerMask.NameToLayer("Gorund");',
         [err("layer", "Gorund", "Ground")]),
    case("layer-02", "layer", "correct, clean", 'int l = LayerMask.NameToLayer("Water");', []),
    case("layer-03", "layer", "one bad name inside GetMask",
         'int m = LayerMask.GetMask("Ground", "Watr");',
         [err("layer", "Watr", "Water")]),
    case("layer-04", "layer", "layer that does not exist, no close match",
         'int l = LayerMask.NameToLayer("Projectiles");',
         [err("layer", "Projectiles", None)]),

    # ---- Input actions ----
    # Corrected after the audit: the Input System compares action names without case
    # (InputActionAsset docs), so "jump" finds "Jump" and is not an error.
    case("input-01", "input_action", "different case, which the Input System accepts",
         'var a = input.actions["jump"];', []),
    case("input-02", "input_action", "typo", 'var a = input.actions["Interract"];',
         [err("input_action", "Interract", "Interact")]),
    case("input-03", "input_action", "correct, clean", 'var a = input.actions["Fire"];', []),
    case("input-04", "input_action", "FindAction with a renamed action",
         'var a = input.actions.FindAction("Shoot");',
         [err("input_action", "Shoot", None)]),

    # ---- Mixed ----
    case("mixed-01", "mixed", "two errors of different kinds in one file",
         'animator.SetTrigger("Jupm"); mat.SetColor("_BaseColour", Color.white);',
         [err("animator_param", "Jupm", "Jump"), err("shader_prop", "_BaseColour", "_BaseColor")]),
    case("mixed-02", "mixed", "all correct, clean",
         'animator.SetFloat("Speed", 0f); mat.SetFloat("_RimPower", 1f); if (other.CompareTag("Enemy")) { }', []),

    # ---- Deliberate failure cases: built to break a naive checker ----
    case("fail-01", "failure", "Unity built-in tag 'Player' is valid but not listed in TagManager",
         'if (other.CompareTag("Player")) { }', [], failure_case=True),
    case("fail-02", "failure", "name built at runtime cannot be checked statically",
         'int n = 2; animator.SetTrigger("Attack" + n);',
         [{"kind": "animator_param", "name": '"Attack" + n', "verdict": "unverifiable", "fix": None}],
         failure_case=True),
    case("fail-03", "failure", "typo inside a comment is not a reference",
         '// animator.SetTrigger("Jmup"); old code\n        animator.SetTrigger("Jump");', [],
         failure_case=True),
    case("fail-04", "failure", "a Debug.Log string that looks like a tag is not a reference",
         'Debug.Log("Enemey spotted");', [], failure_case=True),
    case("fail-05", "failure", "'Jump' is an input action AND an animator parameter; used as animator param, clean",
         'animator.SetTrigger("Jump"); var a = input.actions["Jump"];', [], failure_case=True),
    case("fail-06", "failure", "ambiguous typo, one edit from both 'Hit' and 'Hurt', no single right fix",
         'animator.SetTrigger("Hut");',
         [err("animator_param", "Hut", None)], failure_case=True),
    case("fail-07", "failure", "layer name with a space ('Ignore Raycast') is valid",
         'int l = LayerMask.NameToLayer("Ignore Raycast");', [], failure_case=True),
    case("fail-08", "failure", "a name that is defined only in another kind (tag used as layer)",
         'int l = LayerMask.NameToLayer("Enemy");',
         [err("layer", "Enemy", None)], failure_case=True),
]


if __name__ == "__main__":
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    out = Path(__file__).parent / "cases" / "all_cases.json"
    out.write_text(json.dumps(CASES, indent=2) + "\n")
    print(f"wrote {len(CASES)} cases ({sum(c['failure_case'] for c in CASES)} failure cases) to {out}")
