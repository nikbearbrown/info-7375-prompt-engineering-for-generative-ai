"""Checks every file copied or adapted from JS1-JS5 against its pinned source (REUSE-MAP.md, "How the reuse will be
checked").

NEW, written by Claude Code on 2026-12-18. Standard library only. It changes no file, except `pin`, which rewrites
reuse/PINS.json and reuse/diffs/ and nothing else.

    python3 -B check_reuse.py            check every pin; exit 0 only if no step FAILED (a SKIPPED step is listed)
    python3 -B check_reuse.py --strict   the same, but a SKIPPED step also fails (use it in a full clone)
    python3 -B check_reuse.py pin        rewrite reuse/PINS.json and reuse/diffs/ from the sources in git history
                                         (a full clone only). Run it after changing an adapted file, then read the
                                         change to its diff in git before committing it

The steps, for each entry of reuse/PINS.json:
  1 COPY   the copy's SHA-256 equals the pinned source SHA-256
  2 ADAPT  the diff file exists, and its SHA-256 equals its pin
  3 ADAPT  the diff's source side (its context and removed lines) hashes to the pinned SHA-256 of the first source
  4 ADAPT  the diff's target side (its context and added lines) is byte for byte the adapted file as it is now
  5 BOTH   source verification: for every source, `git show <commit>:<path>` hashes to the pinned SHA-256, and so does
           the source file in the sibling folder, when it is there (a difference means a JS folder was changed)
Steps 1-4 need nothing outside this folder: each diff is a unified diff with full context (the whole file in one
hunk), so it holds both sides. Step 5 needs the JS folders' git history. In a sparse or partial clone it says SKIPPED,
never passed. It never downloads anything: a partial clone is detected and skipped before any `git show`, and git is
told not to fetch (GIT_NO_LAZY_FETCH=1, GIT_TERMINAL_PROMPT=0). Every git command it runs only reads.
2026-12-19 (Claude Code, found in the stranger-run preflight): a partial clone is recognized by either mark,
`extensions.partialclone` or a remote with `promisor = true`. Git 2.46 wrote only the second in a sparse partial
clone, so step 5 failed (`bad object`) instead of saying SKIPPED.

Source paths are relative to the folder that holds final-project/ and the JS1-JS5 folders (fall-2026/yash-s/).
"""
import argparse
import difflib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIBLINGS = Path(os.environ.get("FINAL_PROJECT_SIBLINGS") or HERE.parent)
PINS = Path("reuse") / "PINS.json"
DIFFS = Path("reuse") / "diffs"

# What was copied or adapted, and from where (REUSE-MAP.md, "What was actually done"). `pin` reads this list; `check`
# reads only reuse/PINS.json. For ADAPT, the first source is the diff's base; the others are pinned and verified too.
SPEC = [
    ("postings.py", "COPY", [("js3-filter-tool-score/postings.py", "c5dd2f44")]),
    ("job_filter.py", "COPY", [("js3-filter-tool-score/job_filter.py", "7757d59c")]),
    ("rules/filter_rules.json", "COPY", [("js3-filter-tool-score/rules/filter_rules.json", "7757d59c")]),
    ("rules/us_locations.json", "COPY", [("js3-filter-tool-score/rules/us_locations.json", "c5dd2f44")]),
    ("rules/boilerplate.json", "COPY", [("js3-filter-tool-score/rules/boilerplate.json", "c5dd2f44")]),
    ("claims.py", "COPY", [("js4-plan-evidence-memory/claims.py", "ec1850c4")]),
    ("persona/priya-nair.resume.example.json", "COPY", [("js2-loop-tools-diff/persona/priya-nair.resume.example.json",
                                                         "841dbce4")]),
    ("fingerprint.py", "COPY", [("js5-gate-register-run/fingerprint.py", "8a946392")]),
    ("tests/netguard/sitecustomize.py", "COPY", [("js5-gate-register-run/tests/netguard/sitecustomize.py", "af2c3230")]),
    ("policy.py", "ADAPT", [("js2-loop-tools-diff/policy.py", "841dbce4")]),
    ("pause.py", "ADAPT", [("js5-gate-register-run/pause.py", "8a946392")]),
    ("proposal.py", "ADAPT", [("js5-gate-register-run/proposal.py", "af2c3230")]),
    ("wrong_versions.py", "ADAPT", [("js5-gate-register-run/wrong_versions.py", "30052f0f")]),
    ("agent.py", "ADAPT", [("js5-gate-register-run/run_js5.py", "8a946392"),
                           ("js5-gate-register-run/js5_worker.py", "8a946392"),
                           ("js4-plan-evidence-memory/watcher.py", "ec1850c4")]),
    ("evaluation/evaluate.py", "ADAPT", [("js5-gate-register-run/evaluation_set.py", "35e67247")]),
]


class Skip(Exception):
    """The source is not on this machine (no git history, a partial clone): the step is SKIPPED, never passed."""


