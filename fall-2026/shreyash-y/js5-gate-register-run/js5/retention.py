"""Retention as a lifecycle (REGISTER.md; Shreyash's E1). Claude Code's design.

  raw postings and run outputs   30 days  runs/<dated folder>/...: deleted by `cleanup --apply`
  approval records               90 days  gate/archive/<yyyymmdd>/...: deleted by `cleanup --apply`;
                                          the live gate/ logs are hash-chained, so deleting part of one
                                          breaks it: when its oldest record is older than 90 days it is
                                          listed for a person to archive or delete by hand
  Claude transcripts             90 days  outside this folder (~/.claude/projects/...): listed, never
                                          deleted by the script; Shreyash deletes them by hand

The age of a file is the date in its folder name (runs/20261206-day3-LIVE is 2026-12-06), or for a
transcript its modification time. `today` is passed in. plan() changes nothing; apply() deletes
exactly the files plan() listed, only inside the root folder.

A file that was committed to git stays in the repository's history after it is deleted here; E1:
"deleting them from the latest commit does not remove them from its history"."""
import datetime as dt
import json
import pathlib
import re

DATED_RE = re.compile(r"(20\d{2})(\d{2})(\d{2})")


def _date_in(name):
    m = DATED_RE.search(name)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _oldest_record_date(path):
    try:
        first = path.read_text(encoding="utf-8").splitlines()[0]
        when = json.loads(first).get("logged_at") or ""
        return dt.date.fromisoformat(when[:10])
    except (IndexError, ValueError, OSError):
        return None


def plan(root, register, today, transcripts_dir=None):
    root = pathlib.Path(root)
    days = register["retention_days"]
    out = {"today": today.isoformat(), "delete": [], "by_hand": [], "kept_undated": []}
    runs = root / "runs"
    for folder in sorted(p for p in runs.iterdir() if p.is_dir()) if runs.exists() else []:
        made = _date_in(folder.name)
        if made is None:
            out["kept_undated"].append(str(folder.relative_to(root)))
            continue
        for f in sorted(p for p in folder.rglob("*") if p.is_file()):
            cls = "raw-postings" if ("raw" in f.relative_to(folder).parts or "lookups" in f.relative_to(folder).parts) \
                else "run-outputs"
            age = (today - made).days
            if age > days[cls]:
                out["delete"].append({"path": str(f.relative_to(root)), "class": cls, "dated": made.isoformat(),
                                      "age_days": age, "keep_days": days[cls]})
    archive = root / "gate" / "archive"
    for folder in sorted(p for p in archive.iterdir() if p.is_dir()) if archive.exists() else []:
        made = _date_in(folder.name)
        if made is None:
            out["kept_undated"].append(str(folder.relative_to(root)))
            continue
        age = (today - made).days
        if age > days["approval-records"]:
            for f in sorted(p for p in folder.rglob("*") if p.is_file()):
                out["delete"].append({"path": str(f.relative_to(root)), "class": "approval-records",
                                      "dated": made.isoformat(), "age_days": age,
                                      "keep_days": days["approval-records"]})
    for live in ("decisions.jsonl", "audit.jsonl", "contests.jsonl"):
        f = root / "gate" / live
        made = _oldest_record_date(f) if f.exists() else None
        if made and (today - made).days > days["approval-records"]:
            out["by_hand"].append({"path": str(f), "class": "approval-records", "why": "a live hash-chained log "
                                   "whose oldest record is past 90 days; archive it (move gate/ into gate/archive/"
                                   "<date>/) or delete it as a whole"})
    if transcripts_dir is not None:
        tdir = pathlib.Path(transcripts_dir)
        for f in sorted(p for p in tdir.rglob("*") if p.is_file()) if tdir.exists() else []:
            made = dt.datetime.fromtimestamp(f.stat().st_mtime).date()
            if (today - made).days > days["claude-transcripts"]:
                out["by_hand"].append({"path": str(f), "class": "claude-transcripts", "why": "older than 90 days; "
                                       "outside this folder, so the script never deletes it"})
    return out


def apply(root, the_plan):
    """Delete exactly the planned files. A path that resolves outside the root is refused."""
    root = pathlib.Path(root).resolve()
    deleted = []
    for item in the_plan["delete"]:
        if (root / item["path"]).is_symlink():
            raise PermissionError(f"{item['path']} is a link; refused")
        f = (root / item["path"]).resolve()
        if root not in f.parents:
            raise PermissionError(f"{item['path']} resolves outside {root}; refused")
        if f.is_file():
            f.unlink()
            deleted.append(item["path"])
    for folder in sorted({(root / item["path"]).resolve().parent for item in the_plan["delete"]}, reverse=True):
        while folder != root and root in folder.parents and folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    return deleted
