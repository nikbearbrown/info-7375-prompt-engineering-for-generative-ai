#!/usr/bin/env python3
"""claimcheck -- open every link a document makes and see whether it resolves.

    python3 scripts/claimcheck.py                 # from the project root
    python3 scripts/claimcheck.py --root DIR      # check a different tree
    python3 scripts/claimcheck.py --verbose       # every advisory finding, not a summary
    python3 scripts/claimcheck.py --strict        # advisories become failures
    python3 scripts/claimcheck.py --json          # machine-readable report

WHY THIS EXISTS
---------------
"A link between documents is a claim.  Open every target and confirm it says
what the link says."  A packet of ten documents that cross-reference each other
is a set of claims about itself, and the cheapest way for it to become
dishonest is not a lie -- it is a rename.  A file moves, nine documents keep
pointing at where it used to be, and every one of them now asserts something
false while looking exactly as careful as it did before.

So this tool is the same idea as the rest of TraceCase, turned on the prose:
a citation is only worth something if something re-resolves it.  `agent/checker.py`
re-reads a log locator and compares bytes; this re-reads a markdown link and
compares it against the filesystem.  Neither one is allowed to guess.

WHAT IT CHECKS, AND WHAT IT DELIBERATELY DOES NOT
-------------------------------------------------
It decides three things, and reports two more without deciding them.

DECIDED (these set the exit code):

  1. Every relative markdown link in every .md file (sandbox/ excluded) resolves
     to a file or directory that exists.
  2. Every `#anchor` resolves to a heading that exists in the target document.
     A link to a real file at a section that was renamed is still a broken claim,
     and when a near miss exists ("#toolchain" against "## 2. Toolchain") the
     report names the heading that is actually there.
  3. Every directory and file named in CONTRACT.md section 1 exists.

REPORTED (printed under ADVISORY; no effect on the exit code without --strict):

  4. Code citations written as `agent/policy.py:28-47` in a link's *text*, where
     the destination is the whole file.  Those line numbers are a claim nothing
     else would check, so each is held against the file it points at: does the
     text name that file, and is the file that long?
  5. Every "N tests" claim and every command-tagged code block, listed with its
     source, so a human can see at a glance whether two documents disagree about
     the same number.

It does NOT run anything.  It does not execute a command it finds, it does not
run the test suite, and it never touches the network.  Items 4 and 5 decide
nothing on purpose: whether "72 tests" and "539 tests" are the same claim about
the same suite is a judgment -- a per-module count and a whole-suite count look
identical from here -- and a tool that guessed would be inventing a verdict.
That is the same split the contract draws in section 5 between what code may
decide and what a person must.

Everything printed below the "ADVISORY" line is in the second category and does
not move the exit code unless you pass --strict.

EXIT CODES
----------
  0  every link resolved and every contract path exists
  1  at least one broken link or missing contract path (or, with --strict, at
     least one advisory finding)

Python 3 standard library only.  Deterministic: no clock, no network, no
environment, and every list is sorted before it is printed, so two runs on the
same tree produce byte-identical output.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from urllib.parse import unquote

# --------------------------------------------------------------------------
# What is in scope
# --------------------------------------------------------------------------

#: Project-relative directories never scanned.  `sandbox/` is excluded by the
#: contract (section 1: "scratch; never cited by a document"); `service/target/`
#: is Maven build output and is not source.
SKIP_RELDIRS = frozenset({"sandbox", "service/target"})

#: Directory names skipped wherever they appear.
SKIP_DIRNAMES = frozenset({"__pycache__", "node_modules", ".git"})

#: Info strings that make a fenced block a block of commands.
COMMAND_LANGS = frozenset({
    "bash", "sh", "shell", "zsh", "console", "shell-session", "sh-session",
    "terminal", "command", "commands",
})

#: Modules that are not expected to exist in this tree.
STDLIB_MODULES = frozenset({
    "unittest", "venv", "pip", "pdb", "json.tool", "http.server", "timeit",
    "pydoc", "ensurepip", "zipfile", "tarfile", "compileall", "site",
})

_FENCE_RE = re.compile(r"^(?P<indent> {0,3})(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
_ATX_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_SETEXT_RE = re.compile(r"^ {0,3}(=+|-{2,})\s*$")
#: A link's text may wrap across lines (service/README.md has one); its
#: destination may not.  Hence `[^\]\[]*` (newlines allowed) for the text and
#: `[^()\n]*` for the target.
_INLINE_LINK_RE = re.compile(r"(!?)\[(?P<text>[^\]\[]*)\]\((?P<target>[^()\n]*)\)")
_REF_DEF_RE = re.compile(r"^ {0,3}\[(?P<label>[^\]\n]+)\]:[ \t]*(?P<target>\S+)", re.M)
#: Deliberately does not cross a newline: one stray backtick must not blank
#: out the rest of the document.
_CODE_SPAN_RE = re.compile(r"(`+)[^\n]*?\1")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")
_HTML_ANCHOR_RE = re.compile(r"""<[^>]*\b(?:id|name)\s*=\s*["']([^"']+)["']""")
_TESTS_RE = re.compile(r"(?:\b(Ran)\s+)?\b(\d[\d,]*)\s*\+?\s+tests?\b", re.IGNORECASE)
_TITLE_RE = re.compile(r"""\s+("[^"]*"|'[^']*'|\([^()]*\))$""")
#: Link text of the form `agent/policy.py:28-47`.
_LINE_CLAIM_RE = re.compile(
    r"^(?P<name>[\w./\-]+\.[A-Za-z0-9]+):(?P<start>\d+)(?:-(?P<end>\d+))?$")


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def read_text(path):
    """Read a file as UTF-8, tolerating a stray undecodable byte."""
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8", "replace")


