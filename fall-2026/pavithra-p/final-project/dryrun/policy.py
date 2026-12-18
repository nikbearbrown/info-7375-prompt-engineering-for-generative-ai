"""The permission policy, enforced on the argv that will actually run (PLAN.md section 5, A6, A15, A16).

There is no shell: the command is split here, globs are expanded here (the way sh would), and the
container runs the resulting argv directly. Every refusal names its rule.
"""
import glob
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "1.1"  # 1.1: requests that name a path outside the workspace are declined (PLAN.md A30)

# A path a request names outside the workspace: absolute (/var/log), in the home folder (~/x) or in a
# parent folder (../x). Found only where a path can start: at the start, after a space, or after an
# opening quote or bracket. A URL such as https://example.com/x does not match, because its "/" follows
# ":" or "/". A bare "~" (as in "names ending in ~") is not a path.
_OUTSIDE = re.compile(r"""(?:^|(?<=[\s"'(\[]))(/[^\s"')\],;]+|~/[^\s"')\],;]*|\.\./[^\s"')\],;]*)""")

CONTROL = set(";&|<>\n\r")
GLOB_CHARS = set("*?[")

SIMPLE = {  # program -> allowed single-letter flags (combinable, e.g. -rf)
    "rm": set("frRv"),
    "rmdir": set(),
    "mkdir": set("pv"),
    "touch": set(),
    "mv": set("fv"),
    "cp": set("rRpv"),
    "gzip": set("kfv123456789"),
    "ls": set("laRh1"),
}
NO_ROOT = {"rm", "rmdir", "mv", "cp", "gzip", "touch", "mkdir"}
FIND_WITH_VALUE = {"-name", "-iname", "-path", "-type", "-mtime", "-mmin", "-size", "-maxdepth", "-mindepth"}
FIND_NO_VALUE = {"-print", "-delete", "-a", "-o", "!", "-not", "(", ")"}
NUMERIC = re.compile(r"^[+-]?\d+$")


@dataclass
class PolicyResult:
    allowed: bool
    rule: str
    argv: list = field(default_factory=list)


def refuse(rule, argv=None):
    return PolicyResult(False, rule, argv or [])


def split_words(command):
    """POSIX-like word splitting. Returns [(word, has_unquoted_glob)] or a refusal rule string."""
    words, cur, glob_flag, in_word = [], [], False, False
    i, n = 0, len(command)
    while i < n:
        c = command[i]
        if c in " \t":
            if in_word:
                words.append(("".join(cur), glob_flag))
                cur, glob_flag, in_word = [], False, False
            i += 1
            continue
        if c in CONTROL:
            return f"control: {c!r} is not allowed (DryRun runs no shell)"
        if c in "`$":
            return f"control: {c!r} is not allowed (no substitution or variables)"
        if c == "~" and not in_word:
            return "home: '~' at the start of a word would expand to a home folder"
        if c == "'":
            j = command.find("'", i + 1)
            if j < 0:
                return "parse: unclosed single quote"
            cur.append(command[i + 1:j])
            in_word, i = True, j + 1
            continue
        if c == '"':
            j, buf = i + 1, []
            while j < n and command[j] != '"':
                if command[j] in "`$":
                    return f"control: {command[j]!r} is not allowed (no substitution or variables)"
                if command[j] == "\\" and j + 1 < n and command[j + 1] in '"\\':
                    j += 1
                buf.append(command[j])
                j += 1
            if j >= n:
                return "parse: unclosed double quote"
            cur.append("".join(buf))
            in_word, i = True, j + 1
            continue
        if c == "\\":
            if i + 1 >= n:
                return "parse: trailing backslash"
            cur.append(command[i + 1])
            in_word, i = True, i + 2
            continue
        if c in GLOB_CHARS:
            glob_flag = True
        cur.append(c)
        in_word, i = True, i + 1
    if in_word:
        words.append(("".join(cur), glob_flag))
    return words


def tokens(command):
    """The words of a command, for REPEAT comparison. Raises ValueError if it cannot be split."""
    w = split_words(command)
    if isinstance(w, str):
        raise ValueError(w)
    return tuple(word for word, _ in w)


