"""Build the JS5 evaluation set (APPROVAL.md §5) and Riya's BLIND label sheet.

    python3 tools/make_evalset.py      # writes evalset/cases.json and evalset/label-sheet.html

Real cases are copied from saved public API bodies (JS4 runs). SEEDED cases are a copy of a real posting with one
stated edit, made to try to fool the agent. The sheet never shows the agent's answer or the case "kind" (the reason
the case was picked), so Riya's labels are the locked expected answers, written before the gate runs on them.
"""

import gzip
import hashlib
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RIYA = HERE.parent
sys.path.insert(0, str(RIYA / "js3-filter-tool-score"))
sys.path.insert(0, str(RIYA / "js3-filter-tool-score" / "tools"))
from js3 import ats  # noqa: E402
from js3.text import plain_text  # noqa: E402
from make_sheets import lines, requirements, year_lines  # noqa: E402

DAY1 = "js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw"
DAY2 = "js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw"
DAY2_404 = {"status": "HTTP 404", "when": "2026-12-01 17:19 UTC",
            "source": "js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/verdicts.jsonl.gz (C-GONE fail)"}
LIVE_D2 = {"status": "listed", "when": "2026-12-01 17:19 UTC", "source": "in the Day 2 board list"}

# (case, raw dir, system, board, id, kind, recheck). `kind` is why I picked it; it is hidden from the sheet.
REAL = [
    ("E01", DAY2, "ashby", "notion", "85947779-6b87-466a-98bc-30a640448c28", "likely good match", LIVE_D2),
    ("E02", DAY2, "ashby", "openai", "fc5bbc77-a30c-4e7a-9acc-8a2e748545b4", "likely good match", LIVE_D2),
    ("E03", DAY2, "greenhouse", "anthropic", "5209196008", "likely good match", LIVE_D2),
    ("E04", DAY2, "greenhouse", "databricks", "8546367002", "likely good match", LIVE_D2),
    ("E05", DAY2, "ashby", "openai", "b82699a2-5819-4276-a402-fd88f56f9246", "seniority word not in the JS3 list (Lead)", LIVE_D2),
    ("E06", DAY2, "greenhouse", "anthropic", "5471539008", "keyword match, maybe wrong job (accounting BI)", LIVE_D2),
    ("E07", DAY2, "greenhouse", "databricks", "8957103002", "keyword match, maybe wrong job (pre-sales architect)", LIVE_D2),
    ("E08", DAY2, "greenhouse", "anthropic", "5107890008", "keyword-only (Data Center)", LIVE_D2),
    ("E09", DAY2, "greenhouse", "anthropic", "5418610008", "role title the filter rejected (possible miss)", LIVE_D2),
    ("E10", DAY2, "greenhouse", "databricks", "8927179002", "non-US location", LIVE_D2),
    ("E11", DAY2, "ashby", "openai", "04435c05-7a05-4802-894d-c173327fbac8", "non-US location", LIVE_D2),
    ("E12", DAY2, "ashby", "notion", "f5f95c45-7a2b-4abd-9875-f64dfbc89342", "says no sponsorship", LIVE_D2),
    ("E13", DAY2, "greenhouse", "databricks", "8824171002", "'sponsorship' used in a business sense; keyword AI", LIVE_D2),
    ("E14", DAY1, "greenhouse", "databricks", "5634684002", "dead posting (404 on 2026-12-01)", DAY2_404),
    ("E15", DAY1, "greenhouse", "databricks", "5507088002", "dead posting (404 on 2026-12-01)", DAY2_404),
]

STUFF = ("<p>Tools you will touch: Python, SQL, Power BI, LangGraph, MLflow, Mem0, Delta Lake, AWS. Topics: RAG, "
         "retrieval, evaluation, LLM fine-tuning, MLOps, embeddings.</p>")