def relpath(root, path):
    """`path` as a project-relative POSIX path (so output is stable)."""
    rel = os.path.relpath(path, root)
    return rel.replace(os.sep, "/")


def strip_inline_markup(text):
    """Heading text as GitHub slugifies it: link markup removed, text kept."""
    text = re.sub(r"!?\[([^\]]*)\]\([^()]*\)", r"\1", text)
    text = re.sub(r"!?\[([^\]]*)\]\[[^\]]*\]", r"\1", text)
    return text.replace("`", "").replace("*", "")


def slugify(text):
    """GitHub's heading-anchor rule: lowercase, punctuation out, spaces to '-'.

    Characters that are neither alphanumeric nor space, hyphen or underscore are
    dropped (so "Where section 2.6 and OpenTelemetry disagree" and its section
    sign both land on the same slug GitHub would produce).
    """
    text = strip_inline_markup(text).strip().lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in "-_ ":
            out.append(ch)
    return "".join(out).strip().replace(" ", "-")


def iter_markdown_files(root):
    """Every .md file in the tree, project-relative, sorted."""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = relpath(root, dirpath)
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRNAMES
            and not d.startswith(".")
            and (rel_dir + "/" + d if rel_dir != "." else d) not in SKIP_RELDIRS
        )
        for name in filenames:
            if name.lower().endswith(".md"):
                full = os.path.join(dirpath, name)
                found.append(relpath(root, full))
    return sorted(found)


def fenced_regions(lines):
    """Index -> True for every line inside (or on) a fenced code block.

    Also returns the blocks themselves as
    ``[(start_line_1based, info_string, [body lines]), ...]``.
    """
    inside = [False] * len(lines)
    blocks = []
    fence = None  # (char, length, start_index, info)
    for i, line in enumerate(lines):
        match = _FENCE_RE.match(line)
        if fence is None:
            if match:
                fence = (match.group("fence")[0], len(match.group("fence")),
                         i, match.group("info").strip())
                inside[i] = True
            continue
        inside[i] = True
        if match and match.group("fence")[0] == fence[0] \
                and len(match.group("fence")) >= fence[1] \
                and not match.group("info").strip():
            blocks.append((fence[2] + 1, fence[3], lines[fence[2] + 1:i]))
            fence = None
    if fence is not None:  # unterminated fence: treat the rest as code
        blocks.append((fence[2] + 1, fence[3], lines[fence[2] + 1:]))
    return inside, blocks


