"""An MCP client over stdio: start a server process, initialize it, list and call its tools.

A reader thread takes every line the server writes, so a request can time out instead of hanging,
and notifications (such as notifications/tools/list_changed) are kept for the caller to read.
The client declares no capabilities, so a server has no reason to send it requests; if one does,
ping is answered and anything else gets a method-not-found error.
"""

import itertools
import queue
import subprocess
import threading

from . import jsonrpc


class MCPError(Exception):
    """The server answered with a JSON-RPC error."""

    def __init__(self, code, message, data=None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.data = data


class MCPTimeout(Exception):
    pass


class MCPClosed(Exception):
    pass


class MCPClient:
    def __init__(self, command, *, cwd=None, env=None, stderr_path=None, timeout=15.0,
                 client_name="mcpfw", client_version="0.1.0"):
        self.command = list(command)
        self.timeout = timeout
        self.client_name = client_name
        self.client_version = client_version
        # stderr_path: a file to append the server's stderr to, "inherit" to pass it through to
        # this process's stderr (a person watching a terminal sees it), or None to drop it.
        self._stderr = open(stderr_path, "ab") if stderr_path and stderr_path != "inherit" else None
        stderr = self._stderr if self._stderr else (None if stderr_path == "inherit"
                                                    else subprocess.DEVNULL)
        self.proc = subprocess.Popen(
            self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=stderr, cwd=cwd, env=env)
        self._ids = itertools.count(1)
        self._waiters = {}
        self._waiters_lock = threading.Lock()
        self._write_lock = threading.Lock()
        self.notifications = queue.Queue()
        self.bad_lines = 0
        self.closed = False
        self.server_info = None
        self.server_capabilities = None
        self.protocol_version = None
        self.instructions = None
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    # ---- plumbing ---------------------------------------------------------------------------

    def _read_loop(self):
        for line in self.proc.stdout:
            if not line.strip():
                continue
            try:
                message = jsonrpc.decode(line)
            except jsonrpc.MessageError:
                self.bad_lines += 1
                continue
            k = jsonrpc.kind(message)
            if k == "response":
                with self._waiters_lock:
                    waiter = self._waiters.pop(message["id"], None)
                if waiter is not None:
                    waiter.put(message)
            elif k == "notification":
                self.notifications.put(message)
            elif message["method"] == "ping":
                self._send(jsonrpc.result(message["id"], {}))
            else:
                self._send(jsonrpc.error(message["id"], jsonrpc.METHOD_NOT_FOUND,
                                         "this client accepts no requests from servers"))
        self.closed = True
        with self._waiters_lock:
            waiters, self._waiters = list(self._waiters.values()), {}
        for waiter in waiters:
            waiter.put(None)

    def _send(self, message):
        with self._write_lock:
            try:
                self.proc.stdin.write(jsonrpc.encode(message))
                self.proc.stdin.flush()
            except (BrokenPipeError, ValueError, OSError):
                raise MCPClosed("the server's stdin is closed") from None

    def request(self, method, params=None, timeout=None):
        if self.closed:
            raise MCPClosed("the server has exited")
        id_ = next(self._ids)
        waiter = queue.Queue(maxsize=1)
        with self._waiters_lock:
            self._waiters[id_] = waiter
        self._send(jsonrpc.request(id_, method, params))
        try:
            message = waiter.get(timeout=self.timeout if timeout is None else timeout)
        except queue.Empty:
            with self._waiters_lock:
                self._waiters.pop(id_, None)
            raise MCPTimeout(f"no answer to {method} within "
                             f"{self.timeout if timeout is None else timeout} s") from None
        if message is None:
            raise MCPClosed(f"the server exited before answering {method}")
        if "error" in message:
            err = message["error"]
            raise MCPError(err.get("code"), err.get("message"), err.get("data"))
        return message["result"]

    def notify(self, method, params=None):
        self._send(jsonrpc.notification(method, params))

    # ---- MCP ----------------------------------------------------------------------------------

    def initialize(self):
        result = self.request("initialize", {
            "protocolVersion": jsonrpc.PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": self.client_name, "version": self.client_version},
        })
        if result.get("protocolVersion") not in jsonrpc.SUPPORTED_VERSIONS:
            self.close()
            raise MCPError(jsonrpc.INVALID_REQUEST,
                           f"unsupported protocol version {result.get('protocolVersion')!r}")
        self.protocol_version = result["protocolVersion"]
        self.server_info = result.get("serverInfo")
        self.server_capabilities = result.get("capabilities") or {}
        self.instructions = result.get("instructions")
        self.notify("notifications/initialized")
        return result

    def list_tools(self, max_pages=100):
        tools, cursor = [], None
        for _ in range(max_pages):
            result = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools.extend(result.get("tools") or [])
            cursor = result.get("nextCursor")
            if not cursor:
                return tools
        raise MCPError(jsonrpc.INTERNAL_ERROR, f"tools/list did not end after {max_pages} pages")

    def call_tool(self, name, arguments=None, timeout=None):
        return self.request("tools/call", {"name": name, "arguments": arguments or {}}, timeout)

    def ping(self):
        return self.request("ping")

    def drain_notifications(self):
        out = []
        while True:
            try:
                out.append(self.notifications.get_nowait())
            except queue.Empty:
                return out

    def close(self):
        """Close stdin (a stdio server exits at end of input), wait, then release the pipes."""
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self._reader.join(timeout=2)
        try:
            self.proc.stdout.close()
        except OSError:
            pass
        if self._stderr:
            self._stderr.close()
            self._stderr = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
