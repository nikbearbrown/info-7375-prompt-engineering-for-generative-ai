"""The JS4 supervisor: the only entry point that may start a memory writer (PLAN.md v0.2 s4).

    python -m agent.supervisor import --source DIR [--out out]
    python -m agent.supervisor live   --config config/boards.json [--out out]

1. Acquire <out>/.js4-root.lock with a NONBLOCKING exclusive flock. If another supervisor holds
   it, refuse at once (exit 5): no child, no network, no memory read or write.
2. Write a fresh random token into the lock file and launch the child (agent.importer or
   agent.controller) with that token in its environment. The lock descriptor is not
   inherited by the child, so killing the child cannot release the parent's lock.
3. Request a stop (SIGTERM) at 115 s; SIGKILL at 120 s if the child is still running; then
   wait for the child's exit to be confirmed.
4. Cleanup while still holding the lock: write supervisor/<run-id>.json, and if the child was
   killed or ended without its normal result, an incomplete-run record. Memory is only
   checked (read-only), never repaired; an inconsistency is reported for inspection.
5. Release the lock.

Exit: the child's exit code; 5 if the root lock is held by another supervisor; 6 if the child
was killed or did not finalize (incomplete-run record written). The 115/120 s values are the
PLAN limits; tests pass smaller values to the Python API only, never through the CLI.
"""

import argparse
import errno
import fcntl
import json
import os
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

from . import PROJECT_DIR, js4io, js4limits as L
from .js4trace import utc_now
from .memory import MemoryError_, MemoryInconsistent, MemoryStore

LOCK_NAME = ".js4-root.lock"
TOKEN_ENV = "JS4_SUPERVISOR_TOKEN"
EXIT_LOCKED = 5
EXIT_KILLED = 6
NORMAL_CHILD_EXITS = (0, 2, 3, 4)


class RootLocked(Exception):
    pass


class SupervisorMissing(MemoryError_):
    pass


def _lock_path(root: Path) -> Path:
    return Path(root) / LOCK_NAME


class RootLock:
    def __init__(self, root):
        self.root = js4io.resolve_root(root)
        self.path = _lock_path(self.root)
        self.fd = None
        self.token = None

    def acquire(self, info: dict) -> None:
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | os.O_CLOEXEC, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as err:
            os.close(fd)
            if err.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
                raise RootLocked(f"output root {self.root} is locked by another supervisor") from None
            raise
        self.fd = fd
        self.token = secrets.token_hex(16)
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, (json.dumps({**info, "pid": os.getpid(), "token": self.token}) + "\n").encode())
        os.fsync(fd)

    def release(self) -> None:
        if self.fd is not None:
            os.ftruncate(self.fd, 0)
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            self.fd = None


def lock_is_held_with(root: Path, token: str) -> bool:
    """True if some process holds the root lock AND the lock file carries this token."""
    path = _lock_path(root)
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | os.O_CLOEXEC)
    except OSError:
        return False
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError:
            held = True
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
            held = False
        data = os.read(fd, 4096)
    finally:
        os.close(fd)
    try:
        return held and json.loads(data).get("token") == token
    except (ValueError, AttributeError):
        return False


def require_supervisor(root: Path) -> None:
    token = os.environ.get(TOKEN_ENV)
    if not token or not lock_is_held_with(root, token):
        raise SupervisorMissing("not launched by a supervisor holding this output root's lock; "
                                "use `python -m agent.supervisor ...`")


def lock_guard(root: Path):
    token = os.environ.get(TOKEN_ENV)

    def guard():
        if not token or not lock_is_held_with(root, token):
            raise SupervisorMissing("the supervisor's output-root lock is no longer held; memory write refused")
    return guard