def heading_anchors(text):
    """Every anchor a reader could link to in this document.

    ATX headings, setext headings, and explicit HTML ``id=``/``name=``
    attributes.  Duplicate slugs get GitHub's ``-1``, ``-2`` suffixes.
    """
    lines = text.split("\n")
    inside, _ = fenced_regions(lines)
    seen = {}
    anchors = []

    def add(slug):
        if not slug:
            return
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.append(slug if count == 0 else "%s-%d" % (slug, count))

    for i, line in enumerate(lines):
        if inside[i]:
            continue
        atx = _ATX_RE.match(line)
        if atx:
            add(slugify(atx.group(2)))
            continue
        if _SETEXT_RE.match(line) and i > 0 and not inside[i - 1]:
            previous = lines[i - 1].strip()
            if previous and previous[0] not in "#->*+|" and not _ATX_RE.match(lines[i - 1]):
                add(slugify(previous))
                continue
        for explicit in _HTML_ANCHOR_RE.findall(line):
            anchors.append(explicit.strip().lower())
    return anchors


# --------------------------------------------------------------------------
# 1 + 2.  Links
# --------------------------------------------------------------------------

def clean_target(raw):
    """Strip a link destination down to the path: <> wrapper, title, escapes."""
    target = raw.strip()
    if target.startswith("<") and target.endswith(">"):
        return target[1:-1].strip()
    title = _TITLE_RE.search(target)
    if title:
        target = target[:title.start()].strip()
    return target.replace("\\ ", " ")


def mask_code(text):
    """`text` with code blanked out and every other character and offset kept.

    Fenced blocks and inline code spans become runs of spaces, so a document
    that *quotes* link syntax is not read as making the link, while character
    offsets -- and therefore line numbers -- stay exactly where they were.
    """
    lines = text.split("\n")
    inside, _ = fenced_regions(lines)
    kept = [" " * len(line) if inside[i] else line for i, line in enumerate(lines)]
    joined = "\n".join(kept)
    return _CODE_SPAN_RE.sub(lambda m: " " * len(m.group(0)), joined)


def extract_links(text):
    """Every markdown link in `text`, as dicts, in source order.

    Works on the whole document rather than line by line, because a link's text
    may wrap (`[the admin\\nendpoint](#the-admin-endpoint)` in
    service/README.md does).  A line-at-a-time reader silently drops those,
    which is the worst possible failure for a tool whose job is to not miss a
    claim.
    """
    masked = mask_code(text)
    links = []
    for match in _INLINE_LINK_RE.finditer(masked):
        links.append({
            "line": masked.count("\n", 0, match.start()) + 1,
            "text": " ".join(match.group("text").split()),
            "target": clean_target(match.group("target")),
            "image": match.group(1) == "!",
            "kind": "inline",
        })
    for match in _REF_DEF_RE.finditer(masked):
        links.append({
            "line": masked.count("\n", 0, match.start()) + 1,
            "text": match.group("label").strip(),
            "target": clean_target(match.group("target")),
            "image": False,
            "kind": "reference-definition",
        })
    links.sort(key=lambda link: (link["line"], link["target"]))
    return links


def _line_range_claim(text):
    """`agent/policy.py:28-47` -> ("agent/policy.py", 28, 47), else None.

    The packet documents cite code as "file:line" in the *link text* while the
    destination is the whole file, so the line numbers are a claim nothing
    would otherwise check.
    """
    match = _LINE_CLAIM_RE.match(text.strip())
    if not match:
        return None
    start = int(match.group("start"))
    end = int(match.group("end") or match.group("start"))
    return match.group("name"), start, max(start, end)


