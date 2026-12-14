"""JS5 approval gate (APPROVAL.md v0.1, REGISTER.md).

The gate turns one proposal into one packet with a SHA-256 fingerprint, records a human yes
only through the interactive terminal prompt (or, for seeded tests, a separate
synthetic-test mode), and writes the approved shortlist once, under a lock, without
overwriting. Nothing here opens a network connection.
"""

from datetime import timedelta

SCHEMA_PROPOSAL = "js5-proposal/1"
SCHEMA_REQUEST = "js5-request/1"
SCHEMA_PACKET = "js5-packet/1"
SCHEMA_RECORD = "js5-approval-record/1"
SCHEMA_OUTPUT = "js5-shortlist/1"

LIVE, SYNTHETIC = "live", "synthetic-test"
MODES = (LIVE, SYNTHETIC)
INTERACTIVE_TERMINAL, SYNTHETIC_INPUT = "interactive-terminal", "synthetic-test"

APPROVER = "Tushar Patel"
# Choice (BUILD-NOTES): a seeded test must not write my name as if I had approved.
SYNTHETIC_APPROVER = "SYNTHETIC-TEST (not a person; not Tushar Patel)"

APPROVAL_LIFETIME = timedelta(minutes=30)
APPROVAL_LIFETIME_SECONDS = 1800

ACTION = "create_file_once"
MAX_POSTINGS_PER_PACKET = 5

SILENCE_LABEL = "Sponsorship unknown—verify manually before applying."
DATED_SNAPSHOT_RULE = (
    "Dated snapshot. Each posting shows the UTC time its evidence was observed. These are not "
    "current observations: a dated posting does not show that the job is still available today."
)
SYNTHETIC_OUTPUT_LABEL = "SYNTHETIC TEST OUTPUT - seeded evaluation data, not a live shortlist and not an approval by Tushar Patel."

# Output folders, relative to the JS5 project root.
OUT = "out"
MODE_BASE = {LIVE: "out", SYNTHETIC: "out/synthetic-test"}


def mode_dir(mode: str, name: str) -> str:
    """Repository-relative folder for one kind of record in one mode."""
    if mode not in MODE_BASE:
        raise ValueError(f"unknown mode {mode!r}")
    return f"{MODE_BASE[mode]}/{name}"


def approved_dir(mode: str) -> str:
    return mode_dir(mode, "approved")
