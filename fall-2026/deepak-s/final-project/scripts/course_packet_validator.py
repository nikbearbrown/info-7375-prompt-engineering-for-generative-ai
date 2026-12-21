# Copied unchanged from the INFO 7375 course repository on Dec 17, 2026, for make final-verify.
# Source: https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/fa20c7084368105133747b5e04375b6d5ac1ee7b/lessons/15-supervised-capstone/code/main.py
# Course repo commit: fa20c7084368105133747b5e04375b6d5ac1ee7b (origin/main on Dec 17, 2026).
# Upstream git blob of the file: 7a1759e571b9e5baaeba7ab7b800fa3fc14df845.
# Everything after the marker line below is that file, byte for byte; scripts/test_final_verify.py
# checks its blob id. scripts/final_verify.py calls validate_packet on packet/.
# --- upstream main.py, unchanged ---
# INFO 7375: Supervised agentic capstone
# Companion: lessons/15-supervised-capstone/docs/en.md
# Python standard library; offline reference implementation.
# Read the lesson limitations before reusing this teaching example.
from pathlib import Path

ARTIFACTS = ("brief","data-boundary","action-surface-map","plan","gates",
             "pre-mortem","evidence","artifact","audit-note","transfer-reflection")

def validate_packet(folder):
    root = Path(folder).resolve()
    issues = []
    for name in ARTIFACTS:
        path = root / (name + ".md")
        if not path.resolve().is_relative_to(root):
            issues.append(name + ": outside packet")
        elif not path.is_file():
            issues.append(name + ": missing")
        elif len(path.read_text(encoding="utf-8").strip()) < 40:
            issues.append(name + ": insufficient content")
    return {"structurally_complete":not issues,"issues":issues,
            "human_review":"Evidence, authority, and understanding must still be assessed"}

def demo():
    return {"required_artifacts":list(ARTIFACTS),"note":"Use validate_packet on your own submission"}

if __name__ == "__main__":
    import json
    print(json.dumps(demo(), indent=2))