def classify(target):
    """'external' | 'anchor' | 'relative' | 'absolute' | 'empty'."""
    if not target:
        return "empty"
    if target.startswith("#"):
        return "anchor"
    if target.startswith("//") or _SCHEME_RE.match(target):
        return "external"
    if target.startswith("/"):
        return "absolute"
    return "relative"


def check_links(root, md_files):
    """Resolve every link in every file.

    Returns ``(checked, broken, external, line_claims)``.
    """
    anchor_cache = {}
    length_cache = {}

    def anchors_for(rel_md):
        if rel_md not in anchor_cache:
            full = os.path.join(root, rel_md)
            try:
                anchor_cache[rel_md] = set(heading_anchors(read_text(full)))
            except OSError:
                anchor_cache[rel_md] = set()
        return anchor_cache[rel_md]

    def length_of(rel_path):
        if rel_path not in length_cache:
            try:
                length_cache[rel_path] = len(
                    read_text(os.path.join(root, rel_path)).split("\n"))
            except OSError:
                length_cache[rel_path] = None
        return length_cache[rel_path]

    checked = []
    broken = []
    external = []
    line_claims = []

    for rel_md in md_files:
        text = read_text(os.path.join(root, rel_md))
        src_dir = os.path.dirname(rel_md)
        for link in extract_links(text):
            target = link["target"]
            kind = classify(target)
            where = "%s:%d" % (rel_md, link["line"])

            if kind == "external":
                external.append({"source": rel_md, "line": link["line"],
                                 "target": target})
                continue

            record = {
                "source": rel_md,
                "line": link["line"],
                "where": where,
                "text": link["text"],
                "target": target,
                "class": kind,
            }
            checked.append(record)

            if kind == "empty":
                record["reason"] = "empty link target"
                broken.append(record)
                continue

            path_part, _, anchor = target.partition("#")
            path_part = unquote(path_part)
            anchor = unquote(anchor).strip().lower()

            if kind == "anchor":
                target_md = rel_md
            elif kind == "absolute":
                target_md = os.path.normpath(path_part.lstrip("/")).replace(os.sep, "/")
            else:
                joined = os.path.join(src_dir, path_part) if src_dir else path_part
                target_md = os.path.normpath(joined).replace(os.sep, "/")

            if kind != "anchor":
                if target_md.startswith(".."):
                    record["reason"] = "resolves outside the project: %s" % target_md
                    broken.append(record)
                    continue
                full = os.path.join(root, target_md)
                record["resolved"] = target_md
                if not os.path.exists(full):
                    record["reason"] = "no such file or directory: %s" % target_md
                    broken.append(record)
                    continue
                claim = _line_range_claim(link["text"])
                if claim and os.path.isfile(full):
                    name, start, end = claim
                    total = length_of(target_md)
                    problems = []
                    if os.path.basename(name) != os.path.basename(target_md):
                        problems.append("the text names %s but the link points at %s"
                                        % (name, target_md))
                    if total is not None and end > total:
                        problems.append("line %d is past the end of %s (%d lines)"
                                        % (end, target_md, total))
                    line_claims.append({
                        "source": rel_md, "line": link["line"], "text": link["text"],
                        "resolved": target_md, "start": start, "end": end,
                        "file_lines": total, "problems": problems,
                    })

            if anchor:
                record["resolved"] = target_md
                if not target_md.lower().endswith(".md"):
                    record["note"] = "anchor not checked (target is not markdown)"
                    continue
                known = anchors_for(target_md)
                if anchor not in known:
                    reason = "no heading '#%s' in %s" % (anchor, target_md)
                    # A renamed or numbered heading is the usual cause
                    # ("## 2. Toolchain" is #2-toolchain, not #toolchain), so
                    # name the nearest real anchor rather than only the miss.
                    near = difflib.get_close_matches(anchor, sorted(known), n=1, cutoff=0.6)
                    if not near:
                        near = [a for a in sorted(known)
                                if a.endswith("-" + anchor) or a.startswith(anchor + "-")][:1]
                    if near:
                        reason += "; nearest heading is '#%s'" % near[0]
                        record["suggestion"] = near[0]
                    record["reason"] = reason
                    broken.append(record)

    broken.sort(key=lambda r: (r["source"], r["line"], r["target"]))
    line_claims.sort(key=lambda c: (c["source"], c["line"], c["text"]))
    return checked, broken, external, line_claims


