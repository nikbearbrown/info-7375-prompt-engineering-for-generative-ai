# Report supported claims, withheld results, and diffs from committed memory versions.

import json
import re
from pathlib import Path

from ..loop.trace import Trace
from .claims import board_records
from .memory import Store


# Diff uses listed keys from two actual snapshots, including when one board failed.
def diff(store: Store, before: int, after: int, boards: list, known: bool) -> dict:
    if not known:
        return {"pre_seen_version": before, "post_seen_version": None, "status": "unknown", "boards": {}}
    old = store.read("seen", before)["records"]
    new = store.read("seen", after)["records"]
    changes = {}
    for board in boards:
        previously = board_records(old, board.ats, board.name, listed=True).keys()
        currently = board_records(new, board.ats, board.name, listed=True).keys()
        changes[board.name] = {"added": sorted(currently - previously), "missing": sorted(previously - currently)}
    return {"pre_seen_version": before, "post_seen_version": after, "boards": changes}


# A fence longer than every backtick run keeps a posting inside the code block.
def fence(text: str) -> str:
    longest = max((len(match.group()) for match in re.finditer(r"`+", text)), default=0)
    marker = "`" * max(3, longest + 1)
    return f"{marker}\n{text}\n{marker}"


# Encode source-provided fields inline so they cannot introduce Markdown blocks.
def line_value(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("`", "\\u0060")


# The verdict report cannot reuse a claim value that failed its evidence check.
def save_report(folder: Path, mode: str, exit_: str, reason: str, trace: Trace,
                claims: list[dict], checks: list[dict], changes: dict, writes: dict,
                outcomes: dict, posting_text: dict[str, str]) -> None:
    for name, payload in (("claims", {"mode": mode, "claims": claims}),
                          ("checks", {"mode": mode, "checks": checks}),
                          ("diff", changes)):
        (folder / f"{name}.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    (folder / "trace.jsonl").write_text(trace.jsonl())
    lines = [f"# JS4 {mode}", "", f"Run exit `{exit_}`", "", line_value(reason), "", "## Supported", ""]
    for check in checks:
        if check["status"] == "supported":
            value = check["value"]
            shown = value if value == "n/a (baseline)" else line_value(value)
            if check["kind"] == "still_live":
                shown = f"listed at {line_value(check['evidence']['fetched_at'])}"
            lines.append(f"- {line_value(check['key'] or check['board'])} {check['kind']}: {shown}")
    lines.extend(["", "## Withheld", ""])
    for check in checks:
        if check["status"] != "supported":
            observed = check["evidence"].get("observed")
            detail = f"; evidence shows {line_value(observed)}" if observed is not None else ""
            lines.append(f"- {line_value(check['claim_id'])}: withheld {line_value(check['value'])} "
                         f"({check['status']}, {line_value(check['reason'])}{detail})")
    lines.extend(["", "## Memory writes", "", fence(json.dumps(outcomes, indent=2)),
                  "", "See `trace.jsonl` for write attempts and unconfirmed snapshots."])
    for row in writes.get("unconfirmed_snapshots", []):
        lines.append(f"- {line_value(row)}")
    if posting_text:
        lines.extend(["", "## Posting text", ""])
        for key, text in posting_text.items():
            lines.extend([line_value(key), "", fence(text), ""])
    (folder / "summary.md").write_text("\n".join(lines) + "\n")
