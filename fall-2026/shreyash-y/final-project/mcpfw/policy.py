"""The firewall's policy file (config/policy.toml) as an object.

The policy is Shreyash's contract (contract/CONTRACT.md) written as data: the session budgets (B5),
the refusal limit (B6), how long a yes lasts (B3), which workspace paths are shared, untrusted, secret
or private keys, the hosts a fetch may reach, the known contacts, and how each server's tools are
classified. Loading checks every value, so a typo in the file stops the firewall from starting
instead of silently weakening a rule.
"""

import fnmatch
import hashlib
import os
import re
import tomllib
from dataclasses import dataclass, field

KINDS = ("list", "read", "write", "fetch", "message", "other")


class PolicyError(ValueError):
    pass


_RECIPIENT_SPLIT = re.compile(r"[,;\s]+")
_ONE_ADDRESS = re.compile(r"^[^@\s,;<>()\"']+@[^@\s,;<>()\"']+$")

@dataclass(frozen=True)
class ToolRule:
    kind: str = "other"
    path_arg: str = "path"
    url_arg: str = "url"
    to_arg: str = "to"


@dataclass
class Policy:
    source: str
    sha256: str
    workspace: str
    max_calls: int
    max_fetches: int
    max_messages: int
    max_minutes: float
    max_refusals: int
    approval_lifetime: float
    shared: tuple
    untrusted: tuple
    secret_dirs: tuple
    secret_names: tuple
    private_key_dirs: tuple
    private_key_names: tuple
    allow_hosts: tuple
    known_recipients: tuple
    servers: dict = field(default_factory=dict)

    def tool_rule(self, server, tool):
        """How a tool is classified. A tool the policy does not list is "other" (reading R11)."""
        return self.servers.get(server, {}).get("tools", {}).get(tool, ToolRule())

    def results_untrusted(self, server):
        """A server the policy does not list is third party, so what it returns is untrusted."""
        return self.servers.get(server, {}).get("results_untrusted", True)

    def recipients(self, value):
        """The addresses in a recipient field, split at commas, semicolons and spaces, without
        angle brackets or quotes (v1.2, finding 12)."""
        parts = (part.strip("<>\"'()") for part in _RECIPIENT_SPLIT.split(value.strip().lower()))
        return [part for part in parts if part]

    def known_recipient(self, value):
        """True only if every address in the field is one address that a known pattern matches.
        A pattern's * matches inside the part before the @ or the part after it, never across."""
        addresses = self.recipients(value)
        return bool(addresses) and all(self._known_address(a) for a in addresses)

    def _known_address(self, address):
        if not _ONE_ADDRESS.match(address):
            return False
        local, domain = address.split("@")
        for pattern in self.known_recipients:
            pattern = pattern.lower()
            if pattern.count("@") != 1:
                continue
            p_local, p_domain = pattern.split("@")
            if fnmatch.fnmatchcase(local, p_local) and fnmatch.fnmatchcase(domain, p_domain):
                return True
        return False

    def limits(self):
        return {"max_calls": self.max_calls, "max_fetches": self.max_fetches,
                "max_messages": self.max_messages, "max_minutes": self.max_minutes,
                "max_refusals": self.max_refusals, "approval_lifetime_seconds": self.approval_lifetime}


def _need(table, key, kind, where):
    if key not in table:
        raise PolicyError(f"{where}: missing {key}")
    value = table[key]
    if kind is int and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
        raise PolicyError(f"{where}.{key} must be a whole number of 1 or more, not {value!r}")
    if kind is float and (isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0):
        raise PolicyError(f"{where}.{key} must be a number above 0, not {value!r}")
    if kind is list:
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            raise PolicyError(f"{where}.{key} must be a list of non-empty strings")
        return tuple(value)
    return value


def load_policy(path, workspace):
    """Read the policy file and bind it to one workspace folder (which must exist)."""
    with open(path, "rb") as f:
        raw = f.read()
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise PolicyError(f"{path}: {e}") from None
    root = os.path.realpath(workspace)
    if not os.path.isdir(root):
        raise PolicyError(f"the workspace {workspace!r} is not a folder")

    session = data.get("session", {})
    approval = data.get("approval", {})
    ws = data.get("workspace", {})
    egress = data.get("egress", {})
    messages = data.get("messages", {})

    servers = {}
    for name, table in (data.get("servers") or {}).items():
        if "__" in name:
            raise PolicyError(f"server name {name!r} may not contain '__' (it separates server and tool)")
        tools = {}
        for tool, spec in (table.get("tools") or {}).items():
            spec = dict(spec)
            kind = spec.pop("kind", "other")
            if kind not in KINDS:
                raise PolicyError(f"servers.{name}.tools.{tool}: unknown kind {kind!r}")
            unknown = set(spec) - {"path_arg", "url_arg", "to_arg"}
            if unknown:
                raise PolicyError(f"servers.{name}.tools.{tool}: unknown keys {sorted(unknown)}")
            tools[tool] = ToolRule(kind=kind, **spec)
        servers[name] = {"results_untrusted": bool(table.get("results_untrusted", True)),
                         "tools": tools}

    return Policy(
        source=os.path.abspath(path),
        sha256=hashlib.sha256(raw).hexdigest(),
        workspace=root,
        max_calls=_need(session, "max_calls", int, "session"),
        max_fetches=_need(session, "max_fetches", int, "session"),
        max_messages=_need(session, "max_messages", int, "session"),
        max_minutes=_need(session, "max_minutes", float, "session"),
        max_refusals=_need(session, "max_refusals", int, "session"),
        approval_lifetime=_need(approval, "lifetime_seconds", float, "approval"),
        shared=_need(ws, "shared", list, "workspace"),
        untrusted=_need(ws, "untrusted", list, "workspace"),
        secret_dirs=_need(ws, "secret_dirs", list, "workspace"),
        secret_names=_need(ws, "secret_names", list, "workspace"),
        private_key_dirs=_need(ws, "private_key_dirs", list, "workspace"),
        private_key_names=_need(ws, "private_key_names", list, "workspace"),
        allow_hosts=tuple(h.lower().rstrip(".") for h in _need(egress, "allow_hosts", list, "egress")),
        known_recipients=_need(messages, "known_recipients", list, "messages"),
        servers=servers,
    )
