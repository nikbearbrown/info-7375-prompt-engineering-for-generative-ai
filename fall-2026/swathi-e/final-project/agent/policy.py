# Adapted by Claude Code (Opus 5.5) on 2026-12-17 from JS4 agent/policy.py (branch js4-plan-evidence-memory-swathi-e,
# commit 07bf7f9a; see PROVENANCE.md) to packet/PLAN.md sections 3, 4, 8 and 9, packet/ACTION-SURFACE.md
# sections 1, 2, 4 and 6, and tests/test_policy.py (commit 53609c5d).
"""Permission policy: execution mode, read and write boundaries, dataset hashes, budgets and runtime.

Reused from JS4: PolicyError / BudgetExceeded / RunTimeExceeded, integer limit validation, the injectable
monotonic clock read once at construction, the "exactly the limit is allowed" time rule, counting only
authorized operations, and resolved-path write checks. Removed: HTTP hosts, terms-of-use gate, fetch and
retry, request prioritization (the final project has no HTTP tool; Claude is reached only through model.py).
"""

import copy
import hashlib
import os
import pathlib
import time

MODES = ("replay", "live")
PLAN_LIMITS = {"employers_per_run": 40, "tool_calls_per_employer": 10, "tool_calls_per_run": 400,
               "model_calls_per_employer": 2, "model_calls_per_run": 80, "runtime_seconds": 1800}
RUN_SUBDIRS = ("state", "evidence", "review", "receipts", "logs")
SEALED_SUBDIR = "evidence"  # append-only: an existing file is sealed (ACTION-SURFACE section 2)


class PolicyError(Exception):
    """The operation is refused before it happens."""


class BudgetExceeded(PolicyError):
    """The operation would pass a PLAN.md section 3 limit."""


class RunTimeExceeded(PolicyError):
    """Elapsed active runtime is above runtime_seconds."""


def _check_limits(limits):
    """PLAN_LIMITS with the overrides applied; overrides may only lower a limit."""
    merged = dict(PLAN_LIMITS)
    for key, value in (limits or {}).items():
        if key not in PLAN_LIMITS:
            raise PolicyError(f"unknown limit {key!r}")
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= PLAN_LIMITS[key]:
            raise PolicyError(f"limit {key!r} must be an integer from 0 to {PLAN_LIMITS[key]}, not {value!r}")
        merged[key] = value
    return merged


def _new_usage():
    return {"employers": 0, "tool_calls": {"total": 0, "by_employer": {}},
            "model_calls": {"total": 0, "by_employer": {}}, "elapsed_seconds": 0.0}


