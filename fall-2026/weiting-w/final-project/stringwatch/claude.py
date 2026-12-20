"""Optional Claude suggester (CONTRACT.md sections 6 and 8).

Sends only what gate G1 approved: for each unresolved name, its kind, the name, the
one line of code it is on, and the names the project defines for that kind. The model
answers with one candidate or null. Its answer is then checked by
`suggest.verify_fix`, like any other suggestion.

Uses the Messages API over the standard library, so there is nothing to install.
`ANTHROPIC_API_KEY` is read from the environment and never written anywhere.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .policy import Policy

API_URL = "https://api.anthropic.com/v1/messages"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Review finding 9: urllib follows redirects and copies the headers, key included,
    to the new host, which the Policy never checked. A redirect is now an error."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code,
                                     f"redirect to {newurl} refused", headers, fp)


_OPENER = urllib.request.build_opener(_NoRedirect)


def urlopen(req, timeout: float):
    """Every model request goes through here: the URL the Policy checked is the only one."""
    return _OPENER.open(req, timeout=timeout)
MODEL = os.environ.get("STRINGWATCH_MODEL", "claude-sonnet-5-5")

SYSTEM = (
    "You review string names in Unity C# code. For each item you get the kind of name, "
    "the name as written, the line of code, and the names the project defines for that "
    "kind. Answer with the one defined name the author most likely meant, or null if "
    "there is no single likely answer. Answer only with JSON: "
    '{"answers": [{"id": <int>, "fix": <string or null>, "why": <short string>}]}'
)


def build_items(unresolved: list[dict], index_json: dict) -> list[dict]:
    """The exact data that would leave the machine. G1 fingerprints this list."""
    return [
        {"id": i, "kind": u["kind"], "name": u["name"], "line_of_code": u["snippet"],
         "defined_names": index_json[u["kind"]]}
        for i, u in enumerate(unresolved)
    ]


def ask(policy: Policy, items: list[dict], g1_approved: bool, timeout: float = 60) -> dict:
    """One model call for all items. Returns {id: fix}."""
    url = policy.check_request("POST", API_URL, g1_approved)
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set; use --suggester rule")
    body = json.dumps({
        "model": MODEL, "max_tokens": 4096, "system": SYSTEM,
        "messages": [{"role": "user", "content": json.dumps({"items": items})}],
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01",
        "content-type": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = "".join(b.get("text", "") for b in data.get("content", []))
    return parse_answer(text), f"[stop_reason={data.get('stop_reason')}] {text}"


def parse_answer(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return {}
    try:
        answers = json.loads(text[start:end + 1]).get("answers", [])
    except json.JSONDecodeError:
        return {}
    return {a["id"]: a.get("fix") for a in answers if isinstance(a, dict) and "id" in a}
