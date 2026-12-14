"""Chapter 15's validate_packet, written from the chapter's description of its three conditions.

python3 tools/validate_packet.py packet

For each of the ten names it checks, in order: the path stays inside the packet folder (containment),
it is a file (presence), and its stripped text has at least forty characters. Nothing more: it cannot
judge relevance, truth, authorship, evidence or quality, and its last line says so. Written by Claude
Code on 2026-12-13 from the chapter's text (the course's reference code was not copied)."""
import json
import pathlib
import sys

ARTIFACTS = ("brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem", "evidence", "artifact",
             "audit-note", "transfer-reflection")


def validate_packet(folder):
    root = pathlib.Path(folder).resolve()
    issues = []
    for name in ARTIFACTS:
        path = (root / f"{name}.md").resolve()
        if root not in path.parents:
            issues.append(f"{name}: outside packet")
        elif not path.is_file():
            issues.append(f"{name}: missing")
        elif len(path.read_text(encoding="utf-8").strip()) < 40:
            issues.append(f"{name}: insufficient content")
    return {"structurally_complete": not issues, "issues": issues,
            "human_review": "Evidence, authority, and understanding must still be assessed"}


if __name__ == "__main__":
    result = validate_packet(sys.argv[1] if len(sys.argv) > 1 else "packet")
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["structurally_complete"] else 1)
