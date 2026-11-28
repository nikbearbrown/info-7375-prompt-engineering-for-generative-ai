"""Replay of saved JS3 responses by Git commit and path (PLAN.md sections 2, 4, 10)."""

import hashlib
import pathlib
import subprocess

from agent.formats import check_date

SOURCE_COMMIT = "c2e624eed28e441adfd9d7fce69168f7247529b0"
_JS4_ROOT = pathlib.Path(__file__).resolve().parent.parent


class ReplayError(Exception):
    """Integrity failure: wrong commit, missing object, or sha256 mismatch."""


def _git_show(commit, path):
    """Read `commit:path` from the repository that contains the JS4 folder."""
    completed = subprocess.run(["git", "-C", str(_JS4_ROOT), "show", f"{commit}:{path}"],
                               capture_output=True, check=False)
    if completed.returncode != 0:
        raise FileNotFoundError(f"{commit}:{path}")
    return completed.stdout


def load_blob(commit, path, expected_sha256, read_object=None):
    """Return the bytes of `commit:path` after verifying their sha256.

    `read_object(commit, path) -> bytes` reads the Git object; the default uses
    `git show`. It may raise FileNotFoundError or KeyError for a missing object.
    Raises ReplayError if `commit` is not the full 40-character SOURCE_COMMIT
    (a short hash is refused; checked before reading),
    if the object is missing, or if its sha256 differs from `expected_sha256`.
    """
    if commit != SOURCE_COMMIT:
        raise ReplayError(f"replay requires the full commit {SOURCE_COMMIT}, got {commit!r}")
    read_object = read_object or _git_show
    try:
        blob = read_object(commit, path)
    except (FileNotFoundError, KeyError) as exc:
        raise ReplayError(f"missing object {commit}:{path}") from exc
    actual = hashlib.sha256(blob).hexdigest()
    if actual != expected_sha256:
        raise ReplayError(f"sha256 mismatch for {path}: expected {expected_sha256}, got {actual}")
    return blob


def replay_label(original_date, replay_date):
    """Return the section 10 label for a replayed observation.

    "Replayed from saved responses originally collected [original date];
    replay executed on [actual date]."
    Raises ValueError unless both dates are in the form YYYY-MM-DD (PLAN.md v2.3
    section 10).
    """
    check_date(original_date)
    check_date(replay_date)
    return (f"Replayed from saved responses originally collected {original_date}; "
            f"replay executed on {replay_date}.")