def supervise(kind: str, root, child_args: list[str], *, run_id: str, stop_after=L.NETWORK_STOP_SECONDS,
              kill_after=L.RUN_SECONDS, hooks=None, clock=time.monotonic, poll=0.05, python=sys.executable) -> dict:
    """Run one supervised child. Returns the supervisor record (also written under the root)."""
    hooks = hooks or {}
    lock = RootLock(root)
    start = clock()
    record = {"kind": kind, "run_id": run_id, "root": str(lock.root), "started_at": utc_now(),
              "stop_after_s": stop_after, "kill_after_s": kill_after, "events": []}

    def note(event, **kw):
        record["events"].append({"elapsed_s": round(clock() - start, 3), "at": utc_now(), "event": event, **kw})

    try:
        lock.acquire({"kind": kind, "run_id": run_id, "acquired_at": utc_now()})
    except RootLocked as err:
        record.update(exit_code=EXIT_LOCKED, refused=str(err))
        return record
    try:
        note("lock-acquired", lock=LOCK_NAME)
        if "locked" in hooks:
            hooks["locked"](record)
        module = {"import": "agent.importer", "live": "agent.controller"}[kind]
        env = {**os.environ, TOKEN_ENV: lock.token}
        child = subprocess.Popen([python, "-m", module, *child_args], cwd=PROJECT_DIR, env=env, close_fds=True)
        note("child-started", pid=child.pid, module=module, args=child_args)
        if "child_started" in hooks:
            hooks["child_started"](record, child)
        stop_sent = kill_sent = False
        while child.poll() is None:
            elapsed = clock() - start
            if not stop_sent and elapsed >= stop_after:
                child.send_signal(signal.SIGTERM)
                stop_sent = True
                note("stop-requested", signal="SIGTERM")
            if not kill_sent and elapsed >= kill_after:
                child.kill()
                kill_sent = True
                note("forced-kill", signal="SIGKILL")
            time.sleep(poll)
        code = child.wait()
        note("child-exited", returncode=code)
        record["child_returncode"] = code
        if "child_exited" in hooks:
            hooks["child_exited"](record)

        # ---- cleanup, still holding the lock ----
        normal = not kill_sent and code in NORMAL_CHILD_EXITS
        try:
            version = MemoryStore(lock.root).startup_check()
            record["memory_check"] = {"result": "consistent", "version": version}
        except (MemoryInconsistent, OSError, ValueError) as err:
            record["memory_check"] = {"result": "INCONSISTENT - writes stop for inspection", "error": str(err)}
        if not normal:
            incomplete = {"run_id": run_id, "kind": kind, "termination": "SIGKILL" if kill_sent else f"exit {code}",
                          "returncode": code, "stop_requested": stop_sent, "forced_kill": kill_sent,
                          "elapsed_s": round(clock() - start, 3), "memory_check": record["memory_check"],
                          "artifacts": _artifacts(lock.root, run_id),
                          "note": "No success is claimed and memory was not repaired."}
            js4io.write(lock.root, f"supervisor/{run_id}.incomplete-run.json",
                        (json.dumps(incomplete, indent=2) + "\n").encode())
            record["incomplete_record"] = f"supervisor/{run_id}.incomplete-run.json"
        record["exit_code"] = code if normal else EXIT_KILLED
        if "cleanup" in hooks:
            hooks["cleanup"](record)
        note("cleanup-done")
        js4io.write(lock.root, f"supervisor/{run_id}.json", (json.dumps(record, indent=2) + "\n").encode())
        return record
    finally:
        lock.release()
        if "released" in hooks:
            hooks["released"](record)


def _artifacts(root: Path, run_id: str) -> list[str]:
    run_dir = root / "runs" / run_id
    if not run_dir.exists():
        return []
    return sorted(str(p.relative_to(root)) for p in run_dir.rglob("*") if p.is_file())


def main(argv=None) -> int:
    from .controller import new_run_id
    p = argparse.ArgumentParser(prog="python -m agent.supervisor", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="kind", required=True)
    imp = sub.add_parser("import", help="import a JS3 run as memory v1 (no network)")
    imp.add_argument("--source", type=Path, required=True)
    imp.add_argument("--out", type=Path, default=PROJECT_DIR / "out")
    live = sub.add_parser("live", help="run the two watchers once")
    live.add_argument("--config", type=Path, required=True)
    live.add_argument("--out", type=Path, default=PROJECT_DIR / "out")
    live.add_argument("--offline-fixtures", type=Path, default=None,
                      help="SYNTHETIC offline mode (no sockets): answer from this fixture manifest")
    args = p.parse_args(argv)
    run_id = new_run_id()
    out = js4io.resolve_root(args.out)
    if args.kind == "import":
        run_id = run_id.replace("run-", "import-", 1)
        child = ["--source", str(Path(args.source).resolve()), "--out", str(out), "--import-id", run_id]
    else:
        child = ["--config", str(Path(args.config).resolve()), "--out", str(out), "--run-id", run_id]
        if args.offline_fixtures is not None:
            child += ["--offline-fixtures", str(Path(args.offline_fixtures).resolve())]
    record = supervise(args.kind, out, child, run_id=run_id)
    if record.get("refused"):
        print(f"refused (exit {EXIT_LOCKED}): {record['refused']}; nothing was started", file=sys.stderr)
    else:
        print(f"supervisor: {args.kind} {run_id} child exit {record.get('child_returncode')}; "
              f"supervisor exit {record['exit_code']}; memory {record['memory_check']}; "
              f"record: {out}/supervisor/{run_id}.json")
    return record["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
