"""Fine Print's command line. Run every command from the final-project folder.

  python3 -B -m fineprint collect --run-id ID --approve ID:MAX
  python3 -B -m fineprint exposure --capture runs/ID --folder LABEL=PATH --commit LABEL=COMMIT ... \\
                                   --out eval/seen-keys.json

collect is the only command that touches the network, and only inside the approval it is given.
Exit codes: collect 0 finished, 1 error, 3 incomplete, 4 budget-exhausted (JS5's); the other
commands 0 done, 1 refused; 2 is a usage error. Files are written only inside the project folder,
and an existing output is never replaced."""

import argparse
import json
import re
import sys
import time
from pathlib import Path, PurePosixPath

from fineprint import collect, exposure
from fineprint.boards import CAPTURE_BOARDS
from fineprint.policy import NetworkApproval
from jobwatch import corpus, net

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXIT_CODES = {"finished": 0, "error": 1, "incomplete": 3, "budget-exhausted": 4}
_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
_COMMIT = re.compile(r"[0-9a-f]{7,40}")


class Refused(Exception):
    """A command that cannot go ahead. `code` is its exit code: 1, or 2 for a usage error."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


# Arguments and paths -------------------------------------------------------------------------

def _approval(text):
    try:
        return NetworkApproval.parse(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _labelled(text):
    label, separator, value = text.partition("=")
    if not separator or not _LABEL.fullmatch(label) or not value:
        raise argparse.ArgumentTypeError(f"expected LABEL=VALUE with a short label such as js3, not {text!r}")
    return label, value


def _by_label(pairs, option):
    found = {}
    for label, value in pairs:
        if label in found:
            raise Refused(f"{option} names {label} twice", 2)
        found[label] = value
    return found


def _inside(root, text, what):
    """(the path as given, its full path) for a path inside the project folder; symlinks that lead
    outside are refused."""
    given = PurePosixPath(text)
    if given.is_absolute() or ".." in given.parts or not given.parts:
        raise Refused(f"{what} {text!r}: give a path inside the project folder, without '..'", 2)
    full = Path(root) / given
    resolved, base = full.resolve(), Path(root).resolve()
    if resolved != base and base not in resolved.parents:
        raise Refused(f"{what} {text!r} leads outside the project folder", 2)
    return given.as_posix(), full


def _capture(root, text):
    rel, folder = _inside(root, text, "--capture")
    if not (folder / "trace.json").is_file():
        raise Refused(f"{rel}: no trace.json there, so it is not a capture")
    return rel, folder


def _new_output(root, text, what="--out"):
    rel, path = _inside(root, text, what)
    if path.exists():
        raise Refused(f"{rel} already exists; an output is never replaced")
    return rel, path


def _write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as handle:
        handle.write(data)


def _json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# Commands ------------------------------------------------------------------------------------

def _collect(args, *, root, get, clock, sleep, wall):
    clock = clock or time.monotonic
    if get is None:
        def get(url, deadline):
            return net.https_get(url, deadline, clock=clock)
    result = collect.collect(args.run_id, CAPTURE_BOARDS, root, args.approve, get=get, clock=clock,
                             sleep=sleep or time.sleep, wall=wall or collect.utc_now)
    print(f"collect {result['run_id']}: {result['exit']}: {result['reason']}")
    for entry in result["boards"]:
        http = "" if entry["status"] is None else f"HTTP {entry['status']}"
        count = "" if entry["count"] is None else f"{entry['count']} postings"
        why = f" ({entry['reason']})" if entry["reason"] and entry["reason"] != http else ""
        print(f"  {entry['board']:32} {entry['outcome']:14} {http:9} {count}{why}")
    used = result["used"]
    print(f"  used {used['requests']} of {result['budget']['max_requests'] or 0} approved requests, {used['seconds']:g} s")
    if result["folder"]:
        folder = result["folder"]
        print(f"  evidence: {folder}/results.md, {folder}/trace.json, {folder}/raw/")
    return EXIT_CODES[result["exit"]]


def _exposure(args, *, root, **_):
    folders = _by_label(args.folder, "--folder")
    commits = _by_label(args.commit, "--commit")
    if not folders:
        raise Refused("name at least one folder: --folder LABEL=PATH --commit LABEL=COMMIT", 2)
    unmatched = sorted(set(folders) ^ set(commits))
    if unmatched:
        raise Refused(f"every --folder needs its --commit and the other way round; unmatched: {', '.join(unmatched)}", 2)
    bad = sorted(label for label, commit in commits.items() if not _COMMIT.fullmatch(commit))
    if bad:
        raise Refused(f"a commit is 7 to 40 lowercase hex digits; check: {', '.join(bad)}", 2)
    capture_rel, capture_dir = _capture(root, args.capture)
    out_rel, out_path = _new_output(root, args.out)
    paths = {label: Path(folder) for label, folder in folders.items()}
    for label, folder in paths.items():
        if not folder.is_dir() or not exposure.document_paths(folder):
            raise Refused(f"{label}: no .md, .html or .tsv file in that folder; check the extraction")
    items, _boards = corpus.load(capture_dir)
    keys = {(item.board, item.key) for item in items}
    document = exposure.seen_list(capture_rel, keys, paths, commits)
    _write_new(out_path, _json_bytes(document))
    read = sum(f["documents"] for f in document["folders"])
    print(f"exposure {capture_rel}: {document['seen_count']} of {len(keys)} postings are named in {read} documents; "
          f"wrote {out_rel}")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="python3 -B -m fineprint",
                                     description="Fine Print: capture, sampling and labelling tools.")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("collect", help="one approved capture of the capture boards (the network)")
    run.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    run.add_argument("--approve", type=_approval, metavar="RUN_ID:MAX",
                     help="the student's approval: this run's ID and the most requests it may send")
    run.set_defaults(handler=_collect)

    seen = commands.add_parser("exposure", help="list the captured postings that earlier work already names")
    seen.add_argument("--capture", required=True, help="the capture's folder, for example runs/ID")
    seen.add_argument("--folder", type=_labelled, action="append", default=[], metavar="LABEL=PATH",
                      help="a git archive extraction of an earlier folder, for example js3=/tmp/js3")
    seen.add_argument("--commit", type=_labelled, action="append", default=[], metavar="LABEL=COMMIT",
                      help="the commit that folder was extracted from, for example js3=ae850602")
    seen.add_argument("--out", default="eval/seen-keys.json", help="where to write the list (a new file)")
    seen.set_defaults(handler=_exposure)
    return parser


def main(argv=None, *, root=None, get=None, clock=None, sleep=None, wall=None):
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:              # a usage error (2) or --help (0); argparse printed why
        return stop.code if isinstance(stop.code, int) else 2
    root = Path(root) if root is not None else PROJECT_ROOT
    try:
        return args.handler(args, root=root, get=get, clock=clock, sleep=sleep, wall=wall)
    except Refused as refusal:
        print(f"{args.command}: {refusal}", file=sys.stderr)
        return refusal.code


if __name__ == "__main__":
    sys.exit(main())
