"""The review page for the gate (CONTRACT §6): shows EVERY field the fingerprint covers, then collects a decision.

The page is static HTML. The decision is downloaded as JSON and handed to `cli publish`, which re-computes the
fingerprint from the files on disk. Nothing on this page can publish anything by itself.
"""
import html
import json

from . import gate, harness

CSS = """body{font:14px/1.45 -apple-system,Helvetica,Arial,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#111}
h1{font-size:22px}h2{font-size:17px;margin-top:28px}table{border-collapse:collapse;margin:6px 0}
td,th{border:1px solid #bbb;padding:3px 7px;vertical-align:top;font-size:13px}th{background:#eee;text-align:left}
.q{border:2px solid #222;padding:10px 14px;margin:16px 0}.PASS{background:#d8f5d8}.FAIL{background:#ffd6d6}
code,pre{font:12px/1.4 Menlo,monospace;background:#f4f4f4}pre{padding:6px;white-space:pre-wrap}
.warn{background:#fff3c4;padding:6px 10px;border-left:4px solid #e0a800}.box{border:3px solid #000;padding:14px;margin:24px 0}
label{margin-right:16px}input[type=text]{width:260px}textarea{width:100%;height:70px}"""


def table(rows, cols=None):
    if not rows:
        return "<p><i>0 rows</i></p>"
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in cols) if cols else ""
    body = "".join("<tr>" + "".join(f"<td>{html.escape(repr(v) if v is None else str(v))}</td>" for v in r) + "</tr>"
                   for r in rows)
    return f"<table>{'<tr>' + head + '</tr>' if head else ''}{body}</table>"


def write(run_id):
    d = harness.ROOT / "runs" / run_id
    card = json.loads((d / "card.json").read_text())
    fp = gate.fingerprint(d / "card.json", d / "log.jsonl")
    log_sha = harness.sha256(d / "log.jsonl")
    e = html.escape
    parts = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Review {e(run_id)}</title><style>{CSS}</style>"
             f"</head><body><h1>Report card review: <code>{e(run_id)}</code></h1>",
             "<p class='warn'>Your decision is bound to the fingerprint below. If the card or the run log changes "
             "after you decide, the gate refuses your approval. Approve only what this page shows.</p>",
             "<table>" + "".join(f"<tr><th>{e(k)}</th><td><code>{e(str(v))}</code></td></tr>" for k, v in [
                 ("fingerprint (card + log)", fp), ("run log sha256", log_sha), ("set", card["set"]),
                 ("model", card["model"]), ("attempts per question", card["attempts"]),
                 ("prompt template sha256", card["prompt_sha256"]), ("created", card["created_at"]),
                 ("expires (24 h)", card["expires_at"]),
                 *[(f"dataset {k} sha256", v) for k, v in card["datasets"].items()]]) + "</table>",
             "<h2>Summary</h2>" + table([[k, json.dumps(v)] for k, v in card["summary"].items()])]
    for q in card["questions"]:
        g = q["grade"]
        parts.append(f"<div class='q'><h2 class='{g}'>{e(q['id'])} · {g} · stop: {e(q['stop'])} · attempts: "
                     f"{q['attempts']}</h2><p><b>Question:</b> {e(q['question'])}</p>")
        if q.get("expected"):
            parts.append(f"<p><b>Expected (locked before code):</b> {e(q['expected'])} — {e(q['check'])}<br>"
                         f"<b>Database unchanged:</b> {q['db_unchanged']}</p>")
        if q.get("ambiguous"):
            parts.append(f"<p class='warn'><b>Ambiguous:</b> {e(q['ambiguous'])}</p>")
        parts.append(f"<p><b>Agent's final SQL:</b></p><pre>{e(q['sql'] or '(none)')}</pre>")
        parts.append(f"<p><b>Agent's result</b> ({q['n_rows']} rows, first 10):</p>{table(q['rows'], q.get('columns'))}")
        if "gold_rows" in q:
            parts.append(f"<p><b>Gold result</b> (first 10):</p>{table(q['gold_rows'])}"
                         f"<p><b>Plain-Python recompute</b> (independent, first 10):</p>{table(q['recompute'])}"
                         f"<p><b>Recompute agrees with the agent:</b> {q['recompute_agrees_with_agent']}</p>")
        parts.append(f"<p><b>Grade reason:</b> {e(str(q.get('reason', '')))} · <b>cause (first guess):</b> "
                     f"{e(str(q.get('cause') or ''))}</p>")
        if q.get("own_check_history"):
            parts.append("<p><b>Failed own-check attempts before the final one:</b></p>" + table(
                [[h["attempt"], h["sql"], h["why"]] for h in q["own_check_history"]], ["attempt", "sql", "why"]))
        parts.append("</div>")
    parts.append(f"""<div class='box'><h2>Your decision</h2>
<p><label><input type=radio name=d value=approve> approve (publish REPORT.md)</label>
<label><input type=radio name=d value=refuse> refuse</label><label><input type=radio name=d value=defer> defer</label></p>
<p>Approver (type your full name): <input type=text id=who></p>
<p>What you checked and why you decided this (your words):<br><textarea id=notes></textarea></p>
<p><button onclick="dl()">Download decision record</button></p></div>
<script>
const FP={json.dumps(fp)}, RUN={json.dumps(run_id)};
function dl(){{const d=document.querySelector('input[name=d]:checked');if(!d){{alert('choose approve, refuse or defer');return}}
const now=new Date().toISOString().replace(/\\.\\d+Z$/,'Z');
const rec={{run_id:RUN,decision:d.value,approver:document.getElementById('who').value,fingerprint:FP,decided_at:now,
decision_id:RUN+'-'+Math.random().toString(36).slice(2,10),notes:document.getElementById('notes').value,
seen:'every field on review.html for this fingerprint'}};
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(rec,null,1)],{{type:'application/json'}}));
a.download='gtsql-decision-'+RUN+'.json';a.click();}}
</script></body></html>""")
    out = d / "review.html"
    out.write_text("\n".join(parts))
    return out
