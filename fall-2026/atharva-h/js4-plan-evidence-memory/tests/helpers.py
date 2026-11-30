"""Test helpers. End-to-end tests run the agent in a temporary COPY of this folder, with scripted board
responses built from the frozen baseline, so they never touch the network or this folder's runs/ and state/."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DRIVER = r'''
import gzip, json, sys
import agent, tools
spec = json.load(open("spec.json"))
m = json.load(open("config/baseline_manifest.json"))
bodies = {e["trace_url"]: gzip.decompress(open(e["copy"], "rb").read()) for e in m["entries"]}
for url_part, n in spec.get("drop_first", {}).items():
    url = next(u for u in bodies if url_part in u)
    data = json.loads(bodies[url])
    if isinstance(data, list):
        bodies[url] = json.dumps(data[n:]).encode()
    else:
        data["jobs"] = data["jobs"][n:]
        if "meta" in data:
            data["meta"]["total"] = len(data["jobs"])
        bodies[url] = json.dumps(data).encode()
for url_part in spec.get("empty", []):
    url = next(u for u in bodies if url_part in u)
    bodies[url] = json.dumps({"jobs": [], "meta": {"total": 0}}).encode()
for url_part, text in spec.get("replace_text", {}).items():
    url = next(u for u in bodies if url_part in u)
    bodies[url] = bodies[url].replace(text[0].encode(), text[1].encode())
for url_part, new_id in spec.get("add_synthetic", {}).items():
    url = next(u for u in bodies if url_part in u)
    data = json.loads(bodies[url])
    jobs = data if isinstance(data, list) else data["jobs"]
    copy_ = dict(jobs[0], id=new_id)
    copy_["text" if isinstance(data, list) else "title"] = "SYNTHETIC TEST POSTING (constructed)"
    jobs.append(copy_)
    if isinstance(data, dict) and "meta" in data:
        data["meta"]["total"] = len(jobs)
    bodies[url] = json.dumps(data).encode()
transient = spec.get("transient", [])
def fake(self, req, timeout):
    if any(t in req.full_url for t in transient):
        raise tools.TransientError("TimeoutError: scripted timeout")
    return tools.Response(req.full_url, 200, bodies[req.full_url], 0.01)
tools.Tools._send = fake
def ask(text, timeout):
    if spec.get("ask") == "invent":
        return {"result": json.dumps({"claims": [{"property": k, "status": "supported", "quote": "an invented quote"}
                for k in ("role", "seniority", "years", "location", "sponsorship", "skills")]}), "modelUsage": {}}
    raise AssertionError("no live call expected")
run_dir, out = agent.run(label=spec.get("label", "test"), live_claims=spec.get("live", False), sleep=lambda _: None, ask=ask)
json.dump({"run_dir": run_dir, "out": out}, sys.stdout, default=str)
'''


def sandbox():
    d = tempfile.mkdtemp()
    for name in os.listdir(ROOT):
        if name.endswith(".py") or name in ("PLAN.md", "plan.json"):
            shutil.copy(os.path.join(ROOT, name), d)
    for name in ("config", "baseline"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(d, name))
    with open(os.path.join(d, "driver.py"), "w") as f:
        f.write(DRIVER)
    return d


def run_agent(spec, d=None):
    d = d or sandbox()
    with open(os.path.join(d, "spec.json"), "w") as f:
        json.dump(spec, f)
    done = subprocess.run([sys.executable, "driver.py"], cwd=d, capture_output=True, text=True, timeout=300)
    if done.returncode != 0:
        raise AssertionError(done.stderr[-3000:])
    result = json.loads(done.stdout)
    result["dir"] = d
    return result


def read_trace(result):
    with open(os.path.join(result["dir"], result["run_dir"], "trace.jsonl")) as f:
        return [json.loads(line) for line in f]
