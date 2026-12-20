"""Writes eval/cases/audit.json: one case for each scanner fix made after the audit.

Added 2026-12-20. The reviewer (packet/09-audit-note.md) found these patterns and asked
that each fix come with a case that shows it works. They are regression cases, written
after the findings, so they are reported apart from dev and held-out.

    python3 eval/build_audit_cases.py
    python3 eval/run_eval.py audit
"""
import json
from pathlib import Path

from build_cases import case, err

CASES = [
    # finding 4: a hash call inside a call is checked once, with no false "unverifiable"
    case("audit-04a", "animator_param", "StringToHash inside SetBool, correct name",
         'animator.SetBool(Animator.StringToHash("IsGrounded"), true);', []),
    case("audit-04b", "shader_prop", "PropertyToID inside SetFloat, typo",
         'mat.SetFloat(Shader.PropertyToID("_RimPowr"), 2f);',
         [err("shader_prop", "_RimPowr", "_RimPower")]),
    # finding 5: a string constant in the same file is read
    case("audit-05a", "animator_param", "a const string with a typo",
         'const string P = "Jmup"; animator.SetTrigger(P);',
         [err("animator_param", "Jmup", "Jump")]),
    case("audit-05b", "tag", "a constant from another class: listed, not a finding",
         'if (other.CompareTag(Tags.Player)) { }', []),
    # finding 12: the Input System ignores case
    case("audit-12", "input_action", "different case in FindAction",
         'var a = input.actions.FindAction("fire");', []),
    # finding 15: calls that were not read
    case("audit-15a", "tag", "FindGameObjectWithTag (singular) with a typo",
         'var g = GameObject.FindGameObjectWithTag("Plyer");',
         [err("tag", "Plyer", "Player")]),
    case("audit-15b", "shader_prop", "Material.SetInteger with a typo",
         'mat.SetInteger("_RimPowr", 1);',
         [err("shader_prop", "_RimPowr", "_RimPower")]),
]


if __name__ == "__main__":
    out = Path(__file__).parent / "cases" / "audit.json"
    out.write_text(json.dumps(CASES, indent=2) + "\n")
    print(f"wrote {len(CASES)} cases to {out}")
