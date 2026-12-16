"""A link is a claim. Every packet link is written [text](target) <!--says: phrase-->; this opens the
target and checks the phrase is really there. Usage: python3 linkcheck.py packet/*.md"""
import pathlib
import re
import sys

LINK = re.compile(r"\[([^\]]+)\]\(([^)#\s]+)(#[^)]*)?\)\s*(?:<!--says:\s*(.*?)\s*-->)?")
norm = lambda s: " ".join(s.split()).lower()


def check_file(path):
    path = pathlib.Path(path)
    out = []
    for m in LINK.finditer(path.read_text()):
        text, target, _, says = m.groups()
        if target.startswith("http"):
            continue
        t = (path.parent / target).resolve()
        if not t.exists():
            out.append({"file": str(path), "target": target, "ok": False, "why": "target missing"})
        elif not says:
            out.append({"file": str(path), "target": target, "ok": False, "why": "no <!--says:--> claim to check"})
        else:
            body = t.read_text(errors="replace") if t.is_file() else ""
            ok = norm(says) in norm(body)
            out.append({"file": str(path), "target": target, "says": says, "ok": ok,
                        "why": "found" if ok else "target does not say this"})
    return out


if __name__ == "__main__":
    rows = [r for f in sys.argv[1:] for r in check_file(f)]
    for r in rows:
        print(("OK   " if r["ok"] else "FAIL ") + f"{pathlib.Path(r['file']).name} -> {r['target']}: {r.get('says', '')} [{r['why']}]")
    print(f"{sum(r['ok'] for r in rows)}/{len(rows)} links verified")
    sys.exit(0 if rows and all(r["ok"] for r in rows) else 1)
