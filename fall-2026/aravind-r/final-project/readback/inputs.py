"""Load and validate a dataset directory (CONTRACT.md §2).

A dataset directory holds rubric-v0.md (Markdown table: ID, Clause, Kind), items.jsonl,
policy.json and split.json. Every problem raises InputError with the file and reason.
"""
import json
from pathlib import Path

from .canon import sha256_hex


class InputError(Exception):
    pass


class Clause(object):
    __slots__ = ("id", "text", "kind", "line_no")

    def __init__(self, id, text, kind, line_no):
        self.id, self.text, self.kind, self.line_no = id, text, kind, line_no

    def __repr__(self):
        return "Clause(%r, %r)" % (self.id, self.text[:40])


def _cells(line):
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    return [c.strip() for c in s[1:-1].split("|")]


class Rubric(object):
    """A parsed rubric. `clauses` keeps file order, which is the deterministic rubric order."""

    def __init__(self, raw, name="rubric"):
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        self.raw = raw
        self.name = name
        self.sha256 = sha256_hex(raw)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise InputError("%s: not UTF-8" % name)
        self.lines = text.split("\n")
        self.clauses = []
        header = None
        for i, line in enumerate(self.lines):
            cells = _cells(line)
            if cells is None:
                if header is not None and self.clauses:
                    break  # the table has ended
                continue
            if header is None:
                if [c.lower() for c in cells] == ["id", "clause", "kind"]:
                    header = i
                continue
            if i == header + 1:
                if not all(c and set(c) <= set("-: ") for c in cells):
                    raise InputError("%s line %d: expected the table separator row" % (name, i + 1))
                continue
            if len(cells) != 3:
                raise InputError("%s line %d: expected 3 cells (ID, Clause, Kind), got %d"
                                 % (name, i + 1, len(cells)))
            cid, ctext, kind = cells
            if not cid or not ctext:
                raise InputError("%s line %d: empty clause ID or text" % (name, i + 1))
            if cid in self.by_id_map():
                raise InputError("%s line %d: duplicate clause ID %s" % (name, i + 1, cid))
            self.clauses.append(Clause(cid, ctext, kind, i))
        if header is None:
            raise InputError("%s: no table with header | ID | Clause | Kind |" % name)
        if not self.clauses:
            raise InputError("%s: the clause table is empty" % name)

    def by_id_map(self):
        return {c.id: c for c in self.clauses}

    def clause(self, cid):
        m = self.by_id_map()
        if cid not in m:
            raise InputError("%s: no clause %s" % (self.name, cid))
        return m[cid]

    @property
    def ids(self):
        return [c.id for c in self.clauses]

    def with_clause_text(self, cid, new_text):
        """Bytes of this rubric with one clause cell replaced; every other line is unchanged."""
        if not isinstance(new_text, str) or not new_text.strip():
            raise InputError("new clause text is empty")
        if "|" in new_text or "\n" in new_text or "\r" in new_text:
            raise InputError("new clause text may not contain '|' or a line break")
        c = self.clause(cid)
        lines = list(self.lines)
        lines[c.line_no] = "| %s | %s | %s |" % (c.id, new_text.strip(), c.kind)
        return "\n".join(lines).encode("utf-8")


def load_rubric(path):
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise InputError("%s: %s" % (path, e))
    return Rubric(raw, name=path.name)


def load_items(path):
    path = Path(path)
    items = []
    seen = set()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise InputError("%s: %s" % (path, e))
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as e:
            raise InputError("%s line %d: not JSON (%s)" % (path.name, n, e))
        if not isinstance(item, dict):
            raise InputError("%s line %d: not an object" % (path.name, n))
        iid = item.get("id")
        if not isinstance(iid, str) or not iid:
            raise InputError("%s line %d: id must be a nonempty string" % (path.name, n))
        if iid in seen:
            raise InputError("%s line %d: duplicate id %s" % (path.name, n, iid))
        if not isinstance(item.get("output"), str):
            raise InputError("%s line %d: output must be a string" % (path.name, n))
        ctx = item.get("context", {})
        if not isinstance(ctx, dict) or not all(
                isinstance(k, str) and isinstance(v, str) and v for k, v in ctx.items()):
            raise InputError("%s line %d: context must map source names to relative paths" % (path.name, n))
        if "output" in ctx:
            raise InputError("%s line %d: 'output' is reserved for the item's output" % (path.name, n))
        seen.add(iid)
        items.append(item)
    if not items:
        raise InputError("%s: no items" % path.name)
    return items


def load_policy(path):
    path = Path(path)
    try:
        policy = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise InputError("%s: %s" % (path, e))
    validate_policy(policy, path.name)
    return policy


def validate_policy(policy, name="policy.json"):
    if not isinstance(policy, dict):
        raise InputError("%s: not an object" % name)
    default = policy.get("default")
    clauses = policy.get("clauses", {})
    if not isinstance(default, list) or not all(isinstance(s, str) for s in default):
        raise InputError("%s: default must be a list of source names" % name)
    if not isinstance(clauses, dict) or not all(
            isinstance(v, list) and all(isinstance(s, str) for s in v) for v in clauses.values()):
        raise InputError("%s: clauses must map clause IDs to lists of source names" % name)
    known = policy.get("contexts")
    if known is not None:
        if not isinstance(known, dict):
            raise InputError("%s: contexts must be an object" % name)
        for src in default + [s for v in clauses.values() for s in v]:
            if src not in known:
                raise InputError("%s: source %r is not declared in contexts" % (name, src))


def load_split(path, item_ids):
    path = Path(path)
    try:
        raw = path.read_bytes()
        split = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as e:
        raise InputError("%s: %s" % (path, e))
    if not isinstance(split, dict) or set(split) != {"dev", "heldout"}:
        raise InputError("%s: must have exactly the keys dev and heldout" % path.name)
    for k in ("dev", "heldout"):
        v = split[k]
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or len(set(v)) != len(v):
            raise InputError("%s: %s must be a list of unique item IDs" % (path.name, k))
        unknown = [x for x in v if x not in item_ids]
        if unknown:
            raise InputError("%s: %s lists unknown items %s" % (path.name, k, unknown))
    overlap = set(split["dev"]) & set(split["heldout"])
    if overlap:
        raise InputError("%s: dev and heldout overlap on %s" % (path.name, sorted(overlap)))
    return split, sha256_hex(raw)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_relative(path):
    """Path as recorded in ledgers: POSIX, relative to the project root when inside it."""
    p = Path(path).resolve()
    try:
        return p.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(p)


def resolve_recorded(path):
    """Inverse of project_relative; absolute paths (older ledgers) are kept as they are."""
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


class Dataset(object):
    def __init__(self, root, rubric_path=None):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise InputError("%s: not a folder" % root)
        self.rubric = load_rubric(rubric_path or self.root / "rubric-v0.md")
        self.items = load_items(self.root / "items.jsonl")
        self.items_by_id = {i["id"]: i for i in self.items}
        self.policy = load_policy(self.root / "policy.json")
        self.split, self.split_sha256 = load_split(self.root / "split.json", self.items_by_id)

    def split_ids(self, name):
        if name not in self.split:
            raise InputError("unknown split %r" % name)
        return list(self.split[name])


def load_dataset(root, rubric_path=None):
    return Dataset(root, rubric_path)
