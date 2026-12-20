"""The private folder (PERSONAL.md, The private folder): where real data lives, and the only place private runs write.

Private mode reads a folder only when the command line names it with --private-dir; there is no default. The
folder is refused when it is inside this repo, when this repo is inside it, or when it sits in any git work tree,
so nothing in it can be committed by accident. Paths are resolved first, so a symlink that points into the repo
is refused too. Every file private mode writes carries MARKER: tests/test_personal_privacy.py scans every file
git would commit and fails if one holds it.

The folder's layout:
    profile.json                   the private profile (profile.py)
    boards.json                    the private board list, with the approval (boards.py)
    imports/<UTC time>-applications.json   each import of the tracker (applications.py); never overwritten
    state/<system>-<name>.json     one state file per board, as in the course loop (board_state.py)
    runs/<run id>/                 saved answers, trace, digest (run.py)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .. import policy
from ..errors import Refused

# Split in two so that no file in the repo holds the joined marker, not even this one.
MARKER = "PRIVATE-MODE" + "-OUTPUT of the job-search agent (P1): real data, never commit"
REPO = Path(__file__).resolve().parent.parent.parent
PROFILE, BOARDS, IMPORTS, STATE, RUNS = "profile.json", "boards.json", "imports", "state", "runs"


@dataclass(frozen=True)
class PrivateDir:
    root: Path

    @property
    def profile(self) -> Path:
        return self.root / PROFILE

    @property
    def boards(self) -> Path:
        return self.root / BOARDS

    @property
    def imports(self) -> Path:
        return self.root / IMPORTS

    @property
    def state(self) -> Path:
        return self.root / STATE

    @property
    def runs(self) -> Path:
        return self.root / RUNS

    def files(self) -> policy.Files:
        """A private run's permission policy: writes only in runs/ and state/, reads only in the folder's own files."""
        return policy.Files(self.root, write_roots=[RUNS, STATE], read_roots=[PROFILE, BOARDS, IMPORTS, STATE, RUNS])

    def import_files(self) -> policy.Files:
        """For an import of the tracker: writes only in imports/ (a new file each time)."""
        return policy.Files(self.root, write_roots=[IMPORTS], read_roots=[IMPORTS, BOARDS])

    def board_list_files(self) -> policy.Files:
        """For building or approving the board list: writes only boards.json (through a temporary file beside it)."""
        return policy.Files(self.root, write_roots=[BOARDS, BOARDS + ".tmp"], read_roots=[BOARDS])


def open_private_dir(path, repo: Path = REPO, create: bool = False) -> PrivateDir:
    """The private folder named on the command line, or Refused saying why it cannot be used."""
    if path is None or not str(path).strip():
        raise Refused("refused: private mode needs --private-dir, the folder outside this repo that holds your data")
    given = Path(str(path)).expanduser()
    if not given.is_absolute():
        raise Refused("refused: --private-dir must be an absolute path (or start with ~)")
    root = given.resolve()
    repo = Path(repo).resolve()
    if root == repo or repo in root.parents:
        raise Refused("refused: the private folder is inside this repo; real data must stay outside it")
    if root in repo.parents:
        raise Refused("refused: this repo is inside the private folder; pick a folder that holds only private data")
    work_tree = git_work_tree(root)
    if work_tree is not None:
        raise Refused(f"refused: the private folder is inside a git work tree ({work_tree}); real data stays outside git")
    if not root.is_dir():
        if not create:
            raise Refused("refused: the private folder does not exist; create it first (PERSONAL.md, The private folder)")
        root.mkdir(parents=True)
    return PrivateDir(root)


def git_work_tree(path: Path):
    """The nearest folder at or above `path` that holds .git, or None."""
    for folder in [Path(path), *Path(path).parents]:
        if (folder / ".git").exists():
            return folder
    return None


def stamped(data: dict) -> dict:
    """The same JSON object with the marker as its first key."""
    return {"_private": MARKER, **{k: v for k, v in data.items() if k != "_private"}}


def marker_comment() -> str:
    """The marker as the last line of a Markdown file (an HTML comment, so it does not show when rendered)."""
    return f"<!-- {MARKER} -->"
