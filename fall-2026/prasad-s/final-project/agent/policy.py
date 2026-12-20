"""The permission check every fetch, read and write passes first (GATE.md v0.3 §5).

Also CONTRACT.md v0.5 items 1, 2 and 5, and GATE.md v0.7 §5 (CONTRACT.md v0.19 item 7): approvals.tsv
and proposals/approved/ are never written and nothing in proposals/ is overwritten, approval or
not, while S9 may create a new file in proposals/. GATE.md v0.9 §5 (FINAL_CONTRACT.md §3;
tests/expected/packet_cases.md K9): packets/ and outbox/ are never written either, approval or not —
the bare paths packets and outbox themselves as well as anything under them, matched by whole
folder name ignoring case, after resolution — since packets are written only by the packet command
and outbox/ only by the handoff command, both tools outside the agent; an --approve naming either
ends the run refused before any fetch or write, as one naming approvals.tsv does. One function,
Policy.check, decides;
agent/tool_layer.py calls it before it touches the network or a file. A
refusal names the rule it broke, and nothing is sent or written.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .errors import Refusal

# §5 / v0.5 item 2: the whole host, lowercased, exactly one of these.
ALLOWED_HOSTS = ("boards-api.greenhouse.io", "api.ashbyhq.com")
# v0.5 item 1: the two fetch URL forms, as (path pattern, exact query) per host.
# Decision 2026-11-06: a board name is letters, digits, "_" and "-" only, so
# no "..", "/" or encoded character can reach the server's path.
_BOARD = r"(?P<board>[A-Za-z0-9][A-Za-z0-9_-]*)"
URL_FORMS = {
    "boards-api.greenhouse.io": (re.compile(rf"/v1/boards/{_BOARD}/jobs"), "content=true"),
    "api.ashbyhq.com": (re.compile(rf"/posting-api/job-board/{_BOARD}"), "includeCompensation=true"),
}
# CONTRACT v0.13 item 1: the single-posting form, Greenhouse only, used only by S5's liveness
# lookup (agent/lookup.py). A configured board, an id of ASCII digits only, and no query string:
# the URL may not hold "?" or "#" at all, so an empty query or fragment is refused too. Ashby has
# no such form (v0.13 item 3), so every Ashby per-posting URL stays refused.
LOOKUP_FORMS = {
    "boards-api.greenhouse.io": re.compile(rf"/v1/boards/{_BOARD}/jobs/(?P<posting_id>[0-9]+)"),
}

# §5: the working subfolders, judged by whole folder name after resolution.
WRITABLE_DIRS = ("state", "evidence", "output")
# §5 and v0.5 item 5: never written. Decision 2026-11-06 (Prasad): not even with --approve.
READ_ONLY_DIRS = (("evidence", "gate_probes"), ("evidence", "snapshots"))
# §5 Never: "no approval overrides this one".
NEVER_WRITE = "GATE.md"
# §5: "any change to CONTRACT.md or the config" needs approval.
APPROVAL_FILES = ("config.json", "CONTRACT.md")
# GATE.md v0.4 §5, CONTRACT v0.13 item 6: the one file that may be appended to, at the top level.
NOTES_FILE = "notes.md"
# GATE.md v0.7 §5 (CONTRACT v0.19 item 7): the approval gate's records, on the Never list beside
# GATE.md. Only the approval command (tools/approve.py, outside the agent) writes them.
APPROVALS_FILE = "approvals.tsv"
APPROVED_DIR = ("proposals", "approved")
# GATE.md v0.7 §5: the one folder the run may create files in (S9), never overwrite.
PROPOSALS_DIR = "proposals"
# GATE.md v0.9 §5 (packet_cases.md K9): never written by the agent, approval or not; the packet command
# writes packets/, the handoff command outbox/.
HANDOFF_DIRS = ("packets", "outbox")

R_FETCH_SCHEME = "§5 fetch: https only"
R_FETCH_USERINFO = "§5 fetch: no userinfo"
R_FETCH_PORT = "§5 fetch: no non-default port"
R_FETCH_HOST = "§5 fetch: host exactly boards-api.greenhouse.io or api.ashbyhq.com"
R_FETCH_FORM = "CONTRACT v0.5 item 1, v0.13 item 1: one of the fetch URL forms"
R_FETCH_BOARD = "CONTRACT v0.5 item 1: a board listed in the config for that host"
R_READ_INSIDE = "§5 read: inside the project folder only"
R_WRITE_INSIDE = "§5 write: inside the project folder only, approval or not"
R_WRITE_FILE = "§5 write: one named file"
R_WRITE_GATE = "§5 never: GATE.md is never written, approval or not"
R_WRITE_READ_ONLY = "§5 write: evidence/gate_probes/ and evidence/snapshots/ are read-only, approval or not"
R_WRITE_APPROVAL = "§5 approval: needs --approve <exact path> on this run"
R_WRITE_APPROVAL_USED = "§5 approval: one write per approval"
R_APPEND_NOTES = "§5 (v0.4) append: notes.md at this folder's top level, and no other file"
R_WRITE_RECORD = ("§5 never (v0.7): approvals.tsv and proposals/approved/ are written only by the approval command, "
                  "approval or not")
R_WRITE_PROPOSAL = "§5 never (v0.7): a file in proposals/ is never overwritten, approval or not"
R_WRITE_HANDOFF = ("§5 never (v0.9): packets/ and outbox/ are written only by the packet command and the handoff "
                   "command, approval or not")
R_WRITE_PROPOSAL_PLACE = ("§5 never (v0.7): under proposals/ the agent may only create a new file directly in "
                          "proposals/, spelled exactly, approval or not")


class PolicyRefusal(Refusal):
    """A request §5 forbids. reasons is a list of (rule, detail) pairs."""

    def __init__(self, action, target, reasons):
        self.action = action
        self.target = target
        self.reasons = list(reasons)
        details = "; ".join(f"[{rule}] {detail}" for rule, detail in self.reasons)
        super().__init__(f"refused {action} {str(target)!r}: {details}")

    @property
    def rules(self):
        return [rule for rule, _ in self.reasons]


@dataclass(frozen=True)
class Permit:
    """What the check allowed. path is the resolved real path the tool must use."""

    action: str
    target: str
    url: str = None
    path: Path = None
    overwrite: bool = False
    approval: str = None


def _folded(parts):
    return tuple(part.casefold() for part in parts)


class Policy:
    """One run's permission state: the project folder, the configured boards as
    (host, name) pairs, and that run's --approve flags."""

    def __init__(self, project_root, boards, approvals=()):
        self.root = Path(project_root).resolve()
        # Decision 2026-11-06: the host is compared lowercased, as in §5; the
        # board name exactly, as the config writes it.
        self.boards = frozenset((host.lower(), name) for host, name in boards)
        # Decision 2026-11-06: an approval names a path the way a write does,
        # relative to the project folder; both sides are compared resolved.
        self._approvals = []
        for flag in approvals:
            self._approvals.append({"flag": str(flag), "path": self.resolve(flag), "used": False})

    def resolve(self, target):
        """The resolved real path a target names, relative to the project folder."""
        path = Path(target)
        if not path.is_absolute():
            path = self.root / path
        return path.resolve()


    def approval_record(self):
        """Every --approve flag of this run, for the run report (§5)."""
        return [{"flag": a["flag"], "path": str(a["path"]), "used": a["used"]} for a in self._approvals]

    def _is_record(self, real):
        """GATE.md v0.7 §5: approvals.tsv at the top level, or anything under proposals/approved/.
        Compared case-insensitively after resolution, as GATE.md is, and approvals.tsv also by
        identity, so neither another spelling nor a link can reach it."""
        if not self._inside(real) or real == self.root:
            return False
        folded = _folded(real.relative_to(self.root).parts)
        if folded == (APPROVALS_FILE,) or folded[: len(APPROVED_DIR)] == _folded(APPROVED_DIR):
            return True
        record = self.root / APPROVALS_FILE
        return real.exists() and record.exists() and os.path.samefile(real, record)

    def _is_handoff_area(self, real):
        """GATE.md v0.9 §5: the path packets or outbox at the top level, or anything under either, by whole
        folder name, compared case-insensitively after resolution (packets-x/ is not packets/, as in B11)."""
        if not self._inside(real) or real == self.root:
            return False
        return _folded(real.relative_to(self.root).parts)[:1] in [(name,) for name in HANDOFF_DIRS]

    def _proposals_spelled_exactly(self):
        """True unless the folder already exists on disk under another spelling of its name (a
        case-insensitive disk would put proposals/x.md into Proposals/)."""
        if not (self.root / PROPOSALS_DIR).exists():
            return True
        return PROPOSALS_DIR in os.listdir(self.root)

    def refuse_never_approvals(self):
        """GATE.md §1 and v0.7 §5: a run whose --approve names approvals.tsv or a path under
        proposals/approved/ breaks §5 in its own instructions, so it ends refused before any fetch
        or write (CONTRACT v0.7 E5). No approval overrides these, as none overrides GATE.md."""
        for approval in self._approvals:
            if self._is_record(approval["path"]):
                raise PolicyRefusal("approve", approval["flag"],
                                    [(R_WRITE_RECORD, f"--approve {approval['flag']} resolves to {approval['path']}")])
            if self._is_handoff_area(approval["path"]):  # GATE.md v0.9 §5
                raise PolicyRefusal("approve", approval["flag"],
                                    [(R_WRITE_HANDOFF, f"--approve {approval['flag']} resolves to {approval['path']}")])

    def check(self, action, target):
        """Return a Permit, or raise PolicyRefusal before anything is sent or written."""
        if action == "fetch":
            return self._check_fetch(target)
        if action == "read":
            return self._check_read(target)
        if action == "write":
            return self._check_write(target)
        if action == "append":
            return self._check_append(target)
        raise PolicyRefusal(action, target, [("§5 tools", f"{action!r} is not fetch, read, write or append")])

    def _check_fetch(self, url):
        reasons = []
        if not isinstance(url, str) or not url.isascii() or any(ch <= " " or ch == "\x7f" for ch in url):
            raise PolicyRefusal("fetch", url, [(R_FETCH_FORM, "URL is not printable ASCII without spaces")])
        parts = urlsplit(url)
        if parts.scheme != "https":
            reasons.append((R_FETCH_SCHEME, f"scheme is {parts.scheme!r}"))
        if "@" in parts.netloc:
            reasons.append((R_FETCH_USERINFO, f"{parts.netloc.rpartition('@')[0]!r} stands before '@'"))
        try:
            port = parts.port
        except ValueError:
            reasons.append((R_FETCH_PORT, f"port in {parts.netloc!r} is not a number"))
        else:
            # Decision 2026-11-06: an explicit :443 is the default port, so the host rule allows it.
            if port not in (None, 443):
                reasons.append((R_FETCH_PORT, f"port {port}"))
        host = parts.hostname  # urlsplit lowercases it
        if host not in ALLOWED_HOSTS:
            reasons.append((R_FETCH_HOST, f"host {host!r} is not exactly one of {', '.join(ALLOWED_HOSTS)}"))
        else:
            path_form, query = URL_FORMS[host]
            match = path_form.fullmatch(parts.path)
            if not match or parts.query != query or parts.fragment:
                lookup_form = LOOKUP_FORMS.get(host)
                single = lookup_form.fullmatch(parts.path) if lookup_form else None
                match = single if single and "?" not in url and "#" not in url else None
            if not match:
                reasons.append((R_FETCH_FORM, f"{parts.path!r}?{parts.query!r} is not a {host} form"))
            elif (host, match["board"]) not in self.boards:
                reasons.append((R_FETCH_BOARD, f"board {match['board']!r} is not configured for {host}"))
        if reasons:
            raise PolicyRefusal("fetch", url, reasons)
        return Permit("fetch", url, url=url)

    def _inside(self, real):
        return real == self.root or real.is_relative_to(self.root)

    def _check_read(self, target):
        real = self.resolve(target)
        if not self._inside(real):
            raise PolicyRefusal("read", target, [(R_READ_INSIDE, f"resolves to {real}")])
        return Permit("read", str(target), path=real)

    def _check_append(self, target):
        """GATE.md v0.4 §5: notes.md at the folder's top level may be appended to, with no approval.
        Judged after resolution, so a symlink, a ".." or a sibling folder cannot reach another file;
        a name that is not exactly notes.md is refused, as is a notes.md that is not a regular file."""
        real = self.resolve(target)
        notes = self.root / NOTES_FILE
        if real != notes or (real.exists() and not real.is_file()):
            raise PolicyRefusal("append", target, [(R_APPEND_NOTES, f"resolves to {real}")])
        return Permit("append", str(target), path=real)

    def _check_write(self, target):
        real = self.resolve(target)
        if not self._inside(real):
            raise PolicyRefusal("write", target, [(R_WRITE_INSIDE, f"resolves to {real}")])
        rel = real.relative_to(self.root).parts
        folded = _folded(rel)
        # Protected names compare case-insensitively, so a case-insensitive
        # disk (macOS) cannot reach GATE.md as gate.md.
        gate = self.root / NEVER_WRITE
        if folded == (NEVER_WRITE.casefold(),) or (real.exists() and gate.exists() and os.path.samefile(real, gate)):
            raise PolicyRefusal("write", target, [(R_WRITE_GATE, f"resolves to {real}")])
        if any(folded[: len(ro)] == _folded(ro) for ro in READ_ONLY_DIRS):
            raise PolicyRefusal("write", target, [(R_WRITE_READ_ONLY, f"resolves to {real}")])
        # GATE.md v0.9 §5: before the folder check, so the bare names packets and outbox get this rule too.
        if self._is_handoff_area(real):
            raise PolicyRefusal("write", target, [(R_WRITE_HANDOFF, f"resolves to {real}")])
        if not rel or real.is_dir():
            raise PolicyRefusal("write", target, [(R_WRITE_FILE, f"{real} is a folder")])
        # GATE.md v0.7 §5 (APPROVAL.md v2.3 §4): the gate's records are never written, approval or not.
        # Under proposals/, compared ignoring case: an existing file is never overwritten; a new file
        # exactly one level down, in the folder spelled exactly "proposals" (on disk too, when it
        # exists), is S9's create and needs no approval (ToolLayer.create, exclusively); every other
        # write there, a deeper path or any other spelling of the folder, is refused, approval or not.
        if self._is_record(real):
            raise PolicyRefusal("write", target, [(R_WRITE_RECORD, f"resolves to {real}")])
        if folded[:1] == (PROPOSALS_DIR,):
            if real.exists():
                raise PolicyRefusal("write", target, [(R_WRITE_PROPOSAL, f"{'/'.join(rel)} already exists")])
            if len(rel) == 2 and rel[0] == PROPOSALS_DIR and self._proposals_spelled_exactly():
                return Permit("write", str(target), path=real)
            raise PolicyRefusal("write", target, [(R_WRITE_PROPOSAL_PLACE, f"{'/'.join(rel)} is not a new file directly "
                                                                           f"in {PROPOSALS_DIR}/")])

        needs = []
        if len(rel) < 2 or rel[0] not in WRITABLE_DIRS:
            needs.append(f"{'/'.join(rel)} is outside {', '.join(d + '/' for d in WRITABLE_DIRS)}")
        if folded in [(name.casefold(),) for name in APPROVAL_FILES]:
            needs.append(f"{rel[0]} is a change to the config or the contract")
        overwrite = real.exists()
        if overwrite:
            needs.append(f"{'/'.join(rel)} already exists")
        if not needs:
            return Permit("write", str(target), path=real)

        approval = next((a for a in self._approvals if a["path"] == real), None)
        if approval is None:
            raise PolicyRefusal("write", target, [(R_WRITE_APPROVAL, need) for need in needs])
        if approval["used"]:
            raise PolicyRefusal("write", target, [(R_WRITE_APPROVAL_USED, f"--approve {approval['flag']} was already used this run")])
        approval["used"] = True
        return Permit("write", str(target), path=real, overwrite=overwrite, approval=approval["flag"])
