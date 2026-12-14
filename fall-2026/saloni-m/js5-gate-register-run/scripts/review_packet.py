"""Ask Claude for a read-only critique of the packet (packet/audit-note.md, section 2).

    python3 scripts/review_packet.py

Refuses to run until packet/audit-note.md has Saloni's three predictions (between the PREDICTIONS
markers) committed as they are now. One `claude -p` call: no tools, no MCP, empty temp dir, the
packet text pasted into the prompt as data. The reply is saved unedited in review/ with the date and
the model label the CLI reported. Claude cannot edit anything: it has no tool that writes.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5 import claude  # noqa: E402
from js5.common import stamp  # noqa: E402

DOC = os.path.join(HERE, "packet", "audit-note.md")
MARK = re.compile(r"<!-- PREDICTIONS START -->(.*?)<!-- PREDICTIONS END -->", re.S)
FILES = ["packet/" + n + ".md" for n in ("brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem",
                                         "evidence", "artifact")] + ["APPROVAL.md", "REGISTER.md", "CONTROLLED-FAILURE.md", "CLAIMS.md"]


def predictions(src):
    m = MARK.search(src)
    body = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip() if m else ""
    return body if len(body) >= 120 and "SALONI-WRITES" not in body else None


def main():
    root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=HERE, text=True).strip()
    with open(DOC, encoding="utf-8") as f:
        now = predictions(f.read())
    try:
        head = predictions(subprocess.check_output(["git", "show", f"HEAD:{os.path.relpath(DOC, root)}"], cwd=HERE, text=True))
    except subprocess.CalledProcessError:
        head = None
    if not now or head != now:
        sys.exit("refused: write your three predictions in packet/audit-note.md and commit them first")
    packet = []
    for rel in FILES:
        with open(os.path.join(HERE, rel), encoding="utf-8") as f:
            packet.append(f'<file path="{rel}">\n{f.read()}\n</file>')
    prompt = claude.fill("prompts/review_packet_v1.md", PACKET="\n\n".join(packet))
    rec = claude.call(prompt, timeout=600)
    rec.update(prompt_file="prompts/review_packet_v1.md", files_given=FILES,
               predictions_commit=subprocess.check_output(["git", "log", "-1", "--format=%H %cI", "--", ":(top)" + os.path.relpath(DOC, root)],
                                                          cwd=HERE, text=True).strip())
    dest = os.path.join(HERE, "review", f"claude-review-{stamp()}.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
    print(rec.get("raw") or rec)
    print("\nsaved", os.path.relpath(dest, HERE), "| model:", rec.get("models_used") or rec.get("model"))


if __name__ == "__main__":
    main()
