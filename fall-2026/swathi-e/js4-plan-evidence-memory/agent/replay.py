"""Replay of saved JS3 responses by Git commit and path (PLAN.md sections 2, 4, 10)."""

SOURCE_COMMIT = "c2e624eed28e441adfd9d7fce69168f7247529b0"


class ReplayError(Exception):
    """Integrity failure: wrong commit, missing object, or sha256 mismatch."""


def load_blob(commit, path, expected_sha256, read_object=None):
    """Return the bytes of `commit:path` after verifying their sha256.

    `read_object(commit, path) -> bytes` reads the Git object; the default uses
    `git show`. It may raise FileNotFoundError or KeyError for a missing object.
    Raises ReplayError if `commit` is not the full 40-character SOURCE_COMMIT
    (a short hash is refused; checked before reading),
    if the object is missing, or if its sha256 differs from `expected_sha256`.
    """
    raise NotImplementedError


def replay_label(original_date, replay_date):
    """Return the section 10 label for a replayed observation.

    "Replayed from saved responses originally collected [original date];
    replay executed on [actual date]."
    Raises ValueError unless both dates are in the form YYYY-MM-DD (PLAN.md v2.3
    section 10).
    """
    raise NotImplementedError
