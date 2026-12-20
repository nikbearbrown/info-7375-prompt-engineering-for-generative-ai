"""The sandbox: one throwaway container per README run (Lavanya R's choice A,
notes/2026-12-15-container-decision.md).

Safety (Lavanya R's October brief, section 6): no host folders mounted, no host environment
passed in, no network unless a fixture network is named, the container is deleted when
the run ends, even after a crash. Steps run one after another inside it; files, the
current directory and exported variables carry over, as they would for a person typing
the README into one terminal.
"""
import json
import shlex
import subprocess
import time
from typing import Optional

from .receipt import Receipt

LABEL = "readme-checker=1"
STATE = "/tmp/.readme-checker"


class SandboxError(RuntimeError):
    """The sandbox could not be created or used."""


def _cap(text: str, limit: int):
    if len(text) <= limit:
        return text, False
    head = limit // 5
    tail = limit - head
    cut = len(text) - head - tail
    return f"{text[:head]}\n[... {cut} characters cut by the runner ...]\n{text[-tail:]}", True


class Sandbox:
    MAX_OUTPUT_CHARS = 20_000
    DEFAULT_TIMEOUT_S = 300

    def __init__(self, image: str, network: Optional[str] = None, workdir: str = "/work",
                 env: Optional[dict] = None):
        self.image = image
        self.env = dict(env or {})  # set by the runner and shown at the gate; never copied from the host
        self.network = network or "none"
        self.workdir = workdir
        self.container_id: Optional[str] = None

    def __enter__(self):
        cmd = [
            "docker", "run", "-d", "--pull", "never", "--init",
            "--label", LABEL,
            "--network", self.network,
            "--memory", "1g", "--pids-limit", "512",
            "--security-opt", "no-new-privileges",
            "--env", "HOME=/root",
            *[a for k, v in sorted(self.env.items()) for a in ("--env", f"{k}={v}")],
            "--workdir", self.workdir,
            "--entrypoint", "sleep",
            self.image, "infinity",
        ]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            raise SandboxError(
                f"could not start a container from {self.image!r}: {p.stderr.strip()} "
                f"(prepare it once with: docker pull {self.image})")
        self.container_id = p.stdout.strip()
        self._exec(f"mkdir -p {self.workdir} {STATE} && echo {self.workdir} > {STATE}/cwd", 30)
        return self

    def __exit__(self, *exc):
        if self.container_id:
            subprocess.run(["docker", "rm", "-f", self.container_id], capture_output=True)
            self.container_id = None
        return False

    def copy_in(self, folder: str) -> None:
        """Copy a trusted fixture folder's contents into the workdir (a copy, not a mount)."""
        p = subprocess.run(["docker", "cp", f"{folder.rstrip('/')}/.", f"{self.container_id}:{self.workdir}"],
                           capture_output=True, text=True)
        if p.returncode != 0:
            raise SandboxError(f"could not copy {folder} into the sandbox: {p.stderr.strip()}")

    def inspect(self) -> dict:
        p = subprocess.run(["docker", "inspect", self.container_id],
                           capture_output=True, text=True, check=True)
        return json.loads(p.stdout)[0]

    def _exec(self, script: str, timeout_s: float):
        return subprocess.run(["docker", "exec", self.container_id, "bash", "-c", script],
                              capture_output=True, text=True, timeout=timeout_s,
                              errors="replace")

    MAX_LISTED_FILES = 200

    def list_files(self) -> dict:
        """The project's files (paths relative to the workdir) and the step's current
        directory, read inside the container. Used only for failed steps (d04 fix)."""
        if not self.container_id:
            raise SandboxError("sandbox is not running")
        n = self.MAX_LISTED_FILES
        p = self._exec(f'cat {STATE}/cwd; cd {self.workdir} && '
                       f'find . -path ./.git -prune -o -type f -print | sed "s|^\\./||" | LC_ALL=C sort | head -n {n + 1}', 60)
        lines = [l for l in p.stdout.splitlines() if l.strip()]
        cwd, paths = (lines[0] if lines else self.workdir), lines[1:]
        return {"cwd": cwd, "paths": paths[:n], "truncated": len(paths) > n}

    def run(self, command: str, readme_line: Optional[int] = None,
            timeout_s: float = DEFAULT_TIMEOUT_S) -> Receipt:
        if not self.container_id:
            raise SandboxError("sandbox is not running")
        inner = (
            f'cd "$(cat {STATE}/cwd)" 2>/dev/null || cd {self.workdir}\n'
            f'[ -f {STATE}/env ] && . {STATE}/env\n'
            f'{command}\n'
            f'__rc=$?; pwd > {STATE}/cwd; export -p > {STATE}/env; exit $__rc\n'
        )
        outer = f"timeout --kill-after=5 {int(timeout_s)} bash -c {shlex.quote(inner)}"
        start = time.monotonic()
        try:
            p = self._exec(outer, timeout_s + 30)
            code, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            code = 124
            out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            err = (e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        took = time.monotonic() - start
        timed_out = code in (124, 137) and took >= timeout_s - 0.5
        out, t1 = _cap(out, self.MAX_OUTPUT_CHARS)
        err, t2 = _cap(err, self.MAX_OUTPUT_CHARS)
        return Receipt(command=command, readme_line=readme_line, exit_code=code,
                       stdout=out, stderr=err, duration_s=round(took, 2),
                       timed_out=timed_out, output_truncated=t1 or t2)
