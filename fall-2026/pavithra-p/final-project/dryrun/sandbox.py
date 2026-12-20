"""Run one argv in a locked-down container on a copy of the workspace (PLAN.md S4, A6, A8, A12).

No shell: the argv runs directly. No network, read-only root, non-root user, no capabilities,
process, memory and CPU limits, only the copy mounted. The image is pinned by digest.
"""
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "alpine@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc"
OUTPUT_LIMIT = 4096


@dataclass
class RunResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool

    def as_dict(self):
        return {"exit_code": self.exit_code, "stdout": self.stdout, "stderr": self.stderr, "timed_out": self.timed_out}


def docker_available():
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class DockerSandbox:
    def __init__(self, timeout=20, image=IMAGE):
        self.timeout = timeout
        self.image = image

    def command_line(self, argv, workdir, name):
        return ["docker", "run", "--rm", "--name", name,
                "--network", "none", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--user", "1000:1000",
                "--pids-limit", "64", "--memory", "128m", "--cpus", "1",
                "-v", f"{Path(workdir).resolve()}:/work", "-w", "/work",
                self.image, *argv]

    def run(self, argv, workdir):
        name = "dryrun-" + uuid.uuid4().hex[:12]
        try:
            p = subprocess.run(self.command_line(argv, workdir, name), capture_output=True, text=True,
                               timeout=self.timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=30)
            return RunResult(exit_code=-9, stdout="", stderr=f"timed out after {self.timeout} s; container killed",
                             timed_out=True)
        return RunResult(p.returncode, p.stdout[:OUTPUT_LIMIT], p.stderr[:OUTPUT_LIMIT], False)


class FakeSandbox:
    """For offline tests only: a Python function stands in for the container. Labelled 'fake' everywhere."""
    image = "fake"

    def __init__(self, effect):
        self.effect = effect

    def run(self, argv, workdir):
        return self.effect(Path(workdir), list(argv))
