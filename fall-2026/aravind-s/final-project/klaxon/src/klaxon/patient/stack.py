"""The local Docker Compose stack, driven from Python. The live demo and the end-to-end tests use it.

Every command acts only on this repo's own Compose project ("klaxon") on this
Mac's Docker: the compose file and project name are always passed explicitly,
environment variables that could point docker somewhere else are dropped, and
up() and reset() refuse to run unless docker talks to a local socket. reset()
deletes the stack's data, which is synthetic.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]  # src/klaxon/patient/stack.py -> the repo root
COMPOSE_FILE = REPO / "compose.yaml"
PROJECT = "klaxon"
# Any of these could aim docker or compose at another host, file or project.
FOREIGN_TARGETS = ("DOCKER_HOST", "DOCKER_CONTEXT", "COMPOSE_FILE", "COMPOSE_PROJECT_NAME", "COMPOSE_PROFILES")


class StackError(RuntimeError):
    def __init__(self, message: str, stderr: str = "") -> None:
        super().__init__(message)
        self.stderr = stderr  # docker's own words, for a caller that must not show the command line (it has paths)


def docker() -> str:
    found = shutil.which("docker")
    if found:
        return found
    desktop = Path.home() / ".docker" / "bin" / "docker"  # where Docker Desktop puts it for a user install
    if desktop.exists():
        return str(desktop)
    raise StackError("docker not found: is Docker Desktop installed and running?")


def _env(binary: str) -> dict[str, str]:
    return {name: value for name, value in os.environ.items() if name not in FOREIGN_TARGETS} | {
        "DOCKER_CLI_HINTS": "false",
        # Docker calls its credential helper by name, so its folder must be on PATH too.
        "PATH": f"{Path(binary).parent}{os.pathsep}{os.environ.get('PATH', '')}",
    }


def _run(args: list[str], env: dict[str, str] | None = None, timeout: float = 600) -> str:
    binary = docker()
    done = subprocess.run(
        [binary, *args], cwd=REPO, env=_env(binary) | (env or {}), capture_output=True, text=True, timeout=timeout
    )
    if done.returncode != 0:
        raise StackError(
            f"docker {' '.join(args)} failed ({done.returncode}): {done.stderr.strip()[-2000:]}", stderr=done.stderr
        )
    return done.stdout


def _target() -> list[str]:
    return ["--file", str(COMPOSE_FILE), "--project-name", PROJECT, "--project-directory", str(REPO)]


def compose(*args: str, env: dict[str, str] | None = None, timeout: float = 600) -> str:
    return _run(["compose", *_target(), *args], env=env, timeout=timeout)


NETWORK = f"{PROJECT}_default"  # the network Compose makes for the project: compose.yaml names none of its own


def docker_process(*args: str, stdout: object = subprocess.PIPE, stderr: object = subprocess.PIPE) -> subprocess.Popen:
    """Start one docker command, and leave it running, with a pipe to its standard input (week 9, item 4: the
    injector, fed one record a line). The same docker and environment as compose(), after the same check that docker
    talks to this Mac."""
    ensure_local()
    binary = docker()
    return subprocess.Popen(
        [binary, *args],
        cwd=REPO,
        env=_env(binary),
        stdin=subprocess.PIPE,
        stdout=stdout,
        stderr=stderr,
        text=True,
    )


def ensure_local(timeout: float = 600) -> None:
    """Refuse unless docker's current endpoint is a socket on this machine (Docker Desktop's is)."""
    endpoint = _run(["context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], timeout=timeout).strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise StackError(f"refusing: docker points at {endpoint!r}, not this machine")


def reset() -> None:
    """Stop the stack and delete its volumes: the next up() starts from empty books."""
    ensure_local()
    compose("down", "--volumes", "--remove-orphans")


def up(handler: str = "idempotent", confirmer: str = "by_our_id") -> None:
    """Build, start, and wait until every service reports healthy."""
    ensure_local()
    settings = {"LEDGER_HANDLER": handler, "CONFIRMER_HANDLER": confirmer}
    # The known-bad "retry forever" setting only ever comes from a fault (klaxon.faults), and the payments API without
    # its circuit breaker only from a deploy (klaxon.patient.deploys): never from a stray variable. The same for the
    # bad deploys of faults 4 to 6 (week 4).
    settings |= {"LEDGER_BAD_EVENTS": "dead_letter", "CONFIRMER_BAD_EVENTS": "dead_letter", "PROVIDER_BREAKER": "on"}
    settings |= {"CHARGE_AMOUNT_UNIT": "cents", "REFUND_CONNECTION": "returned", "WEBHOOK_SECRET_VERSION": "v1"}
    settings |= {"API_LOG_LEVEL": "info"}  # debug only ever comes from a deploy: the held-out fault 2's decoy
    compose("up", "--detach", "--build", "--wait", env=settings)


def start_container(service: str) -> None:
    """Start one stopped service's container, without Compose also starting what it depends on."""
    container = compose("ps", "--all", "--quiet", service).strip()
    if not container:
        raise StackError(f"{service} has no container (make up)")
    _run(["start", container])


def container_env(service: str) -> dict[str, str]:
    """The environment a running service's container actually has (not what compose.yaml says)."""
    container = compose("ps", "--quiet", service).strip()
    if not container:
        raise StackError(f"{service} is not running (make up)")
    pairs = json.loads(_run(["inspect", "--format", "{{json .Config.Env}}", container]))
    return dict(pair.split("=", 1) for pair in pairs)


def containers(timeout: float = 600) -> list[dict]:
    """Every container of the project, running or not, as `docker compose ps` describes it. Reads only."""
    text = compose("ps", "--all", "--format", "json", timeout=timeout).strip()
    if not text:
        return []
    # Compose prints a JSON array in some versions and one JSON object per line in others.
    return json.loads(text) if text.startswith("[") else [json.loads(line) for line in text.splitlines() if line]


def inspect(*container_ids: str, timeout: float = 600) -> list[dict]:
    """`docker inspect` of these containers. Reads only. Their environment holds passwords: never pass it on whole."""
    if not container_ids:
        return []
    # Containers only, and ids after "--": an id can never be read as an option or name another kind of object.
    return json.loads(_run(["inspect", "--type", "container", "--", *container_ids], timeout=timeout))


def describe() -> dict:
    """Versions and images, for evidence files."""
    version = json.loads(_run(["version", "--format", "{{json .}}"]))
    return {
        "docker_client": version.get("Client", {}).get("Version"),
        "docker_server": (version.get("Server") or {}).get("Version"),
        "compose": compose("version", "--short").strip(),
        "images": [
            {
                "service": image.get("ContainerName"),
                "image": f"{image.get('Repository')}:{image.get('Tag')}",
                "id": image.get("ID"),
            }
            for image in json.loads(compose("images", "--format", "json") or "[]")
        ],
    }
