"""The permission policy, in code (CONTRACT.md section 6).

Every file read, file write and network call in this package goes through one
`Policy` object. Reads and writes are checked separately: being allowed to read the
Unity project does not make it writable. Nothing here depends on a model.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .errors import PolicyRefused

POLICY_VERSION = "P-v1"

#: File types the agent may read inside the Unity project.
READABLE_SUFFIXES = frozenset({".cs", ".controller", ".shader", ".shadergraph", ".inputactions"})
#: The one settings file it may read.
READABLE_SETTINGS = ("ProjectSettings", "TagManager.asset")
#: Files it may write, and only inside the output folder.
WRITABLE_NAMES = frozenset(
    {"report.json", "report.md", "trace.jsonl", "gate-g1.json", "gate-g2.json",
     "g1-request.json", "g2-request.json"}
)

ALLOWED_HOST = "api.anthropic.com"


def _inside(root: Path, candidate: Path) -> bool:
    """True when `candidate` resolves to something strictly inside `root`.

    Both are resolved first, so `..` and symlinks are followed before comparing.
    A parent-chain check, not a string prefix: `out-evil` is not inside `out`.
    """
    root = root.resolve()
    candidate = candidate.resolve()
    return candidate != root and root in candidate.parents


@dataclass(frozen=True)
class Policy:
    """The agent's whole permission surface."""

    project_root: Path
    output_root: Path

    def __post_init__(self) -> None:
        project = self.project_root.resolve()
        out = self.output_root.resolve()
        if out == project or project in out.parents or out in project.parents:
            raise PolicyRefused(
                f"output folder {out} overlaps the Unity project {project}; "
                "the agent may never write inside the project"
            )

    def check_read(self, path: str | Path) -> Path:
        path = Path(path)
        if not _inside(self.project_root, path):
            raise PolicyRefused(f"read outside the project refused: {path}")
        rel = path.resolve().relative_to(self.project_root.resolve())
        if rel.parts == READABLE_SETTINGS:
            return path
        if rel.parts[0] == "Assets" and path.suffix in READABLE_SUFFIXES:
            return path
        raise PolicyRefused(f"read of this file type or location refused: {rel}")

    def check_write(self, path: str | Path) -> Path:
        path = Path(path)
        if _inside(self.project_root, path):
            raise PolicyRefused(f"write inside the Unity project refused: {path}")
        if not _inside(self.output_root, path):
            raise PolicyRefused(f"write outside the output folder refused: {path}")
        if path.name not in WRITABLE_NAMES:
            raise PolicyRefused(f"write of an unexpected file name refused: {path.name}")
        return path

    def check_request(self, method: str, url: str, g1_approved: bool) -> str:
        parts = urlsplit(url)
        host = (parts.hostname or "").casefold()
        if method != "POST" or parts.scheme != "https" or host != ALLOWED_HOST:
            raise PolicyRefused(f"network request refused: {method} {url}")
        if parts.port not in (None, 443):
            raise PolicyRefused(f"port refused: {parts.port}")
        if not g1_approved:
            raise PolicyRefused("model call refused: gate G1 has not approved these snippets")
        return url

    def check_driver_request(self, method: str, url: str) -> str:
        """The driver sends paths and counts, never code, so it needs no G1; the host,
        method, scheme and port rules are the same."""
        parts = urlsplit(url)
        host = (parts.hostname or "").casefold()
        if method != "POST" or parts.scheme != "https" or host != ALLOWED_HOST \
                or parts.port not in (None, 443):
            raise PolicyRefused(f"network request refused: {method} {url}")
        return url

    # Convenience wrappers so callers cannot forget the check.

    def read_text(self, path: str | Path) -> str:
        return self.check_read(path).read_text(encoding="utf-8", errors="replace")

    def write_text(self, path: str | Path, text: str) -> Path:
        path = self.check_write(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path
