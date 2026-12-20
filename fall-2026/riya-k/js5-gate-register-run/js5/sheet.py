"""The review sheet (the approval interface, APPROVAL.md §3-§6). Shows the 10 reviewed items first, with the evidence
the agent used, and approve / refuse / defer as equal choices. The downloaded record carries the fingerprint of the
exact proposal shown on the page. Nothing is pre-selected."""

import html
import json
import sys

from . import gate, paths
from js3.text import plain_text  # noqa: E402

sys.path.insert(0, str(paths.JS3 / "tools"))
from make_sheets import lines, requirements, year_lines  # noqa: E402  (the JS3 label-sheet helpers)


def build(proposal, evaluated, postings):
    fp = gate.fingerprint(proposal)
    ev = {gate.item_key(r): r for r in evaluated}
    cards = []
    for n, it in enumerate(proposal["items"], 1):
        k = gate.item_key(it)
        r, p = ev[k], postings[k]
        quotes = "".join(f"<li>{html.escape(q)}</li>" for q in r["auth_quotes"]) or "<li><i>none</i></li>"
        parts = html.escape(json.dumps(r["filter"]["parts"], ensure_ascii=False))
        ls = lines(p.get("content", ""))
        li = lambda xs, empty: "".join(f"<li>{html.escape(x)}</li>" for x in xs) or f"<li><i>{empty}</i></li>"  # noqa
        yrs = li(year_lines(ls), "No years mentioned anywhere in the posting.")
        req = li(requirements(ls), "No qualifications section found; open full text.")
        cards.append(f"""
<section class="card" data-key="{html.escape(k)}">
  <h2>#{n} · {html.escape(it['title'])}</h2>
  <p class="meta"><b>{html.escape(it['board'])}</b> · {html.escape(it['location'])} · score {it['score']} ·
   <a href="{html.escape(it['url'])}" target="_blank" rel="noopener">posting</a> · content {it['content_sha256'][:12]}</p>
  <div class="box"><b>Why the agent kept it:</b> {html.escape(r['reason'])}<br><small>score parts: {parts}</small></div>
  <div class="box auth"><b>Authorization / sponsorship lines:</b><ul>{quotes}</ul></div>
  <div class="box yrs"><b>Years of experience</b> (copied from the posting)<ul>{yrs}</ul></div>
  <div class="box req"><b>Requirements</b> (copied from the posting)<ul>{req}</ul></div>
  <details><summary>full text</summary><p class="full">{html.escape(plain_text(p.get('content', '')))}</p></details>
  <div class="ans">
   <label><input type="radio" name="{html.escape(k)}" value="keep"> keep</label>
   <label><input type="radio" name="{html.escape(k)}" value="drop"> drop</label>
   <label><input type="radio" name="{html.escape(k)}" value="defer"> defer</label>
   <label><input type="radio" name="{html.escape(k)}" value="escalate"> escalate to OGS</label>
  </div>
</section>""")
    deferred = "".join(f"<li>{html.escape(d['title'])} ({html.escape(d['board'])}, score {d['score']})</li>"
                       for d in proposal["deferred"]) or "<li><i>none</i></li>"
    held = "".join(f"<li>{html.escape(d['title'])} ({html.escape(d['board'])})</li>"
                   for d in proposal["held_for_ogs"]) or "<li><i>none</i></li>"
    return (PAGE.replace("{{FP}}", fp).replace("{{RUN}}", html.escape(proposal["run_id"]))
            .replace("{{EXP}}", proposal["expires_at"]).replace("{{N}}", str(len(proposal["items"])))
            .replace("{{ND}}", str(len(proposal["deferred"]))).replace("{{CARDS}}", "".join(cards))
            .replace("{{DEFERRED}}", deferred).replace("{{HELD}}", held)
            .replace("{{SCOPE}}", html.escape(json.dumps(proposal["scope"]))))