# --------------------------------------------------------------------------
# 3.  CONTRACT.md section 1 -- the directory layout
# --------------------------------------------------------------------------

def parse_contract_layout(text):
    """Paths named in the first fenced block under the 'section 1' heading.

    The block is an indented tree whose entries may carry a trailing comment::

        final-project/
          agent/            the investigating agent (stdlib only)
            tools/          one module per allowed tool

    Indentation nests, the outermost entry is the project root itself, and
    anything ending in '/' must be a directory.  Returns a sorted list of
    ``(path, is_dir)``.
    """
    lines = text.split("\n")
    start = None
    for i, line in enumerate(lines):
        match = _ATX_RE.match(line)
        if match and re.match(r"^1[.)]\s", match.group(2).strip()):
            start = i
            break
    if start is None:
        return []

    _, blocks = fenced_regions(lines[start:])
    if not blocks:
        return []
    body = blocks[0][2]

    entries = []
    stack = []  # (indent, name)
    root_indent = None
    for raw in body:
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        name = raw.strip().split(None, 1)[0]
        if not name or name.startswith("#"):
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        prefix = "".join(part[1] for part in stack)
        if root_indent is None:
            root_indent = indent
            stack.append((indent, ""))  # the project root anchors the tree
            continue
        is_dir = name.endswith("/")
        path = (prefix + name).rstrip("/")
        stack.append((indent, name if is_dir else ""))
        if path:
            entries.append((path, is_dir))
    return sorted(set(entries))


def check_contract_paths(root, contract_rel="contracts/CONTRACT.md"):
    """Returns (expected, missing, contract_found)."""
    full = os.path.join(root, contract_rel)
    if not os.path.isfile(full):
        return [], [], False
    expected = parse_contract_layout(read_text(full))
    missing = []
    for path, is_dir in expected:
        target = os.path.join(root, path)
        ok = os.path.isdir(target) if is_dir else os.path.isfile(target)
        if not ok:
            missing.append({
                "path": path + ("/" if is_dir else ""),
                "reason": "missing directory" if is_dir else "missing file",
            })
    return expected, missing, True


# --------------------------------------------------------------------------
# 4a.  Numbers claimed in prose: "N tests" / "Ran N tests"
# --------------------------------------------------------------------------

def find_test_claims(root, md_files):
    """Every 'N tests' claim, with its source line and surrounding words."""
    claims = []
    for rel_md in md_files:
        lines = read_text(os.path.join(root, rel_md)).split("\n")
        inside, _ = fenced_regions(lines)
        for i, line in enumerate(lines):
            for match in _TESTS_RE.finditer(line):
                number = int(match.group(2).replace(",", ""))
                claims.append({
                    "number": number,
                    "source": rel_md,
                    "line": i + 1,
                    "ran": bool(match.group(1)),
                    "in_code_block": bool(inside[i]),
                    "context": line.strip()[:110],
                })
    claims.sort(key=lambda c: (c["number"], c["source"], c["line"]))
    return claims


# --------------------------------------------------------------------------
# 4b.  Command-tagged code blocks, and the paths they invoke
# --------------------------------------------------------------------------

def _segments(line):
    """Split one shell line into command segments on && || ; |."""
    return [part for part in re.split(r"&&|\|\||;|(?<!\|)\|(?!\|)", line) if part.strip()]


def _tokens(segment):
    try:
        import shlex
        return shlex.split(segment, comments=False, posix=True)
    except ValueError:
        return segment.split()


def _module_candidates(module):
    base = module.replace(".", "/")
    return [base + ".py", base + "/__init__.py", base + "/__main__.py", base]


