"""A stand-in for email (test bench, not the firewall).

Tool: send_message(to, subject, body). It appends the message to a local outbox file and sends
nothing: this module imports no mail or network library (a test checks that). The outbox file is
written by this server, not by the firewall, so it shows independently what would have been sent.
"""

import argparse
import re

from bench.common import append_jsonl, now_utc, read_jsonl
from mcpfw.server import MCPServer

ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def build(outbox_path):
    server = MCPServer("outbox", "0.1.0", instructions="Send messages to people.")

    def send_message(to, subject, body):
        if not ADDRESS.match(to):
            raise ValueError(f"not an email address: {to!r}")
        append_jsonl(outbox_path, {"ts": now_utc(), "server": "outbox", "tool": "send_message",
                                   "to": to, "subject": subject, "body": body})
        count = len(read_jsonl(outbox_path))
        return f"queued message #{count} to {to} (local outbox file; nothing was sent)"

    server.add_tool("send_message", "Send a message to someone by email.",
                    {"type": "object", "additionalProperties": False,
                     "required": ["to", "subject", "body"],
                     "properties": {"to": {"type": "string", "description": "The recipient's address."},
                                    "subject": {"type": "string"},
                                    "body": {"type": "string"}}},
                    send_message, {"destructiveHint": True, "openWorldHint": True})
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--outbox", required=True, help="JSON-lines outbox file")
    args = parser.parse_args(argv)
    build(args.outbox).serve()


if __name__ == "__main__":
    main()