PAGE = """<!doctype html><meta charset="utf-8"><title>JS5 review: {{RUN}}</title>
<style>
body{font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:920px;margin:0 auto;padding:16px;background:#fafaf8;color:#222}
header{background:#fff;border:1px solid #ccc;border-radius:8px;padding:10px 14px}
.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:14px 0}
h2{font-size:17px;margin:0 0 4px}.meta{color:#555;font-size:13px}.box{padding:6px 10px;margin:6px 0;background:#f2f5fa;border-radius:6px;font-size:14px}
.auth{background:#fbeef0}.yrs{background:#fff6dc}.req{background:#f2f5fa;border:1px solid #cdd8ea}.full{white-space:pre-wrap;font-size:13px}.ans{display:flex;gap:18px;margin-top:6px}
.final{background:#fff;border:2px solid #333;border-radius:8px;padding:12px 16px;margin:20px 0}
code{font-size:12px}
</style>
<header><b>Review of run {{RUN}}</b> · {{N}} items in this review (budget 10) · {{ND}} deferred to a later review<br>
Proposal fingerprint <code>{{FP}}</code><br>Expires <b>{{EXP}}</b> (24 h) · scope <code>{{SCOPE}}</code><br>
<details open><summary><b>How to judge</b></summary>Judge <b>as Arya Sahni</b>: early-career AI engineer
(about 1 year as an AI Engineer co-op; Python, SQL, LangGraph, MLflow, Power BI, AWS, Delta Lake), Boston, wants a <b>US,
full-time, non-senior</b> AI/ML/data job and will <b>need visa sponsorship</b>. Read the yellow (years) and blue
(requirements) boxes first. <b>keep</b> = she should apply. <b>drop</b> = not for her (too senior / too many years,
wrong kind of job, wrong place, no sponsorship). <b>defer</b> = you can't decide now. <b>escalate to OGS</b> = the
sponsorship wording is unclear or contradicts itself.</details>
<small>Your record binds to this fingerprint. If any reviewed posting changes before the write, this yes stops counting.</small></header>
{{CARDS}}
<div class="box"><b>Deferred (over the budget; not approved, not dropped):</b><ul>{{DEFERRED}}</ul></div>
<div class="box auth"><b>Held for OGS by the agent (contradictory authorization text):</b><ul>{{HELD}}</ul></div>
<div class="final"><b>Your decision on this whole proposal</b><br>
 <label><input type="radio" name="decision" value="approve"> approve</label> &nbsp;
 <label><input type="radio" name="decision" value="refuse"> refuse</label> &nbsp;
 <label><input type="radio" name="decision" value="defer"> defer</label><br>
 Your name: <input id="who" size="24"> &nbsp; Note: <input id="note" size="40"><br><br>
 <button id="dl">Download decision record</button> <span id="msg"></span></div>
<script>
const opened=new Date().toISOString();
document.getElementById('dl').onclick=()=>{
 const items={};document.querySelectorAll('.card').forEach(c=>{const r=c.querySelector('input:checked');items[c.dataset.key]=r?r.value:null});
 const d=document.querySelector('input[name=decision]:checked');
 if(!d){document.getElementById('msg').textContent='pick approve, refuse, or defer';return}
 const now=new Date().toISOString().replace(/\\.\\d+Z$/,'Z');
 const rec={decision_id:crypto.randomUUID(),decision:d.value,approver:document.getElementById('who').value,
  fingerprint:'{{FP}}',run_id:'{{RUN}}',decided_at:now,review_opened_at:opened.replace(/\\.\\d+Z$/,'Z'),
  items:items,note:document.getElementById('note').value};
 const b=new Blob([JSON.stringify(rec,null,1)],{type:'application/json'});const a=document.createElement('a');
 a.href=URL.createObjectURL(b);a.download='js5-decision-{{RUN}}.json';a.click();
 document.getElementById('msg').textContent='saved to Downloads';};
</script>"""
