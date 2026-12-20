"""Static HTML report generated from a run's ledger. No JavaScript: anchors and tables only.

Shows: how to use Readback; the run's label (FIXTURE / LIVE) and ledger integrity; the
clause × item agreement heatmap per round with links to the evidence; the gate card exactly
as hashed, with its digest and the decisions taken; the loop timeline with budget and stop
reason; and the evidence for every graded pair (verdicts, tests, citations, quote checks,
quarantines labelled INJECTED or natural).
"""
import datetime as dt
import html
import json
import sys
from pathlib import Path

from .canon import canonical
from .ledger import Ledger
from .loop import DISPLAY_KEYS
from .policy import GuardedWriter, PolicyDenied

CSS = """
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;color:#1d1d1f;background:#fafaf7}
main{max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 8px;border-bottom:1px solid #ddd;padding-bottom:4px}
h3{font-size:15px;margin:18px 0 6px}
.label{display:inline-block;padding:2px 8px;border-radius:4px;font-weight:600;font-size:13px;background:#333;color:#fff}
.label.FIXTURE{background:#6b4fbb}.label.LIVE{background:#0a7d4f}.label.RECORDED{background:#a05a00}.label.SEEDED{background:#b00058}
.bad{color:#b00020;font-weight:600}.ok{color:#0a7d4f;font-weight:600}
table{border-collapse:collapse;margin:8px 0;font-size:14px}th,td{border:1px solid #d6d6d0;padding:4px 8px;text-align:left;vertical-align:top}
th{background:#f0f0ea}
td.cell{text-align:center;min-width:92px}td.cell a{color:inherit;text-decoration:none;display:block}
.agree-pass{background:#d8f0e0}.agree-fail{background:#e4e4e4}.split{background:#ffd98a;font-weight:600}.incomplete{background:#f7c6cc}
pre{white-space:pre-wrap;word-break:break-word;background:#fff;border:1px solid #ccc;padding:10px;font-size:13px}
ol.how li{margin:4px 0}code{background:#eee;padding:1px 4px;border-radius:3px;font-size:13px}
.ev{background:#fff;border:1px solid #e0e0da;padding:8px 12px;margin:8px 0}
.small{font-size:13px;color:#555}
"""


def e(x):
    return html.escape("" if x is None else str(x), quote=True)


def _cell_class(a, b):
    if a is None or b is None:
        return "incomplete", "incomplete"
    if a != b:
        return "split", "A %s · B %s" % (a, b)
    return ("agree-pass" if a == "pass" else "agree-fail"), "both %s" % a


