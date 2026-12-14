"""Two-day diff of the seen state (PLAN.md v2.1 §0 Run 2; CONTRACT.md v0.13 item 4). Writes no files.

Given two state versions, prints per board what changed between them: new ids (in the later
version only), ids gone (their flag became gone), and every other flag change, each with the
source and observation time the later version records. It prints board keys, ids, flags,
labels, file names, hashes and times, and never posting text (the state holds none).

Usage:
    python3.13 tools/state_diff.py <old> <new> [--state-dir state]

<old> and <new> are version numbers (2 means state/state_v2.json) or paths to state files.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def resolve(arg, state_dir):
    if arg.isdigit():
        return state_dir / f"state_v{int(arg)}.json"
    return Path(arg)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("boards"), dict) or "version" not in data:
        raise ValueError(f"{path} is not a v0.13 state file")
    return data


def source_text(entry):
    source = entry.get("source") or {}
    where = source.get("file") or source.get("lookup") or "?"
    digest = f" sha256 {source['sha256'][:12]}" if source.get("sha256") else ""
    return f"{where}{digest} at {entry.get('observed_at', '?')} [{entry.get('label', '?')}]"


def diff(old, new):
    """{board: {"new": [...], "gone": [...], "changed": [...]}} for every board with a change."""
    changes = {}
    for board in sorted(set(old["boards"]) | set(new["boards"])):
        before, after = old["boards"].get(board, {}), new["boards"].get(board, {})
        removed = sorted(set(before) - set(after))
        if removed:  # the state never removes an id; say so loudly if one did
            raise ValueError(f"{board}: ids removed between versions: {', '.join(removed)}")
        found = {"new": [], "gone": [], "changed": []}
        for posting_id in sorted(after):
            entry = after[posting_id]
            if posting_id not in before:
                found["new"].append((posting_id, entry))
            elif entry["flag"] != before[posting_id]["flag"]:
                kind = "gone" if entry["flag"] == "gone" else "changed"
                found[kind].append((posting_id, before[posting_id]["flag"], entry))
        if any(found.values()):
            changes[board] = found
    return changes


def render(old, new, changes):
    lines = [f"state v{old['version']} -> v{new['version']} (run: {new.get('run', '?')})"]
    if not changes:
        lines.append("no changes")
    for board, found in changes.items():
        lines.append(f"{board}: {len(found['new'])} new, {len(found['gone'])} gone, {len(found['changed'])} other flag changes")
        for posting_id, entry in found["new"]:
            lines.append(f"  new      {posting_id}  {entry['flag']}  from {source_text(entry)}")
        for posting_id, was, entry in found["gone"]:
            lines.append(f"  gone     {posting_id}  {was} -> gone  from {source_text(entry)}")
        for posting_id, was, entry in found["changed"]:
            lines.append(f"  changed  {posting_id}  {was} -> {entry['flag']}  from {source_text(entry)}")
    return "\n".join(lines)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="python3.13 tools/state_diff.py", description=__doc__.splitlines()[0])
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--state-dir", default=str(ROOT / "state"))
    args = parser.parse_args(argv)
    state_dir = Path(args.state_dir)
    try:
        old, new = load(resolve(args.old, state_dir)), load(resolve(args.new, state_dir))
        print(render(old, new, diff(old, new)), file=out)
    except (OSError, ValueError) as exc:
        print(f"state_diff: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