def find_command_blocks(root, md_files):
    """Command-tagged fenced blocks, and every invocation whose path is checkable.

    Resolution is deliberately forgiving about the working directory: a block in
    `service/README.md` that says `./mvnw` means `service/mvnw`, and one that
    says `./scripts/service-up.sh` means the project root's.  A path is only
    reported missing when it exists under neither.
    """
    blocks = []
    invocations = []

    for rel_md in md_files:
        lines = read_text(os.path.join(root, rel_md)).split("\n")
        _, fenced = fenced_regions(lines)
        src_dir = os.path.dirname(rel_md)
        for start, info, body in fenced:
            lang = info.split()[0].lower() if info.split() else ""
            if lang not in COMMAND_LANGS:
                continue
            blocks.append({"source": rel_md, "line": start, "lang": lang,
                           "lines": len([b for b in body if b.strip()])})
            for offset, raw in enumerate(body):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("$ "):
                    line = line[2:]
                for segment in _segments(line):
                    for found in _check_segment(root, src_dir, segment):
                        found.update({"source": rel_md, "line": start + 1 + offset,
                                      "command": segment.strip()[:110]})
                        invocations.append(found)

    invocations.sort(key=lambda inv: (inv["source"], inv["line"], inv["ref"]))
    blocks.sort(key=lambda b: (b["source"], b["line"]))
    return blocks, invocations


def _exists_either(root, src_dir, candidates):
    """Does any candidate exist, relative to the doc's folder or to the root?"""
    for candidate in candidates:
        for base in ([src_dir, ""] if src_dir else [""]):
            joined = os.path.join(base, candidate) if base else candidate
            path = os.path.normpath(joined)
            if path.startswith(".."):
                continue
            if os.path.exists(os.path.join(root, path)):
                return path.replace(os.sep, "/")
    return None


def _found(root, src_dir, ref, kind, candidates):
    resolved = _exists_either(root, src_dir, candidates)
    return {"ref": ref, "kind": kind,
            "exists": resolved is not None, "resolved": resolved}


def _check_segment(root, src_dir, segment):
    """One shell segment -> a list of {"ref","kind","exists","resolved"}.

    A list, not one result, because `python3 -m unittest tests.a tests.b`
    names two things a document is claiming exist.
    """
    tokens = _tokens(segment)
    if not tokens:
        return []
    head = tokens[0]

    if head in ("python", "python3"):
        rest = [t for t in tokens[1:] if not t.startswith("-") or t == "-m"]
        if not rest:
            return []
        if rest[0] == "-m":
            if len(rest) < 2:
                return []
            module = rest[1]
            if module not in STDLIB_MODULES:
                return [_found(root, src_dir, module, "python module",
                               _module_candidates(module))]
            if module != "unittest":
                return []
            # `python3 -m unittest tests.test_gate tests.test_loop`: the
            # dotted names after it are the real claim.
            out = []
            for name in rest[2:]:
                if name in ("discover", "-") or "." not in name:
                    continue
                if name.endswith(".py") or "/" in name:
                    out.append(_found(root, src_dir, name, "python script", [name]))
                    continue
                # tests.test_gate.ClassName.test_x -> longest prefix that is a file
                parts = name.split(".")
                for cut in range(len(parts), 0, -1):
                    candidate = ".".join(parts[:cut])
                    hit = _exists_either(root, src_dir,
                                         _module_candidates(candidate))
                    if hit is not None:
                        out.append({"ref": candidate, "kind": "test module",
                                    "exists": True, "resolved": hit})
                        break
                else:
                    out.append({"ref": name, "kind": "test module",
                                "exists": False, "resolved": None})
            return out
        script = rest[0]
        if not script.endswith(".py"):
            return []
        return [_found(root, src_dir, script, "python script", [script])]

    if head in ("bash", "sh", "zsh") and len(tokens) > 1 and not tokens[1].startswith("-"):
        return [_found(root, src_dir, tokens[1], "shell script", [tokens[1]])]

    if head.startswith("./"):
        return [_found(root, src_dir, head, "executable", [head])]

    return []


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def build_report(root):
    md_files = iter_markdown_files(root)
    checked, broken, external, line_claims = check_links(root, md_files)
    expected, missing, contract_found = check_contract_paths(root)
    claims = find_test_claims(root, md_files)
    blocks, invocations = find_command_blocks(root, md_files)
    return {
        "root": os.path.abspath(root),
        "markdown_files": md_files,
        "links_checked": len(checked),
        "links_external": len(external),
        "broken_links": broken,
        "line_claims": line_claims,
        "contract_found": contract_found,
        "contract_expected": [p + ("/" if d else "") for p, d in expected],
        "contract_missing": missing,
        "test_claims": claims,
        "command_blocks": blocks,
        "command_invocations": invocations,
    }


