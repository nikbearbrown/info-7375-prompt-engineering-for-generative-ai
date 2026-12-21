"""An independent recheck of every accepted quote (Phase 2 plan, Task 10; the student's rule 10: "An
accepted misquote ... fails the run").

  recheck.quotes(run_dir, capture_dir) -> [{"label_id", "category", "source_field", "quote", "found"}]

For each record a run accepted (results.json, each posting's "resolved"), the recheck looks for its
quote in the posting as the capture saved it: the raw body of the posting's board, checked against
the SHA-256 in the capture's trace.json, then decoded and read here. This file imports nothing from
fineprint or jobwatch, so a fault in checks.py, text.py or the carried readers cannot hide itself:
the posting's text is rebuilt by this file's own code.

How the text is rebuilt: HTML entities are decoded until nothing changes (Greenhouse escapes its
HTML, sometimes twice); the markup is read with Python's html.parser and its tags dropped; runs of
whitespace, a non-breaking space included, become one space. A quote is found when it appears,
character for character after the same whitespace rule, in the field it names: a Greenhouse job's
title, location.name or content; an Ashby job's title, location or descriptionHtml. One reader puts
a space where any tag was ("<b>Python</b>experience" reads "Python experience") and another only
where a block ends, so the text is built both ways and a quote is found in either. Words, case
and punctuation must match exactly."""

import gzip
import hashlib
import html
import json
from html.parser import HTMLParser
from pathlib import Path

FIELDS = ("title", "location", "description")
BLOCK_TAGS = frozenset("p li h1 h2 h3 h4 h5 h6 div td th dt dd ul ol dl tr table br hr section article header "
                       "footer blockquote".split())


class RecheckError(Exception):
    """The run or the capture cannot be rechecked: a missing or damaged file, a body that does not
    match its SHA-256, or a posting the capture does not have."""


def _decoded(text):
    while True:
        once = html.unescape(text)
        if once == text:
            return text
        text = once


class _Text(HTMLParser):
    """The text of some markup. tight: a space only where a block tag is, otherwise where any tag is."""

    def __init__(self, tight):
        super().__init__(convert_charrefs=True)
        self.tight = tight
        self.parts = []

    def _tag(self, tag):
        if not self.tight or tag in BLOCK_TAGS:
            self.parts.append(" ")

    def handle_starttag(self, tag, attrs):
        self._tag(tag)

    def handle_startendtag(self, tag, attrs):
        self._tag(tag)

    def handle_endtag(self, tag):
        self._tag(tag)

    def handle_data(self, data):
        self.parts.append(data)


def texts(markup):
    """The field's text, built both ways."""
    decoded = _decoded(markup if isinstance(markup, str) else "")
    built = []
    for tight in (False, True):
        reader = _Text(tight)
        reader.feed(decoded)
        reader.close()
        built.append(" ".join("".join(reader.parts).split()))
    return built


def found(quote, markup):
    wanted = " ".join(str(quote or "").split())
    return bool(wanted) and any(wanted in text for text in texts(markup))


def _json_file(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RecheckError(f"{what} could not be read: {error}") from None


def _fields(ats, job):
    """{field: text} of one saved job, as the board wrote it."""
    if ats == "greenhouse":
        location = job.get("location")
        return {"key": str(job.get("id")), "title": job.get("title"),
                "location": location.get("name") if isinstance(location, dict) else None,
                "description": job.get("content")}
    return {"key": job.get("jobUrl"), "title": job.get("title"), "location": job.get("location"),
            "description": job.get("descriptionHtml")}


def capture_postings(capture_dir):
    """{(board, key): {field: text}} for every job in the capture's usable bodies, each body checked
    against its SHA-256 in trace.json first."""
    capture_dir = Path(capture_dir)
    trace = _json_file(capture_dir / "trace.json", "the capture's trace.json")
    postings = {}
    for event in trace.get("events") or []:
        if event.get("event") != "request" or event.get("outcome") != "usable" or not event.get("raw"):
            continue
        board, raw = str(event.get("board")), str(event["raw"])
        if ".." in Path(raw).parts or Path(raw).is_absolute():
            raise RecheckError(f"trace.json names a body outside the capture: {raw}")
        try:
            body = gzip.decompress((capture_dir / raw).read_bytes())
        except (OSError, EOFError) as error:
            raise RecheckError(f"{raw} could not be read: {error}") from None
        if hashlib.sha256(body).hexdigest() != event.get("sha256"):
            raise RecheckError(f"{raw} does not match the SHA-256 in trace.json; it is not read")
        try:
            jobs = json.loads(body)["jobs"]
        except (ValueError, KeyError, TypeError) as error:
            raise RecheckError(f"{raw} is not a board's job list: {error}") from None
        ats = board.split("/")[0]
        for job in jobs:
            if isinstance(job, dict):
                fields = _fields(ats, job)
                postings.setdefault((board, fields["key"]), fields)
    return postings


def quotes(run_dir, capture_dir):
    """Every quote the run accepted, with whether it is in the posting's saved text."""
    run_dir = Path(run_dir)
    run = _json_file(run_dir / "results.json", "the run's results.json")
    expected = (run.get("capture") or {}).get("trace_sha256")
    try:
        trace_sha256 = hashlib.sha256((Path(capture_dir) / "trace.json").read_bytes()).hexdigest()
    except OSError as error:
        raise RecheckError(f"the capture's trace.json could not be read: {error}") from None
    if expected is not None and expected != trace_sha256:
        raise RecheckError("the capture is not the one the run read (the SHA-256 of its trace.json differs)")
    postings = capture_postings(capture_dir)
    checked = []
    for entry in run.get("results") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("decision"), dict):
            continue
        for category, item in (entry.get("resolved") or {}).items():
            if not isinstance(item, dict) or item.get("kind") != "record":
                continue
            posting = postings.get((entry.get("board"), entry.get("key")))
            if posting is None:
                raise RecheckError(f"{entry.get('label_id')}: {entry.get('board')} {entry.get('key')} is not in "
                                   f"the capture")
            field = item.get("source_field")
            markup = posting.get(field) if field in FIELDS else None
            checked.append({"label_id": entry.get("label_id"), "category": category, "source_field": field,
                            "quote": item.get("quote"), "found": found(item.get("quote"), markup)})
    return checked
