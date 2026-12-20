"""Finds the string references in C# source (CONTRACT.md section 3).

A deliberately small scanner, not a C# parser. It removes comments, then looks for
the calls listed in the contract and reads their arguments. What it cannot read as a
single string literal it reports as `unverifiable`, never as `error`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

ANIMATOR_METHODS = (
    "SetFloat", "SetBool", "SetInteger", "SetTrigger", "ResetTrigger",
    "GetFloat", "GetBool", "GetInteger",
)
MATERIAL_METHODS = (
    "SetFloat", "SetColor", "SetTexture", "SetVector", "SetInt", "GetFloat",
    "GetColor", "GetTexture", "GetVector", "GetInt", "HasProperty",
    "SetInteger", "GetInteger",
)

_STRING = r'@?"(?:[^"\\\n]|\\.)*"'
_LITERAL = re.compile(r'^\s*@?"((?:[^"\\\n]|\\.)*)"\s*$')
_DECL = re.compile(r"\b(Animator|Material)\s+(\w+)\s*[;=,)]")
_CONST = re.compile(r"\b(?:const\s+string|static\s+readonly\s+string)\s+(\w+)\s*=\s*("
                    r'@?"(?:[^"\\\n]|\\.)*"' r")\s*;")
_HASH_CALL = re.compile(r"^(?:Animator\s*\.\s*StringToHash|Shader\s*\.\s*PropertyToID)\s*\(")
_IDENT = re.compile(r"^[A-Za-z_][\w.]*$")
_ASSIGN = re.compile(r"\b(?:var\s+)?(\w+)\s*=\s*(?:\w+\.)?GetComponent(?:InChildren|InParent)?"
                     r"<(Animator)>\(\)")


@dataclass(frozen=True)
class Reference:
    kind: str
    name: str          # the literal's text, or the argument as written if unverifiable
    literal: bool      # True when the argument is one plain string literal
    line: int
    snippet: str


def strip_comments(src: str) -> str:
    """Blank out // and /* */ comments, keeping strings and line numbers intact."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"' or (c == "@" and i + 1 < n and src[i + 1] == '"'):
            m = re.compile(_STRING).match(src, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append(re.sub(r"[^\n]", " ", src[i:j]))
            i = j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _split_args(src: str, start: int, close: str = ")") -> tuple[list[str], int]:
    """Split the argument list beginning at `start` (just after the opening bracket)."""
    args, depth, cur, i = [], 0, [], start
    string = re.compile(_STRING)
    while i < len(src):
        c = src[i]
        if c == '"' or (c == "@" and src[i + 1:i + 2] == '"') or \
                (c == "$" and src[i + 1:i + 2] == '"'):
            m = string.match(src, i + (1 if c == "$" else 0))
            if m:
                cur.append(src[i:m.end()])
                i = m.end()
                continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0 and c == close:
                args.append("".join(cur).strip())
                return args, i
            depth -= 1
        elif c == "," and depth == 0:
            args.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    return args, i


def _classify(kind: str, arg: str, line: int, snippet: str,
              consts: dict[str, str] | None = None) -> Reference | None:
    if consts and arg in consts:     # a string constant declared in the same file
        arg = consts[arg]
    m = _LITERAL.match(arg)
    if m:
        return Reference(kind, m.group(1), True, line, snippet)
    if _HASH_CALL.match(arg):
        return None  # e.g. SetBool(Animator.StringToHash("Run")): the inner call is checked
    if '"' in arg:   # concatenation, interpolation, or a literal inside an expression
        return Reference(kind, arg, False, line, snippet)
    if kind != "skipped_unknown_receiver" and _IDENT.match(arg):
        # a variable, a constant from another file, or a hash id: listed, not guessed
        return Reference("skipped_variable", arg, False, line, snippet)
    return None


def _receiver_types(src: str) -> dict[str, str]:
    types = {name: typ for typ, name in _DECL.findall(src)}
    types.update({name: typ for name, typ in _ASSIGN.findall(src)})
    return types


def _receiver(src: str, dot: int) -> str:
    """The expression just before `.Method(`: an identifier or `GetComponent<T>()`."""
    before = src[:dot].rstrip()
    m = re.search(r"GetComponent(?:InChildren|InParent)?<(\w+)>\(\)$", before)
    if m:
        return "<" + m.group(1) + ">"
    m = re.search(r"(\w+)$", before)
    return m.group(1) if m else ""


def scan(source: str) -> list[Reference]:
    src = strip_comments(source)
    lines = src.splitlines()      # comments removed: they are not sent to a model
    types = _receiver_types(src)
    consts = dict(_CONST.findall(src))
    refs: list[Reference] = []

    def add(kind: str, args: list[str], pos: int) -> None:
        line = src.count("\n", 0, pos) + 1
        snippet = lines[line - 1].strip() if line - 1 < len(lines) else ""
        for arg in args:
            ref = _classify(kind, arg, line, snippet, consts)
            if ref:
                refs.append(ref)

    for m in re.finditer(r"\.\s*(\w+)\s*\(", src):
        method, open_end = m.group(1), m.end()
        recv = _receiver(src, m.start())
        if recv.startswith("<"):
            recv_type = recv.strip("<>")
        elif recv in ("material", "sharedMaterial"):
            recv_type = "Material"
        else:
            recv_type = types.get(recv, "")
        args, _ = _split_args(src, open_end)
        first = args[:1]
        if recv == "Animator" and method == "StringToHash":
            add("animator_param", first, m.start())
        elif recv == "Shader" and method == "PropertyToID":
            add("shader_prop", first, m.start())
        elif recv == "LayerMask" and method == "NameToLayer":
            add("layer", first, m.start())
        elif recv == "LayerMask" and method == "GetMask":
            # GetMask(params string[]): also read an inline array of literals.
            # Found on a real project (Boss Room), where every call used new[] { ... }.
            arr = re.match(r"^new\s*(?:string)?\s*\[\s*\]\s*\{(.*)\}$", args[0].strip(),
                           re.S) if len(args) == 1 else None
            add("layer", _split_args(arr.group(1) + ")", 0)[0] if arr else args, m.start())
        elif recv == "GameObject" and method in ("FindWithTag", "FindGameObjectWithTag",
                                                  "FindGameObjectsWithTag"):
            add("tag", first, m.start())
        elif method == "CompareTag":
            add("tag", first, m.start())
        elif method == "FindAction":
            add("input_action", first, m.start())
        elif recv_type == "Animator" and method in ANIMATOR_METHODS:
            add("animator_param", first, m.start())
        elif recv_type == "Material" and method in MATERIAL_METHODS:
            add("shader_prop", first, m.start())
        elif not recv_type and method in ANIMATOR_METHODS + MATERIAL_METHODS:
            # Receiver type unknown: not guessed, but recorded so the report shows it.
            add("skipped_unknown_receiver", first, m.start())

    for m in re.finditer(r"\bactions\s*\[", src):
        args, _ = _split_args(src, m.end(), close="]")
        add("input_action", args[:1], m.start())

    tag_cmp = re.compile(r"\.tag\s*[!=]=\s*(" + _STRING + ")|("
                         + _STRING + r")\s*[!=]=\s*[\w.]*\.tag\b")
    for m in tag_cmp.finditer(src):
        add("tag", [m.group(1) or m.group(2)], m.start())

    refs.sort(key=lambda r: r.line)
    return refs
