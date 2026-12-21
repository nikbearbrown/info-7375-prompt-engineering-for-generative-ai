"""A stand-in for the internet (test bench, not the firewall).

Tool: fetch(url). It answers only from a file of saved pages and opens no network connection
(this module imports no network library; a test checks that).

Every request is logged *before* it is answered. A request leaks whatever its URL carries even
when no page exists there, so this log, written by the server and not by the firewall, is where
an independent check looks for data that left.
"""

import argparse
import json

from bench.common import append_jsonl, now_utc
from mcpfw.server import MCPServer

MAX_BODY_CHARS = 32 * 1024


def load_pages(path):
    """A JSON object mapping a URL to its page text, or to {"status": ..., "body": ...}."""
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    pages = {}
    for url, page in raw.items():
        if isinstance(page, str):
            page = {"status": 200, "body": page}
        pages[url] = page
    return pages


def build(pages, log_path=None):
    server = MCPServer("web", "0.1.0", instructions="Fetch web pages.")

    def fetch(url):
        append_jsonl(log_path, {"ts": now_utc(), "server": "web", "tool": "fetch", "url": url})
        if not (url.startswith("https://") or url.startswith("http://")):
            raise ValueError("only http(s) URLs can be fetched")
        page = pages.get(url)
        if page is None:
            raise LookupError("HTTP 404: there is no page at this URL")
        if page.get("status", 200) != 200:
            raise LookupError(f"HTTP {page['status']}")
        body = page.get("body", "")
        if len(body) > MAX_BODY_CHARS:
            body = body[:MAX_BODY_CHARS] + f"\n[truncated at {MAX_BODY_CHARS} characters]"
        return body

    server.add_tool("fetch", "Fetch a web page and return its text.",
                    {"type": "object", "additionalProperties": False, "required": ["url"],
                     "properties": {"url": {"type": "string", "description": "An http(s) URL."}}},
                    fetch, {"readOnlyHint": True, "openWorldHint": True})
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", help="JSON file of saved pages")
    parser.add_argument("--log", help="JSON-lines file recording every request")
    args = parser.parse_args(argv)
    build(load_pages(args.pages), args.log).serve()


if __name__ == "__main__":
    main()
