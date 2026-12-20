"""What a teacher's check is bound to (packet/plan.md, contract 1, Dec 17, 2026).

A check stores a fingerprint of each part it names, taken from the draft the Author page had
loaded. At render a check counts only while the part's fingerprint is the same, so a later
edit, merge, add, delete or re-run that changes the part clears it, and so does a part id that
comes to name other content. A checked part is touchable only when every drawn child of it is
touchable too (option A): Explore takes the smallest region under the finger, so an unchecked
child would otherwise speak with its parent's name.
"""

import hashlib
import json
import re
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from typing import Any

from app.models.regions import RegionsFile

Ring = tuple[tuple[float, float], ...]
SUGGESTION_ID = re.compile(r"^s\d+$")  # spill suggestions (render/regions_json.py), never parts


@dataclass(frozen=True)
class PartView:
    """One part as the teacher reviews it: what its fingerprint is made of."""

    id: str
    label: str
    description: str | None
    pieces: tuple[Ring, ...]  # polygon_mm of every region piece of the part
    members: tuple[str, ...]  # ids of the parts merged into it
    parent: str | None


def _digest(obj: Any) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _pieces(p: PartView) -> list[list[list[float]]]:
    return sorted([[list(pt) for pt in ring] for ring in p.pieces])


def fingerprints(parts: Sequence[PartView]) -> dict[str, str]:
    """Each part's sha256 over its label, description, pieces, merged members, parent, and
    each child's id with a hash of the child's pieces. Independent of the input order."""
    children: dict[str, list[PartView]] = {}
    for p in parts:
        if p.parent is not None:
            children.setdefault(p.parent, []).append(p)
    out: dict[str, str] = {}
    for p in parts:
        kids = sorted(children.get(p.id, []), key=lambda c: c.id)
        out[p.id] = _digest(
            {
                "label": p.label,
                "description": p.description,
                "pieces": _pieces(p),
                "members": sorted(p.members),
                "parent": p.parent,
                "children": [[c.id, _digest(_pieces(c))] for c in kids],
            }
        )
    return out


def part_views(file: RegionsFile, members: Mapping[str, Sequence[str]]) -> list[PartView]:
    """The parts of a regions file, spill suggestions left out. A part's main region (the
    one whose id is the part id) gives its label, description and parent."""
    by_part: dict[str, list[Any]] = {}
    for r in file.regions:
        if SUGGESTION_ID.match(r.id):
            continue
        by_part.setdefault(r.id.partition("_")[0], []).append(r)
    views = []
    for pid, rs in by_part.items():
        main = next((r for r in rs if r.id == pid), rs[0])
        views.append(
            PartView(
                id=pid,
                label=main.label,
                description=main.description,
                pieces=tuple(tuple((float(x), float(y)) for x, y in r.polygon_mm) for r in rs),
                members=tuple(members.get(pid, ())),
                parent=main.parent,
            )
        )
    return views


def with_children_checked(
    fresh: Set[str], parent_of: Mapping[str, str | None], suggestions: Set[str] = frozenset()
) -> set[str]:
    """The parts of fresh whose every drawn child is in the result too, all the way down.
    A suggestion is nobody's child: it is drawn for the teacher and never touchable."""
    children: dict[str, list[str]] = {}
    for child, parent in parent_of.items():
        if parent is not None and child not in suggestions:
            children.setdefault(parent, []).append(child)
    memo: dict[str, bool] = {}

    def ok(pid: str, path: frozenset[str]) -> bool:
        if pid not in memo:
            memo[pid] = (
                pid in fresh
                and pid not in path
                and all(ok(c, path | {pid}) for c in children.get(pid, []))
            )
        return memo[pid]

    return {p for p in fresh if ok(p, frozenset())}


@dataclass(frozen=True)
class CheckState:
    touchable: frozenset[str]  # part ids: a fresh check, and every drawn child touchable
    stale: tuple[str, ...]  # part ids still on the sheet whose latest check no longer matches
    fingerprints: dict[str, str]  # part id -> fingerprint now


def check_state(
    file: RegionsFile,
    checks: Mapping[str, str | None],
    members: Mapping[str, Sequence[str]],
) -> CheckState:
    """checks: part id -> the fingerprint its latest check stored ("" for a check stored
    before checks were bound), or None when the latest word on the part is an uncheck."""
    views = part_views(file, members)
    now = fingerprints(views)
    fresh = {p for p, fp in checks.items() if fp and now.get(p) == fp}
    stale = tuple(
        sorted(p for p, fp in checks.items() if fp is not None and p in now and p not in fresh)
    )
    touchable = with_children_checked(fresh, {v.id: v.parent for v in views})
    return CheckState(touchable=frozenset(touchable), stale=stale, fingerprints=now)
