"""Two-day diff of memory versions (PLAN.md step 10).

    python3 -m js4.diff <version_a> <version_b>

Reads out/state/history/seen.v<N>.json, or out/state/seen.json when N is
the current version (the newest version has not been archived yet), and
writes out/diff/<run_a>_vs_<run_b>.md through agent.policy:

  new         in B, not in A
  gone        listed in A, gone in B
  reappeared  gone in A, listed in B

each with its source in B (raw SHA-256, run id, live/seeded).
"""

import argparse
import sys
from pathlib import Path

from agent import policy
from js4.compare import GONE, LISTED, parse_time
from js4.run import SEEN_PATH
from js4.store import Store

DIFF_DIR = Path("out") / "diff"


class DiffError(Exception):
    pass


def load_version(store, version):
    """(data, sha256, where) for an archived or the current version."""
    archived = dict(store.history())
    if version in archived:
        data, sha = store.read_archived(version)
        return data, sha, archived[version].as_posix()
    data, current, sha = store.read()
    if version == current and current > 0:
        return data, sha, f"{store.path.as_posix()} (current)"
    raise DiffError(f"version {version} not found (current is v{current}, "
                    f"archived: {sorted(archived)})")


def diff(a, b):
    pa, pb = a.get("postings", {}), b.get("postings", {})
    new = sorted((k for k in pb if k not in pa), key=int)
    gone = sorted((k for k in pb if k in pa and pa[k]["status"] == LISTED
                   and pb[k]["status"] == GONE), key=int)
    reappeared = sorted((k for k in pb if k in pa and pa[k]["status"] == GONE
                         and pb[k]["status"] == LISTED), key=int)
    dropped = sorted((k for k in pa if k not in pb), key=int)
    return {"new": new, "gone": gone, "reappeared": reappeared,
            "missing_from_b": dropped}


def _run_line(label, version, data, sha, where):
    run = (data.get("runs") or [{}])[-1]
    mode = data.get("last_mode", "?")
    tag = " **SEEDED (replay of a saved response)**" if mode == "seeded" \
        else ""
    return [f"- {label}: v{version} from {where}, SHA-256 {sha}",
            f"  - run {data.get('last_run_id')}, mode {mode}{tag}, "
            f"fetched_at {data.get('last_fetched_at')}",
            f"  - raw {run.get('raw_path')} SHA-256 {run.get('raw_sha256')}"]


def _src(entry):
    s = entry.get("source", {})
    return (f"source: run {s.get('run_id')}, {s.get('mode')}, raw SHA-256 "
            f"{s.get('raw_sha256')}")


def render(va, a, sha_a, where_a, vb, b, sha_b, where_b, d):
    pb = b.get("postings", {})
    lines = [f"# Diff {a.get('last_run_id')} vs {b.get('last_run_id')}", "",
             *_run_line("A", va, a, sha_a, where_a),
             *_run_line("B", vb, b, sha_b, where_b), ""]
    try:
        if parse_time(a["last_fetched_at"]) >= parse_time(b["last_fetched_at"]):
            lines += ["**Warning: A was not fetched before B.**", ""]
    except (KeyError, TypeError, ValueError):
        lines += ["**Warning: a fetch time is missing or unreadable.**", ""]
    for name in ("new", "gone", "reappeared"):
        lines += [f"## {name.capitalize()} ({len(d[name])})", ""]
        lines += [f"- {k}: {pb[k].get('title', '')} ({_src(pb[k])})"
                  for k in d[name]] or ["- (none)"]
        lines.append("")
    if d["missing_from_b"]:
        lines += ["## Unexpected: in A but missing from B "
                  f"({len(d['missing_from_b'])})", "",
                  *[f"- {k}" for k in d["missing_from_b"]], ""]
    return "\n".join(lines)


def run_diff(version_a, version_b, root=policy.ROOT):
    if version_a == version_b:
        raise DiffError("the two versions are the same")
    store = Store(SEEN_PATH, root)
    a, sha_a, where_a = load_version(store, version_a)
    b, sha_b, where_b = load_version(store, version_b)
    d = diff(a, b)
    name = f"{a.get('last_run_id')}_vs_{b.get('last_run_id')}.md"
    path = DIFF_DIR / name
    text = render(version_a, a, sha_a, where_a, version_b, b, sha_b, where_b,
                  d)
    policy.write_new(path, text.encode("utf-8"), root)
    return path, d


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m js4.diff")
    parser.add_argument("version_a", type=int)
    parser.add_argument("version_b", type=int)
    args = parser.parse_args(argv)
    try:
        path, d = run_diff(args.version_a, args.version_b)
    except (DiffError, policy.PolicyRefusal) as exc:
        print(f"refused: {exc}")
        return 3
    print(f"new {len(d['new'])}, gone {len(d['gone'])}, reappeared "
          f"{len(d['reappeared'])}")
    print(f"diff: {path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
