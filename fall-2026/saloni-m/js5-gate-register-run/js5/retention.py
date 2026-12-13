"""REGISTER.md 'Data': delete files under out/ older than their retention (config/register.json). New in JS5.

    python3 -m js5.retention                 # dry run: lists what WOULD be deleted, deletes nothing
    python3 -m js5.retention --delete        # deletes, and appends what it deleted to out/retention-log.jsonl
    python3 -m js5.retention --purge-all --delete   # course-end purge of out/runs and out/proposals (REGISTER.md)

Age is the file's modification time. Only paths inside out/ are touched (Policy.check_write).
"""
import argparse
import datetime as dt
import json
import os
import sys

from js5.common import HERE, OUT, config, iso, utcnow


def due(retention_days, now, root=HERE, purge_all=False):
    out = []
    for rel, days in retention_days.items():
        base = os.path.join(root, rel)
        for dirpath, _, files in os.walk(base):
            for fn in files:
                p = os.path.join(dirpath, fn)
                age = now - dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc)
                if purge_all and rel in ("out/runs", "out/proposals", "out/tracker") or age > dt.timedelta(days=days):
                    out.append((os.path.relpath(p, root), age.days))
    return sorted(out)


def main(argv=None):
    from js5.common import make_policy
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true")
    ap.add_argument("--purge-all", action="store_true")
    a = ap.parse_args(argv)
    policy, now = make_policy(), utcnow()
    files = due(config("register")["retention_days"], now, purge_all=a.purge_all)
    if not a.delete:
        print(json.dumps({"dry_run": True, "would_delete": len(files), "files": files[:50]}, indent=1))
        return 0
    deleted = []
    for rel, days in files:
        p = os.path.join(HERE, rel)
        if policy.check_write(p).outcome != "allow":
            continue
        os.remove(p)
        deleted.append(rel)
    log = os.path.join(OUT, "retention-log.jsonl")
    old = open(log, "rb").read() if os.path.exists(log) else b""
    policy.write_bytes(log, old + (json.dumps({"at_utc": iso(now), "deleted": deleted, "purge_all": a.purge_all}) + "\n").encode())
    print(json.dumps({"deleted": len(deleted)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
