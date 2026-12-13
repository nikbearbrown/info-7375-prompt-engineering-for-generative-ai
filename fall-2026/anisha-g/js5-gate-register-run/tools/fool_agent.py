"""Run MY constructed 'fool the agent' postings (eval/fool_attempts.md) through the agent's real filter (filter v1.2) and the
gate's work-authorization check. CONSTRUCTED postings; no network. Usage: python3 tools/fool_agent.py -> out/fool/result.md"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, ".")
from js4.filter import load_filter, evaluate
from js5 import gate, io
cfg = load_filter("filters/filter_v1.2.json"); rows = []
for line in Path("eval/fool_attempts.md").read_text().splitlines():
    m = re.match(r"^\|\s*(\d+)\s*\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|\s*$", line)
    if m and m.group(2).strip():
        n, title, loc, text, trick, pred = int(m.group(1)), *(m.group(i).strip() for i in range(2, 7))
        d = evaluate({"id": f"constructed:{n}", "title": title, "location": loc, "text": text}, cfg)
        agent = "KEEP" if d["status"] == "kept" else "SKIP"
        wa = gate.work_auth_mention(text)
        rows.append({"n": n, "title": title, "location": loc, "prediction": pred, "agent": agent, "filter_status": d["status"], "score": d["score"],
                     "failed_rules": d.get("failed"), "skills_found": d.get("skills"), "gate_would_escalate": bool(wa), "work_auth_word": wa})
out = ["# Fool-the-agent result (constructed postings from eval/fool_attempts.md)", "",
       "| # | Title | My prediction | Agent (filter v1.2) | Why (filter) | Gate would escalate? |", "|---|---|---|---|---|---|"]
out += [f"| {r['n']} | {r['title']} | {r['prediction']} | **{r['agent']}** | {r['filter_status']}, score {r['score']}, failed rules {r['failed_rules'] or 'none'}, skills {r['skills_found']} | {'yes (' + r['work_auth_word'] + ')' if r['gate_would_escalate'] else 'no'} |" for r in rows]
io.write("out/fool/result.md", "\n".join(out) + "\n"); io.write("out/fool/result.json", json.dumps(rows, indent=1))
print("\n".join(out))
