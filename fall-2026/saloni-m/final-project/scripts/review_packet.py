"""The audit reviewer: one read-only Claude critique of the packet (packet/audit-note.md §2).

    python3 scripts/review_packet.py

Adapted from my JS5 scripts/review_packet.py. Refuses to run until packet/audit-note.md has my
predictions (between the PREDICTIONS markers) committed as they are now. One `claude -p` call: no
tools, no MCP, empty temp dir, packet text pasted in as data. The reply is saved unedited in
review/ with the date and the model label the CLI reported.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from optc import claude  # noqa: E402
from optc.common import stamp  # noqa: E402

DOC = HERE / "packet" / "audit-note.md"
MARK = re.compile(r"<!-- PREDICTIONS START -->(.*?)<!-- PREDICTIONS END -->", re.S)
FILES = ["packet/" + n + ".md" for n in ("brief", "data-boundary", "action-surface-map", "plan", "gates", "premortem",
                                         "evidence", "artifact")] + ["CONTRACT.md", "CONTROLLED-FAILURE.md", "README.md"]


def predictions(src):
    m = MARK.search(src or "")
    body = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip() if m else ""
    return body if len(body) >= 120 and "SALONI-WRITES" not in body else None


def main():
    root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=HERE, text=True).strip()
    rel = str(DOC.relative_to(root))
    now = predictions(DOC.read_text(encoding="utf-8"))
    try:
        head = predictions(subprocess.check_output(["git", "show", f"HEAD:{rel}"], cwd=HERE, text=True))
    except subprocess.CalledProcessError:
        head = None
    if not now or head != now:
        sys.exit("refused: write your predictions in packet/audit-note.md §1 and commit them first")
    packet = [f'<file path="{f}">\n{(HERE / f).read_text(encoding="utf-8")}\n</file>' for f in FILES]
    prompt = claude.fill("prompts/review_packet_v1.md", PACKET="\n\n".join(packet))
    rec = claude.call(prompt, timeout=900)
    rec.update(prompt_file="prompts/review_packet_v1.md", files_given=FILES,
               predictions_commit=subprocess.check_output(["git", "log", "-1", "--format=%H %cI", "--", rel],
                                                          cwd=root, text=True).strip())
    dest = HERE / "review" / f"claude-review-{stamp()}.json"
    dest.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    print(rec.get("raw") or rec)
    print("\nsaved", dest.relative_to(HERE), "| model:", rec.get("models_used") or rec.get("model"))


if __name__ == "__main__":
    main()