def build(run_dir):
    run_dir = Path(run_dir).resolve()
    path = run_dir / "ledger.jsonl"
    ok = Ledger.verify(path)
    entries = Ledger.read(path)
    start = next((x["payload"] for x in entries if x["type"] == "run.start"), {})
    label = start.get("label", "UNKNOWN")
    run_id = entries[0]["run_id"] if entries else run_dir.name
    stops = [x for x in entries if x["type"] == "stop"]
    verdicts = {}   # (round, clause, item, judge, purpose) -> latest payload incl. incomplete
    evidence = {}   # (round, clause, item) -> [entries]
    rounds = []
    for x in entries:
        p = x["payload"]
        if "clause" in p and "item" in p and "round" in p:
            evidence.setdefault((p["round"], p["clause"], p["item"]), []).append(x)
        if x["type"] in ("judge.verdict", "judge.incomplete"):
            verdicts[(p["round"], p["clause"], p["item"], p["judge"], p["purpose"])] = (x["type"], p)
        if x["type"] == "agreement" and p["round"] not in rounds:
            rounds.append(p["round"])
    items = start.get("items", [])
    clauses = []
    for x in entries:
        if x["type"] == "agreement" and x["payload"]["clause"] not in clauses:
            clauses.append(x["payload"]["clause"])

    h = []
    w = h.append
    w("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Readback report · %s</title>"
      "<style>%s</style></head><body><main>" % (e(run_id), CSS))
    w("<h1>Readback report · run <code>%s</code></h1>" % e(run_id))
    w("<p><span class='label %s'>%s</span> &nbsp;generated %s UTC from <code>%s</code> &nbsp;·&nbsp; ledger %s, "
      "%d events, head <code>%s</code></p>" % (
          e(label), e(label), e(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")), e(path.name),
          "<span class='ok'>verifies</span>" if ok else "<span class='bad'>FAILS VERIFICATION</span>",
          len(entries), e(entries[-1]["sha256"][:16] if entries else "-")))
    if start.get("seeded"):
        case = start.get("planted_case") or {}
        w("<p><span class='label SEEDED'>SEEDED</span> &nbsp;planted case <code>%s</code> (%s, clause %s): "
          "the rubric was made vague on purpose, so any card here is SEEDED, not a finding about the real "
          "rubric.</p>" % (e(case.get("id", "?")), e(case.get("kind", "?")), e(case.get("clause", "?"))))
    if label == "FIXTURE":
        w("<p class='small'>FIXTURE: every verdict below came from the deterministic offline fixture, not from a model. "
          "It shows how Readback behaves, not how real judges read the rubric.</p>")

    w("<h2>How to use Readback</h2><ol class='how'>"
      "<li><b>Load a rubric</b>: a <code>rubric-v0.md</code> table (ID, Clause, Kind) in a dataset folder with "
      "<code>items.jsonl</code>, <code>policy.json</code> and <code>split.json</code>. For the AMI demo: "
      "<code>python3 -m readback convert-ami --source _source --out data/ami</code>.</li>"
      "<li><b>Load outputs</b>: one line per output in <code>items.jsonl</code>, or use the AMI demo data.</li>"
      "<li><b>Run</b>: <code>python3 -m readback run --data data/ami --split dev --provider fixture "
      "--out-root out --run-id demo</code>. Two judges grade every output on every clause; where they split, "
      "Readback works out whether the wording caused it.</li>"
      "<li><b>Answer Readback's question at the gate</b>: the card below shows the question, both readings and a "
      "proposed edit. Approve with <code>python3 -m readback gate --run out/demo --card ID --sha DIGEST --approve "
      "--answer A</code> (or <code>--refuse</code>, <code>--defer</code>, <code>--rewrite TEXT</code>). Nothing "
      "becomes a new rubric version unless the digest you send matches the card you saw.</li></ol>")

    w("<h2>Run summary</h2><table>")
    for k in ("split", "provider", "fixture_scenario", "threshold", "rubric_v0_sha256", "split_sha256"):
        if k in start:
            w("<tr><th>%s</th><td><code>%s</code></td></tr>" % (e(k), e(start[k])))
    if start.get("inject"):
        w("<tr><th>inject</th><td><b>INJECTED</b> controlled failure: <code>%s</code></td></tr>" % e(json.dumps(start["inject"])))
    for s in stops:
        p = s["payload"]
        w("<tr><th>stop (seq %d)</th><td><b>%s</b> · round %s · calls used %s of %s</td></tr>" % (
            s["seq"], e(p["reason"]), e(p.get("round")), e(p.get("calls_used")), e(p.get("budget"))))
    w("</table>")

    for r in rounds:
        w("<h2>Agreement heatmap · round %s</h2>" % e(r))
        w("<table><tr><th>clause</th>%s<th>agreement</th><th>coverage</th></tr>" % "".join(
            "<th>%s</th>" % e(i) for i in items))
        for c in clauses:
            ag = next((x["payload"] for x in entries if x["type"] == "agreement"
                       and x["payload"]["round"] == r and x["payload"]["clause"] == c), None)
            if ag is None:
                continue
            row = ["<tr><th>%s</th>" % e(c)]
            for i in items:
                va = verdicts.get((r, c, i, "A", "grade"))
                vb = verdicts.get((r, c, i, "B", "grade"))
                a = va[1].get("verdict") if va and va[0] == "judge.verdict" else None
                b = vb[1].get("verdict") if vb and vb[0] == "judge.verdict" else None
                if va is None and vb is None:
                    row.append("<td class='cell'>-</td>")
                    continue
                cls, text = _cell_class(a, b)
                row.append("<td class='cell %s'><a href='#ev-%s-%s-%s'>%s</a></td>" % (cls, e(r), e(c), e(i), e(text)))
            a = "N/A" if ag["agreement"] is None else "%.2f" % ag["agreement"]
            row.append("<td>%s%s</td><td>%.2f</td></tr>" % (a, " ✗" if ag.get("clears") is False else "",
                                                           ag["coverage"] or 0))
            w("".join(row))
        w("</table><p class='small'>Green: both pass · grey: both fail · amber: judges split · red: no valid verdict "
          "from at least one judge. Click a cell for its evidence. ✗ marks a clause below the threshold.</p>")

    cards = [x for x in entries if x["type"] == "card.created"]
    w("<h2>Gate</h2>")
    if not cards:
        w("<p>No card was created in this run.</p>")
    for x in cards:
        cid = x["payload"]["card_id"]
        f = run_dir / "cards" / ("%s.json" % cid)
        w("<h3 id='card-%s'>Card <code>%s</code> · clause %s%s</h3>" % (
            e(cid), e(cid), e(x["payload"]["clause"]),
            " · supersedes %s" % e(x["payload"]["supersedes"]) if x["payload"].get("supersedes") else ""))
        if f.is_file():
            card = json.loads(f.read_text(encoding="utf-8"))
            disp = {k: card[k] for k in DISPLAY_KEYS}
            w("<p><b>Question.</b> %s</p>" % e(card["question"]))
            w("<table><tr><th></th><th>Reading A (judge A, %s)</th><th>Reading B (judge B, %s)</th></tr>" % (
                e(card["reading_a"]["model"]), e(card["reading_b"]["model"])))
            w("<tr><th>test applied</th><td>%s</td><td>%s</td></tr>" % (e(card["reading_a"]["test"]), e(card["reading_b"]["test"])))
            w("<tr><th>verdict</th><td>%s</td><td>%s</td></tr></table>" % (e(card["reading_a"]["verdict"]), e(card["reading_b"]["verdict"])))
            w("<p><b>Clause now:</b> %s<br><b>Proposed:</b> %s<br><b>Disputed phrase:</b> <code>%s</code></p>" % (
                e(card["old_text"]), e(card["proposed_text"]), e(card["phrase"])))
            w("<p class='small'>Exact display payload; the digest covers these bytes:</p><pre>%s</pre>"
              "<p>card_sha256 <code>%s</code></p>" % (e(canonical(disp).decode("utf-8")), e(card["card_sha256"])))
        else:
            w("<p class='bad'>card file missing</p>")
    decisions = [x for x in entries if x["type"] == "gate.decision"]
    if decisions:
        w("<h3>Decisions</h3><table><tr><th>seq</th><th>card</th><th>decision</th><th>result</th><th>detail</th></tr>")
        for x in decisions:
            p = x["payload"]
            detail = {k: v for k, v in p.items() if k not in ("card_id", "decision", "result")}
            w("<tr><td>%d</td><td>%s</td><td>%s</td><td><b>%s</b></td><td><code>%s</code></td></tr>" % (
                x["seq"], e(p.get("card_id")), e(p["decision"]), e(p["result"]), e(json.dumps(detail, ensure_ascii=False))))
        w("</table>")

    w("<h2>Loop timeline</h2><table><tr><th>seq</th><th>type</th><th>summary</th></tr>")
    for x in entries:
        p = x["payload"]
        keys = ("judge", "clause", "item", "purpose", "round", "attempt", "verdict", "ok", "class", "reason",
                "result", "outcome", "action", "agreement", "card_id", "label", "error")
        summary = " · ".join("%s=%s" % (k, p[k]) for k in keys if k in p and not isinstance(p[k], (dict, list)))
        style = " class='bad'" if x["type"] in ("verdict.quarantine", "policy.deny", "judge.malformed") else ""
        w("<tr%s><td>%d</td><td>%s</td><td>%s</td></tr>" % (style, x["seq"], e(x["type"]), e(summary)))
    w("</table>")

    w("<h2>Evidence</h2>")
    for (r, c, i), xs in sorted(evidence.items(), key=lambda kv: (str(kv[0][0]), kv[0][1], kv[0][2])):
        w("<div class='ev' id='ev-%s-%s-%s'><h3>round %s · %s · %s</h3>" % (e(r), e(c), e(i), e(r), e(c), e(i)))
        for x in xs:
            p = x["payload"]
            if x["type"] == "judge.verdict":
                cites = "<br>".join("[%s] “%s”" % (e(ct["source"]), e(ct["quote"])) for ct in p.get("cites", []))
                w("<p><b>#%d judge %s (%s)</b> %s: <b>%s</b>%s<br>test: %s<br>reason: %s<br>cites: %s</p>" % (
                    x["seq"], e(p["judge"]), e(p.get("model")), e(p["purpose"]), e(p["verdict"]),
                    " (cached)" if p.get("cached") else "", e(p.get("test")), e(p.get("reason")), cites))
            elif x["type"] in ("quote.check", "verdict.quarantine", "judge.malformed", "judge.incomplete",
                               "verdict.rerun", "attribution"):
                tag = ""
                if x["type"] == "verdict.quarantine":
                    tag = " <span class='bad'>%s</span>" % e(p.get("label"))
                body = {k: v for k, v in p.items() if k not in ("clause", "item", "round")}
                w("<p class='small'>#%d <b>%s</b>%s <code>%s</code></p>" % (
                    x["seq"], e(x["type"]), tag, e(json.dumps(body, ensure_ascii=False))))
        w("</div>")
    w("<p class='small'>Generated by <code>python3 -m readback report</code> from the ledger only. "
      "No JavaScript; every link is an in-page anchor.</p></main></body></html>")
    return "\n".join(h)


def write_report(run, out=None, stream=None):
    stream = stream or sys.stdout
    run_dir = Path(run).resolve()
    if not (run_dir / "ledger.jsonl").is_file():
        stream.write("refused: no ledger at %s\n" % (run_dir / "ledger.jsonl"))
        return 2
    page = build(run_dir)
    writer = GuardedWriter(run_dir.parent)
    try:
        target = writer.write(Path(out).resolve() if out else run_dir / "report.html", page)
    except PolicyDenied as err:
        stream.write("refused: %s\n" % err)
        return 2
    stream.write("wrote %s\n" % target)
    return 0
