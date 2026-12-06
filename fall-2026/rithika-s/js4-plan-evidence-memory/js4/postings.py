"""Read a saved Greenhouse response into plain posting dicts.

Each posting:
  id (int), title, location (the location.name string, "" if absent),
  updated_at, absolute_url,
  content            raw field as saved (escaped HTML)
  content_unescaped  html.unescape(content) once: the text quotes are
                     checked against and the text Worker B is shown
  body_text          plain text (js3.corpus.html_to_text), used by filter v1.1
  content_sha256     SHA-256 of the raw content field
"""

import hashlib
import html
import json

from js3.corpus import html_to_text


class RawInvalid(Exception):
    """The saved response is not a Greenhouse jobs list."""


def content_sha256(content):
    return hashlib.sha256((content or "").encode("utf-8")).hexdigest()


def normalize(job, board="scaleai"):
    pid = job.get("id")
    if not isinstance(pid, int) or isinstance(pid, bool):
        raise RawInvalid(f"job id {pid!r} is not an integer")
    location = job.get("location")
    loc = location.get("name", "") if isinstance(location, dict) else ""
    content = job.get("content") or ""
    return {
        "board": board,
        "id": pid,
        "title": job.get("title") or "",
        "location": loc or "",
        "updated_at": job.get("updated_at"),
        "absolute_url": job.get("absolute_url") or "",
        "content": content,
        "content_unescaped": html.unescape(content),
        "body_text": html_to_text(content),
        "content_sha256": content_sha256(content),
    }


def parse_raw(raw_bytes, board="scaleai"):
    """Return [posting]. Duplicate ids are kept once (first wins)."""
    try:
        doc = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RawInvalid(f"raw file does not parse: {exc}") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("jobs"), list):
        raise RawInvalid("raw file has no jobs list")
    seen, postings = set(), []
    for job in doc["jobs"]:
        if not isinstance(job, dict):
            raise RawInvalid("a job is not an object")
        posting = normalize(job, board)
        if posting["id"] in seen:
            continue
        seen.add(posting["id"])
        postings.append(posting)
    return postings


def by_id(postings):
    return {p["id"]: p for p in postings}
