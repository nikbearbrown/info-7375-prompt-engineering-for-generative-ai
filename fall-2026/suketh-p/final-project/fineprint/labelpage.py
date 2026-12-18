"""The blind labelling page and the label template (DESIGN.md 5.2; plan Task 8).

  python3 -B -m fineprint label-page --sample eval/sample.json [--schema labels/schema.json] [--out-dir labels]

build() writes two files and never replaces either:

  labels/LABEL-POSTINGS.html   every sampled posting in label-ID order: its title, location field,
                               board, capture time and text; and a legend of the label columns
  labels/labels-template.tsv   the label columns (from labels/schema.json) and one row per label
                               ID with every value cell empty, for the student to write in

The page is blind: it shows nothing about how a posting was drawn (stratum, split), what the
filter made of it, or any model output, and a label ID says nothing either (fineprint/sample.py).
It is one self-contained file: no script, nothing loaded from elsewhere, and no link that leaves
the page. Every text that comes from a posting is escaped, so posting markup shows as text and
never runs.

The posting's text is shown block by block (each paragraph, list item, table cell or heading on
its own line, a heading in bold), read with the carried jobwatch/experience.py block reader:
entities decoded, markup removed, whitespace collapsed, as plain as jobwatch.evidence.plain, but
with the lines kept, so the heading a sentence sits under ("Nice to have", "Strong candidates may
also have") stays visible. That is Claude Code's change to the plan, which named
jobwatch.evidence.plain (one run-on line per posting)."""

import html
import re
from pathlib import Path

from jobwatch import experience

PAGE = "LABEL-POSTINGS.html"
TEMPLATE = "labels-template.tsv"
_LABEL_ID = re.compile(r"L([0-9]{2,})")
_COLUMN = re.compile(r"[a-z][a-z0-9_]*")
_STYLE = """
:root { color-scheme: light dark; }
body { margin: 0; font: 16px/1.5 -apple-system, "Segoe UI", Roboto, sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 16px; }
table.legend { border-collapse: collapse; margin: 8px 0 16px; }
table.legend th, table.legend td { border: 1px solid #999; padding: 4px 8px; text-align: left; vertical-align: top; }
nav { line-height: 2; }
nav a { margin-right: 4px; }
section { border: 1px solid #999; border-radius: 8px; padding: 12px 16px; margin: 16px 0; }
section h3 { margin: 0 0 8px; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; margin: 0 0 8px; }
dt { opacity: 0.75; }
dd { margin: 0; }
.text p { margin: 4px 0; }
.text .heading { font-weight: 700; margin-top: 12px; }
"""


def _esc(text):
    return html.escape(" ".join(str(text).split()), quote=True)


def columns(schema):
    """The template's columns: the ID, the posting's columns, then one per category and category column."""
    names = [schema["id_column"]] + [column["name"] for column in schema["posting_columns"]]
    names += [f"{category['name']}_{column['suffix']}" for category in schema["categories"]
              for column in schema["category_columns"]]
    bad = [name for name in names if not isinstance(name, str) or not _COLUMN.fullmatch(name)]
    if bad:
        raise ValueError(f"a column name is lowercase letters, digits and '_': {bad}")
    if len(set(names)) != len(names):
        raise ValueError("a column name appears twice in the schema")
    return names


def _legend(schema):
    """[(column, what to write, what it records)], one per column, in column order."""
    def write(values):
        return "your own words" if values is None else ", ".join(f"<code>{_esc(v)}</code>" for v in values)

    rows = [(schema["id_column"], "already in the template", "This posting's ID on this page.")]
    rows += [(c["name"], write(c["values"]), _esc(c["meaning"])) for c in schema["posting_columns"]]
    rows += [(f"{category['name']}_{c['suffix']}", write(c["values"]), _esc(f"{category['meaning']} {c['meaning']}"))
             for category in schema["categories"] for c in schema["category_columns"]]
    return rows


def _number(label_id):
    match = _LABEL_ID.fullmatch(label_id) if isinstance(label_id, str) else None
    if match is None:
        raise ValueError(f"{label_id!r} is not a label ID like L01")
    return int(match.group(1))


