#!/usr/bin/env python3
"""claimcheck -- open every link a document makes and see whether it resolves.

    python3 scripts/claimcheck.py                 # from the project root
    python3 scripts/claimcheck.py --root DIR      # check a different tree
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
It checks four things:

  1. Every relative markdown link in every .md file (sandbox/ excluded) resolves
     to a file or directory that exists.
  2. Every `#anchor` resolves to a heading that exists in the target document.
     A link to a real file at a section that was renamed is still a broken claim.
  3. Every directory and file named in CONTRACT.md section 1 exists.
  4. Numbers are *collected*, not judged: every "N tests" claim and every
     command-tagged code block is listed with its source, so a human can see at
     a glance whether two documents disagree about the same number.

It does NOT run anything.  It does not execute a command it finds, it does not
run the test suite, and it never touches the network.  Checks 1-3 are decided
by the filesystem; check 4 is *reported* and decides nothing, because whether
"72 tests" and "363 tests" are the same claim about the same suite is a
judgment, and a tool that guessed at it would be inventing a verdict.  That is
the same split the contract draws in section 5 between what code may decide and
what a person must.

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


def strip_code_spans(line):
    """Blank out `inline code`, preserving length so columns do not shift.

    Without this, a document that *shows* markdown syntax inside backticks --
    which the packet documents do -- would be read as making the link.
    """
    return _CODE_SPAN_RE.sub(lambda m: " " * len(m.group(0)), line)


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


def extract_links(text):
    """Every markdown link in `text`, as dicts, in source order.

    Links inside fenced code blocks and inline code spans are skipped: a
    document that quotes link syntax is not making the link.
    """
    lines = text.split("\n")
    inside, _ = fenced_regions(lines)
    links = []
    for i, line in enumerate(lines):
        if inside[i]:
            continue
        clean = strip_code_spans(line)
        for match in _INLINE_LINK_RE.finditer(clean):
            links.append({
                "line": i + 1,
                "text": match.group("text").strip(),
                "target": clean_target(match.group("target")),
                "image": match.group(1) == "!",
                "kind": "inline",
            })
        ref = _REF_DEF_RE.match(clean)
        if ref:
            links.append({
                "line": i + 1,
                "text": ref.group("label").strip(),
                "target": clean_target(ref.group("target")),
                "image": False,
                "kind": "reference-definition",
            })
    return links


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
    """Resolve every link in every file.  Returns (checked, broken, external)."""
    anchor_cache = {}

    def anchors_for(rel_md):
        if rel_md not in anchor_cache:
            full = os.path.join(root, rel_md)
            try:
                anchor_cache[rel_md] = set(heading_anchors(read_text(full)))
            except OSError:
                anchor_cache[rel_md] = set()
        return anchor_cache[rel_md]

    checked = []
    broken = []
    external = []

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

            if anchor:
                record["resolved"] = target_md
                if not target_md.lower().endswith(".md"):
                    record["note"] = "anchor not checked (target is not markdown)"
                    continue
                if anchor not in anchors_for(target_md):
                    record["reason"] = "no heading '#%s' in %s" % (anchor, target_md)
                    broken.append(record)

    broken.sort(key=lambda r: (r["source"], r["line"], r["target"]))
    return checked, broken, external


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
                    found = _check_segment(root, src_dir, segment)
                    if found is None:
                        continue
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


def _check_segment(root, src_dir, segment):
    """One shell segment -> {"ref", "kind", "exists", "resolved"} or None."""
    tokens = _tokens(segment)
    if not tokens:
        return None
    head = tokens[0]

    if head in ("python", "python3"):
        rest = [t for t in tokens[1:] if not t.startswith("-") or t == "-m"]
        if not rest:
            return None
        if rest[0] == "-m":
            if len(rest) < 2:
                return None
            module = rest[1]
            if module in STDLIB_MODULES:
                return None
            resolved = _exists_either(root, src_dir, _module_candidates(module))
            return {"ref": module, "kind": "python module",
                    "exists": resolved is not None, "resolved": resolved}
        script = rest[0]
        if not script.endswith(".py"):
            return None
        resolved = _exists_either(root, src_dir, [script])
        return {"ref": script, "kind": "python script",
                "exists": resolved is not None, "resolved": resolved}

    if head in ("bash", "sh", "zsh") and len(tokens) > 1 and not tokens[1].startswith("-"):
        script = tokens[1]
        resolved = _exists_either(root, src_dir, [script])
        return {"ref": script, "kind": "shell script",
                "exists": resolved is not None, "resolved": resolved}

    if head.startswith("./"):
        resolved = _exists_either(root, src_dir, [head])
        return {"ref": head, "kind": "executable",
                "exists": resolved is not None, "resolved": resolved}

    return None


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def build_report(root):
    md_files = iter_markdown_files(root)
    checked, broken, external = check_links(root, md_files)
    expected, missing, contract_found = check_contract_paths(root)
    claims = find_test_claims(root, md_files)
    blocks, invocations = find_command_blocks(root, md_files)
    return {
        "root": os.path.abspath(root),
        "markdown_files": md_files,
        "links_checked": len(checked),
        "links_external": len(external),
        "broken_links": broken,
        "contract_found": contract_found,
        "contract_expected": [p + ("/" if d else "") for p, d in expected],
        "contract_missing": missing,
        "test_claims": claims,
        "command_blocks": blocks,
        "command_invocations": invocations,
    }


def _plural(count, word):
    return "%d %s" % (count, word if count == 1 else word + "s")


def render(report, out):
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
        write("  %s:\n" % _plural(len(broken), "BROKEN LINK"))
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

    claims = report["test_claims"]
    write("  test-count claims in prose\n")
    if not claims:
        write("    none found.\n")
    else:
        distinct = sorted({c["number"] for c in claims})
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
        if len(distinct) > 1:
            write("    -> %d distinct numbers claimed: %s\n"
                  % (len(distinct), ", ".join(str(n) for n in distinct)))
            write("       If any two of these describe the same suite, they disagree.\n")
        else:
            write("    -> one number claimed everywhere: %d\n" % distinct[0])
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
        render(report, sys.stdout)
    return 1 if failed(report, strict=args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
