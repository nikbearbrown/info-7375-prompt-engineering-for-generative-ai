"""Fact check: every hash, number, path and test name in the given .md files must exist in a
committed file (at HEAD) other than the .md file itself, or (paths) exist in HEAD, or (hashes) be
a commit. Run from the js4-plan-evidence-memory folder:  python3 fact_check.py FILE.md ... [--ignore=TOKEN]
Exit 0 when every token is found, 1 otherwise. Prints each missing token with its line."""
import re
import subprocess
import sys

HEX = re.compile(r"\b[0-9a-f]{7,64}\b")
NUM = re.compile(r"(?<![\w.$/:-])\d[\d,]*\d(?:\.\d+)?(?![\w/])")  # not after ':' (file:line refs)
PLACEHOLDER = re.compile(r"(^|/)(R|k|n)(/|$)|-R\.|^notes/|\.lock$")  # planned: run id R, versions k/n, notes/, lock files
PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.<>*-]*|[\w-]+\.(?:md|py|json|jsonl|sh|txt|tsv|csv|ini|body))(?![\w/])")
TEST = re.compile(r"\btest_\w+")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def in_other_committed_file(token, me):
    r = git("grep", "-F", "-q", "-e", token, "HEAD", "--", ".", f":!{me}")
    return r.returncode == 0


def path_in_head(p):
    p = p.rstrip("/").rstrip(".")
    if "<" in p or "*" in p:
        return True  # a pattern, not a path
    for cand in (p, p.split(":")[0]):
        if git("cat-file", "-e", f"HEAD:./{cand}").returncode == 0 or git("cat-file", "-e", f"HEAD:{cand}").returncode == 0:
            return True  # relative to this folder, or relative to the repo root
    return False


def test_file_exists(name):
    """A test module name (test_x) is a fact when tests/**/test_x.py is committed."""
    return bool(git("ls-files", f"*{name}.py").stdout.strip())


def is_commit(h):
    return git("cat-file", "-e", f"{h}^{{commit}}").returncode == 0


def main(files, ignore=()):
    bad = planned = 0
    if ignore:
        print(f"fact_check: ignoring tokens (not facts; e.g. a slash in quoted words): {', '.join(ignore)}")
    planned_names = set()
    for md in files:
        for line in open(md, encoding="utf-8"):
            for m in PATH.findall(line):
                if PLACEHOLDER.search(m):
                    planned_names.add(m.rstrip("/").rsplit("/", 1)[-1])
    for md in files:
        for n, line in enumerate(open(md, encoding="utf-8"), 1):
            seen = set()
            for h in HEX.findall(line):
                if h.isdigit() or h in seen:
                    continue
                seen.add(h)
                if not (is_commit(h) or in_other_committed_file(h, md)):
                    bad += 1
                    print(f"{md}:{n}: hash not found: {h}")
            for m in PATH.findall(line):
                if m in ignore:
                    continue
                if m.startswith(("http", "//")) or "." not in m and "/" not in m:
                    continue
                if PLACEHOLDER.search(m) or (("/" not in m.rstrip("/")) and m in planned_names
                                             and not path_in_head(m)):
                    planned += 1  # a planned output (PLAN.md), reported, not checked
                    continue
                here = md.rsplit("/", 1)[0] + "/" + m if "/" in md else m
                if not (path_in_head(m) or path_in_head(here) or in_other_committed_file(m, md)):
                    bad += 1
                    print(f"{md}:{n}: path not found: {m}")
            for t in TEST.findall(line):
                if not (in_other_committed_file(t, md) or test_file_exists(t)):
                    bad += 1
                    print(f"{md}:{n}: test name not found: {t}")
            for num in NUM.findall(line):
                if num in seen:
                    continue
                seen.add(num)
                if not (in_other_committed_file(num, md) or in_other_committed_file(num.replace(",", ""), md)):
                    bad += 1
                    print(f"{md}:{n}: number not found: {num}")
    print(f"fact_check: {len(files)} file(s), {bad} not found, {planned} planned path(s) skipped "
          f"(placeholder run id R, versions k/n, notes/, or a planned file name)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    ign = [a.split("=", 1)[1] for a in args if a.startswith("--ignore=")]
    sys.exit(main([a for a in args if not a.startswith("--ignore=")], ignore=tuple(ign)))
