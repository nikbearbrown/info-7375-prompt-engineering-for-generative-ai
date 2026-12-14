"""Check every report claim in claims/claims.json against its record.
The checker opens each record itself; it never trusts the claim text.
Exit 1 if any claim still in the report is unsupported."""
import json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text("utf-8", errors="replace")


def check(c):
    kind, exp = c["check"], c["expect"]
    try:
        if kind == "contains":
            text = read(c["record"])
            miss = [e for e in exp if e not in text]
            return not miss, "all expected text present" if not miss else f"missing: {miss}"
        if kind == "regex":
            text = read(c["record"])
            miss = [e for e in exp if not re.search(e, text)]
            return not miss, "all patterns match" if not miss else f"no match: {miss}"
        if kind == "contains_multi":
            miss = [f"{f}: {s}" for f, s in exp if s not in read(f)]
            return not miss, "all files contain the text" if not miss else f"missing: {miss}"
        if kind == "git_ancestor":
            r = subprocess.run(["git", "merge-base", "--is-ancestor", exp[0], exp[1]], cwd=ROOT)
            return r.returncode == 0, f"git merge-base --is-ancestor {exp[0]} {exp[1]} -> exit {r.returncode}"
        if kind == "present_then_absent":
            pid, before, after = exp
            a, b = pid in read(before), pid in read(after)
            return a and not b, f"in {before}: {a}; in {after}: {b}"
        return False, c.get("why_unsupported", "no record")
    except FileNotFoundError as e:
        return False, f"record missing: {e}"


def main():
    claims = json.loads(read("claims/claims.json"))["claims"]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"JS5 claim check {now}")
    bad = 0
    for c in claims:
        ok, why = check(c)
        status = "SUPPORTED" if ok else "UNSUPPORTED"
        where = "in report" if c["in_report"] else "REMOVED/kept out of report"
        if not ok and c["in_report"]:
            bad += 1
        print(f"{c['id']:<4} {status:<11} | {where:<26} | {c['claim']}\n     record: {c['record']}\n     check: {why}")
    print(f"\nunsupported claims still in the report: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
