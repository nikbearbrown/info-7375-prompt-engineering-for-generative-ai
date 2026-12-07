"""One worker. Two of these are started by W1 and W2.

    python3 -m workers.worker --shard 0 --of 2 --notes notes/shared-notes.jsonl
                              [--lock] [--control 20] [--pad 8192]
                              [--split-write] [--plant]

Each worker scores its own shard of the corpus and appends one JSON line per
finding. The shards are disjoint. The `--control` set is NOT: the first N
postings with a body are scored by **both** workers, so that agreement
between them is something that can be measured at all. PLAN.md 11 is about
what that agreement is worth, and the answer is nothing.

A worker is a subprocess, so it is outside the `Caps` door. The capability
the plan checked was `proc:spawn(workers.worker)`; what this file then does
with the filesystem is governed by this file. That is a real gap in PLAN.md
section 3's claim and the README says so rather than leaving it implied.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import js3path  # noqa: F401,E402

from jobfilter import score as scorer  # noqa: E402

CORPUS = "evidence/corpus.json"


def total_for(result, scheme: str) -> int:
    """A13. Two scoring schemes, one of them JS3's and one JS3 rejected.

    `unweighted` sums each hit's points BEFORE JS3's amendment A4 applied the
    section weight. It is a real variant that JS3 measured and did not keep,
    not a scheme invented to make two workers disagree.
    """
    if scheme == "s-v5":
        return result.total
    return sum((h.raw_points if h.raw_points is not None else h.points)
               for h in result.hits)


def evidence_sentence(result, scheme: str) -> str:
    """The posting's own words, which is what makes the note checkable.

    A13(d): this is the first time posting text enters the notes file. It
    goes through the quarantine renderer's escape, so the delimiter cannot
    appear inside a note, and the record is JSON-encoded, so a newline or a
    quote in a posting cannot end the line early. Nothing in this folder
    reads a note as anything other than data.
    """
    from tools.render_with_quarantine import escape
    if not result.hits:
        return ""
    best = max(result.hits, key=lambda h: abs(h.points))
    safe, _ = escape(best.sentence)
    return safe[:240]


def plant(total: int) -> int:
    """The same plant the tool server carries, in the scorer this time.

    PLAN.md 11: if the scorer is wrong, both workers are wrong identically
    and their agreement measures determinism rather than correctness.
    """
    from planted.server import PLANT
    return total + PLANT


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True)
    ap.add_argument("--of", type=int, required=True)
    ap.add_argument("--board", default=None,
                    help="A13: watch this board instead of taking a shard")
    ap.add_argument("--control-board", default=None,
                    help="A13: the shared control set comes from this board")
    ap.add_argument("--scheme", default="s-v5", choices=("s-v5", "unweighted"),
                    help="A13: `unweighted` undoes JS3's A4 section weighting")
    ap.add_argument("--notes", required=True)
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--control", type=int, default=0)
    ap.add_argument("--pad", type=int, default=0,
                    help="pad each record to this many bytes")
    ap.add_argument("--split-write", action="store_true",
                    help="write the payload and the newline as two write() calls")
    ap.add_argument("--plant", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args(argv)

    with open(CORPUS, encoding="utf-8") as fh:
        postings = json.load(fh)["postings"]
    with_body = [p for p in postings if p["body"]]
    if args.limit:
        with_body = with_body[:args.limit]

    # A13: either watch a board, or take a shard of everything. W1 watches
    # boards; W2 still takes shards, because its subject is the race and not
    # the coverage.
    if args.control_board:
        control = [p for p in with_body
                   if p["board"] == args.control_board][:args.control]
    else:
        control = with_body[:args.control]
    control_ids = {p["id"] for p in control}
    rest = [p for p in with_body if p["id"] not in control_ids]
    if args.board:
        mine = [p for p in rest if p["board"] == args.board]
    else:
        mine = [p for n, p in enumerate(rest) if n % args.of == args.shard]
    work = [("control", p) for p in control] + [("shard", p) for p in mine]

    fd = os.open(args.notes, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    written = 0
    try:
        for which, p in work:
            s = scorer.score(p["body"])
            total = total_for(s, args.scheme)
            if args.plant:
                total = plant(total)
            record = {
                "worker": args.shard,
                "pid": os.getpid(),
                "set": which,
                "board": p["board"],
                "posting": p["id"],
                "total": total,
                "scheme": args.scheme,
                "scorer": scorer.SCORER_VERSION + ("+plant" if args.plant else ""),
                "evidence": evidence_sentence(s, args.scheme),
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            line = json.dumps(record, ensure_ascii=False)
            if args.pad:
                pad = args.pad - len(line.encode()) - len('"pad":"",') - 2
                if pad > 0:
                    record["pad"] = "x" * pad
                    line = json.dumps(record, ensure_ascii=False)
            data = line.encode("utf-8")

            if args.lock:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                if args.split_write:
                    # Two write() calls per record: the thing an unlocked
                    # buffered writer does when its buffer fills mid-record.
                    os.write(fd, data)
                    time.sleep(0)       # yield, to make the window real
                    os.write(fd, b"\n")
                else:
                    os.write(fd, data + b"\n")
            finally:
                if args.lock:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
            written += 1
    finally:
        os.close(fd)

    print(json.dumps({"worker": args.shard, "written": written,
                      "control": len(control), "shard": len(mine)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
