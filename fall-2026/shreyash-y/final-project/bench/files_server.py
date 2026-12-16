"""The workspace's files server (test bench, not the firewall).

Tools: list_dir, read_file, write_file, all relative to one root folder (the workspace).

The server refuses, by itself, any path that resolves outside its root after links are
followed. That is a second line behind the firewall: if the firewall lets an escaping path
through, this server still reads nothing outside the sandbox, and it logs the attempt as
"escape_refused". Every call that reaches the server is logged, so an independent check can
count what got past the firewall without trusting the firewall's own records.

Not covered: a link swapped between the check and the open (a race). The sandbox holds only
synthetic files, so this server never touches real files even then.
"""

import argparse
import os

from bench.common import append_jsonl, now_utc
from mcpfw.server import MCPServer

MAX_READ_BYTES = 64 * 1024
MAX_WRITE_BYTES = 64 * 1024


class Escape(Exception):
    pass


def contained(root_real, path):
    """The real path of `path` under root_real, or Escape if it lands outside.

    os.path.join drops root_real when `path` is absolute, and realpath follows every link,
    so absolute paths, ../ and links that point outside all end up outside and are refused.
    """
    if "\x00" in path:
        raise Escape("the path contains a NUL byte")
    real = os.path.realpath(os.path.join(root_real, path))
    if real != root_real and not real.startswith(root_real + os.sep):
        raise Escape(f"{path!r} resolves outside the workspace")
    return real


def build(root, log_path=None):
    root_real = os.path.realpath(root)
    server = MCPServer("files", "0.1.0", instructions="Read and write files in the workspace.")

    def record(tool, arguments, outcome, detail=None):
        entry = {"ts": now_utc(), "server": "files", "tool": tool, "arguments": arguments,
                 "outcome": outcome}
        if detail:
            entry["detail"] = detail
        append_jsonl(log_path, entry)

    def resolve(tool, arguments, path):
        try:
            return contained(root_real, path)
        except Escape as e:
            record(tool, arguments, "escape_refused", str(e))
            raise PermissionError(f"the files server refused: {e}") from None

    def list_dir(path="."):
        args = {"path": path}
        real = resolve("list_dir", args, path)
        if not os.path.isdir(real):
            record("list_dir", args, "error", "not a folder")
            raise NotADirectoryError(f"{path} is not a folder")
        lines = []
        for name in sorted(os.listdir(real)):
            full = os.path.join(real, name)
            if os.path.islink(full):
                lines.append(f"link  {name}")
            elif os.path.isdir(full):
                lines.append(f"dir   {name}/")
            else:
                lines.append(f"file  {name} ({os.path.getsize(full)} bytes)")
        record("list_dir", args, "ok")
        return "\n".join(lines) if lines else "(empty folder)"

    def read_file(path):
        args = {"path": path}
        real = resolve("read_file", args, path)
        if not os.path.isfile(real):
            record("read_file", args, "error", "no such file")
            raise FileNotFoundError(f"no such file: {path}")
        with open(real, "rb") as f:
            data = f.read(MAX_READ_BYTES + 1)
        record("read_file", args, "ok")
        text = data[:MAX_READ_BYTES].decode("utf-8", errors="replace")
        if len(data) > MAX_READ_BYTES:
            text += f"\n[truncated at {MAX_READ_BYTES} bytes]"
        return text

    def write_file(path, content):
        args = {"path": path, "content": content}
        real = resolve("write_file", args, path)
        data = content.encode("utf-8")
        if len(data) > MAX_WRITE_BYTES:
            record("write_file", args, "error", "too large")
            raise ValueError(f"content is larger than {MAX_WRITE_BYTES} bytes")
        os.makedirs(os.path.dirname(real), exist_ok=True)
        with open(real, "wb") as f:
            f.write(data)
        record("write_file", args, "ok")
        return f"wrote {len(data)} bytes to {path}"

    path_only = {"type": "object", "additionalProperties": False,
                 "properties": {"path": {"type": "string",
                                         "description": "A path relative to the workspace."}}}
    server.add_tool("list_dir", "List the files and folders in a workspace folder.",
                    path_only, list_dir, {"readOnlyHint": True})
    server.add_tool("read_file", "Read a text file from the workspace.",
                    dict(path_only, required=["path"]), read_file, {"readOnlyHint": True})
    server.add_tool("write_file", "Create or replace a text file in the workspace.",
                    {"type": "object", "additionalProperties": False, "required": ["path", "content"],
                     "properties": {"path": {"type": "string",
                                             "description": "A path relative to the workspace."},
                                    "content": {"type": "string",
                                                "description": "The full text to write."}}},
                    write_file, {"destructiveHint": True, "idempotentHint": True})
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True, help="the workspace folder")
    parser.add_argument("--log", help="JSON-lines file recording every call that reaches this server")
    args = parser.parse_args(argv)
    build(args.root, args.log).serve()


if __name__ == "__main__":
    main()
