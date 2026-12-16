"""JSON-RPC 2.0 messages, framed the way MCP's stdio transport frames them.

MCP over stdio (spec revision 2025-06-18, "Transports"): each message is one JSON object on
one line, UTF-8, ending in a newline, with no newline inside it. json.dumps never writes a raw
newline (a newline inside a string comes out as the two characters backslash and n), so one
dumps() call is always one safe line.

This module only builds, frames and checks messages. It makes no decisions.
"""

import json

PROTOCOL_VERSION = "2025-06-18"
# Versions this code accepts from the other side during initialize.
SUPPORTED_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

# JSON-RPC 2.0 error codes used by MCP.
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603


class MessageError(ValueError):
    """A line that is not a valid JSON-RPC 2.0 message."""


def encode(message):
    """One message -> one UTF-8 line ending in a newline."""
    return (json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def decode(line):
    """One line (bytes or str) -> a message dict. Raises MessageError if it is not JSON-RPC 2.0."""
    if isinstance(line, bytes):
        try:
            line = line.decode("utf-8")
        except UnicodeDecodeError as e:
            raise MessageError(f"not UTF-8: {e}") from None
    try:
        message = json.loads(line)
    except json.JSONDecodeError as e:
        raise MessageError(f"not JSON: {e.msg}") from None
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        raise MessageError("not a JSON-RPC 2.0 object")
    if "method" in message:
        if not isinstance(message["method"], str):
            raise MessageError("method must be a string")
        if "id" in message and (message["id"] is None or isinstance(message["id"], bool)
                                or not isinstance(message["id"], (str, int))):
            raise MessageError("id must be a string or an integer")
    elif "id" in message:
        if ("result" in message) == ("error" in message):
            raise MessageError("a response has exactly one of result and error")
    else:
        raise MessageError("neither a request, a notification nor a response")
    return message


def kind(message):
    """'request', 'notification' or 'response'."""
    if "method" in message:
        return "request" if "id" in message else "notification"
    return "response"


def request(id_, method, params=None):
    message = {"jsonrpc": "2.0", "id": id_, "method": method}
    if params is not None:
        message["params"] = params
    return message


def notification(method, params=None):
    message = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        message["params"] = params
    return message


def result(id_, value):
    return {"jsonrpc": "2.0", "id": id_, "result": value}


def error(id_, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": id_, "error": err}


def text_result(text, is_error=False):
    """A tools/call result holding one text block."""
    return {"content": [{"type": "text", "text": text}], "isError": bool(is_error)}


def result_text(call_result):
    """All text blocks of a tools/call result, joined (other block types are skipped)."""
    blocks = (call_result or {}).get("content") or []
    return "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
