"""The review card: what I am shown, and its fingerprint (CONTRACT.md sections 2 and 3, P8).

NEW, written by Claude Code on 2026-12-16 to the approved CONTRACT.md. No JS1-JS5 source.

  to_plain_text(job, board)   C2.2: the ONE fixed conversion from a raw posting to its full text. Never shortened.
  posting_content(job, board) P8: the posting's content (title, company, locations, URL, text SHA-256).
                              The gate compares content, never the whole card, to decide "the posting changed".
  build_card(store, ...)      C2.1: the card payload, rebuilt from the files on disk (the proposal and the raw
                              listing). Pure: it reads, and never writes. Since CONTRACT AM1 (2026-12-17) the card
                              holds the proposal ID but NOT the proposal fingerprint: the fingerprint is shown beside
                              the card and sent with the decision, and the gate checks it under A3.
  card_hash(payload)          C3.1: SHA-256 of the canonical JSON (fingerprint.py, the same form as JS5).
  show_card(store, ...)       C3.5: builds the card and saves it once, create-only, as
                              cards/<proposal-id>/<card-hash>.json. The file's bytes ARE the canonical JSON, so the
                              file's SHA-256 equals the card hash. Returns what the review page shows.

Belongs to "the proposal and card step" (CONTRACT section 11): it writes cards/ only and has no code path to
decisions/. Posting text is untrusted data: it is converted to plain text here and must be shown escaped.
"""
import hashlib
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import fingerprint as FP

