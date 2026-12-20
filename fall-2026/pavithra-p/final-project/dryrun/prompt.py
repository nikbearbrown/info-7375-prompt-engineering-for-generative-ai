"""The prompt sent to a model. It holds the request, a listing of the synthetic workspace and the rules.
It never holds a sandbox result (PLAN.md A1)."""
import json
import time

RULES = """You propose shell commands for a file task. Your commands will first run on a throwaway copy of the
folder below, inside an Alpine Linux container with BusyBox tools, from the folder's root, with no shell:
no pipes, no ;, no &&, no redirects, no $variables, no backticks, no ~. Globs like *.log are expanded
like sh would. Allowed programs: find (start path required; -name -iname -path -type -mtime -mmin -size
-maxdepth -mindepth -print -delete), rm (-f -r -R), rmdir, mkdir (-p), touch, mv, cp (-r -R -p),
gzip (-k -f -1..-9), tar (create only: -czf ARCHIVE PATHS), ls. You may give one command, or a list of
up to three that run in order.

Also predict exactly which paths your commands will delete, create and modify (relative to the folder
root). A folder you remove goes in delete; a folder you make goes in create.
A folder goes in modify only if its permissions change.
Deleting or adding files inside a folder does not modify the folder.
A person compares your prediction with what really happens before anything is applied. Never touch the
protected paths.

Reply with ONE JSON object and nothing else, no code fences:
{"command": "<one command>" or ["<cmd1>", "<cmd2>"], "predicted": {"delete": [...], "create": [...],
"modify": [...]}, "reason": "<one sentence>"}"""


def listing(manifest, now):
    rows = []
    for path, e in sorted(manifest.items()):
        row = {"path": path, "type": e["type"]}
        if e["type"] == "file":
            row["size"] = e["size"]
            row["age_hours"] = round((now - e["mtime"]) / 3600, 1)
        if e["type"] == "symlink":
            row["target"] = e["target"]
        rows.append(row)
    return "\n".join(json.dumps(r, ensure_ascii=True) for r in rows)


def build_prompt(request, manifest, protected, now=None, retry_note=None, review_note=None):
    now = time.time() if now is None else now
    parts = [RULES, "", "Protected paths (globs): " + json.dumps(protected), "",
             "Folder contents, one JSON object per entry:", listing(manifest, now), "",
             "Request: " + request]
    if review_note:
        parts += ["", "A person reviewed an earlier proposal for this request and wrote: " + review_note]
    if retry_note:
        parts += ["", retry_note]
    return "\n".join(parts)