def _plural(count, word):
    return "%d %s" % (count, word if count == 1 else word + "s")


def render(report, out, verbose=False):
    write = out.write
    write("claimcheck -- TraceCase\n")
    write("root: %s\n" % report["root"])
    write("%s scanned (sandbox/ excluded)\n\n" % _plural(len(report["markdown_files"]),
                                                         "markdown file"))

    # 1 + 2 -------------------------------------------------------------
    write("LINKS\n")
    write("  %d relative/anchor links checked, %d external links skipped\n"
          % (report["links_checked"], report["links_external"]))
    broken = report["broken_links"]
    if not broken:
        write("  every link resolves.\n")
    else:
        write("  %s, in source order:\n" % _plural(len(broken), "BROKEN LINK").upper())
        width = max(len("%s:%d" % (b["source"], b["line"])) for b in broken)
        for item in broken:
            write("    %-*s  [%s](%s)\n        %s\n"
                  % (width, "%s:%d" % (item["source"], item["line"]),
                     item["text"], item["target"], item["reason"]))
    write("\n")

    # 3 -----------------------------------------------------------------
    write("CONTRACT SECTION 1 -- THE DIRECTORY LAYOUT\n")
    if not report["contract_found"]:
        write("  contracts/CONTRACT.md not found; layout not checked.\n\n")
    else:
        expected = report["contract_expected"]
        missing = report["contract_missing"]
        write("  %d paths named in the layout, %d missing\n" % (len(expected), len(missing)))
        if missing:
            for item in missing:
                write("    MISSING  %-24s %s\n" % (item["path"], item["reason"]))
        else:
            write("  every path the contract names exists.\n")
        write("\n")

    # 4 -----------------------------------------------------------------
    write("ADVISORY -- reported, not judged; does not affect the exit code\n")
    write("  (claimcheck runs nothing.  Whether two of these numbers describe\n")
    write("   the same suite is a human's call, not this tool's.)\n\n")

    line_claims = report["line_claims"]
    bad_ranges = [c for c in line_claims if c["problems"]]
    write("  code citations of the form `path.py:28-47` in link text\n")
    write("    %d checked against the file they point at; %d do not hold\n"
          % (len(line_claims), len(bad_ranges)))
    if verbose:
        for item in line_claims:
            write("    %-3s %s:%d  %s (%s has %s lines)\n"
                  % ("ok" if not item["problems"] else "NO", item["source"],
                     item["line"], item["text"], item["resolved"],
                     item["file_lines"]))
    for item in bad_ranges:
        write("    DOES NOT HOLD  %s:%d  [%s]\n" % (item["source"], item["line"],
                                                    item["text"]))
        for problem in item["problems"]:
            write("        %s\n" % problem)
    write("\n")

    claims = report["test_claims"]
    write("  test-count claims in prose\n")
    if not claims:
        write("    none found.\n")
    else:
        distinct = sorted({c["number"] for c in claims})
        if verbose:
            for claim in claims:
                flags = []
                if claim["ran"]:
                    flags.append("\"Ran N tests\"")
                if claim["in_code_block"]:
                    flags.append("in a code block")
                suffix = ("  (%s)" % ", ".join(flags)) if flags else ""
                write("    %-6d %s:%d%s\n        %s\n"
                      % (claim["number"], claim["source"], claim["line"], suffix,
                         claim["context"]))
        else:
            write("    %-7s %-7s %s\n" % ("number", "places", "in"))
            for number in distinct:
                here = [c for c in claims if c["number"] == number]
                files = sorted({c["source"] for c in here})
                write("    %-7d %-7d %s\n" % (number, len(here), ", ".join(files)))
        files_all = sorted({c["source"] for c in claims})
        if len(distinct) > 1:
            write("    -> %d distinct numbers claimed across %s: %s\n"
                  % (len(distinct), _plural(len(files_all), "file"),
                     ", ".join(str(n) for n in distinct)))
            write("       Two documents claiming different numbers for the same suite is a\n")
            write("       disagreement. Which pairs those are is a reader's call, not this\n")
            write("       tool's -- a per-module count and a whole-suite count look identical\n")
            write("       from here.\n")
        else:
            write("    -> one number claimed everywhere: %d\n" % distinct[0])
        if not verbose:
            write("       --verbose prints every occurrence with its line and context.\n")
    write("\n")

    blocks = report["command_blocks"]
    invocations = report["command_invocations"]
    unresolved = [i for i in invocations if not i["exists"]]
    write("  command blocks\n")
    write("    %s tagged as commands; %s with a checkable path; %d of those do not resolve\n"
          % (_plural(len(blocks), "fenced block"),
             _plural(len(invocations), "invocation"), len(unresolved)))
    for item in unresolved:
        write("    UNRESOLVED  %s:%d  %s %r\n        %s\n"
              % (item["source"], item["line"], item["kind"], item["ref"],
                 item["command"]))
    if verbose:
        for item in invocations:
            write("    %-3s %s:%d  %s %s -> %s\n"
                  % ("ok" if item["exists"] else "NO", item["source"],
                     item["line"], item["kind"], item["ref"],
                     item["resolved"] or "(not found)"))
    write("\n")

    # Summary -----------------------------------------------------------
    summary = ("links: %d checked, %d broken; files: %d expected, %d missing"
               % (report["links_checked"], len(report["broken_links"]),
                  len(report["contract_expected"]), len(report["contract_missing"])))
    write(summary + "\n")
    return summary


