"""JS5 Step 3: a link is a claim. Opens every link in the packet (and README.md, if present) and checks that the target says what
the link says. Links into the course repository resolve to the local clone, so no network is used.
Writes out/links/links_<label>.json and exits 1 unless every link is "ok".

    /usr/bin/python3 -B scripts/js5_check_links.py --label v1
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import claimgraph as cg  # noqa: E402

COURSE = ROOT.parent / "info-7375-prompt-engineering-for-generative-ai"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    files = sorted((ROOT / "packet").glob("*.md")) + [f for f in [ROOT / "README.md"] if f.exists()]
    results = []
    for f in files:
        for r in cg.check_links(f.read_text(), base=f.parent, course_root=COURSE):
            results.append(dict(r, file=str(f.relative_to(ROOT))))
    out = ROOT / "out" / "links" / f"links_{a.label}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        sys.exit(f"refused: {out} exists")
    out.write_text(json.dumps(results, indent=1) + "\n")
    bad = [r for r in results if r["status"] != "ok"]
    print(f"{len(results)} links, {len(results) - len(bad)} ok")
    for r in bad:
        print(f"  {r['status']:16} {r['file']}: [{r['text']}] -> {r['target'][-60:]}  says {r.get('says')!r}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
