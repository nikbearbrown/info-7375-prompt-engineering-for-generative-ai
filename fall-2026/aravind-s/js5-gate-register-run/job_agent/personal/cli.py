"""The `private` subcommand (PERSONAL.md, Commands). Every action needs --private-dir; there is no default.

    python3 -m job_agent private init                --private-dir DIR
    python3 -m job_agent private check               --private-dir DIR
    python3 -m job_agent private build-boards        --private-dir DIR --ranked FILE.md
    python3 -m job_agent private approve-boards      --private-dir DIR --by NAME --words "THE APPROVAL"
    python3 -m job_agent private import-applications --private-dir DIR --tracker FILE.xlsx
    python3 -m job_agent private run                 --private-dir DIR [--approve REASON] [--max-boards N] ...
    python3 -m job_agent private digest              --private-dir DIR [--run RUN_ID]

Only `run` reaches the network. Messages name files and counts, never the profile's values.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ..errors import BrokenInput
from ..errors import Refused
from . import applications, boards, leaks, limits, privacy, profile
from . import run as run_mod

README = """This folder holds real job-search data for the job-search agent's private mode (P1).
It must stay outside every git repository, and nothing in it is ever committed or shared.
PERSONAL.md in the agent's repo describes each file. Deleting this folder deletes everything private mode knows.
"""


def add_parser(commands) -> None:
    private = commands.add_parser("private", help="private mode (PERSONAL.md): your real profile, from a folder "
                                                  "outside the repo named with --private-dir")
    actions = private.add_subparsers(dest="action", required=True)

    def action(name, text):
        parser = actions.add_parser(name, help=text)
        parser.add_argument("--private-dir", required=True,
                            help="the private folder, outside this repo and outside git (no default)")
        return parser

    action("init", "create the private folder and its subfolders")
    action("check", "check the profile, the board list and its approval, the newest import, and that the repo "
                    "holds none of the private folder; fetch nothing")
    build = action("build-boards", "draft boards.json from your ranked list of openings (no approval yet)")
    build.add_argument("--ranked", type=Path, required=True, help="the ranked list (Markdown), only read")
    approve = action("approve-boards", "record your approval of exactly the boards now in boards.json")
    approve.add_argument("--by", required=True, help="who approves")
    approve.add_argument("--words", required=True, help="the words of the approval, as given")
    imported = action("import-applications", "import past applications from the tracker (.xlsx, only read)")
    imported.add_argument("--tracker", type=Path, required=True)
    one = action("run", "one private run over your boards, then the morning digest (network)")
    one.add_argument("--approve", metavar="REASON", help="approve replacing a board's state (GATE.md); "
                                                         "the reason goes into the trace")
    for name in ("boards", "requests", "seconds"):
        one.add_argument(f"--max-{name}", type=int, help="lower this budget for one run (raising it is refused)")
    show = action("digest", "print the newest private run's digest (or --run RUN_ID)")
    show.add_argument("--run", dest="run_id")


def main(args, say=print) -> int:
    if args.action == "init":
        folder = privacy.open_private_dir(args.private_dir, create=True)
        for name in (privacy.IMPORTS, privacy.STATE, privacy.RUNS):
            (folder.root / name).mkdir(exist_ok=True)
        note = folder.root / "README.txt"
        if not note.exists():
            note.write_text(README, encoding="utf-8")
        say(f"private folder ready: {folder.root} (put profile.json there; PERSONAL.md says what goes in it)")
        return 0
    folder = privacy.open_private_dir(args.private_dir)
    if args.action == "check":
        return _check(folder, say)
    if args.action == "build-boards":
        draft = boards.draft_from_ranked(Path(args.ranked).read_text(encoding="utf-8"))
        target = boards.write_draft(folder, draft, source=Path(args.ranked).name)
        counts = ", ".join(f"{n} {s}" for s, n in draft["by_system"].items())
        say(f"drafted {len(draft['boards'])} boards ({counts}) from {draft['rows_with_links']} ranked rows; "
            f"{len(draft['set_aside'])} names set aside; written to {target.name}, not yet approved")
        return 0
    if args.action == "approve-boards":
        approval = boards.approve(folder, by=args.by, words=args.words)
        say(f"approved {approval['boards']} boards on {approval['on']} (fingerprint {approval['fingerprint'][:12]})")
        return 0
    if args.action == "import-applications":
        data = applications.read_tracker(args.tracker)
        target = applications.write_import(folder, data)
        dated = sum(1 for r in data["applied"] if r["applied_on"])
        say(f"imported {len(data['applied'])} applications ({dated} with a date) from {data['rows_read']} rows "
            f"into imports/{target.name}; the tracker was only read")
        return 0
    if args.action == "digest":
        say(run_mod.latest_digest(folder, args.run_id).read_text(encoding="utf-8"))
        return 0
    budgets = limits.budgets().lowered(boards=args.max_boards, requests=args.max_requests, seconds=args.max_seconds)
    data = run_mod.run(folder, budgets=budgets, approve=args.approve or None, say=say)
    return data["exit_code"]


def _check(folder, say) -> int:
    files = folder.files()
    loaded = profile.load(files.check_read(folder.profile))
    listed = boards.load(files.check_read(folder.boards))
    path, imported = applications.newest(folder, files)
    if not isinstance(loaded, dict):
        raise BrokenInput("the private profile did not load")
    say(f"profile.json: a valid private profile ({len(loaded['preferences']['title_includes'])} role words, "
        f"{len(loaded['preferences']['cities'])} cities)")
    say(f"boards.json: {len(listed['boards'])} boards, approved on {listed['approval']['on']}")
    say(f"applications: {len(imported['applied'])} in {path.name}" if imported else "applications: none imported yet")
    problems = leaks.scan(privacy.REPO, folder)
    if problems:
        for problem in problems:
            say(f"PRIVACY: {problem}")
        raise Refused(f"refused: the repo holds {len(problems)} piece(s) of the private folder; remove them first")
    say(f"privacy: no file in the repo holds the private marker, a copy of a private file, or a private posting link")
    return 0
