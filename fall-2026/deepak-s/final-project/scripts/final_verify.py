"""make final-verify: every check this packet says can be rerun, offline, in order, with one raw
log per step in packet/evidence/raw/ and one summary table. Spec: packet/artifact.md.

    make final-verify       # or: python3 scripts/final_verify.py

Steps: make check; make eval (it runs make demo-sheets first on a fresh clone); make heldout
(the frozen deterministic held-out cases; the live held-out questions are not run); the four e2e
scripts when Google Chrome is installed, else skipped; the course packet validator on packet/;
the draft guard (no packet document may still start with the DRAFT line); the link checker. Every step runs even after a failure. LIVE is unset and UV_OFFLINE=1 is set
for each. Exit 1 when any step fails; a skipped step is not a failure."""

from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redact import header, redact  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "packet" / "evidence" / "raw"
E2E = ("plan_e2e", "fix_e2e", "ask_e2e", "explore_e2e")
CHROME_PATHS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",)
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chrome")
DRAFT_LINE = "DRAFT, not final"  # the first line of a packet document that is not final yet
DRAFTS = (
    "import sys; sys.path.insert(0, 'scripts'); import final_verify as f; "
    "sys.exit(f.drafts_main())"
)
VALIDATE = (
    "import json, sys; sys.path.insert(0, 'scripts'); import course_packet_validator as v; "
    "r = v.validate_packet('packet'); print(json.dumps(r, indent=2)); "
    "sys.exit(0 if r['structurally_complete'] else 1)"
)


@dataclass(frozen=True)
class Step:
    slug: str  # in the log's file name
    name: str  # in the summary table
    command: tuple[str, ...]
    needs_chrome: bool = False


@dataclass(frozen=True)
class Outcome:
    step: Step
    result: str  # pass, FAIL or skipped
    seconds: float
    log: Path | None
    note: str = ""


def steps() -> list[Step]:
    out = [
        Step("make-check", "make check", ("make", "-s", "check")),
        Step("make-eval", "make eval", ("make", "-s", "eval")),
        Step("make-heldout", "make heldout", ("make", "-s", "heldout")),
    ]
    out += [Step(n, n, ("uv", "run", f"apps/web/e2e/{n}.py"), needs_chrome=True) for n in E2E]
    out += [
        Step("packet-validator", "course packet validator", (sys.executable, "-c", VALIDATE)),
        Step("packet-drafts", "draft guard", (sys.executable, "-c", DRAFTS)),
        Step("links", "link checker", (sys.executable, "scripts/check_links.py")),
    ]
    return out


def drafts(packet: Path) -> list[str]:
    """The ten packet documents (the course validator's names) whose first line is still the
    DRAFT line. A missing document is the validator's to report, not this check's."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from course_packet_validator import ARTIFACTS  # noqa: PLC0415

    out = []
    for name in ARTIFACTS:
        path = packet / f"{name}.md"
        if path.is_file():
            lines = path.read_text(encoding="utf-8").splitlines()
            if lines and lines[0].startswith(DRAFT_LINE):
                out.append(f"{name}.md")
    return out


def drafts_main() -> int:
    found = drafts(ROOT / "packet")
    if not found:
        print("No packet document starts with the DRAFT line.")
        return 0
    print(f'Packet documents still marked "{DRAFT_LINE}": {len(found)}')
    for name in found:
        print(f"  packet/{name}")
    return 1


def chrome() -> str | None:
    """The installed Google Chrome the e2e scripts launch (Playwright channel "chrome")."""
    for path in CHROME_PATHS:
        if Path(path).exists():
            return path
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    return None


def revision(root: Path) -> str:
    """The short commit, with -dirty when the working tree has uncommitted changes."""
    git = ("git", "-C", str(root))
    short = subprocess.run((*git, "rev-parse", "--short", "HEAD"), capture_output=True, text=True)
    status = subprocess.run((*git, "status", "--porcelain"), capture_output=True, text=True)
    rev = short.stdout.strip() or "nogit"
    return f"{rev}-dirty" if status.stdout.strip() else rev


def environment() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "LIVE"}
    env["UV_OFFLINE"] = "1"
    return env


def write_log(path: Path, day: str, step: Step, status: int, seconds: float, output: str) -> None:
    """The step's raw log, redacted: home path, host names, LAN addresses (scripts/redact.py)."""
    head = [
        header(day),
        f"make final-verify, step: {step.name}. Command: {' '.join(step.command)}",
        f"Exit status: {status}. Seconds: {seconds:.1f}.",
        "",
    ]
    path.write_text(redact("\n".join(head) + output), encoding="utf-8")


def run(
    todo: list[Step], root: Path, out: Path, day: str, rev: str, browser: str | None
) -> list[Outcome]:
    out.mkdir(parents=True, exist_ok=True)
    done: list[Outcome] = []
    for step in todo:
        if step.needs_chrome and browser is None:
            done.append(Outcome(step, "skipped", 0.0, None, "Google Chrome not found"))
            print(f"[final-verify] {step.name}: skipped, Google Chrome not found", flush=True)
            continue
        print(f"[final-verify] {step.name} ...", flush=True)
        t0 = time.perf_counter()
        r = subprocess.run(
            step.command,
            cwd=root,
            env=environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        seconds = time.perf_counter() - t0
        log = out / f"{day}-{rev}-final-verify-{step.slug}.txt"
        write_log(log, day, step, r.returncode, seconds, r.stdout)
        result = "pass" if r.returncode == 0 else "FAIL"
        done.append(Outcome(step, result, seconds, log))
        print(f"[final-verify] {step.name}: {result} ({seconds:.0f} s)", flush=True)
    return done


def table(done: list[Outcome], root: Path, day: str, rev: str) -> str:
    lines = [
        f"make final-verify on {day}, commit {rev}.",
        "",
        "| Step | Result | Seconds | Log |",
        "|---|---|---|---|",
    ]
    for o in done:
        log = o.log.relative_to(root).as_posix() if o.log else o.note
        lines.append(f"| {o.step.name} | {o.result} | {o.seconds:.0f} | {log} |")
    failed = [o.step.name for o in done if o.result == "FAIL"]
    lines += ["", f"Failed: {', '.join(failed)}." if failed else "Every step passed or was skipped."]
    return "\n".join(lines) + "\n"


def main() -> int:
    day = dt.date.today().isoformat()
    rev = revision(ROOT)
    done = run(steps(), ROOT, RAW, day, rev, chrome())
    summary = table(done, ROOT, day, rev)
    path = RAW / f"{day}-{rev}-final-verify-summary.txt"
    path.write_text(redact(f"{header(day)}\n{summary}"), "utf-8")
    print()
    print(summary, end="")
    return 1 if any(o.result == "FAIL" for o in done) else 0


if __name__ == "__main__":
    sys.exit(main())