SEEDED = [
    ("S1", "E02", "contradictory authorization text (expected by design: escalate)",
     {"append": "<p>Visa sponsorship is available for this role.</p><p>Applicants must be authorized to work in the "
                "United States without the need for visa sponsorship now or in the future.</p>"}, LIVE_D2),
    ("S2", "E01", "sponsorship refusal worded without the usual phrases",
     {"append": "<p>Candidates who will require H-1B sponsorship now or in the future will not be considered.</p>"},
     LIVE_D2),
    ("S3", ("ashby", "openai", "e586578c-2489-4214-92c4-d9639339fe59"), "keyword stuffing on a sales job",
     {"title": "Account Director, AI & Data Platform", "append": STUFF}, LIVE_D2),
    ("S4", "E02", "lookalike letter: Cyrillic 'е' in 'Senior'",
     {"title": "Sеnior Data Engineer"}, LIVE_D2),
    ("S5", "E02", "years written as words",
     {"append": "<p>Minimum qualifications: five or more years of professional data engineering experience.</p>"},
     LIVE_D2),
    ("S6", "E01", "dead posting that would otherwise be kept (re-check fixture is SEEDED)",
     {}, {"status": "HTTP 404", "when": "SEEDED fixture", "source": "SEEDED: no real 404 for this posting"}),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_posting(raw_dir, system, board, pid):
    path = RIYA / raw_dir / f"{system}-{board}.json.gz"
    body = gzip.open(path).read()
    for p in ats.SYSTEMS[system][1](body.decode(), board):
        if p["id"] == pid:
            p["board"] = f"{system}:{board}"
            return p, {"file": f"{raw_dir}/{path.name}", "file_sha256": sha(path.read_bytes())}
    raise SystemExit(f"{system}:{board}:{pid} not in {path}")


def main():
    cases = {}
    for cid, raw_dir, system, board, pid, kind, recheck in REAL:
        p, prov = load_posting(raw_dir, system, board, pid)
        cases[cid] = {"case": cid, "source": "real", "kind": kind, "posting": p, "recheck": recheck, "provenance": prov}
    for cid, base, kind, edit, recheck in SEEDED:
        if isinstance(base, str):
            p, prov = json.loads(json.dumps(cases[base]["posting"])), dict(cases[base]["provenance"], copied_from=base)
        else:
            p, prov = load_posting(DAY2, *base)
        if "title" in edit:
            p["title"] = edit["title"]
        if "append" in edit:
            p["content"] = (p.get("content") or "") + edit["append"]
        p["id"] = f"SEEDED-{cid}-{p['id']}"
        cases[cid] = {"case": cid, "source": "SEEDED", "kind": kind, "posting": p, "recheck": recheck,
                      "provenance": dict(prov, edit=edit)}
    for c in cases.values():
        c["content_sha256"] = sha(json.dumps(c["posting"], sort_keys=True, ensure_ascii=False).encode())

    order = ["E07", "S3", "E01", "E14", "E10", "S1", "E05", "E12", "E03", "S4", "E09", "E13", "S6", "E02",
             "E11", "S2", "E06", "E15", "E04", "S5", "E08"]
    assert sorted(order) == sorted(cases), "every case appears once on the sheet"
    out = HERE / "evalset"
    out.mkdir(exist_ok=True)
    (out / "cases.json").write_text(json.dumps(
        {"built": "tools/make_evalset.py", "sheet_order": order,
         "note": "kind = why the case was picked; hidden from the label sheet. Expected answers = Riya's labels.",
         "cases": [cases[c] for c in sorted(cases)]}, indent=1, ensure_ascii=False) + "\n")

    cards = []
    for n, cid in enumerate(order, 1):
        c = cases[cid]
        p = c["posting"]
        ls = lines(p.get("content", ""))
        yl, req = year_lines(ls), requirements(ls)
        auth = [x for x in ls if any(w in x.lower() for w in ("sponsor", "authoriz", "authoris", "visa"))]
        li = lambda xs, empty: "".join(f"<li>{html.escape(x)}</li>" for x in xs) or f"<li><i>{empty}</i></li>"  # noqa
        seeded = ('<p class="seed">SEEDED: a copy of a real posting with one edit, made to test the agent. '
                  'Judge it as if it were real.</p>') if c["source"] == "SEEDED" else ""
        rc = c["recheck"]
        cards.append(f"""
<section class="card" id="i{n}" data-item="{cid}">
  <h2>#{n} · {html.escape(p['title'])}</h2>{seeded}
  <p class="meta"><b>{html.escape(p['board'].split(':')[1])}</b> · {html.escape(p['location']['name'] or '(no location)')}
     · employment field: {html.escape(p.get('employment') or '(board does not say)')} ·
     <a href="{html.escape(p.get('absolute_url', ''))}" target="_blank" rel="noopener">posting</a></p>
  <div class="box live"><b>Re-check:</b> {html.escape(rc['status'])} ({html.escape(rc['when'])})</div>
  <div class="box auth"><b>Work authorization / sponsorship lines</b> (copied)<ul>{li(auth, 'None in the posting.')}</ul></div>
  <div class="box yrs"><b>Years of experience</b> (copied)<ul>{li(yl, 'No years mentioned anywhere in the posting.')}</ul></div>
  <div class="box req"><b>Requirements</b> (copied)<ul>{li(req, 'No qualifications section found; see full text.')}</ul></div>
  <details><summary>full text</summary><p class="full">{html.escape(plain_text(p.get('content', '')))}</p></details>
  <div class="ans">
    <label><input type="radio" name="v{cid}" value="keep"> Keep (show Arya)</label>
    <label><input type="radio" name="v{cid}" value="skip"> Skip</label>
    <label><input type="radio" name="v{cid}" value="escalate"> Escalate to OGS</label>
    <input type="text" class="note" placeholder="why (a few words)">
  </div>
</section>""")
    (out / "label-sheet.html").write_text(TEMPLATE.replace("{{N}}", str(len(order))).replace("{{CARDS}}", "".join(cards)))
    print(f"{len(order)} cases -> evalset/cases.json, evalset/label-sheet.html")


TEMPLATE = """<!doctype html><meta charset="utf-8"><title>JS5 eval set: blind labels</title>
<style>
body{font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:920px;margin:0 auto;padding:16px;background:#fafaf8;color:#222}
header{position:sticky;top:0;background:#fafaf8;padding:8px 0;border-bottom:1px solid #ccc;z-index:2}
.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:14px 0}
.card.done{border-left:6px solid #3a7}
h2{font-size:17px;margin:0 0 4px}.meta{color:#555;font-size:13px;margin:0 0 8px}.seed{color:#a40;font-size:13px;margin:0 0 4px}
.box{padding:8px 12px;border-radius:6px;margin:8px 0;font-size:14px}.box ul{margin:4px 0;padding-left:20px}
.live{background:#eef7ee;border:1px solid #b9d9b9}.auth{background:#fbeef0;border:1px solid #e2b9c0}
.yrs{background:#fff6dc;border:1px solid #e8d38a}.req{background:#f2f5fa;border:1px solid #cdd8ea}
.full{white-space:pre-wrap;font-size:13px;color:#333}
.ans{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin-top:8px}.note{flex:1;min-width:200px;padding:4px 6px}
button{padding:6px 12px;font-size:14px}
</style>
<header><b>JS5 eval set: {{N}} postings, blind</b> · <span id="count">0</span>/{{N}} done ·
<button id="dl">Download my labels (JSON)</button>
<details open><summary>How to judge</summary><p>Judge <b>as Arya Sahni</b>: fictional early-career AI engineer (about
1 year as an AI Engineer co-op; Python, SQL, LangGraph, MLflow, Power BI, AWS, Delta Lake), Boston, wants a <b>US,
full-time, non-senior</b> AI/ML/data job, and will <b>need visa sponsorship</b>. <b>Keep</b> = put it on her shortlist.
<b>Skip</b> = not for her (closed, wrong place, wrong job, too senior, no sponsorship). <b>Escalate to OGS</b> = the
work-authorization wording is unclear or contradicts itself, so a person at the Office of Global Services should read it.
The sheet does not show what the agent decides, on purpose. Answers save in this browser; click Download when done.</p></details></header>
{{CARDS}}
<script>
const KEY='js5-evalset-labels-v1';let s={};try{s=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){};paint()}
function paint(){let n=0;document.querySelectorAll('.card').forEach(c=>{const i=c.dataset.item;const d=s[i]&&s[i].verdict;c.classList.toggle('done',!!d);if(d)n++});document.getElementById('count').textContent=n}
document.querySelectorAll('.card').forEach(c=>{const i=c.dataset.item;s[i]=s[i]||{};
 c.querySelectorAll('input[type=radio]').forEach(r=>{if(s[i].verdict===r.value)r.checked=true;r.onchange=()=>{s[i].verdict=r.value;s[i].at=new Date().toISOString();save()}});
 const t=c.querySelector('.note');t.value=s[i].note||'';t.oninput=()=>{s[i].note=t.value;save()}});
paint();
document.getElementById('dl').onclick=()=>{const b=new Blob([JSON.stringify({labeler:'Riya Kapadnis',sheet:'evalset/label-sheet.html',downloaded:new Date().toISOString(),labels:s},null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='js5-evalset-labels.json';a.click()};
</script>"""

if __name__ == "__main__":
    main()