class PinError(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------ the full-context diff
def _lines(data, what):
    if data and not data.endswith(b"\n"):
        raise PinError(f"{what} does not end with a newline; the diff could not restore it exactly")
    return [line + b"\n" for line in data.split(b"\n")[:-1]]


def full_diff(source, target, source_label, target_label):
    """A unified diff of source -> target with the whole file as context (one hunk), as bytes."""
    a, b = _lines(source, source_label), _lines(target, target_label)
    if a == b:
        raise PinError(f"{target_label} is identical to {source_label}; it is a COPY, not an ADAPT")
    return b"".join(difflib.diff_bytes(difflib.unified_diff, a, b, source_label.encode("utf-8"),
                                       target_label.encode("utf-8"), n=max(len(a), len(b))))


def sides(diff):
    """(source bytes, target bytes) from a full-context diff. Raises PinError if it is not one."""
    lines = _lines(diff, "the diff")
    if len(lines) < 3 or not lines[0].startswith(b"--- ") or not lines[1].startswith(b"+++ ") \
            or not lines[2].startswith(b"@@ "):
        raise PinError("not a unified diff with one hunk")
    src, dst = [], []
    for n, line in enumerate(lines[3:], 4):
        mark, body = line[:1], line[1:]
        if mark == b" ":
            src.append(body)
            dst.append(body)
        elif mark == b"-":
            src.append(body)
        elif mark == b"+":
            dst.append(body)
        else:
            raise PinError(f"diff line {n} is not context, removed or added (it is not a full-context diff)")
    return b"".join(src), b"".join(dst)


# ------------------------------------------------------------------ source verification (step 5)
class GitHistory:
    """Reads a source as committed: `git show <commit>:./<path>`, run in the folder that holds the JS folders."""

    ENV = {"GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}

    def __init__(self, root=SIBLINGS, run=subprocess.run):
        self.root, self.run = Path(root), run
        self._state = None

    def _git(self, *args):
        env = dict(os.environ, **self.ENV)
        return self.run(["git", "-C", str(self.root), *args], capture_output=True, env=env)

    def _available(self):
        if self._state is None:
            try:
                inside = self._git("rev-parse", "--is-inside-work-tree")
            except OSError:
                self._state = "git is not installed"
            else:
                if inside.returncode != 0 or inside.stdout.strip() != b"true":
                    self._state = f"{self.root.name}/ is not in a git repository"
                elif self._partial_clone():
                    self._state = "this is a partial clone: the sources are not on this machine, and nothing is downloaded"
                else:
                    self._state = "ok"
        if self._state != "ok":
            raise Skip(self._state)

    def _partial_clone(self):
        """True if this repository keeps file contents on a remote until they are needed (a partial clone)."""
        if self._git("config", "--get", "extensions.partialclone").returncode == 0:
            return True
        promisor = self._git("config", "--get-regexp", r"^remote\..*\.promisor$")
        return promisor.returncode == 0 and any(line.split()[-1:] == [b"true"]
                                                for line in promisor.stdout.lower().splitlines())

    def full_commit(self, commit):
        self._available()
        out = self._git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
        if out.returncode != 0:
            raise PinError(f"commit {commit} is not in this repository")
        return out.stdout.decode("ascii").strip()

    def read(self, commit, path):
        self._available()
        out = self._git("show", f"{commit}:./{path}")
        if out.returncode != 0:
            raise PinError(f"git show {commit[:8]}:{path} failed: {out.stderr.decode('utf-8', 'replace').strip()}")
        return out.stdout


# ------------------------------------------------------------------ check
def load_pins(project=HERE):
    return json.loads((Path(project) / PINS).read_text(encoding="utf-8"))


def check(project=HERE, pins=None, history=None, siblings=SIBLINGS, steps=(1, 2, 3, 4, 5)):
    """[(target, step, status, detail)], status PASS, FAIL or SKIPPED. `steps` chooses which steps run."""
    project = Path(project)
    pins = load_pins(project) if pins is None else pins
    history = GitHistory(siblings) if history is None else history
    out = []

    def add(target, step, ok, detail):
        out.append((target, step, ok, detail))

    for entry in pins["entries"]:
        target, plan, sources = entry["target"], entry["plan"], entry["sources"]
        wanted = set(steps) & ({1, 5} if plan == "COPY" else {2, 3, 4, 5})
        if not wanted:
            continue
        data = None
        if wanted & {1, 4}:                             # only steps 1 and 4 read the file in this folder
            try:
                data = (project / target).read_bytes()
            except OSError as e:
                add(target, 0, "FAIL", f"the file is missing: {e}")
                continue
        if plan == "COPY" and 1 in steps:
            got = sha256(data)
            add(target, 1, "PASS" if got == sources[0]["sha256"] else "FAIL",
                f"SHA-256 {got[:12]} {'equals' if got == sources[0]['sha256'] else 'differs from'} the source's "
                f"{sources[0]['sha256'][:12]} ({sources[0]['path']})")
        if plan == "ADAPT" and {2, 3, 4} & set(steps):
            try:
                diff = (project / entry["diff"]["path"]).read_bytes()
            except OSError as e:
                add(target, 2, "FAIL", f"the diff file is missing: {e}")
                diff = None
            if diff is not None:
                if 2 in steps:
                    ok = sha256(diff) == entry["diff"]["sha256"]
                    add(target, 2, "PASS" if ok else "FAIL",
                        f"{entry['diff']['path']} {'matches' if ok else 'does not match'} its pinned SHA-256")
                try:
                    source_side, target_side = sides(diff)
                except PinError as e:
                    add(target, 3, "FAIL", str(e))
                else:
                    if 3 in steps:
                        ok = sha256(source_side) == sources[0]["sha256"]
                        add(target, 3, "PASS" if ok else "FAIL",
                            f"the diff starts from {sources[0]['path']} as pinned" if ok else
                            f"the diff's source side is not the pinned {sources[0]['path']}")
                    if 4 in steps:
                        ok = target_side == data
                        add(target, 4, "PASS" if ok else "FAIL",
                            "the file is the source plus the recorded changes" if ok else
                            "the file differs from the diff's result: it changed after the last `pin`")
        if 5 in steps:
            for src in sources:
                try:
                    committed = history.read(src["commit"], src["path"])
                except Skip as e:
                    add(target, 5, "SKIPPED", f"{src['path']}: {e}")
                    continue
                except PinError as e:
                    add(target, 5, "FAIL", str(e))
                    continue
                ok = sha256(committed) == src["sha256"]
                detail = (f"{src['path']} at {src['commit'][:8]} {'hashes' if ok else 'does NOT hash'} to the pinned "
                          f"{src['sha256'][:12]}")
                local = Path(siblings) / src["path"]
                if ok and local.is_file() and sha256(local.read_bytes()) != src["sha256"]:
                    ok, detail = False, f"{src['path']} in the sibling folder was changed after {src['commit'][:8]}"
                add(target, 5, "PASS" if ok else "FAIL", detail)
    return out


# ------------------------------------------------------------------ pin
def build_pins(project=HERE, history=None, spec=SPEC):
    """(pins document, {diff path: diff bytes}) from the sources in git history. Raises Skip or PinError."""
    project = Path(project)
    history = GitHistory() if history is None else history
    entries, diffs = [], {}
    for target, plan, sources in spec:
        pinned = []
        for path, commit in sources:
            full = history.full_commit(commit)
            pinned.append({"path": path, "commit": full, "sha256": sha256(history.read(full, path))})
        entry = {"target": target, "plan": plan, "sources": pinned}
        data = (project / target).read_bytes()
        if plan == "COPY":
            if sha256(data) != pinned[0]["sha256"]:
                raise PinError(f"{target} is not a byte-for-byte copy of {sources[0][0]}; refusing to pin it as COPY")
        else:
            rel = (DIFFS / (target.replace("/", "__") + ".diff")).as_posix()
            diff = full_diff(history.read(pinned[0]["commit"], sources[0][0]), data, f"a/{sources[0][0]}",
                             f"b/final-project/{target}")
            diffs[rel] = diff
            entry["diff"] = {"path": rel, "sha256": sha256(diff)}
        entries.append(entry)
    doc = {"record": "reuse_pins", "schema": 1, "written_by": "check_reuse.py pin",
           "source_root": "the folder that holds final-project/ and the JS1-JS5 folders (fall-2026/yash-s/)",
           "entries": entries}
    return doc, diffs


def write_pins(project, doc, diffs):
    project = Path(project)
    (project / DIFFS).mkdir(parents=True, exist_ok=True)
    for rel, data in diffs.items():
        (project / rel).write_bytes(data)
    fd, tmp = tempfile.mkstemp(dir=project / PINS.parent, prefix=".PINS.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, project / PINS)


def exit_code(results, strict=False):
    """1 if any step FAILED, or, with strict, if any step was SKIPPED; else 0. A skipped step is never a pass."""
    statuses = {r[2] for r in results}
    return 1 if "FAIL" in statuses or (strict and "SKIPPED" in statuses) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check the copies and adaptations of JS1-JS5 files against their pins.")
    ap.add_argument("action", nargs="?", choices=["check", "pin"], default="check")
    ap.add_argument("--strict", action="store_true", help="a SKIPPED step also fails")
    a = ap.parse_args(argv)
    if a.action == "pin":
        try:
            doc, diffs = build_pins()
        except (Skip, PinError, OSError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        write_pins(HERE, doc, diffs)
        print(f"pinned {len(doc['entries'])} files; wrote {PINS} and {len(diffs)} diffs in {DIFFS}/")
        return 0
    try:
        results = check()
    except (OSError, ValueError, KeyError) as e:
        print(f"REFUSED: cannot read {PINS}: {e}", file=sys.stderr)
        return 2
    for target, step, status, detail in results:
        print(f"{status:7} step {step}  {target}: {detail}")
    counts = {s: sum(1 for r in results if r[2] == s) for s in ("PASS", "FAIL", "SKIPPED")}
    print(f"\n{counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIPPED']} skipped"
          + (" (skipped steps are NOT passes)" if counts["SKIPPED"] else ""))
    return exit_code(results, a.strict)


if __name__ == "__main__":
    sys.exit(main())
