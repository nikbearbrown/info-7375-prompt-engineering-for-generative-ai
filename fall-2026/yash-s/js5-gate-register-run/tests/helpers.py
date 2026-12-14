"""Shared test helpers. Every proposal and listing here is SYNTHETIC, built in a temporary folder.
Nothing here reads the real proposals/, approvals/ or shortlist/, and nothing makes a request."""
import datetime
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import importlib.util  # noqa: E402

# Load tests/netguard/sitecustomize.py under its own name, so another sitecustomize already loaded by this
# Python cannot stand in for it. From here on, every socket in this test process is blocked.
_spec = importlib.util.spec_from_file_location("js5_netguard", Path(__file__).resolve().parent / "netguard" / "sitecustomize.py")
NETGUARD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(NETGUARD)

import proposal as PR  # noqa: E402

UTC = datetime.timezone.utc
OBSERVED = datetime.datetime(2026, 12, 13, 15, 0, 0, tzinfo=UTC)          # a fixed SYNTHETIC observation time
APPROVER = "Yash Saraf"


def at(hours):
    return OBSERVED + datetime.timedelta(hours=hours)


def outcome(key, category="review", score=80, outcome="propose"):
    board, pid = key.split(":", 1)
    o = {"key": key, "outcome": outcome, "js3_decision": category, "score": score,
         "evidence": {"raw_file": f"runs/r/{board}/raw.json", "raw_sha256": "0" * 64, "json_path": "jobs[0]"}}
    if outcome == "propose":
        o.update(category=category, reasons=[], claims={"pay": {"status": "not stated", "value": "-"}},
                 authorization="unknown: no visa or work-authorization wording (not eligible, not ineligible)",
                 quoted_untrusted={"title": f"Engineer {pid}", "location": "San Francisco, CA", "url": f"https://example.invalid/{pid}"})
    else:
        o["reason"] = f"SYNTHETIC {outcome}"
    return o


def make_root(n_anthropic=8, n_openai=4, confirmed=1, extra=()):
    """A temporary project folder with config/ and one SYNTHETIC proposal 'prop-r' (n items + pre-review extras)."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    (root / "config").mkdir()
    shutil.copy2(ROOT / "config" / "gate.json", root / "config" / "gate.json")
    outs = [outcome(f"anthropic:{100 + i}", "confirmed" if i < confirmed else "review", 90 - i) for i in range(n_anthropic)]
    outs += [outcome(f"openai:o{i}", "review", 70 - i) for i in range(n_openai)]
    outs += list(extra)
    sources = {"anthropic": {"listing_url": "SYNTHETIC", "http_status": 200, "raw_file": "runs/r/anthropic/raw.json",
                             "raw_sha256": "0" * 64, "listed": max(n_anthropic, 1)},
               "openai": {"listing_url": "SYNTHETIC", "http_status": 200, "raw_file": "runs/r/openai/raw.json",
                          "raw_sha256": "0" * 64, "listed": max(n_openai, 1)}}
    prop = PR.assemble({"boards": ["anthropic", "openai"], "observation_date": "2026-12-13"}, "r", PR.iso(OBSERVED),
                       sources, outs, PR.iso(at(0.1)))
    (root / "proposals").mkdir()
    (root / "proposals" / "prop-r.json").write_text(json.dumps(prop, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return tmp, root, prop


def listing(ids, ats="greenhouse"):
    return json.dumps({"jobs": [{"id": int(i) if ats == "greenhouse" and str(i).isdigit() else i} for i in ids]}).encode()


class FakeNet:
    """A fake network: answers listing and lookup URLs from tables, and counts every request."""

    def __init__(self, anthropic_ids=(), openai_ids=(), lookups=None, listing_status=None):
        self.anthropic, self.openai = list(anthropic_ids), list(openai_ids)
        self.lookups = lookups or {}
        self.listing_status = listing_status or {}
        self.calls, self.slept = [], []

    def get(self, url, timeout):
        self.calls.append(url)
        board = "anthropic" if "greenhouse" in url else "openai"
        if "/jobs/" in url and "?" not in url:
            return self.lookups.get(url.rsplit("/", 1)[1], {"status": 404, "body": b"{}"})
        seq = self.listing_status.get(board)
        if seq:
            r = seq.pop(0)
            if r is not None:
                return r
        return {"status": 200, "body": listing(self.anthropic if board == "anthropic" else self.openai,
                                               "greenhouse" if board == "anthropic" else "ashby")}

    def sleep(self, s):
        self.slept.append(s)