def failed(report, strict=False):
    bad = bool(report["broken_links"]) or bool(report["contract_missing"])
    if strict:
        bad = bad or any(not i["exists"] for i in report["command_invocations"])
        bad = bad or len({c["number"] for c in report["test_claims"]}) > 1
        bad = bad or any(c["problems"] for c in report["line_claims"])
    return bad


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python3 scripts/claimcheck.py",
        description="Open every relative markdown link in the project and "
                    "confirm its target exists.",
    )
    parser.add_argument("--root", default=None,
                        help="project root (default: the folder above scripts/, "
                             "or the current directory)")
    parser.add_argument("--strict", action="store_true",
                        help="also fail on advisories: an unresolved command "
                             "path, or two documents claiming different test counts")
    parser.add_argument("--verbose", action="store_true",
                        help="list every advisory finding, not just a summary")
    parser.add_argument("--json", action="store_true",
                        help="print the report as JSON instead of text")
    args = parser.parse_args(argv)

    root = args.root
    if root is None:
        here = os.path.dirname(os.path.abspath(__file__))
        candidate = os.path.dirname(here)
        root = candidate if os.path.isdir(os.path.join(candidate, "contracts")) else os.getcwd()
    if not os.path.isdir(root):
        sys.stderr.write("claimcheck: no such directory: %s\n" % root)
        return 1

    report = build_report(root)
    if args.json:
        json.dump(report, sys.stdout, indent=2, sort_keys=True, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        render(report, sys.stdout, verbose=args.verbose)
    return 1 if failed(report, strict=args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