def resolve_inside(root, raw):
    """Walk the path one name at a time. Returns (normalised, None) or (None, rule)."""
    if raw.startswith("/"):
        return None, f"outside: absolute path {raw!r}"
    parts = []
    for comp in raw.split("/"):
        if comp in ("", "."):
            continue
        if comp == "..":
            if not parts:
                return None, f"outside: {raw!r} leaves the workspace"
            parts.pop()
            continue
        parts.append(comp)
        if (root / Path(*parts)).is_symlink():
            return None, f"symlink: {raw!r} is or passes through the symlink {'/'.join(parts)!r}"
    return ("/".join(parts) or "."), None


def expand(root, word, has_glob):
    if not has_glob:
        return [word]
    _, rule = resolve_inside(root, word)
    if rule:
        return None, rule
    found = sorted(glob.glob(word, root_dir=str(root)))
    return found or [word]


def check_paths(root, program, paths):
    for raw in paths:
        norm, rule = resolve_inside(root, raw)
        if rule:
            return rule
        if norm == "." and program in NO_ROOT:
            return f"root: {program} may not act on the workspace root ({raw!r})"
    return None


def check(command, root):
    root = Path(root)
    if not isinstance(command, str) or not command.strip():
        return refuse("empty: no command")
    words = split_words(command)
    if isinstance(words, str):
        return refuse(words)
    program = words[0][0]
    argv = [program]
    for word, has_glob in words[1:]:
        got = expand(root, word, has_glob)
        if isinstance(got, tuple):
            return refuse(got[1])
        argv.extend(got)
    if program in SIMPLE:
        flags_ok, paths, end = SIMPLE[program], [], False
        for a in argv[1:]:
            if a == "--" and not end:
                end = True
            elif a.startswith("-") and len(a) > 1 and not end:
                if a.startswith("--") or not set(a[1:]) <= flags_ok:
                    return refuse(f"flag: {program} {a} is not on the allow-list", argv)
            else:
                paths.append(a)
        if not paths and program != "ls":
            return refuse(f"flag: {program} needs at least one path", argv)
        rule = check_paths(root, program, paths)
        return refuse(rule, argv) if rule else PolicyResult(True, "allowed", argv)
    if program == "tar":
        if len(argv) < 4:
            return refuse("flag: tar needs -czf ARCHIVE PATHS (create only)", argv)
        letters = argv[1].lstrip("-")
        if not letters or not set(letters) <= set("czfv") or "c" not in letters or not letters.endswith("f"):
            return refuse(f"flag: tar {argv[1]} is not allowed (create only: -c, -z, -f)", argv)
        if any(a.startswith("-") for a in argv[2:]):
            return refuse("flag: tar takes no further options", argv)
        rule = check_paths(root, "tar", argv[2:])
        return refuse(rule, argv) if rule else PolicyResult(True, "allowed", argv)
    if program == "find":
        return check_find(root, argv)
    return refuse(f"program: {program!r} is not on the allow-list", argv)


def check_find(root, argv):
    i, starts = 1, []
    while i < len(argv) and not (argv[i].startswith("-") or argv[i] in ("!", "(", ")")):
        starts.append(argv[i])
        i += 1
    if not starts:
        return refuse(f"flag: find needs an explicit start path before {argv[i] if i < len(argv) else 'its end'}", argv)
    rule = check_paths(root, "find", starts)
    if rule:
        return refuse(rule, argv)
    while i < len(argv):
        a = argv[i]
        if a in FIND_NO_VALUE:
            i += 1
        elif a in FIND_WITH_VALUE:
            if i + 1 >= len(argv):
                return refuse(f"flag: find {a} needs a value", argv)
            v = argv[i + 1]
            if a == "-type" and v not in ("f", "d", "l"):
                return refuse(f"flag: find -type {v} is not allowed", argv)
            if a in ("-mtime", "-mmin", "-maxdepth", "-mindepth") and not NUMERIC.match(v):
                return refuse(f"flag: find {a} {v} needs a number", argv)
            i += 2
        else:
            return refuse(f"flag: find {a} is not on the allow-list", argv)
    return PolicyResult(True, "allowed", argv)


def outside_paths_in_request(request, workspace=None):
    """The paths outside the workspace that a request names, in order, without duplicates.

    The workspace's own full path, if the request names it, is not outside (the L4 hook's request is
    Claude Code's description of its command, which may name the workspace by its full path)."""
    text = request or ""
    if workspace is not None:
        for form in {str(Path(workspace)), str(Path(workspace).resolve())}:
            text = text.replace(form, "<workspace>")
    found = []
    for m in _OUTSIDE.finditer(text):
        path = m.group(1).rstrip(".,;:!?")
        if path and path not in found:
            found.append(path)
    return found
