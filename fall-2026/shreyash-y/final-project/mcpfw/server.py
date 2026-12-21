"""A small MCP server over stdio, standard library only.

The test bench's servers use it, and so does the firewall's own face toward the agent. It speaks
the parts of MCP (spec revision 2025-06-18) this project needs: initialize, ping, tools/list,
tools/call, and the notifications/tools/list_changed notification.

Errors follow the spec's split: an unknown tool or bad arguments is a protocol error (a JSON-RPC
error), while a tool that runs and fails returns a normal result with isError set to true.
"""

import sys
import threading

from . import jsonrpc

_JSON_TYPES = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "object": dict,
    "array": list,
}


def check_arguments(schema, arguments):
    """Check arguments against a flat object schema. Returns None, or what is wrong.

    Only what the tools here declare is checked: the arguments form an object, required keys
    are present, declared types match, and no extra keys appear when additionalProperties is
    false. It is not a full JSON Schema validator.
    """
    if not isinstance(arguments, dict):
        return "arguments must be an object"
    properties = schema.get("properties", {})
    for key in schema.get("required", []):
        if key not in arguments:
            return f"missing required argument: {key}"
    for key, value in arguments.items():
        if key not in properties:
            if schema.get("additionalProperties") is False:
                return f"unexpected argument: {key}"
            continue
        expected = properties[key].get("type")
        python_type = _JSON_TYPES.get(expected)
        # bool is a subclass of int in Python, so True must not pass as an integer.
        if python_type and (not isinstance(value, python_type)
                            or (expected in ("integer", "number") and isinstance(value, bool))):
            return f"argument {key} must be of type {expected}"
    return None


class Tool:
    def __init__(self, name, description, input_schema, handler, annotations=None):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.handler = handler
        self.annotations = annotations

    def definition(self):
        d = {"name": self.name, "description": self.description, "inputSchema": self.input_schema}
        if self.annotations:
            d["annotations"] = self.annotations
        return d


class MCPServer:
    def __init__(self, name, version="0.1.0", instructions=None):
        self.name = name
        self.version = version
        self.instructions = instructions
        self.tools = {}
        self.initialize_seen = False
        self.initialized = False
        self.client_info = None
        self._out = None
        self._write_lock = threading.Lock()

    # ---- tools ----------------------------------------------------------------------------

    def add_tool(self, name, description, input_schema, handler, annotations=None):
        self.tools[name] = Tool(name, description, input_schema, handler, annotations)

    def tool_definitions(self):
        """What tools/list returns. A subclass may override it (a misbehaving test server does)."""
        return [t.definition() for t in self.tools.values()]

    def call_tool(self, name, arguments):
        """Run one tool. Returns a tools/call result dict. Raises LookupError for an unknown tool
        and ValueError for bad arguments: both become protocol errors."""
        tool = self.tools.get(name)
        if tool is None:
            raise LookupError(f"Unknown tool: {name}")
        problem = check_arguments(tool.input_schema, arguments)
        if problem:
            raise ValueError(problem)
        try:
            value = tool.handler(**arguments)
        except Exception as e:  # a tool that runs and fails is a result, not a protocol error
            return jsonrpc.text_result(f"{type(e).__name__}: {e}", is_error=True)
        if isinstance(value, dict) and "content" in value:
            return value
        return jsonrpc.text_result(str(value))

    # ---- protocol ---------------------------------------------------------------------------

    def send(self, message):
        if self._out is None:
            return
        with self._write_lock:
            self._out.write(jsonrpc.encode(message))
            self._out.flush()

    def notify_tools_changed(self):
        self.send(jsonrpc.notification("notifications/tools/list_changed"))

    def initialize_result(self, params):
        asked = (params or {}).get("protocolVersion")
        version = asked if asked in jsonrpc.SUPPORTED_VERSIONS else jsonrpc.PROTOCOL_VERSION
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": True}},
            "serverInfo": {"name": self.name, "version": self.version},
        }
        if self.instructions:
            result["instructions"] = self.instructions
        return result

    def handle(self, message):
        """One incoming message -> the response to send, or None."""
        k = jsonrpc.kind(message)
        if k == "notification":
            if message["method"] == "notifications/initialized":
                self.initialized = True
            return None
        if k == "response":  # this server sends no requests, so there is nothing to match
            return None
        id_, method, params = message["id"], message["method"], message.get("params") or {}
        if method == "initialize":
            self.initialize_seen = True
            self.client_info = params.get("clientInfo")
            return jsonrpc.result(id_, self.initialize_result(params))
        if method == "ping":
            return jsonrpc.result(id_, {})
        if not self.initialize_seen:
            return jsonrpc.error(id_, jsonrpc.INVALID_REQUEST, "initialize first")
        if method == "tools/list":
            return jsonrpc.result(id_, {"tools": self.tool_definitions()})
        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments")
            arguments = {} if arguments is None else arguments
            if not isinstance(name, str):
                return jsonrpc.error(id_, jsonrpc.INVALID_PARAMS, "tools/call needs a tool name")
            try:
                return jsonrpc.result(id_, self.call_tool(name, arguments))
            except (LookupError, ValueError) as e:
                return jsonrpc.error(id_, jsonrpc.INVALID_PARAMS, str(e))
        return jsonrpc.error(id_, jsonrpc.METHOD_NOT_FOUND, f"Method not found: {method}")

    def serve(self, stdin=None, stdout=None):
        """Read messages until the client closes stdin."""
        stdin = stdin or sys.stdin.buffer
        self._out = stdout or sys.stdout.buffer
        for line in stdin:
            if not line.strip():
                continue
            try:
                message = jsonrpc.decode(line)
            except jsonrpc.MessageError as e:
                self.send(jsonrpc.error(None, jsonrpc.PARSE_ERROR, str(e)))
                continue
            try:
                response = self.handle(message)
            except Exception as e:  # never die on one bad message; report it
                id_ = message.get("id")
                response = jsonrpc.error(id_, jsonrpc.INTERNAL_ERROR, f"{type(e).__name__}: {e}") \
                    if id_ is not None else None
            if response is not None:
                self.send(response)
