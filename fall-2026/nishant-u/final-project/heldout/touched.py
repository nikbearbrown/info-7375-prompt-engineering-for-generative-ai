"""Which saved postings were ever audited, labeled, reviewed or used (the rule behind group C's pool).

A posting key counts as touched if its job id appears in:
  - JS1 labels and the sealed split: experiment/labeling/, dev_ids.json, heldout_ids.json, experiment/sampling/,
    experiment/runs/;
  - the JS3 audit: audit/audit.csv, audit/AUDIT-REPORT.md, the file names in audit/postings/;
  - E1-E12: the E-rows of EVALUATION.md and runs/2026-12-12-eval/;
  - reviews: approved/, SHORTLIST.md, review/, packet/review/;
  - or any other file of this folder (documents, code, tests, prompts, notes, shortlists), EXCEPT raw bodies,
    memory/, state/, seeded/, this heldout/ folder, the final held-out tests, and the automated per-run machine
    records under runs/, out/ and out3/ (reports, traces, snapshots, claims, diffs, worker proposals, ...),
    which list every posting a run saw.
Greenhouse ids match as whole numbers; Ashby ids match in full or by their 8-character prefix.
This is the rule used for the 2026-12-17 count (223 untouched of 299). Read-only.

    python -m heldout.touched            # prints counts only, never titles
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MACHINE = re.compile(
    r"(report\.json|report\.md|trace\.jsonl|snapshot\.json|claims.*\.json|diff\.json|commit\.json|verify\.json|"
    r"checks\.json|numbers\.json|new-recount.*\.json|p10\.json|manifest\.json|meta\.json|seen_ids\.json|"
    r"results\.json|check-.*\.json|memory\.json|stale-write.*\.json|lost-update\.json|proposal\.json|"
    r"report\.PLANTED\.json)$")
SKIP_PREFIXES = ("memory/", "state/", "seeded/", "heldout/", "tests/test_final_heldout")


def saved_postings(root=ROOT):
    """{key: title} from memory/memory.json and every saved real raw body (seeded copies excluded)."""
    out = {}
    mem = json.loads((root / "memory" / "memory.json").read_text(encoding="utf-8"))["postings"]
    for key, rec in mem.items():
        out[key] = rec.get("title")
    for p in sorted(root.rglob("*")):
        if not p.is_file() or not (p.suffix == ".body" or p.name == "raw.json"):
            continue
        rel = p.relative_to(root).as_posix()
        if "SEEDED" in p.name or rel.startswith(SKIP_PREFIXES):
            continue
        if p.name == "raw.json":
            source = json.loads((p.parent / "meta.json").read_text(encoding="utf-8"))["source"]
            system, company = "greenhouse", re.search(r"boards/([^/]+)/jobs", source).group(1)
        else:
            system, company = re.match(r"\d+-(greenhouse|ashby)-(.+?)\.body$", p.name).groups()
        if "no-such-board" in company:
            continue
        try:
            jobs = json.loads(p.read_bytes()).get("jobs", [])
        except ValueError:
            continue
        for job in jobs:
            out.setdefault(f"{system}:{company}:{job['id']}", job.get("title"))
    return out


def mentioned(text, key):
    jid = key.rsplit(":", 1)[1]
    if key.startswith("greenhouse"):
        return re.search(rf"(?<!\d){re.escape(jid)}(?!\d)", text) is not None
    prefix = re.escape(jid[:8])
    return jid in text or re.search(rf"(?<![0-9a-f]){prefix}(?![0-9a-f-]{{2}})", text) is not None


def _read(paths, root):
    out = {}
    for p in paths:
        if p.is_file() and "__pycache__" not in p.parts:
            out[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8", errors="replace")
    return out


def sources(root=ROOT):
    """{source name: {file: text}}: the four named sources, then "other"."""
    g = lambda pattern: sorted(root.glob(pattern))
    ev = (root / "EVALUATION.md").read_text(encoding="utf-8")
    named = {
        "js1_labels": _read(g("experiment/labeling/*") + g("experiment/dev_ids.json") + g("experiment/heldout_ids.json")
                            + g("experiment/sampling/**/*") + g("experiment/runs/**/*"), root),
        "js3_audit": _read(g("audit/audit.csv") + g("audit/AUDIT-REPORT.md"), root)
                     | {"audit/postings (names)": "\n".join(p.name for p in g("audit/postings/*"))},
        "e1_e12": {"EVALUATION.md E-rows": "\n".join(l for l in ev.splitlines() if re.match(r"\|\s*E\d+\s*\|", l))}
                  | _read(g("runs/2026-12-12-eval/*"), root),
        "reviewed": _read(g("approved/**/*") + g("SHORTLIST.md") + g("review/*") + g("packet/review/**/*"), root),
    }
    taken = {f for files in named.values() for f in files}
    other = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix in (".body", ".pyc"):
            continue
        rel = p.relative_to(root).as_posix()
        if rel in taken or p.name == "raw.json" or "/raw/" in rel or rel.startswith(SKIP_PREFIXES):
            continue
        if rel.startswith(("runs/", "out/", "out3/")) and MACHINE.search(p.name) and not rel.startswith("runs/2026-12-12-eval"):
            continue
        other.update(_read([p], root))
    return named | {"other": other}


def touched_keys(root=ROOT):
    """{key: [source names]} for every saved posting mentioned by at least one source."""
    src = sources(root)
    out = {}
    for key in saved_postings(root):
        hits = [name for name, files in src.items() if any(mentioned(t, key) for t in files.values())]
        if hits:
            out[key] = hits
    return out


def main():
    postings = saved_postings()
    touched = touched_keys()
    by_board = Counter(k.rsplit(":", 1)[0] for k in postings)
    untouched = Counter(k.rsplit(":", 1)[0] for k in postings if k not in touched)
    for board in sorted(by_board):
        print(f"{board}: {by_board[board]} saved, {untouched[board]} untouched")
    print(f"total: {len(postings)} saved, {len(postings) - len(touched)} untouched")


if __name__ == "__main__":
    sys.exit(main())
