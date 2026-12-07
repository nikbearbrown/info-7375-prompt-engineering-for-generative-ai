"""Test helpers. Everything here is offline. Fixtures marked CONSTRUCTED are made up for tests, not collected."""
import gzip
import json
import os
import shutil
import tempfile

from js3.js2 import transport

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = os.path.join(HERE, "seed", "2026-11-17T06-16-31Z")


def temp_base():
    """A throwaway copy of the folder's inputs (config, filter, persona, plan, PLAN.md). Outputs go in it."""
    d = tempfile.mkdtemp(prefix="js4test-")
    for x in ("config", "filter", "persona", "plan"):
        shutil.copytree(os.path.join(HERE, x), os.path.join(d, x))
    shutil.copy(os.path.join(HERE, "PLAN.md"), d)
    return d


def seed_bytes(key):
    return gzip.open(os.path.join(SEED, key.replace(":", "-") + ".json.gz")).read()


def resp(status=200, body=b"", kind=None):
    return transport.Response(status, body, kind, None, 0.0, {"decision": "ALLOW"})


class FakeGet:
    """CONSTRUCTED transport. Board lists answer with the 2026-11-17 seed bytes unless overridden; per-posting
    lookups answer 404 for ids in `gone`, else 200 with {"id": id}. Every URL asked is recorded."""

    def __init__(self, boards=None, gone=(), lookup_status=None):
        self.boards = boards or {}
        self.gone = set(map(str, gone))
        self.lookup_status = lookup_status or {}
        self.asked = []

    def __call__(self, url, timeout, max_bytes):
        from js3.js2 import policy
        d = policy.check_request("GET", url, {"User-Agent": "test"})
        if d["decision"] != policy.ALLOW:
            raise policy.PolicyDenied(d)
        self.asked.append(url)
        for key, (src_ats, slug) in _BOARD_URLS.items():
            if url.startswith(_board_prefix(src_ats, slug)) and "/jobs/" not in url and "/postings/" + slug + "/" not in url:
                v = self.boards.get(key)
                if v is None:
                    return resp(200, seed_bytes(key))
                return v() if callable(v) else v
        pid = url.split("?")[0].rstrip("/").split("/")[-1]
        if pid in self.lookup_status:
            return self.lookup_status[pid]
        if pid in self.gone:
            return resp(404, b'{"status":404,"error":"Job not found"}')
        try:
            num = int(pid)
        except ValueError:
            num = pid
        return resp(200, json.dumps({"id": num, "pay_input_ranges": []}).encode())


def _board_prefix(src_ats, slug):
    from js3.js2 import ats
    return ats.board_url(src_ats, slug).split("?")[0]


_BOARD_URLS = {
    "greenhouse:klaviyo": ("greenhouse", "klaviyo"), "greenhouse:hubspotjobs": ("greenhouse", "hubspotjobs"),
    "greenhouse:toast": ("greenhouse", "toast"), "greenhouse:datadog": ("greenhouse", "datadog"),
    "greenhouse:webflow": ("greenhouse", "webflow"), "ashby:linear": ("ashby", "linear"),
    "ashby:webflow": ("ashby", "webflow"), "lever:spotify": ("lever", "spotify"),
}


def stub_claude(reply_obj=None, text=None):
    """CONSTRUCTED Claude: returns a fixed reply, saves the record like the real call does."""
    from js4 import store

    def call(prompt, budget, save_path, purpose):
        budget.take_claude(0.0)
        t = text if text is not None else json.dumps(reply_obj)
        return {"ok": True, "text": t, "cost_usd": 0.0, "error": None}
    return call


GOOD_SUMMARY = {"location": {"cities": [], "workplace": "not_stated", "quote": ""},
                "sponsorship": {"value": "not_stated", "quote": ""}, "pay": {"not_stated": True},
                "injection_seen": False}
