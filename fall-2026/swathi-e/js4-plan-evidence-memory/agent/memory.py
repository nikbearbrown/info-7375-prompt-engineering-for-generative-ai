"""Versioned memory with compare-and-swap and append-only history (PLAN.md section 6)."""

LISTED = "Listed in the latest complete board response."
NOT_OBSERVED = "Not observed this run (board incomplete or suspect)."
PREVIOUSLY_LISTED = (
    "Previously listed; not present in the latest complete board response. "
    "Current availability not verified."
)


class StateError(Exception):
    """Base class for memory integrity failures."""


class SchemaError(StateError):
    """The state file does not match the schema."""


class UninitializedError(StateError):
    """A write was attempted before the first state version was initialized."""


class StaleWriteError(StateError):
    """The expected version differs from the current one.

    `record` holds {"expected_version", "actual_version", "worker", "run_id", "timestamp"}.
    """

    def __init__(self, record):
        raise NotImplementedError


class VersionedStore:
    """State under `state_dir`: `state_path` (current), `history_path` (append-only),
    `rejections_path` = state_dir / "rejections.jsonl" (append-only)."""

    def __init__(self, state_dir):
        raise NotImplementedError

    def initialize(self, run_id):
        """Write the first state version (version 1); returns read()."""
        raise NotImplementedError

    def read(self):
        """Return {"version", "sha256", "state"}; raises SchemaError or UninitializedError."""
        raise NotImplementedError

    def commit(self, proposal, worker, run_id):
        """Under an exclusive lock, compare proposal["expected_version"] and write.

        Success returns {"version", "sha256"} with version increased by 1 and a
        history entry appended. A stale version appends exactly one JSON line
        (expected_version, actual_version, worker, run_id, timestamp ending in
        "+00:00") to rejections_path, raises StaleWriteError, and leaves the
        state file and history unchanged.
        """
        raise NotImplementedError

    def history(self):
        """Return the list of history entries, oldest first."""
        raise NotImplementedError


def prepare_proposal(current, board_results, check_results, run_id):
    """Prepare S4 changes from read() output and this run's board results.

    board_results: {board: {"status", "ids", "source_ref", "observed_on"}};
    Greenhouse ids may be ints or numeric strings and are stored as strings
    (PLAN.md v2.3 section 9).
    check_results: [{"board", "posting_id", "check", "result"}].
    Returns {"expected_version", "run_id", "board_statuses", "changes",
    "not_observed"}. changes: [{"board", "posting_id", "availability", "new",
    "source_ref", "verification"}], only for complete boards. not_observed:
    [{"board", "posting_id", "phrase"}] for remembered postings on other boards.
    """
    raise NotImplementedError
