"""Answer-key check sheets (CONTRACT §5): Riya hand-checks >= 8 gold answers; the stranger checks 5 pre-picked ones.

    python3 tools/make_check_sheet.py            # writes eval/hand-check.html and eval/second-check.html
The sheet shows the question, the gold SQL and the full gold result. It records agree / disagree / unsure + why,
downloaded as JSON. The checker judges whether the gold answer answers the question AS WRITTEN.
"""
import html, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECOND = ["Q02", "D10", "H04", "H14", "H19"]   # eval/second-check.md, picked before the stranger sees them
CSS = """body{font:15px/1.5 -apple-system,Helvetica,Arial,sans-serif;max-width:980px;margin:24px auto;padding:0 16px}
.c{border:2px solid #222;padding:10px 14px;margin:14px 0}.req{border-color:#c00}pre{background:#f4f4f4;padding:6px;
white-space:pre-wrap;font:12px Menlo,monospace}table{border-collapse:collapse}td{border:1px solid #bbb;padding:2px 7px;
font-size:13px}textarea{width:100%;height:46px}.top{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:2px solid #000}"""


def sheet(qs, title, who, intro, minimum, required):
    con = sqlite3.connect(f"file:{ROOT/'data'/'Chinook_Sqlite.sqlite'}?mode=ro", uri=True)
    e = html.escape
    out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{e(title)}</title><style>{CSS}</style></head><body>",
           f"<div class='top'><b>{e(title)}</b> · checked: <span id=n>0</span> (need at least {minimum}) · "
           f"<button onclick=dl()>Download my checks (JSON)</button></div><p>{intro}</p>"]
    for q in qs:
        rows = con.execute(q["gold_sql"]).fetchall()
        tbl = "".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in r) + "</tr>" for r in rows[:40])
        req = q["id"] in required
        out.append(f"<div class='c{' req' if req else ''}'><b>{e(q['id'])}</b> ({q['split']})"
                   f"{' · <b style=color:#c00>required</b>' if req else ''}"
                   f"{' · <b>ambiguous:</b> ' + e(q['ambiguous']) if q.get('ambiguous') else ''}"
                   f"<p><b>Question:</b> {e(q['question'])}</p><p><b>Gold SQL:</b></p><pre>{e(q['gold_sql'])}</pre>"
                   f"<p><b>Gold result</b> ({len(rows)} rows{', first 40' if len(rows) > 40 else ''}; order matters: "
                   f"{'yes' if q['ordered'] else 'no'}):</p><table>{tbl}</table><p>"
                   + "".join(f"<label><input type=radio name={q['id']} value={v} onchange=cnt()> {v}</label> "
                             for v in ("agree", "disagree", "unsure"))
                   + f"</p><textarea id='w_{q['id']}' placeholder='why, in your words'></textarea></div>")
    ids = json.dumps([q["id"] for q in qs])
    out.append(f"""<script>const IDS={ids};
function cnt(){{document.getElementById('n').textContent=IDS.filter(i=>document.querySelector('input[name='+i+']:checked')).length}}
function dl(){{const c={{}};for(const i of IDS){{const r=document.querySelector('input[name='+i+']:checked');
if(r)c[i]={{verdict:r.value,why:document.getElementById('w_'+i).value}}}}
const rec={{checker_role:{json.dumps(who)},checker_name:prompt('Your name'),downloaded:new Date().toISOString(),checks:c}};
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(rec,null,1)]));
a.download={json.dumps(Path(title).stem.replace(' ', '-').lower() + '.json')};a.click()}}</script></body></html>""")
    return "\n".join(out)


def main():
    dev = json.loads((ROOT / "eval/dev.json").read_text())["dev"]
    held = json.loads((ROOT / "eval/heldout.json").read_text())["heldout"]
    allq = dev + held
    (ROOT / "eval/hand-check.html").write_text(sheet(
        allq, "gtsql hand check", "builder (Riya)",
        "Check at least 8 gold answers, including every red <b>required</b> one (the ambiguous Q02 and the "
        "controlled-failure question D10). For each: does the gold SQL answer the question <i>as written</i>, and does "
        "the result look right? Disagree = the gold answer is wrong or answers a different question. Write why.",
        8, {"Q02", "D10"}))
    pick = [q for q in allq if q["id"] in SECOND]
    (ROOT / "eval/second-check.html").write_text(sheet(
        pick, "gtsql second check", "stranger (did not help build it)",
        "You did not help build this. For each of these 5 answers, read the question and the gold result: does the "
        "result answer the question as written? Agree, disagree, or unsure, and why. You do not need to know SQL; the "
        "SQL is shown for reference only.", 5, set(SECOND)))
    print("wrote eval/hand-check.html (30 questions) and eval/second-check.html (5)")


if __name__ == "__main__":
    sys.exit(main())
