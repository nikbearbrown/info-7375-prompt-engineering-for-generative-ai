"""Turns eval/my_heldout.txt (one case per line) into eval/cases/heldout_mine.json.

Line format:   C# code  |  expected
  expected is one of:
    ok                          the code is correct, nothing should be reported
    kind name -> Fix            name is wrong, should be Fix
    kind name -> ?              name is wrong, no single right fix
    kind name -> unverifiable   name is built at runtime
  several findings on one line are separated by  ;;
  kind is one of: anim, shader, tag, layer, input
Lines starting with # are comments. A short note after ## at the end is kept as the description.
Example:
  animator.SetTrigger("Jmup"); | anim Jmup -> Jump   ## transposed letters
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_cases import case  # noqa: E402

KINDS = {"anim": "animator_param", "shader": "shader_prop", "tag": "tag",
         "layer": "layer", "input": "input_action"}


def parse_expected(text):
    text = text.strip()
    if text.lower() == "ok":
        return []
    findings = []
    for part in text.split(";;"):
        left, right = part.split("->")
        kind, name = left.strip().split(None, 1)
        right = right.strip()
        finding = {"kind": KINDS[kind], "name": name.strip(), "verdict": "error", "fix": right}
        if right == "?":
            finding["fix"] = None
        elif right == "unverifiable":
            finding["verdict"], finding["fix"] = "unverifiable", None
        findings.append(finding)
    return findings


here = Path(__file__).parent
cases = []
for lineno, line in enumerate((here / "my_heldout.txt").read_text().splitlines(), 1):
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    line, _, note = line.partition("##")
    try:
        code, expected = line.rsplit("|", 1)
        findings = parse_expected(expected)
    except (ValueError, KeyError) as exc:
        sys.exit(f"line {lineno} could not be read ({exc}): {line}")
    kinds = {f["kind"] for f in findings}
    category = kinds.pop() if len(kinds) == 1 else ("mixed" if kinds else "clean")
    cases.append(case(f"mine-{len(cases) + 1:02d}", category, note.strip() or "(no note)",
                      code.strip(), findings))

out = here / "cases" / "heldout_mine.json"
out.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + "\n")
print(f"wrote {len(cases)} cases to {out}")
for c in cases:
    print(f"  {c['id']}: {len(c['expected'])} expected finding(s)  {c['description']}")
