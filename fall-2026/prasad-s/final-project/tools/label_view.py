"""Labeling viewer: a sealed set's postings, one at a time, for hand labels.

FILTER.md v1 §2 (the posting's own text) and §5 (hand verdicts); SEAL.md v1.3
§§1, 6, 7, 8 and the 2026-12-13 amendment; FINAL_CONTRACT.md §5, §6. Run from
the project folder:

    python3.13 tools/label_view.py [--set js3|final] list
    python3.13 tools/label_view.py [--set js3|final] show N
    python3.13 tools/label_view.py [--set js3|final] template > PATH
    python3.13 tools/label_view.py [--set js3|final] check PATH

--set comes before the command. Without it, or with --set js3, the tool is
JS3's viewer, unchanged: the set shown is JS3's held-out set, since SEAL.md §8
vault/js3_heldout_ids_v2.tsv (30 postings, positions 1-30).

--set final is the final's mode (SEAL.md amendment 2026-12-13, which allows
the final's set to be opened once, for labeling). Before it reads anything
else, it checks vault/final_heldout_ids.tsv against the SHA-256 recorded in
vault/final_heldout_ids.sha256 (one line, "<sha256>  vault/final_heldout_ids.tsv")
and, on a mismatch, every command prints one fixed refusal line and exits 1.
The set shown is the final's set (20 postings, positions 1-20, rank order
across both groups); JS3's set and the exposed set are never shown in it.
template and check use JS3 mode's file format and verdict words; check also
refuses a posting named on two lines.

In either mode, show prints a posting's board key and id, then its title,
location and text, cleaned as FILTER.md F1 says, and nothing else: no rule
verdict, score, condition, skill match, highlight, group, rank, URL, date,
department or compensation. The exposed set, vault/js3_heldout_ids.tsv (the
first JS3 set, retired by §8), is never shown, and in JS3 mode neither is the
final's set (SEAL.md §1, §7). Every command reads all three set files, checks
every rank, and refuses if any two share a posting. The tool never writes a
file.

No message contains a posting id, a board key next to a position, or a
repeated argument: error and check messages get pasted into chats, and
SEAL.md v1.5 §8 keeps the sealed sets out of them. check names lines and
positions only, never a cell. Ids appear only in list's output, in show's
posting lines, and in template's rows (the labels file itself, which stays
in ~/js3-vault/ or, for the final, ~/final-vault/).

Standard library only.
"""

import argparse
import hashlib
import html
import json
import re
import sys
import textwrap
from pathlib import Path

_JS3 = Path(__file__).resolve().parent.parent
if str(_JS3) not in sys.path:
    sys.path.insert(0, str(_JS3))

from tools import seal_draw  # noqa: E402  CORPUS, its file reader, the rank and F1's title cleanup

SET_SIZE = 30  # SEAL.md v1.3 §4, §8: JS3's held-out set (v2) is 22 product + 8 other
SEAL_HEADER = ("board_key", "id", "group", "rank")
LABEL_HEADER = ("position", "board_key", "id", "verdict", "parts", "evidence")
VERDICTS = ("worth", "not_worth", "unclear")  # FILTER.md §5
PARTS = ("role", "level", "location")  # FILTER.md §5, "How the three parts combine"
MISSING = "(missing)"
WRAP = 100

# Final mode (SEAL.md amendment 2026-12-13; FINAL_CONTRACT.md §5, §6).
FINAL_SIZE = 20  # SEAL.md §4: the final's set is 15 product + 5 other
FINAL_HASH_FILE = "final_heldout_ids.sha256"
SEAL_MISMATCH = (f"refused: {seal_draw.VAULT}/{seal_draw.FINAL_FILE} does not match "
                 f"{seal_draw.VAULT}/{FINAL_HASH_FILE}; final mode does not run")
_HASH_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")

