"""A register validator, written from Chapter 14's contract (not from the course reference code), plus
JS5's data rows and role acceptances.

    python3 -m js5.register check [register/register.json]

Status, worst first: incomplete > awaiting-acceptance > review-required > ready-for-human-review.
"ready-for-human-review" means the record has a minimum shape. It does not mean a human reviewed it, that
anyone consented, or that the workflow is acceptable (Ch. 14).
"""
import json
import os
import sys

from . import store

FIELDS = ("owner", "purpose", "data_classes", "retention_days", "approver", "evaluation", "incident_contact")
PLAIN = ("public", "synthetic", "internal")  # anything else is routed to a person
ROW = ("id", "what", "label", "provenance", "stored", "kept", "deleted")
LABELS = ("public", "synthetic", "internal", "personal", "unknown")


def _missing(v):
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v)


def validate(rec):
    issues, routes = [], []
    for f in FIELDS:
        if f not in rec or (f != "retention_days" and _missing(rec[f])):
            issues.append(f)
    if "retention_days" in rec:
        d = rec["retention_days"]
        if type(d) is not int or d < 0:  # exact type: True is not one day
            raise ValueError(f"retention_days must be a non-negative int, got {d!r}")
    if "data_classes" in rec:
        dc = rec["data_classes"]
        if not isinstance(dc, list) or not all(isinstance(x, str) for x in dc):
            raise ValueError(f"data_classes must be a list of strings, got {dc!r}")
        odd = [x for x in dc if x not in PLAIN]
        if odd:
            routes.append(f"sensitive or unknown data class {odd}: data review")
    if rec.get("external_write"):
        routes.append("external action approval")
    for i, row in enumerate(rec.get("data") or []):
        for f in ROW:
            if _missing(row.get(f)):
                issues.append(f"data[{i}].{f}")
        if row.get("label") not in LABELS:
            issues.append(f"data[{i}].label {row.get('label')!r} not in {LABELS}")
        if row.get("label") not in (rec.get("data_classes") or []):
            issues.append(f"data[{i}].label {row.get('label')!r} not declared in data_classes")
    waiting = [r["role"].split(":")[0] for r in rec.get("roles") or [] if _missing(r.get("accepted_by"))]
    if issues:
        status = "incomplete"
    elif waiting:
        status = "awaiting-acceptance"
    elif routes:
        status = "review-required"
    else:
        status = "ready-for-human-review"
    return {"status": status, "issues": issues, "routes": routes, "roles_not_accepted": waiting,
            "human_review": "a named person must still accept each role and check each row against the files"}


def check_paths(rec, base=store.BASE):
    """Every path a data row names exists (a glob may match nothing only if the row says so)."""
    import glob
    bad = []
    for row in rec.get("data") or []:
        for p in row.get("paths") or []:  # optional_paths (e.g. approved/, only after a release) are not required
            if not glob.glob(os.path.join(base, p)):
                bad.append(f"{row['id']}: {p} matches nothing")
    return bad


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    path = argv[1] if len(argv) > 1 else os.path.join(store.BASE, "register", "register.json")
    with open(path, encoding="utf-8") as f:
        rec = json.load(f)
    res = validate(rec)
    res["paths_missing"] = check_paths(rec)
    print(json.dumps(res, indent=1))
    return 0 if res["status"] != "incomplete" and not res["paths_missing"] else 2


if __name__ == "__main__":
    sys.exit(main())
