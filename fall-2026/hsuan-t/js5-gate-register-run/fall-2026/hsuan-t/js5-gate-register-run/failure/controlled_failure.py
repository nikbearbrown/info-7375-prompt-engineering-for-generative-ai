#!/usr/bin/env python3
"""C4 controlled failure: plant the bug PREDICTION.md describes, catch it, fix it, recheck.

Usage (from the repository root):
  python fall-2026/hsuan-t/js5-gate-register-run/failure/controlled_failure.py <out> <scratch>

Never touches the real gate/screen.py or runs/: it copies the JS5 folder into <scratch>
(which must not exist yet), then
1. trigger  - switches off the location/authorization rule in the copy's gate/screen.py, runs
              run_eval.py there and points the copy's EVAL_REPORT.md at that run;
2. caught   - runs `verify_checks.py skip-rate <scratch>` (the independent check);
3. recheck  - restores the original gate/screen.py, deletes the planted run, runs run_eval.py
              again, points the report at the new run and reruns the same check.
Writes <out>/01-trigger.txt, 02-caught.txt and 03-recheck.txt. Line 1 of each is
`SEEDED <UTC time>`; line 2 of 01-trigger.txt is the last commit of failure/PREDICTION.md.
The planted run stays in <scratch>/planted-run/ and the fixed one in <scratch>/<JS5>/runs/;
tests/fixtures/controlled_failure/ holds copies of both for the replay test.
"""

import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
HERE = Path(__file__).resolve().parents[1]
# The plant: both location/authorization ifs of screen_posting become dead code.
RULES = ('    if not US_LOCATION.search(', '    if NO_SPONSORSHIP.search(')


def repo_root() -> Path:
    for folder in (HERE, *HERE.parents):
        if (folder / ".git").exists():
            return folder
    raise SystemExit("no git repository above " + str(HERE))


def stamp() -> str:
    return "SEEDED " + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(args: list[str], cwd: Path) -> tuple[int, str]:
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return result.returncode, (result.stdout + result.stderr).rstrip()


def plant(screen: Path) -> str:
    text = screen.read_text(encoding="utf-8")
    for rule in RULES:
        if rule not in text:
            raise SystemExit(f"cannot plant: {rule.strip()!r} not found in {screen}")
        text = text.replace(rule, rule.replace("    if ", "    if False and ", 1))
    screen.write_text(text, encoding="utf-8")
    return "\n".join(line for line in text.splitlines() if "if False and" in line)


def eval_run(js5: Path) -> tuple[Path, str]:
    code, out = run([sys.executable, str(js5 / "run_eval.py")], js5)
    if code != 0:
        raise SystemExit("run_eval.py failed:\n" + out)
    decisions = Path(out.split("wrote ", 1)[1].strip())
    log = (decisions.parent / "run.log").read_text(encoding="utf-8").rstrip()
    report = js5 / "EVAL_REPORT.md"
    rate = log.splitlines()[-1].rsplit("= ", 1)[1]
    text = re.sub(r"runs/eval-[0-9TZ-]+/", f"runs/{decisions.parent.name}/", report.read_text(encoding="utf-8"))
    text = re.sub(r"Skip rate:\s*\d*\.\d+", f"Skip rate: {rate}", text)
    report.write_text(text, encoding="utf-8")
    return decisions, f"$ python run_eval.py\nexit {code}\n{out}\n{log}"


def check(root: Path, js5: Path) -> str:
    code, out = run([sys.executable, str(js5 / "verify_checks.py"), "skip-rate", str(root)], root)
    return f"$ python {JS5}/verify_checks.py skip-rate <scratch>\n{out}\nexit {code}"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    out, scratch = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    root = repo_root()
    commit = run(["git", "log", "-1", "--format=%H", "--", f"{JS5}/failure/PREDICTION.md"], root)[1]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit(f"failure/PREDICTION.md is not committed: {commit!r}")
    js5 = scratch / JS5
    shutil.copytree(HERE, js5, ignore=shutil.ignore_patterns("__pycache__", "runs", "evidence", ".pytest_cache"))
    out.mkdir(parents=True, exist_ok=True)

    def save(name: str, text: str) -> None:
        # The scratch folder's absolute path (it names the machine's home folder) is not evidence.
        (out / name).write_text(text.replace(str(scratch), "<scratch>"), encoding="utf-8")

    planted = plant(js5 / "gate" / "screen.py")
    bad_run, trigger = eval_run(js5)
    save("01-trigger.txt", f"{stamp()}\n{commit}\nScratch copy of {JS5}; planted in gate/screen.py "
                           f"(location/authorization rule off):\n{planted}\n{trigger}\n")
    save("02-caught.txt", f"{stamp()}\n{check(scratch, js5)}\n")

    shutil.copy2(HERE / "gate" / "screen.py", js5 / "gate" / "screen.py")
    shutil.move(str(bad_run.parent), str(scratch / "planted-run"))
    _, rerun = eval_run(js5)
    save("03-recheck.txt", f"{stamp()}\nFix: gate/screen.py restored from the repository; planted run removed.\n"
                           f"{rerun}\n{check(scratch, js5)}\n")
    print(f"wrote {out}/01-trigger.txt, 02-caught.txt, 03-recheck.txt (scratch kept in {scratch})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
