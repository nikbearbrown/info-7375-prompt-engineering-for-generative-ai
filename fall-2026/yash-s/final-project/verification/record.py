"""Runs one check and saves what it printed, with the facts needed to audit it later.

Written by Claude Code on 2026-12-19 after the independent audit (finding F6: the headline checks were printed, not
saved). It asserts nothing itself: the checks are the project's own commands, and their output is saved as printed.

    python3 -B verification/record.py NAME -- COMMAND [ARGS...]
    python3 -B verification/record.py NAME --withhold-command -- COMMAND [ARGS...]

Run from the final-project folder. It writes verification/results/<UTC time>-NAME.txt, create-only, holding:
the command (or, with --withhold-command, the statement that it was withheld: the privacy scan's command contains
the private terms it searches for), the Python that runs this recorder, the start and end times, the exit code,
the git commit (HEAD) and every uncommitted change in this folder, then the output exactly as printed, except that
the home-folder path is replaced with "~". The exit code of the check is passed through.
Python 3.9 or newer, standard library only. Git is only read (rev-parse, log, status).
"""
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # the final-project folder
RESULTS = HERE / "verification" / "results"


def git(*args):
    r = subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else f"(git {' '.join(args)} failed: {r.stderr.strip()})"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv or argv.index("--") < 1 or argv.index("--") == len(argv) - 1:
        print(__doc__, file=sys.stderr)
        return 2
    sep = argv.index("--")
    opts, command = argv[:sep], argv[sep + 1:]
    name, withhold = opts[0], "--withhold-command" in opts[1:]
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name) or set(opts[1:]) - {"--withhold-command"}:
        print("NAME must be lower-case letters, digits, dots and hyphens; the only option is --withhold-command",
              file=sys.stderr)
        return 2
    home = str(Path.home())
    started = datetime.datetime.now(datetime.timezone.utc)
    proc = subprocess.run(command, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    ended = datetime.datetime.now(datetime.timezone.utc)
    status = git("status", "--porcelain", "--", ".")
    header = [
        f"check:        {name}",
        "command:      " + ("WITHHELD: it contains the private terms it searches for" if withhold
                            else " ".join(command).replace(home, "~")),
        f"run from:     the final-project folder",
        f"recorder:     Python {sys.version.split()[0]} ({sys.executable.replace(home, '~')})",
        f"started UTC:  {started.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"ended UTC:    {ended.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"exit code:    {proc.returncode}",
        f"git HEAD:     {git('log', '-1', '--format=%H %cd', '--date=iso')}",
        "uncommitted:  " + ("none in this folder" if not status else "\n              ".join(status.splitlines())),
        "-" * 72,
    ]
    text = "\n".join(header) + "\n" + proc.stdout.replace(home, "~")
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{started.strftime('%Y%m%dT%H%M%SZ')}-{name}.txt"
    with open(path, "x", encoding="utf-8") as f:       # create-only: a saved result is never overwritten
        f.write(text)
    print(text, end="" if text.endswith("\n") else "\n")
    print(f"saved: verification/results/{path.name} (exit {proc.returncode})")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