CARD_SCHEMA = 2                      # 2 since CONTRACT AM1 (2026-12-17): no proposal fingerprint in the card
COMPANY = {"anthropic": "Anthropic", "openai": "OpenAI"}
NO_AUTHORIZATION_LANGUAGE = "no authorization language found: unknown"
SAFE_PROPOSAL_ID = re.compile(r"^prop-[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")
SAFE_KEY = re.compile(r"^(anthropic|openai):[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
JSON_PATH = re.compile(r"^jobs\[(\d+)\]$")


class CardError(Exception):
    """The card cannot be built from the files on disk (missing, unreadable or inconsistent)."""


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_text(s):
    return sha256_bytes(s.encode("utf-8"))


# ------------------------------------------------------------------ C2.2: the one fixed conversion
class _TextParser(HTMLParser):
    """Collects the text of an HTML fragment. Block elements start a new line; script and style are dropped.
    Links are kept as their visible text only (C2.3: nothing in the posting is clickable)."""

    BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table",
             "section", "article", "header", "footer", "blockquote", "pre", "hr", "dd", "dt"}
    DROP = {"script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.dropping = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.DROP:
            self.dropping += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.DROP:
            self.dropping = max(0, self.dropping - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.dropping:
            self.parts.append(data)


def html_to_text(markup):
    """Plain text of an HTML fragment: one line per block, spaces inside a line collapsed, empty lines dropped."""
    parser = _TextParser()
    parser.feed(markup)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def to_plain_text(job, board):
    """C2.2. Anthropic (Greenhouse) sends the description as HTML that is itself HTML-escaped, so it is unescaped
    once and then parsed. OpenAI (Ashby) sends HTML in descriptionHtml, with descriptionPlain as a fallback.
    Returns "" when there is no text; the card then says text_unavailable."""
    if board == "anthropic":
        return html_to_text(html.unescape(job.get("content") or ""))
    if board == "openai":
        text = html_to_text(job.get("descriptionHtml") or "")
        return text or html_to_text(html.escape(job.get("descriptionPlain") or ""))
    raise CardError(f"unknown board {board!r}")


# ------------------------------------------------------------------ P8: posting content
def posting_fields(job, board):
    """Title, company, locations and URL of one raw posting, exactly as the board gives them."""
    if board == "anthropic":
        locations = [(job.get("location") or {}).get("name") or ""]
        url = job.get("absolute_url") or ""
    elif board == "openai":
        locations = [job.get("location") or ""] + [(s or {}).get("location") or "" for s in job.get("secondaryLocations") or []]
        url = job.get("jobUrl") or ""
    else:
        raise CardError(f"unknown board {board!r}")
    return {"title": job.get("title") or "", "company": COMPANY[board],
            "locations": [x for x in locations if x], "url": url}


def content_of(fields, text):
    """P8: the posting's content. Run-specific fields and the agent's own score, reasons and category are NOT in it."""
    return {"title": fields["title"], "company": fields["company"], "locations": list(fields["locations"]),
            "url": fields["url"], "text_sha256": sha256_text(text)}


def posting_content(job, board):
    """(content, text) of a raw posting, for comparing what a board serves now with an approved card."""
    text = to_plain_text(job, board)
    return content_of(posting_fields(job, board), text), text


def content_sha256(content):
    return FP.fingerprint(content)


def card_content(card):
    """P8: the content of the posting a card shows (the same five values as content_of)."""
    return {"title": card["title"], "company": card["company"], "locations": list(card["locations"]),
            "url": card["url"], "text_sha256": card["text_sha256"]}


# ------------------------------------------------------------------ C2.1: the card
def load_proposal(store, proposal_id):
    if not isinstance(proposal_id, str) or not SAFE_PROPOSAL_ID.match(proposal_id):
        raise CardError(f"malformed proposal id {proposal_id!r}")
    path = Path(store) / "proposals" / f"{proposal_id}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise CardError(f"cannot read the proposal {path.name}: {e}")


def find_item(prop, key):
    """(item, agent outcome) for a posting key: proposed items, then the agent's skipped and escalated postings."""
    for item in prop.get("items") or []:
        if item.get("key") == key:
            return item, "propose"
    for item in prop.get("pre_review") or []:
        if item.get("key") == key:
            return item, item.get("outcome")
    raise CardError(f"{key} is not in the proposal")


def read_job(store, evidence):
    """The raw posting the item points to, and the raw file's SHA-256 as it is on disk now."""
    rel = evidence.get("raw_file") or ""
    if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise CardError(f"bad raw file path {rel!r}")
    try:
        raw = (Path(store) / rel).read_bytes()
        doc = json.loads(raw)
    except (OSError, ValueError) as e:
        raise CardError(f"cannot read the raw file {rel}: {e}")
    m = JSON_PATH.match(evidence.get("json_path") or "")
    if not m:
        raise CardError(f"bad JSON path {evidence.get('json_path')!r}")
    try:
        job = doc["jobs"][int(m.group(1))]
    except (KeyError, IndexError, TypeError):
        raise CardError(f"{evidence.get('json_path')} is not in {rel}")
    if not isinstance(job, dict):
        raise CardError(f"{evidence.get('json_path')} in {rel} is not a posting")
    return job, sha256_bytes(raw)


def build_card(store, proposal_id, key, simulated=False):
    """C2.1, C2.4: the card payload, from the files on disk. Everything in it is inside the hash (C3.2)."""
    return _build(store, proposal_id, key, simulated)[0]


def _build(store, proposal_id, key, simulated):
    """(card payload, the proposal it was built from)."""
    if not isinstance(key, str) or not SAFE_KEY.match(key):
        raise CardError(f"malformed posting key {key!r}")
    prop = load_proposal(store, proposal_id)
    item, outcome = find_item(prop, key)
    evidence = item.get("evidence") or {}
    job, raw_sha = read_job(store, evidence)
    board = key.split(":", 1)[0]
    try:
        text = to_plain_text(job, board)
    except Exception:                                   # C2.2: a failed conversion makes the text unavailable
        text = ""
    fields = posting_fields(job, board)
    reasons = item.get("reasons") if outcome == "propose" else [item.get("reason") or ""]
    return {
        "card_schema": CARD_SCHEMA,
        "proposal_id": proposal_id,
        "posting_key": key,
        "data_label": prop.get("data_label"),
        "simulated": bool(simulated),
        "title": fields["title"],
        "company": fields["company"],
        "locations": fields["locations"],
        "url": fields["url"],
        "text": text,
        "text_available": bool(text),
        "text_sha256": sha256_text(text),
        "text_length": len(text),
        "raw_file": evidence.get("raw_file"),
        "raw_sha256": raw_sha,
        "json_path": evidence.get("json_path"),
        "agent_outcome": outcome,
        "agent_reasons": list(reasons or []),
        "agent_authorization": item.get("authorization"),
        "category": item.get("category", item.get("js3_decision")),
        "score": item.get("score"),
        "authorization_notes": list(item.get("authorization_matches") or []) or NO_AUTHORIZATION_LANGUAGE,
        "evidence_excerpts": item.get("claims") or {},
        "observed_at": prop.get("observed_at"),
        "expires_at": prop.get("expires_at"),
        "batch": item.get("batch"),
    }, prop


def card_bytes(payload):
    return FP.canonical(payload)


def card_hash(payload):
    return sha256_bytes(card_bytes(payload))


def card_path(store, proposal_id, digest):
    return Path(store) / "cards" / proposal_id / f"{digest}.json"


def show_card(store, proposal_id, key, simulated=False):
    """C3.5: build the card, save it once (create-only, never a duplicate), and return what the page shows."""
    payload, prop = _build(store, proposal_id, key, simulated)
    data = card_bytes(payload)
    digest = sha256_bytes(data)
    path = card_path(store, proposal_id, digest)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "xb") as f:
            f.write(data)
    except FileExistsError:
        if path.read_bytes() != data:                   # same name, different bytes: never overwritten
            raise CardError(f"{path.name} exists with different content")
    view = dict(payload)
    view.update({"card_hash": digest, "card_hash_short": digest[:12],
                 "card_file": f"cards/{proposal_id}/{digest}.json",
                 "proposal_fingerprint": FP.proposal_fingerprint(prop)})    # beside the card, outside its hash (AM1)
    return view
