"""Convert the cheat-sheet Markdown (simple subset) to a 2-page print HTML."""
import html, re, sys

src, out, size = sys.argv[1], sys.argv[2], float(sys.argv[3])
size2 = float(sys.argv[4]) if len(sys.argv) > 4 else size  # font for page 2
size3 = float(sys.argv[5]) if len(sys.argv) > 5 else size2  # font for page 3
size4 = float(sys.argv[6]) if len(sys.argv) > 6 else size3  # font for pages 4+
lines = open(src, encoding="utf-8").read().split("\n")


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


body, i, in_list, in_code = [], 0, False, False
sides = []


def close_list():
    global in_list
    if in_list:
        body.append("</ul>")
        in_list = False


while i < len(lines):
    ln = lines[i]
    if ln.startswith("```"):
        close_list()
        if in_code:
            body.append("</pre>")
            in_code = False
        else:
            body.append("<pre>")
            in_code = True
        i += 1
        continue
    if in_code:
        body.append(html.escape(ln))
        i += 1
        continue
    s = ln.strip()
    if s == "---":
        close_list()
        i += 1
        continue
    if s.startswith("# SIDE"):
        close_list()
        sides.append(body)
        body = []
        body.append(f'<h1>{inline(s[2:])}</h1>')
        i += 1
        continue
    if s.startswith("|"):
        close_list()
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            rows.append(lines[i].strip())
            i += 1
        cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
        t = ["<table class=\"wide\">" if len(cells[0]) >= 4 or cells[0][0].startswith(("Topic", "T/F")) else "<table>"]
        for k, r in enumerate(cells):
            if k == 1 and all(re.fullmatch(r":?-+:?", c or "-") for c in r):
                continue
            tag = "th" if k == 0 else "td"
            t.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>")
        t.append("</table>")
        if t[0].startswith('<table class="wide"') and body and body[-1].startswith("<h3>"):
            body[-1] = body[-1].replace("<h3>", '<h3 class="wide">', 1)
        body.append("".join(t))
        continue
    m = re.match(r"^(#{1,4}) (.*)", s)
    if m:
        close_list()
        lvl = len(m.group(1))
        body.append(f"<h{lvl+1}>{inline(m.group(2))}</h{lvl+1}>")
        i += 1
        continue
    m = re.match(r"^(\s*)[-*] (.*)", ln)
    if m:
        if not in_list:
            body.append("<ul>")
            in_list = True
        cls = ' class="sub"' if len(m.group(1)) >= 2 else ""
        body.append(f"<li{cls}>{inline(m.group(2))}</li>")
        i += 1
        continue
    m = re.match(r"^\d+\. (.*)", s)
    if m and not s.startswith("1 "):
        close_list()
        body.append(f"<p>{inline(s)}</p>")
        i += 1
        continue
    close_list()
    if s.startswith("NAV:"):
        body.append(f'<p class="nav">{inline(s[4:].strip())}</p>')
    elif s:
        body.append(f"<p>{inline(s)}</p>")
    i += 1
close_list()
sides.append(body)
header, rest = sides[0], sides[1:]

css = f"""
@page {{ size: letter; margin: 0.2in; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'Arial Narrow', 'Avenir Next Condensed', Arial, sans-serif; font-size: {size}pt;
  line-height: 1.18; color: #000; margin: 0; }}
.page {{ column-count: 3; column-gap: 0.12in;
  column-rule: 0.5pt solid #999; column-fill: balance; }}
.page + .page {{ break-before: page; }}
h1 {{ column-span: all; font-size: {size+3}pt; margin: 0 0 2pt; padding: 1pt 3pt;
  background: #000; color: #fff; }}
h2 {{ font-size: {size+1.8}pt; margin: 3pt 0 1pt; padding: 0.6pt 3pt; background: #222; color: #fff;
  break-after: avoid; }}
h3 {{ font-size: {size+1.6}pt; margin: 3pt 0 1pt; padding: 0.6pt 3pt; background: #333; color: #fff;
  break-after: avoid; }}
p {{ margin: 0.8pt 0; }}
ul {{ margin: 0.5pt 0 0.5pt 0; padding-left: 8pt; }}
li {{ margin: 0.4pt 0; }}
li.sub {{ margin-left: 7pt; list-style: circle; }}
table {{ border-collapse: collapse; width: 100%; margin: 1pt 0 2pt; break-inside: auto; }}
th, td {{ overflow-wrap: break-word; border: 0.5pt solid #777; padding: 0.6pt 1.5pt; vertical-align: top; text-align: left; }}
th {{ background: #eee; }}
tr {{ break-inside: avoid; }}
.p1 {{ column-count: 1; }}
.page:not(.p1) {{ font-size: {size2}pt; }}
.page:not(.p1) h3 {{ font-size: {size2+1.6}pt; }}
.p3 {{ font-size: {size3}pt !important; }}
.p3 h3 {{ font-size: {size3+1.6}pt !important; }}
.p4 {{ font-size: {size4}pt !important; }}
.p4 h3 {{ font-size: {size4+1.6}pt !important; }}
.page table.wide, .page h3.wide {{ column-span: all; }}
code {{ font-family: Menlo, monospace; font-size: {size-0.6}pt; background: #f2f2f2; }}
pre {{ font-family: Menlo, monospace; font-size: {size-1}pt; margin: 1pt 0; white-space: pre-wrap;
  background: #f2f2f2; padding: 1pt; }}
b {{ font-weight: 700; }}
.head {{ column-span: all; font-size: {size}pt; border: 0.8pt solid #000; padding: 1pt 3pt; margin-bottom: 2pt; }}
.nav {{ font-size: {size+0.3}pt; margin: 1pt 0 0; }}
.head h2 {{ color: #000; background: none; border: none; font-size: {size+2.5}pt; margin: 0; padding: 0; }}
"""
pages = []
for k, side in enumerate(rest):
    cls = "page p1" if k == 0 else ("page" if k == 1 else ("page p3" if k == 2 else "page p4"))
    head = ('<div class="head">' + "\n".join(header) + "</div>") if k == 0 else ""
    pages.append(f'<div class="{cls}">' + head + "\n".join(side) + "</div>")
open(out, "w", encoding="utf-8").write(
    f"<!doctype html><html><head><meta charset='utf-8'><title>Cheat sheet</title><style>{css}</style></head><body>{''.join(pages)}</body></html>"
)
