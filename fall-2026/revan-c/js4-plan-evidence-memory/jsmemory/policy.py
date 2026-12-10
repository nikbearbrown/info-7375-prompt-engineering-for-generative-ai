"""PLAN.md §2 permissions for JS4, enforced before any network or filesystem call.

Network: GET to the three exact JS2 board URLs only (the JS2 demonstration board is refused).
Files: read the four seeded JS2 inputs, the fictional résumé, and JS4's own folders; write evidence/js4
and runs/js4, and state/js4 only with --approve-state-write. Containment uses resolved real paths.
"""
import os
import pathlib

from jsloop.policy import PolicyDenied, check_request as _js2_check_request

SELECTION = ("klaviyo", "duolingo", "patchmypc")
WATCHERS = {"W-GH": ("klaviyo", "duolingo"), "W-LV": ("patchmypc",)}
BOARD_WATCHER = {b: w for w, boards in WATCHERS.items() for b in boards}

RESUME_PATH = "resumes/aarav-patel.json"
JS2_TRACE = "runs/js2/2026-11-10T06-33-08Z_normal.json"
SEEDED_FILES = tuple(f"evidence/js2/2026-11-10T06-33-08Z_{b}.body" for b in SELECTION)
STATE_DIR = "state/js4"
WRITE_DIRS = ("evidence/js4", "runs/js4")


def check_request(method, url):
    board = _js2_check_request(method, url, demo=False)
    if board.name not in SELECTION:
        raise PolicyDenied("selection", f"{board.name} is not one of the three JS4 boards")
    return board


def _inside(path, root):
    return path == root or path.is_relative_to(root)


class Workspace:
    """All JS4 file access goes through here. `base` is the repository root."""

    def __init__(self, base):
        self.base = pathlib.Path(os.path.realpath(base))
        self._write = [self._real(d) for d in WRITE_DIRS]
        self._state = self._real(STATE_DIR)
        self._read_files = {self._real(p) for p in (RESUME_PATH, JS2_TRACE, *SEEDED_FILES)}

    def _real(self, path):
        path = pathlib.Path(path)
        return pathlib.Path(os.path.realpath(path if path.is_absolute() else self.base / path))

    def rel(self, real_path):
        return pathlib.Path(real_path).relative_to(self.base).as_posix()

    def _require_sound_roots(self):
        for root in [*self._write, self._state, *self._read_files]:
            if not _inside(root, self.base):
                raise PolicyDenied("root-outside-repository", f"{root} resolves outside {self.base}")

    def check_read(self, path):
        self._require_sound_roots()
        real = self._real(path)
        if real in self._read_files or _inside(real, self._state) or any(_inside(real, r) for r in self._write):
            return real
        raise PolicyDenied("outside-read-roots", f"{path} is not a JS4 input or a JS4 folder")

    def read_bytes(self, path):
        return self.check_read(path).read_bytes()

    def exists(self, path):
        return self.check_read(path).exists()

    def check_write(self, path, *, approve_state_write=False):
        self._require_sound_roots()
        real = self._real(path)
        if any(_inside(real, r) for r in self._write):
            return real
        if _inside(real, self._state):
            if approve_state_write:
                return real
            raise PolicyDenied("needs-approval", f"writing {STATE_DIR}/ needs --approve-state-write")
        raise PolicyDenied("outside-write-roots", f"{path} resolves to {real}, outside {WRITE_DIRS} and {STATE_DIR}")

    def write_new(self, path, data):
        """Create a new file; never overwrite or follow a planted symlink."""
        real = self.check_write(path)
        real.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(real, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        return self.rel(real)

    def replace(self, path, data, *, approve_state_write=False):
        """Write a complete temporary file, then atomically rename it over `path`."""
        real = self.check_write(path, approve_state_write=approve_state_write)
        tmp = self.check_write(real.with_name(real.name + ".tmp"), approve_state_write=approve_state_write)
        real.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, real)
        return self.rel(real)

    def append(self, path, data, *, approve_state_write=False):
        real = self.check_write(path, approve_state_write=approve_state_write)
        real.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(real, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "ab") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        return self.rel(real)

    def unique_path(self, directory, stem, suffix):
        candidate, n = f"{directory}/{stem}{suffix}", 1
        while self._real(candidate).exists():
            candidate, n = f"{directory}/{stem}-{n}{suffix}", n + 1
        return candidate

    def list_dir(self, directory, pattern):
        real = self.check_read(directory)
        return sorted(self.rel(p) for p in real.glob(pattern)) if real.is_dir() else []