def _postings(sample, items_by_id):
    """[(label_id, posting)] in label-ID order. Every sample item needs its own posting."""
    members = sorted(sample["items"], key=lambda member: _number(member["label_id"]))
    ids = [member["label_id"] for member in members]
    if len(set(ids)) != len(ids):
        raise ValueError("a label ID appears twice in the sample")
    found = []
    for member in members:
        item = items_by_id.get(member["label_id"])
        if item is None:
            raise ValueError(f"{member['label_id']}: no posting was given for {member['board']} {member['key']}")
        if (item.board, item.key) != (member["board"], member["key"]):
            raise ValueError(f"{member['label_id']}: the posting given is {item.board} {item.key}, "
                             f"but the sample names {member['board']} {member['key']}")
        found.append((member["label_id"], item))
    return found


def _posting_html(label_id, item):
    text = [f'<p class="heading">{_esc(words)}</p>' if heading else f"<p>{_esc(words)}</p>"
            for heading, words in experience.blocks(item.description)]
    location = _esc(item.location) if (item.location or "").strip() else "(blank)"
    return "\n".join([f'<section id="{label_id}">', f"<h3>{label_id} &middot; {_esc(item.title)}</h3>", "<dl>",
                      f"<dt>Location field</dt><dd>{location}</dd>", f"<dt>Board</dt><dd>{_esc(item.board)}</dd>",
                      f"<dt>Captured</dt><dd>{_esc(item.captured_at)}</dd>", "</dl>", '<div class="text">',
                      *(text or ["<p>(no text)</p>"]), "</div>", "</section>"])


def page(postings, schema):
    """The page's HTML for [(label_id, posting)] in label-ID order."""
    heading = f"Fine Print: {len(postings)} posting{'' if len(postings) == 1 else 's'} to label"
    parts = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">', f"<title>{heading}</title>",
             f"<style>{_STYLE}</style>", "</head>", "<body>", "<main>", f'<h1 id="top">{heading}</h1>',
             f"<p>Label each posting yourself, in <code>{TEMPLATE}</code> next to this page: one row per label ID, "
             "one column per line of the table below, each value written exactly as shown. A spreadsheet program or "
             "a text editor can open it; save it as tab-separated text.</p>",
             "<p>For each posting this page shows its title, its location field, its board, when it was captured "
             "and its text, and nothing else. The text is the saved posting with its markup removed, one paragraph, "
             "list item or heading per line; headings are in bold.</p>",
             "<h2>The columns</h2>"]
    if schema.get("written_by"):
        parts.append(f"<p>{_esc(schema['written_by'])}</p>")
    parts += ['<table class="legend">', "<tr><th>Column</th><th>Write</th><th>What it records</th></tr>"]
    parts += [f"<tr><td><code>{_esc(name)}</code></td><td>{write}</td><td>{meaning}</td></tr>"
              for name, write, meaning in _legend(schema)]
    parts += ["</table>", "<h2>The postings</h2>",
              "<nav>" + " ".join(f'<a href="#{label_id}">{label_id}</a>' for label_id, _ in postings) + "</nav>"]
    parts += [_posting_html(label_id, item) for label_id, item in postings]
    parts += ["</main>", "</body>", "</html>"]
    return "\n".join(parts) + "\n"


def build(sample, items_by_id, schema, out_dir):
    """Write LABEL-POSTINGS.html and labels-template.tsv into out_dir; returns their paths.
    sample: fineprint/sample.py's document; items_by_id: {label_id: jobwatch.screen.Item}."""
    names = columns(schema)
    postings = _postings(sample, items_by_id)
    out = Path(out_dir)
    page_path, template_path = out / PAGE, out / TEMPLATE
    for path in (page_path, template_path):
        if path.exists():
            raise FileExistsError(f"{path.name} already exists; labels are never written over")
    template = "\t".join(names) + "\n" + "".join(label_id + "\t" * (len(names) - 1) + "\n" for label_id, _ in postings)
    text = page(postings, schema)
    out.mkdir(parents=True, exist_ok=True)
    with open(page_path, "x", encoding="utf-8") as handle:
        handle.write(text)
    with open(template_path, "x", encoding="utf-8") as handle:
        handle.write(template)
    return page_path, template_path