class Policy:
    """mode: "replay" or "live"; run_dir: runs/<run_id>/; read_paths: files or folders that may be read.

    live: the owner's explicit --live flag (section 8.9). limits: lower overrides of PLAN_LIMITS. usage: the
    usage() of an earlier session, continued on resume (section 3). clock: monotonic seconds function.
    """

    def __init__(self, mode, run_dir, read_paths, live=False, limits=None, usage=None, clock=None):
        if mode not in MODES:
            raise PolicyError(f"unknown mode: {mode!r}")
        if mode == "live" and live is not True:
            raise PolicyError("live mode needs the owner's explicit --live flag")
        self.mode = mode
        self.run_dir_given = pathlib.Path(os.path.abspath(run_dir))  # not resolved: links must stay visible
        self.run_dir = pathlib.Path(run_dir).resolve()
        self.read_paths = [pathlib.Path(p).resolve() for p in read_paths]
        self.limits = _check_limits(limits)
        self._usage = copy.deepcopy(usage) if usage is not None else _new_usage()
        self._previous_elapsed = float(self._usage.get("elapsed_seconds", 0.0))
        self.clock = clock or time.monotonic
        self.start = self.clock()

    # ---- time and budgets ------------------------------------------------------------------------

    def elapsed(self):
        """Active runtime: earlier sessions plus this one."""
        return self._previous_elapsed + (self.clock() - self.start)

    def _check_time(self):
        if self.elapsed() > self.limits["runtime_seconds"]:
            raise RunTimeExceeded(f"elapsed {self.elapsed():.3f} s is above {self.limits['runtime_seconds']} s")

    def _count(self, kind, input_id, per_employer, per_run):
        self._check_time()
        counts = self._usage[kind]
        used = counts["by_employer"].get(input_id, 0)
        if used + 1 > self.limits[per_employer]:
            raise BudgetExceeded(f"{kind} budget for employer {input_id} exhausted ({used} used)")
        if counts["total"] + 1 > self.limits[per_run]:
            raise BudgetExceeded(f"{kind} budget for the run exhausted ({counts['total']} used)")
        counts["by_employer"][input_id] = used + 1
        counts["total"] += 1

    def start_employer(self, input_id):
        self._check_time()
        if self._usage["employers"] + 1 > self.limits["employers_per_run"]:
            raise BudgetExceeded(f"employer budget exhausted ({self._usage['employers']} processed)")
        self._usage["employers"] += 1

    def authorize_tool_call(self, input_id):
        """One retrieval query against the slim dataset (section 8.1)."""
        self._count("tool_calls", input_id, "tool_calls_per_employer", "tool_calls_per_run")

    def authorize_model_call(self, input_id):
        self._count("model_calls", input_id, "model_calls_per_employer", "model_calls_per_run")

    def usage(self):
        """{"employers", "tool_calls", "model_calls", "elapsed_seconds"}, a copy safe to persist."""
        return dict(copy.deepcopy(self._usage), elapsed_seconds=self.elapsed())

    # ---- paths and hashes ------------------------------------------------------------------------

    def check_read(self, path):
        """Return the resolved path if it is, or is inside, an allowed read path; else PolicyError."""
        resolved = pathlib.Path(path).resolve()
        for allowed in self.read_paths:
            if resolved == allowed or allowed in resolved.parents:
                return resolved
        raise PolicyError(f"read outside the approved paths refused: {path}")

    def check_run_dir(self):
        """PolicyError unless the run directory and its existing subfolders are real folders, not links."""
        if self.run_dir_given.is_symlink():
            raise PolicyError(f"the run directory is a symbolic link: {self.run_dir_given}")
        for name in RUN_SUBDIRS:
            folder = self.run_dir_given / name
            if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
                raise PolicyError(f"run subfolder {name}/ is not a real folder")

    def check_write(self, path):
        """Return the resolved path if it is inside run_dir/<RUN_SUBDIRS>/ and not a sealed file.

        The path is checked as written (no "..", first part one of RUN_SUBDIRS) and on disk: the run directory,
        every folder below it and the target itself must not be symbolic links, and the resolved path must still
        lie inside the resolved subfolder. A link can therefore never redirect a write outside the run directory.
        """
        given = pathlib.Path(path)
        absolute = pathlib.Path(os.path.abspath(given if given.is_absolute() else self.run_dir_given / given))
        try:
            parts = absolute.relative_to(self.run_dir_given).parts
        except ValueError:
            raise PolicyError(f"write outside the run directory refused: {path}") from None
        if len(parts) < 2 or parts[0] not in RUN_SUBDIRS or ".." in pathlib.Path(path).parts:
            raise PolicyError(f"write outside the run directory refused: {path}")
        current = self.run_dir_given
        for part in ("",) + parts:
            current = current / part if part else current
            if current.is_symlink():
                raise PolicyError(f"symbolic link in a write path refused: {current}")
        resolved = absolute.resolve()
        if (self.run_dir / parts[0]).resolve() not in resolved.parents:
            raise PolicyError(f"write outside the run directory refused: {path}")
        if parts[0] == SEALED_SUBDIR and resolved.exists():
            raise PolicyError(f"sealed evidence cannot be overwritten: {path}")
        return resolved

    def verify_sha256(self, path, expected):
        """PolicyError unless the (readable) file's SHA-256 equals expected exactly."""
        digest = hashlib.sha256(self.check_read(path).read_bytes()).hexdigest()
        if expected != digest:
            raise PolicyError(f"SHA-256 mismatch for {path}: expected {expected!r}, found {digest}")
