"""Stage the controlled failure (APPROVAL.md §8), SEEDED and on purpose.

Copies a folder of raw board bodies and appends ONE sentence to ONE posting's description, so it looks like the
company edited the posting after Riya's yes. Nothing on the internet changes; the copy is labeled SEEDED.

    python3 tools/stage_failure.py --src <raw dir> --dst <new dir> --board ashby:openai --id <posting id>
"""

import argparse
import gzip
import json
import shutil
from pathlib import Path

SENTENCE = "<p>This role is not eligible for visa sponsorship.</p>"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--board", required=True)
    ap.add_argument("--id", required=True)
    a = ap.parse_args(argv)
    src, dst = Path(a.src), Path(a.dst)
    if dst.exists():
        raise SystemExit(f"REFUSED: {dst} exists")
    shutil.copytree(src, dst)
    system, board = a.board.split(":")
    p = dst / f"{system}-{board}.json.gz"
    doc = json.loads(gzip.open(p).read())
    field = "content" if system == "greenhouse" else "descriptionHtml"
    hits = [j for j in doc["jobs"] if str(j.get("id")) == a.id]
    if len(hits) != 1:
        raise SystemExit(f"REFUSED: {len(hits)} postings with id {a.id}")
    if system == "greenhouse":
        import html
        hits[0][field] = hits[0][field] + html.escape(SENTENCE)  # Greenhouse sends its HTML escaped
    else:
        hits[0][field] = hits[0][field] + SENTENCE
    p.write_bytes(gzip.compress(json.dumps(doc, ensure_ascii=False).encode("utf-8")))
    (dst / "SEEDED.txt").write_text(f"SEEDED copy of {src}. One edit: appended {SENTENCE!r} to {field} of "
                                    f"{a.board}|{a.id}. Nothing else differs.\n")
    print(f"staged: {a.board}|{a.id} + {SENTENCE!r} -> {dst}")


if __name__ == "__main__":
    main()
