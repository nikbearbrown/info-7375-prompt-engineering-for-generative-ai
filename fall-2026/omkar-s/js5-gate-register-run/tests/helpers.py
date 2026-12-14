"""CONSTRUCTED fixtures for the gate tests: a tiny JS4-shaped run in a temp folder, and a fake transport.
Nothing here is a real posting or a real observation."""
import copy
import gzip
import json
import os
import shutil
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
JS5 = os.path.dirname(HERE)

CFG = {"approvers": ["Omkar Salian"], "never_approvers": ["claude", "claude code", "agent"],
       "attention_budget": 8, "expiry_hours": 24, "live_fact_expires_hours": 72,
       "persona_work_authorization": None,
       "recheck": {"request_timeout_seconds": 5, "max_response_bytes": 1000000, "max_requests": 40}}
SOURCES = {"sources": [{"ats": "greenhouse", "slug": "acme", "company": "Acme (CONSTRUCTED)"},
                       {"ats": "lever", "slug": "zeta", "company": "Zeta (CONSTRUCTED)"}]}
OBS = "2026-12-12T08:00:00Z"
TEXT = "<p>Build backend services in Python and Go. 2+ years of experience. Boston, MA.</p>"


def gh_job(pid, title="Software Engineer II", text=TEXT, loc="Boston, MA"):
    return {"id": int(pid), "title": title, "location": {"name": loc}, "offices": [{"location": "Boston, MA, United States"}],
            "content": text, "absolute_url": f"https://example.invalid/{pid}"}


class Fixture:
    """A JS5 base (config/) and a JS4-shaped run (runs/<id>/G/...) in one temp dir."""

    def __init__(self, n=3, extra_text=None):
        self.dir = tempfile.mkdtemp(prefix="js5-test-")
        os.makedirs(os.path.join(self.dir, "config"))
        self.cfg = copy.deepcopy(CFG)
        self.write_cfg()
        with open(os.path.join(self.dir, "config", "sources.json"), "w") as f:
            json.dump(SOURCES, f)
        self.run_id = "2026-12-12T08-00-00Z-fixture"
        self.run = os.path.join(self.dir, "runs", self.run_id)
        self.jobs = [gh_job(1000 + i, title=f"Software Engineer {i}",
                            text=TEXT + ((extra_text or {}).get(i, ""))) for i in range(n)]
        self.write_run()

    def write_cfg(self):
        with open(os.path.join(self.dir, "config", "gate.json"), "w") as f:
            json.dump(self.cfg, f)

    def write_run(self, jobs=None):
        jobs = jobs if jobs is not None else self.jobs
        g = os.path.join(self.run, "G")
        os.makedirs(os.path.join(g, "raw"), exist_ok=True)
        raw = f"runs/{self.run_id}/G/raw/greenhouse-acme.json.gz"
        with gzip.open(os.path.join(self.dir, raw), "wb") as f:
            f.write(json.dumps({"jobs": jobs}).encode())
        keys = [f"greenhouse:acme:{j['id']}" for j in jobs]
        res = {"kept": keys, "base_version": 3, "boards": [
            {"source": "greenhouse:acme", "status": "ok", "health": "ok", "observed_utc": OBS, "raw_path": raw, "seeded": False}]}
        with open(os.path.join(g, "result.json"), "w") as f:
            json.dump(res, f)
        with open(os.path.join(g, "records.jsonl"), "w") as f:
            for i, j in enumerate(jobs):
                f.write(json.dumps({"id": str(j["id"]), "source": "greenhouse:acme", "company": "Acme (CONSTRUCTED)",
                                    "title": j["title"], "location": j["location"]["name"], "url": j["absolute_url"],
                                    "score": 9 - i * 0.25, "filter_version": "1.6", "verdict": "keep"}) + "\n")
        with open(os.path.join(g, "checks.jsonl"), "w") as f:
            for k in keys:
                f.write(json.dumps({"key": k, "claim": "live", "check": "C1 per-posting lookup", "result": "verified",
                                    "checks_version": "v5"}) + "\n")
        with open(os.path.join(g, "liveness.jsonl"), "w") as f:
            for j in jobs:
                f.write(json.dumps({"id": str(j["id"]), "board": "greenhouse:acme", "status": "live",
                                    "observed_utc": OBS, "http_status": 200}) + "\n")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class Resp:
    def __init__(self, status, body=b"", error_kind=None):
        self.status, self.body, self.error_kind = status, body, error_kind


def fake_get(jobs_by_id=None, status_by_id=None, calls=None):
    """A CONSTRUCTED transport: answers per-posting URLs from a dict; records every URL asked."""
    jobs_by_id = jobs_by_id or {}
    status_by_id = status_by_id or {}

    def get(url, timeout, max_bytes):
        if calls is not None:
            calls.append(url)
        pid = url.split("/jobs/")[1].split("?")[0]
        st = status_by_id.get(pid, 200 if pid in jobs_by_id else 404)
        if st == "timeout":
            return Resp(None, b"", "timeout")
        if st != 200:
            return Resp(st, b"{}")
        return Resp(200, json.dumps(jobs_by_id[pid]).encode())
    return get
