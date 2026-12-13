"""The boards a capture may request (DESIGN.md 5.2; plan Task 3).

A board is an applicant-tracking system and the employer's slug on it. Its endpoint is the
board's whole public job list, the two endpoints JS2 to JS5 used (JS5 jobwatch/boards.py at
41098bdf): Greenhouse with content=true, and Ashby's posting API. CAPTURE_BOARDS starts as the
three JS boards; the list the student approves replaces it in the capture-request commit.

The slug becomes part of a URL and of a file name (raw/<ats>-<slug>.body.gz), so it is limited
to letters, digits, '.', '_' and '-' and must start with a letter or digit."""

import re
from dataclasses import dataclass

GREENHOUSE = "greenhouse"
ASHBY = "ashby"
ENDPOINTS = {
    GREENHOUSE: "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true",
    ASHBY: "https://api.ashbyhq.com/posting-api/job-board/{slug}",
}
_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


@dataclass(frozen=True)
class Board:
    ats: str
    slug: str

    def __post_init__(self):
        if self.ats not in ENDPOINTS:
            raise ValueError(f"unknown applicant-tracking system {self.ats!r}; use one of {', '.join(ENDPOINTS)}")
        if not isinstance(self.slug, str) or not _SLUG.fullmatch(self.slug):
            raise ValueError(f"{self.slug!r} is not a board slug: letters, digits, '.', '_' or '-'")

    @property
    def name(self):
        return f"{self.ats}/{self.slug}"

    @property
    def url(self):
        return ENDPOINTS[self.ats].format(slug=self.slug)


CAPTURE_BOARDS = (
    Board(GREENHOUSE, "anthropic"),
    Board(GREENHOUSE, "databricks"),
    Board(ASHBY, "linear"),
)
