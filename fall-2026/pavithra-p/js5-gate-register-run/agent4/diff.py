"""The diff between two memory versions (PLAN.md section 7): what one day changed in memory.

Read only: it compares two saved state.v<n>.json files and writes a Markdown report under runs/diffs/.
"Fresh is not true" rows are postings that version a held as listed and version b holds as gone: memory keeps both
facts, each with its own time and source.
"""
from collections import Counter

from . import common, memory


def compare(a_state, b_state):
    a_p, b_p = a_state["postings"], b_state["postings"]
    added = sorted(set(b_p) - set(a_p))
    removed = sorted(set(a_p) - set(b_p))  # should stay empty: memory never drops a posting
    changed = []
    for key in sorted(set(a_p) & set(b_p)):
        sa, sb = a_p[key]["facts"]["status"], b_p[key]["facts"]["status"]
        if sa["value"] != sb["value"]:
            changed.append((key, sa, sb))
    claims_added = sorted(k for k in b_p if (b_p[k].get("claims") or {}).get("prompt_sha256")
                          and (a_p.get(k, {}).get("claims") or {}).get("prompt_sha256") != b_p[k]["claims"]["prompt_sha256"])
    boards = {}
    for bk in sorted(set(a_state["boards"]) | set(b_state["boards"])):
        ba, bb = a_state["boards"].get(bk, {}), b_state["boards"].get(bk, {})
        boards[bk] = {"a": (ba.get("last_result"), ba.get("jobs"), ba.get("last_checked_at")),
                      "b": (bb.get("last_result"), bb.get("jobs"), bb.get("last_checked_at"))}
    notes_added = b_state["notes"][len(a_state["notes"]):]
    return {"added": added, "removed": removed, "changed": changed, "claims_added": claims_added,
            "boards": boards, "notes_added": notes_added}


def render(a, b, a_state, b_state, d):
    b_p = b_state["postings"]
    L = [f"# Memory diff: version {a} to version {b}", "",
         f"Version {a}: written {a_state['written_at']} by {a_state.get('written_by')} (run {a_state.get('run')}).",
         f"Version {b}: written {b_state['written_at']} by {b_state.get('written_by')} (run {b_state.get('run')}).",
         f"Made by `python3 -m agent4 diff {a} {b}` on {common.now_iso()}; it reads the two saved files only.", "",
         "## Boards", "", f"| Board | v{a}: result, jobs, checked at | v{b}: result, jobs, checked at |", "|---|---|---|"]
    for bk, x in d["boards"].items():
        L.append(f"| {bk} | {', '.join(str(v) for v in x['a'])} | {', '.join(str(v) for v in x['b'])} |")
    by_board = Counter(b_p[k]["board"] for k in d["added"])
    labels = Counter((b_p[k].get("new_check") or {}).get("label", "?") for k in d["added"])
    L += ["", f"## New to memory: {len(d['added'])}", ""]
    L += [f"- {bk}: {n}" for bk, n in sorted(by_board.items())]
    L += ["", "Second label (C2, from the source's own date):"] + [f"- {lab}: {n}" for lab, n in sorted(labels.items())]
    moves = Counter(f"{sa['value']} -> {sb['value']}" for _, sa, sb in d["changed"])
    L += ["", f"## Status changed: {len(d['changed'])}", ""] + [f"- {m}: {n}" for m, n in sorted(moves.items())]
    gone = [(k, sa, sb) for k, sa, sb in d["changed"] if sa["value"] == "listed" and sb["value"] == "gone"]
    L += ["", f"## Fresh is not true: {len(gone)} postings memory held as listed are gone", "",
          "| Posting | Title | Listed (as of, source) | Gone (as of, source) |", "|---|---|---|---|"]
    for k, sa, sb in gone:
        L.append(f"| {k} | {b_p[k]['facts']['title']['value']} | {sa['fetched_at']}, {sa['method']} | {sb['fetched_at']}, {sb['method']} |")
    other = [(k, sa, sb) for k, sa, sb in d["changed"] if not (sa["value"] == "listed" and sb["value"] == "gone")]
    if other:
        L += ["", "## Other status changes", "", "| Posting | From | To | Why |", "|---|---|---|---|"]
        L += [f"| {k} | {sa['value']} | {sb['value']} | {sb['method']} |" for k, sa, sb in other]
    L += ["", f"## Postings dropped from memory: {len(d['removed'])} (memory never drops a posting; this should be 0)",
          "", f"## Claims added or re-asked: {len(d['claims_added'])}", ""]
    for k in d["claims_added"]:
        f = (b_p[k].get("claims") or {}).get("fields", {})
        L.append(f"- {k}: " + ", ".join(f"{n} {v['result']}" for n, v in f.items()) if f else f"- {k}: no claims ({b_p[k]['claims'].get('result')})")
    L += ["", f"## Notes added: {len(d['notes_added'])}", ""]
    for n in d["notes_added"]:
        L.append(f"- {n.get('by')} ({n.get('kind')}): {n.get('text', '')[:160]!r}" + (f" flags: {n['flags']}" if n.get("flags") else ""))
    return "\n".join(L) + "\n"


def run(a, b, memory_dir=common.MEMORY, pol=None, out=None):
    pol = pol or common.policy()
    a_state, b_state = memory.read(memory_dir, a), memory.read(memory_dir, b)
    d = compare(a_state, b_state)
    text = render(a, b, a_state, b_state, d)
    out = out or common.RUNS / "diffs" / f"diff-v{a}-v{b}.md"
    pol.write_text(out, text)
    return out, d
