"""Builds the index of names a Unity project defines (CONTRACT.md sections 2 and 3).

Parsing is line-based on purpose: Unity's YAML uses custom tags that a stock YAML
loader rejects, and the fields needed here are on predictable lines.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .policy import Policy

KINDS = ("animator_param", "shader_prop", "tag", "layer", "input_action")

#: Unity's built-in tags, valid even though TagManager.asset does not list them.
BUILTIN_TAGS = frozenset(
    {"Untagged", "Respawn", "Finish", "EditorOnly", "MainCamera", "Player", "GameController"}
)
#: Unity's built-in layers (slots 0, 1, 2, 4, 5).
BUILTIN_LAYERS = frozenset({"Default", "TransparentFX", "Ignore Raycast", "Water", "UI"})

_SHADER_PROP = re.compile(r"^\s*(?:\[[^\]]*\]\s*)*(_\w+)\s*\(")


@dataclass
class Index:
    names: dict[str, set[str]] = field(default_factory=lambda: {k: set() for k in KINDS})
    sources: list[str] = field(default_factory=list)
    #: kinds whose definitions could not be read (e.g. a Git LFS pointer), with why
    unreadable: dict[str, list[str]] = field(default_factory=dict)

    def defines(self, kind: str, name: str) -> bool:
        if kind in CASE_INSENSITIVE:
            return name.casefold() in {n.casefold() for n in self.names[kind]}
        return name in self.names[kind]

    def as_json(self) -> dict:
        return {k: sorted(v) for k, v in self.names.items()}


#: Unity's Input System compares action and map names without case
#: ("name comparisons are case-insensitive", InputActionAsset docs). Tags, layers,
#: animator parameters and shader properties are compared with case.
CASE_INSENSITIVE = {"input_action"}


def parse_controller(text: str) -> set[str]:
    names, inside = set(), False
    for line in text.splitlines():
        if line.strip().startswith("m_AnimatorParameters:"):
            inside = True
            continue
        if inside:
            m = re.match(r"^\s*-\s*m_Name:\s*(.+?)\s*$", line)
            if m:
                names.add(m.group(1))
            elif re.match(r"^\s{0,2}m_\w+:", line):
                inside = False
    return names


def parse_shader(text: str) -> set[str]:
    names, inside, depth = set(), False, 0
    for line in text.splitlines():
        if not inside and line.strip().startswith("Properties"):
            inside = True
        if inside:
            m = _SHADER_PROP.match(line)
            if m and depth == 1:
                names.add(m.group(1))
            depth += line.count("{") - line.count("}")
            if depth <= 0 and "}" in line:
                break
    return names


def parse_shadergraph(text: str) -> set[str]:
    """A .shadergraph file is several JSON objects one after another. The graph object
    lists its properties by id; each property's reference name (what C# must use) is
    its override name if set, otherwise its generated default name."""
    decoder, objects, i = json.JSONDecoder(), [], 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        obj, i = decoder.raw_decode(text, i)
        objects.append(obj)
    graph = next((o for o in objects if o.get("m_Type", "").endswith("GraphData")), None)
    if graph is None:
        return set()
    ids = {p.get("m_Id") for p in graph.get("m_Properties", [])}
    names = set()
    for o in objects:
        if o.get("m_ObjectId") in ids:
            ref = o.get("m_OverrideReferenceName") or o.get("m_DefaultReferenceName")
            if ref:
                names.add(ref)
    return names


def parse_tag_manager(text: str) -> tuple[set[str], set[str]]:
    tags, layers, section = set(), set(), None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "tags:":
            section = "tags"
            continue
        if stripped == "layers:":
            section = "layers"
            continue
        m = re.match(r"^\s*-\s?(.*?)\s*$", line)
        if m and section:
            if m.group(1):
                (tags if section == "tags" else layers).add(m.group(1))
        elif stripped and not stripped.startswith("-"):
            section = None
    return tags, layers


def parse_input_actions(text: str) -> set[str]:
    data = json.loads(text)
    names = set()
    for amap in data.get("maps", []):
        for action in amap.get("actions", []):
            names.add(action["name"])
            names.add(f"{amap['name']}/{action['name']}")
    return names


_KINDS_FROM = {
    ".controller": ("animator_param",), ".shader": ("shader_prop",),
    ".shadergraph": ("shader_prop",), ".inputactions": ("input_action",),
    "TagManager.asset": ("tag", "layer"),
}


def build_index(policy: Policy, files: list[Path]) -> Index:
    index = Index()
    index.names["tag"] |= BUILTIN_TAGS
    index.names["layer"] |= BUILTIN_LAYERS
    for path in files:
        if path.suffix == ".cs":
            continue
        text = policy.read_text(path)
        rel = path.relative_to(policy.project_root).as_posix()
        index.sources.append(rel)
        if text.startswith("version https://git-lfs.github.com/spec/"):
            # Found on a real project (Boss Room): the file is a Git LFS pointer, not
            # the asset. Reading it as the asset would make every name look undefined.
            for kind in _KINDS_FROM.get(path.suffix, _KINDS_FROM.get(path.name, ())):
                index.unreadable.setdefault(kind, []).append(f"{rel} is a Git LFS pointer")
            continue
        if path.suffix == ".controller":
            index.names["animator_param"] |= parse_controller(text)
        elif path.suffix == ".shader":
            index.names["shader_prop"] |= parse_shader(text)
        elif path.suffix == ".shadergraph":
            index.names["shader_prop"] |= parse_shadergraph(text)
        elif path.suffix == ".inputactions":
            index.names["input_action"] |= parse_input_actions(text)
        elif path.name == "TagManager.asset":
            tags, layers = parse_tag_manager(text)
            index.names["tag"] |= tags
            index.names["layer"] |= layers
    return index