_TAG = re.compile(r"<[^>]*>")
_WHITESPACE = re.compile(r"\s+")
_DIGITS = re.compile(r"[0-9]+")


class ViewError(Exception):
    """A refusal or an error. Nothing from any posting is printed."""


# ---------------------------------------------------------------- the three sets

def read_seal_file(path, name):
    """[(rank, board, id)] from a draw output. Any doubt about the file refuses."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ViewError(f"cannot read {name} ({type(exc).__name__})") from exc
    if not lines or tuple(lines[0].split("\t")) != SEAL_HEADER:
        raise ViewError(f"{name}: the header is not {', '.join(SEAL_HEADER)}")
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not line:
            continue
        cells = line.split("\t")
        if len(cells) != len(SEAL_HEADER):
            raise ViewError(f"{name} line {number}: expected {len(SEAL_HEADER)} columns")
        board, posting_id, _group, rank = cells
        # SEAL.md §5: recomputed, so an edited rank (and so an edited order) is caught.
        if rank != seal_draw.rank(board, posting_id):
            raise ViewError(f"{name} line {number}: rank is not SEAL.md §5's hash of this posting")
        rows.append((rank, board, posting_id))
    if len({(b, i) for _, b, i in rows}) != len(rows):
        raise ViewError(f"{name}: a posting is listed twice")
    return rows


def load_sets(root):
    """(JS3's set as [(board, id)] in position order, the final's set, the exposed set), the last two as {(board, id)}.

    JS3's set is the v2 file (SEAL.md §8). Positions follow the rank column,
    lowest first, across both groups. A posting in any two of the three sets
    refuses every command (SEAL.md §1, §8).
    """
    vault = Path(root) / seal_draw.VAULT

    def read(file_name):
        return read_seal_file(vault / file_name, f"{seal_draw.VAULT}/{file_name}")

    js3_rows = read(seal_draw.JS3_V2_FILE)
    final_rows = read(seal_draw.FINAL_FILE)
    exposed_rows = read(seal_draw.JS3_FILE)
    if len(js3_rows) != SET_SIZE:
        raise ViewError(f"{seal_draw.VAULT}/{seal_draw.JS3_V2_FILE} holds {len(js3_rows)} postings; "
                        f"SEAL.md §4 says {SET_SIZE}")
    js3 = [(b, i) for _, b, i in sorted(js3_rows)]
    final = {(b, i) for _, b, i in final_rows}
    exposed = {(b, i) for _, b, i in exposed_rows}
    named = (("JS3's set", set(js3)), ("the final's set", final), ("the exposed set", exposed))
    for index, (a_name, a) in enumerate(named):
        for b_name, b in named[index + 1:]:
            if a & b:
                raise ViewError(f"a posting is in both {a_name} and {b_name}; refusing (SEAL.md §1, §8)")
    return js3, final, exposed


def position_of(arg, js3, final, exposed):
    """show takes a position 1-30 and nothing else.

    A refusal says which kind of argument it was and never repeats it: the
    argument may be a posting id, and refusals get pasted (SEAL.md §8).
    """
    if _DIGITS.fullmatch(arg) and 1 <= int(arg) <= SET_SIZE:
        return int(arg)
    if any(arg == posting_id for _, posting_id in final):
        raise ViewError(f"refused: the argument is an id in the final's set, which is never shown in JS3 "
                        f"(SEAL.md §1, §7); show takes a position 1-{SET_SIZE} (see list)")
    if any(arg == posting_id for _, posting_id in exposed):
        raise ViewError(f"refused: the argument is an id in the exposed set, the first JS3 set, retired by "
                        f"SEAL.md §8; show takes a position 1-{SET_SIZE} (see list)")
    if any(arg == posting_id for _, posting_id in js3):
        raise ViewError(f"refused: the argument is an id in JS3's set; show takes a position 1-{SET_SIZE} "
                        f"(see list), not an id")
    raise ViewError(f"refused: the argument is not a position 1-{SET_SIZE}, and not an id in JS3's set, "
                    f"the final's set or the exposed set")


# ---------------------------------------------------------------- final mode: the seal and the set

def check_final_seal(root):
    """Refuse unless vault/final_heldout_ids.tsv hashes to the value in vault/final_heldout_ids.sha256.

    Runs before anything else in final mode. The hash file must be one line in
    shasum's format naming exactly the sealed file. A mismatch, or a sealed
    file that cannot be read, gives the one fixed SEAL_MISMATCH line.
    """
    vault = Path(root) / seal_draw.VAULT
    shown_hash = f"{seal_draw.VAULT}/{FINAL_HASH_FILE}"
    sealed_name = f"{seal_draw.VAULT}/{seal_draw.FINAL_FILE}"
    try:
        lines = (vault / FINAL_HASH_FILE).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise ViewError(f"refused: cannot read {shown_hash} ({type(exc).__name__}); final mode does not run") from exc
    match = _HASH_LINE.fullmatch(lines[0]) if len(lines) == 1 else None
    if match is None or match.group(2) != sealed_name:
        raise ViewError(f"refused: {shown_hash} is not one line \"<sha256>  {sealed_name}\"; final mode does not run")
    try:
        actual = hashlib.sha256((vault / seal_draw.FINAL_FILE).read_bytes()).hexdigest()
    except OSError as exc:
        raise ViewError(SEAL_MISMATCH) from exc
    if actual != match.group(1):
        raise ViewError(SEAL_MISMATCH)


def load_final_sets(root):
    """(the final's set as [(board, id)] in position order, JS3's set, the exposed set), the last two as {(board, id)}.

    The seal check comes first. Then every guard of load_sets runs unchanged
    (headers, recomputed ranks, JS3's set size, no posting in two sets), and
    the final's set must hold FINAL_SIZE postings. Positions follow the rank
    column, lowest first, across both groups, as in JS3 mode.
    """
    check_final_seal(root)
    js3, _final, exposed = load_sets(root)
    name = f"{seal_draw.VAULT}/{seal_draw.FINAL_FILE}"
    final_rows = read_seal_file(Path(root) / seal_draw.VAULT / seal_draw.FINAL_FILE, name)
    if len(final_rows) != FINAL_SIZE:
        raise ViewError(f"{name} holds {len(final_rows)} postings; SEAL.md §4 says {FINAL_SIZE}")
    return [(b, i) for _, b, i in sorted(final_rows)], set(js3), exposed


def final_position_of(arg, final, js3, exposed):
    """In final mode, show takes a position 1-20 and nothing else. A refusal never repeats the argument."""
    if _DIGITS.fullmatch(arg) and 1 <= int(arg) <= FINAL_SIZE:
        return int(arg)
    if any(arg == posting_id for _, posting_id in js3):
        raise ViewError(f"refused: the argument is an id in JS3's set, which is not shown in final mode; "
                        f"show takes a position 1-{FINAL_SIZE} (see list)")
    if any(arg == posting_id for _, posting_id in exposed):
        raise ViewError(f"refused: the argument is an id in the exposed set, the first JS3 set, retired by "
                        f"SEAL.md §8; show takes a position 1-{FINAL_SIZE} (see list)")
    if any(arg == posting_id for _, posting_id in final):
        raise ViewError(f"refused: the argument is an id in the final's set; show takes a position "
                        f"1-{FINAL_SIZE} (see list), not an id")
    raise ViewError(f"refused: the argument is not a position 1-{FINAL_SIZE}, and not an id in the final's set, "
                    f"JS3's set or the exposed set")


# ---------------------------------------------------------------- the posting's own text (FILTER.md §2, F1)

def _ats(board):
    ats = board.split(":", 1)[0]
    if ats not in ("greenhouse", "ashby"):
        raise ViewError("unknown ATS in a posting's board key")
    return ats


def _collapse(value):
    """Collapse every whitespace run and trim. Not text, or empty after that, is missing (None)."""
    if not isinstance(value, str):
        return None
    return _WHITESPACE.sub(" ", value).strip() or None


def clean_title(board, job):
    _ats(board)
    return seal_draw.clean_title(job.get("title"))  # F1: the same cleanup the draw's groups used


def clean_location(board, job):
    if _ats(board) == "greenhouse":
        location = job.get("location")
        return _collapse(location.get("name")) if isinstance(location, dict) else None
    # CONTRACT v0.5 item 3, as JS2's adapters.ashby_location runs it: location, then each
    # secondaryLocations[].location, each trimmed, joined with "; ". A part that is not
    # text, or is empty after trimming, is left out (JS2 decision 2026-11-06).
    parts = [job.get("location")]
    secondaries = job.get("secondaryLocations")
    if isinstance(secondaries, list):
        parts += [entry.get("location") for entry in secondaries if isinstance(entry, dict)]
    parts = [part.strip() for part in parts if isinstance(part, str) and part.strip()]
    return _collapse("; ".join(parts)) if parts else None


def clean_text(board, job):
    if _ats(board) == "greenhouse":
        content = job.get("content")
        if not isinstance(content, str):
            return None
        # §4 steps 2-4, as JS2's rule.clean_content runs them: unescape once, every tag
        # becomes a space, whitespace collapsed.
        return _collapse(_TAG.sub(" ", html.unescape(content)))
    return _collapse(job.get("descriptionPlain"))  # §4 step 4 only


def find_job(root, corpus, board, posting_id, set_name="JS3's set"):
    """The copy of (board, id) from the latest corpus file that has it (FILTER.md §3).

    Files are taken in UTC order, stable on CORPUS order, and a later copy
    replaces an earlier one, as in seal_draw.load_corpus. Every corpus file is
    read and checked with seal_draw.read_corpus_file, so a missing or
    unparseable file stops the run and is named (FILTER.md §3). set_name only
    words the refusal for a posting that is in no corpus file.
    """
    latest = None
    for entry_board, rel, _utc in sorted(corpus, key=lambda entry: entry[2]):
        try:
            raw, rows = seal_draw.read_corpus_file(root, entry_board, rel)
        except seal_draw.SealError as exc:
            raise ViewError(str(exc)) from exc
        if entry_board != board or posting_id not in {job_id for job_id, _ in rows}:
            continue
        for (job_id, _), job in zip(rows, json.loads(raw)["jobs"]):
            if job_id == posting_id:
                latest = job
    if latest is None:
        raise ViewError(f"a posting in {set_name} is not in the corpus")
    return latest


def show_lines(board, posting_id, job):
    """The board key, the id and the three fields. Wrapping changes no words."""
    title = clean_title(board, job)
    location = clean_location(board, job)
    text = clean_text(board, job)
    lines = [
        f"board_key: {board}",
        f"id: {posting_id}",
        f"title: {title or MISSING}",
        f"location: {location or MISSING}",
    ]
    if text is None:
        lines.append(f"text: {MISSING}")
    else:
        lines.append("text:")
        lines += textwrap.wrap(text, width=WRAP, break_long_words=False, break_on_hyphens=False)
    return lines


# ---------------------------------------------------------------- labels file (FILTER.md §5)

_EXPOSED_ROW = "names an id in the exposed set (the first JS3 set, SEAL.md §8)"


def check_labels(text, js3, final, exposed):
    """Every problem in a filled labels file for JS3's set. A problem never quotes a cell."""
    return _label_problems(text, js3, SET_SIZE, "JS3's set",
                           ((final, "names an id in the final's set"), (exposed, _EXPOSED_ROW)),
                           repeated_posting=False)


def check_final_labels(text, final, js3, exposed):
    """Every problem in a filled labels file for the final's set: JS3 mode's checks, plus a posting
    named on two lines. A problem names lines and positions only, never a cell."""
    return _label_problems(text, final, FINAL_SIZE, "the final's set",
                           ((js3, "names an id in JS3's set"), (exposed, _EXPOSED_ROW)),
                           repeated_posting=True)


def _label_problems(text, shown, size, set_name, others, repeated_posting):
    """shown is the set being labeled, in position order, and size its positions' upper bound; others are
    (set, problem) for the other two sets. Every position 1..len(shown) needs a row."""
    problems = []
    lines = [line.rstrip("\r") for line in text.split("\n")]
    if lines[0] != "\t".join(LABEL_HEADER):
        problems.append("line 1: the header is not " + ", ".join(LABEL_HEADER))
    first_line = {}
    posting_line = {}
    for number, line in enumerate(lines[1:], start=2):
        if line == "":
            continue
        cells = line.split("\t")
        where = f"line {number}"
        if len(cells) != len(LABEL_HEADER):
            problems.append(f"{where}: {len(cells)} columns, expected {len(LABEL_HEADER)} "
                            f"(a tab inside evidence makes extra columns)")
            continue
        position, board, posting_id, verdict, parts, evidence = cells
        if not (_DIGITS.fullmatch(position) and 1 <= int(position) <= size):
            problems.append(f"{where}: position is not a whole number 1-{size}")
        else:
            p = int(position)
            where = f"line {number} (position {p})"
            if p in first_line:
                problems.append(f"{where}: position {p} is already on line {first_line[p]}")
            else:
                first_line[p] = number
            if (board, posting_id) != shown[p - 1]:
                other = next((problem for keys, problem in others if (board, posting_id) in keys), None)
                if other is not None:
                    problems.append(f"{where}: {other}")
                else:
                    problems.append(f"{where}: board_key and id do not match {set_name} at this position")
        if repeated_posting:
            key = (board, posting_id)
            if key in posting_line:
                problems.append(f"{where}: this posting is already on line {posting_line[key]}")
            else:
                posting_line[key] = number
        if verdict not in VERDICTS:
            problems.append(f"{where}: verdict is not one of {', '.join(VERDICTS)}")
        elif verdict == "worth":
            if parts != "-":
                problems.append(f"{where}: parts must be - for worth")
        else:
            names = [name.strip() for name in parts.split(",")]
            if any(name not in PARTS for name in names):
                problems.append(f"{where}: parts must list one or more of {', '.join(PARTS)}, "
                                f"comma-separated, for {verdict}")
            elif len(set(names)) != len(names):
                problems.append(f"{where}: parts lists a part twice")
        if not evidence.strip():
            problems.append(f"{where}: evidence is empty")
    for p in range(1, len(shown) + 1):
        if p not in first_line:
            problems.append(f"position {p}: no row")
    return problems


# ---------------------------------------------------------------- commands

def cmd_list(root, out):
    js3, _, _ = load_sets(root)
    out.write("".join(f"{p}\t{board}\t{posting_id}\n" for p, (board, posting_id) in enumerate(js3, start=1)))


def cmd_show(root, corpus, arg, out):
    js3, final, exposed = load_sets(root)
    board, posting_id = js3[position_of(arg, js3, final, exposed) - 1]
    job = find_job(root, corpus, board, posting_id)
    out.write("\n".join(show_lines(board, posting_id, job)) + "\n")


def cmd_template(root, out):
    js3, _, _ = load_sets(root)
    rows = [f"{p}\t{board}\t{posting_id}\t\t\t" for p, (board, posting_id) in enumerate(js3, start=1)]
    out.write("\n".join(["\t".join(LABEL_HEADER)] + rows) + "\n")


def cmd_check(root, path, out):
    js3, final, exposed = load_sets(root)
    try:
        text = Path(path).read_text(encoding="utf-8-sig")  # read only; a spreadsheet's BOM is allowed
    except (OSError, UnicodeDecodeError) as exc:
        raise ViewError(f"cannot read the labels file ({type(exc).__name__})") from exc  # PATH is not repeated
    problems = check_labels(text, js3, final, exposed)
    out.write("ok\n" if not problems else "\n".join(problems) + "\n")
    return 1 if problems else 0


def _read_labels(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")  # read only; a spreadsheet's BOM is allowed
    except (OSError, UnicodeDecodeError) as exc:
        raise ViewError(f"cannot read the labels file ({type(exc).__name__})") from exc  # PATH is not repeated


def cmd_final_list(root, out):
    final, _, _ = load_final_sets(root)
    out.write("".join(f"{p}\t{board}\t{posting_id}\n" for p, (board, posting_id) in enumerate(final, start=1)))


def cmd_final_show(root, corpus, arg, out):
    final, js3, exposed = load_final_sets(root)
    board, posting_id = final[final_position_of(arg, final, js3, exposed) - 1]
    job = find_job(root, corpus, board, posting_id, set_name="the final's set")
    out.write("\n".join(show_lines(board, posting_id, job)) + "\n")


def cmd_final_template(root, out):
    final, _, _ = load_final_sets(root)
    rows = [f"{p}\t{board}\t{posting_id}\t\t\t" for p, (board, posting_id) in enumerate(final, start=1)]
    out.write("\n".join(["\t".join(LABEL_HEADER)] + rows) + "\n")


def cmd_final_check(root, path, out):
    final, js3, exposed = load_final_sets(root)
    problems = check_final_labels(_read_labels(path), final, js3, exposed)
    out.write("ok\n" if not problems else "\n".join(problems) + "\n")
    return 1 if problems else 0


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    """argparse's own errors repeat the argument they reject ("invalid choice: ...",
    "unrecognized arguments: ..."), and an argument may be a posting id. This
    parser's errors repeat nothing; main prints one fixed usage line instead.
    Subparsers are made from the same class."""

    def error(self, message):
        raise _UsageError()


USAGE = "label_view.py list | show N | template | check PATH"  # unchanged: a JS3 test pins it
SETS = ("js3", "final")


def main(argv=None, root=seal_draw.JS3_ROOT, corpus=seal_draw.CORPUS, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="label_view.py", allow_abbrev=False,
                     description="Show a sealed set's postings for hand labels (FILTER.md §5): JS3's held-out "
                                 "set by default, the final's set with --set final.")
    parser.add_argument("--set", dest="which", choices=SETS, default="js3",
                        help="js3 (default): JS3's held-out set, positions 1-30; final: the final's set, "
                             "positions 1-20, after its SHA-256 check. Comes before the command.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="positions with board key and id, in rank order")
    show = sub.add_parser("show", help="one posting's board key, id, title, location and text")
    show.add_argument("position", metavar="N", help="a position from list (1-30, or 1-20 with --set final)")
    sub.add_parser("template", help="print an empty labels TSV to stdout; never writes a file")
    check = sub.add_parser("check", help="validate a filled labels file; never changes it")
    check.add_argument("path", metavar="PATH")
    try:
        args = parser.parse_args(argv)
    except _UsageError:
        err.write(f"error: not a valid command line; usage: {USAGE}\n")
        return 2
    try:
        if args.which == "final":
            if args.command == "list":
                cmd_final_list(root, out)
            elif args.command == "show":
                cmd_final_show(root, corpus, args.position, out)
            elif args.command == "template":
                cmd_final_template(root, out)
            else:
                return cmd_final_check(root, args.path, out)
        elif args.command == "list":
            cmd_list(root, out)
        elif args.command == "show":
            cmd_show(root, corpus, args.position, out)
        elif args.command == "template":
            cmd_template(root, out)
        else:
            return cmd_check(root, args.path, out)
    except ViewError as exc:
        err.write(f"error: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
