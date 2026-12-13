"""Open every link in the packet and confirm it says what the link says (the brief: "a link is a claim").

    python3 check_packet.py

Each link in packet/*.md has the form [text](path), optionally followed by ` — says: "quoted text"`. For every
link, this checks that the target exists. For a link with a quote, it also checks that the quoted text appears in
the target, after removing Markdown emphasis (* and `) and collapsing whitespace on both sides. External (http)
links are listed, not fetched.

Read-only. Prints one line per link and exits 1 if any target is missing or any quote isn't found.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKET = os.path.join(HERE, "packet")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
SAYS = ' — says: "'


def norm(text):
    return re.sub(r"\s+", " ", text.replace("*", "").replace("`", "")).strip()


def quote_after(line, end):
    """The quoted text after a link, or None. It ends at the last '"' before a table cell break or the line end."""
    if not line.startswith(SAYS, end):
        return None
    rest = line[end + len(SAYS):]
    cut = rest.find('" |')
    if cut < 0:
        cut = rest.rstrip().rfind('"')
    return rest[:cut] if cut >= 0 else None


def check():
    results = []
    for doc in sorted(glob.glob(os.path.join(PACKET, "*.md"))):
        with open(doc, encoding="utf-8") as f:
            lines = f.read().splitlines()
        for n, line in enumerate(lines, 1):
            for m in LINK.finditer(line):
                target = m.group(2)
                where = f"packet/{os.path.basename(doc)}:{n}"
                if target.startswith(("http://", "https://")):
                    results.append((where, target, "external, not fetched", True))
                    continue
                path = os.path.normpath(os.path.join(os.path.dirname(doc), target.split("#")[0]))
                if not os.path.exists(path):
                    results.append((where, target, "MISSING target", False))
                    continue
                quote = quote_after(line, m.end())
                if quote is None:
                    results.append((where, target, "exists", True))
                    continue
                if os.path.isdir(path):
                    results.append((where, target, "a folder: a quote can't be checked", False))
                    continue
                if SAYS.strip() in quote:
                    results.append((where, target, "two quoted links on one line: split them", False))
                    continue
                with open(path, encoding="utf-8", errors="replace") as f:
                    found = norm(quote) in norm(f.read())
                results.append((where, target, f'says "{quote}"' if found else f'QUOTE NOT FOUND: "{quote}"', found))
    return results


def main():
    results = check()
    for where, target, note, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {where}  {target}  {note}")
    bad = [r for r in results if not r[3]]
    quoted = sum(1 for r in results if r[2].startswith("says"))
    print(f"\n{len(results)} links, {quoted} with a checked quote, {len(bad)} failing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
