"""Bridge between the web interface and the unchanged ProductLens backend.

Every action that changes a run goes through the existing command line
(`python3 -m productlens run|gate|verify`), started as a child process. The web
layer never writes to runs/ or out/ itself and never computes a gate decision:
the CLI's own `gate --seen <sha256>` path checks the hash, the operator name,
the reason rules, the blocking issues and the budget, exactly as it does in a
terminal. The web layer only reads state.json, events.jsonl, gate<N>.txt,
partial.md and the exported files, and shows them.

Added on 2026-12-20, after the evaluation. Not covered by the evaluation results.
"""

import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

RUN_ID = re.compile(r"^r-\d{8}-\d{6}-[0-9a-f]{4}$")
SID = re.compile(r"^S\d{2}$")
RUN_LINE = re.compile(r"^run (r-\d{8}-\d{6}-[0-9a-f]{4}): ", re.M)
EXPORTS = {"brief.html": "text/html; charset=utf-8", "brief.md": "text/markdown; charset=utf-8"}
STEPS = ("intake", "gate1", "agent:market", "agent:customer", "agent:risk", "evaluate", "revise", "assemble", "export")
CLI_TIMEOUT = 900  # seconds; above the run's own 600 s active-time budget
PUBLIC_MAX_RUNS = 300       # public demo: stop accepting new runs once this many are stored
PUBLIC_RATE = (10, 600)     # public demo: at most 10 new runs per visitor address per 10 minutes


class WebError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def default_root():
    return Path(__file__).resolve().parent.parent


class Backend:
    """Runs the CLI in `root` (the folder that holds productlens/, corpus/, runs/, out/)."""

    def __init__(self, root=None, allow_live=False, public=False):
        self.root = Path(root) if root else default_root()
        self.allow_live = bool(allow_live) and not public  # public mode is mock-only, whatever the flags say
        self.public = bool(public)
        self.jobs = {}
        self.lock = threading.Lock()
        self.recent = {}  # visitor address -> start times (public mode only)

    # ------------------------------------------------------------ CLI
    def cli(self, args, stdin_text="", timeout=CLI_TIMEOUT):
        cmd = [sys.executable, "-m", "productlens", *args]
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        p = subprocess.run(cmd, cwd=self.root, input=stdin_text, capture_output=True, text=True,
                           timeout=timeout, env=env)
        return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr.strip()}

    # ------------------------------------------------------------ scenarios (read-only)
    def scenarios(self):
        out = []
        for d in sorted((self.root / "corpus").glob("S[0-9][0-9]")):
            f = d / "sources.json"
            if not f.is_file():
                continue
            data = json.loads(f.read_text(encoding="utf-8"))
            out.append({
                "id": data.get("scenario", d.name), "name": data.get("name", ""), "feature": data.get("feature", ""),
                "objective": data.get("objective", ""),
                "sources": [{k: s.get(k) for k in ("id", "publisher", "title", "url", "accessed", "published", "type",
                                                   "excerpt", "caveat", "license", "attribution")}
                            for s in data.get("sources", [])],
            })
        return out

    # ------------------------------------------------------------ live data statement
    def constants(self):
        """Read-only constants from the backend itself, so the interface cannot drift from them."""
        sys.path.insert(0, str(self.root))
        try:
            from productlens import __version__
            from productlens.__main__ import LIVE_DATA
            from productlens.budget import DEFAULT_LIMITS
            from productlens.loop import EXCLUSIONS, QUESTIONS
        finally:
            sys.path.pop(0)
        return {"live_data": LIVE_DATA, "limits": dict(DEFAULT_LIMITS), "questions": dict(QUESTIONS),
                "exclusions": list(EXCLUSIONS), "backend_version": __version__}

    def _mode_args(self, mode, live_confirm, need_confirm):
        """Return (extra CLI args, stdin) for the mode. Live needs the same typed confirmation as the terminal."""
        if mode == "mock":
            return [], ""
        if mode != "live":
            raise WebError("mode must be mock or live")
        if self.public:
            raise WebError("live mode is not available in the public demo; it runs only on your own machine", 403)
        if not self.allow_live:
            raise WebError("live mode is disabled on this server (start it locally with --allow-live)", 403)
        if not need_confirm:
            return ["--model", "claude-cli"], ""
        lc = live_confirm or {}
        if (lc.get("confirm") or "").strip().lower() != "yes" or not (lc.get("operator") or "").strip():
            raise WebError("live mode needs the typed confirmation 'yes' and your name")
        name = lc["operator"].strip().replace("\n", " ")
        return ["--model", "claude-cli"], f"yes\n{name}\n"

    # ------------------------------------------------------------ actions
    def admit(self, client):
        """Public demo only: cap stored runs and new runs per visitor, so the demo cannot fill the disk."""
        if not self.public:
            return
        runs = self.root / "runs"
        if runs.is_dir() and sum(1 for _ in runs.glob("r-*")) >= PUBLIC_MAX_RUNS:
            raise WebError("the public demo is full; try again later or run ProductLens locally", 503)
        now = time.time()
        with self.lock:
            times = [t for t in self.recent.get(client, []) if now - t < PUBLIC_RATE[1]]
            if len(times) >= PUBLIC_RATE[0]:
                raise WebError("too many new runs from this address; wait a few minutes", 429)
            self.recent[client] = times + [now]

    def start_run(self, scenario, mode="mock", plant=None, live_confirm=None, client=None):
        self.admit(client)
        if not SID.match(scenario or "") or not (self.root / "corpus" / scenario / "sources.json").is_file():
            raise WebError(f"unknown scenario {scenario!r}")
        if plant not in (None, "", "F3", "F9"):
            raise WebError("plant must be F3, F9 or empty")
        extra, stdin = self._mode_args(mode, live_confirm, need_confirm=True)
        args = ["run", scenario, "--no-prompt", *extra] + (["--plant", plant] if plant else [])
        res = self.cli(args, stdin, timeout=120)
        m = RUN_LINE.search(res["stdout"])
        if not m:
            raise WebError(res["stderr"] or res["stdout"].strip() or "the run did not start", 500)
        return {"run_id": m.group(1), "cli": res}

    def decide(self, run_id, gate, decision, operator, seen, reason="", live_confirm=None):
        """Record a gate decision through `productlens gate`. Continuing work runs in the background."""
        self._check_id(run_id)
        st = self.state(run_id)
        if gate not in (1, 2):
            raise WebError("gate must be 1 or 2")
        if decision not in ("approve", "refuse", "defer"):
            raise WebError("decision must be approve, refuse or defer")
        if not re.fullmatch(r"[0-9a-f]{64}", seen or ""):
            raise WebError("seen must be the 64-character sha256 shown with the gate")
        mode = "live" if st["mode"] == "live" else "mock"
        extra, stdin = self._mode_args(mode, live_confirm, need_confirm=(decision == "approve"))
        args = ["gate", run_id, "--gate", str(gate), "--decision", decision, "--operator", operator or "",
                "--seen", seen, "--reason", reason or "", *extra]
        with self.lock:
            job = self.jobs.get(run_id)
            if job and job["running"]:
                raise WebError("this run is already working; wait for it to stop", 409)
            job = {"running": True, "action": f"gate {gate} {decision}", "started": time.time(), "result": None}
            self.jobs[run_id] = job

        def work():
            try:
                job["result"] = self.cli(args, stdin)
            except subprocess.TimeoutExpired:
                job["result"] = {"rc": -1, "stdout": "", "stderr": "the CLI did not finish within the time limit"}
            except Exception as exc:  # noqa: BLE001 - reported to the operator, never swallowed
                job["result"] = {"rc": -1, "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}
            finally:
                job["running"] = False
                job["finished"] = time.time()

        threading.Thread(target=work, daemon=True).start()
        return {"accepted": True}

    def verify(self, run_id):
        self._check_id(run_id)
        res = self.cli(["verify", run_id], timeout=60)
        return {"ok": res["rc"] == 0, "output": (res["stdout"].strip() or res["stderr"])}

    # ------------------------------------------------------------ reads
    def _check_id(self, run_id):
        if not RUN_ID.match(run_id or ""):
            raise WebError("invalid run id", 404)

    def run_dir(self, run_id):
        self._check_id(run_id)
        return self.root / "runs" / run_id

    def state(self, run_id):
        f = self.run_dir(run_id) / "state.json"
        if not f.is_file():
            raise WebError(f"run {run_id} not found", 404)
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            time.sleep(0.05)  # the CLI replaces state.json atomically; one retry covers a read during a write
            return json.loads(f.read_text(encoding="utf-8"))

    def list_runs(self):
        if self.public:
            return []  # a public demo does not list other visitors' runs
        out = []
        base = self.root / "runs"
        for d in sorted(base.glob("r-*"), reverse=True):
            if not RUN_ID.match(d.name) or not (d / "state.json").is_file():
                continue
            try:
                st = json.loads((d / "state.json").read_text(encoding="utf-8"))
            except ValueError:
                continue
            u = st.get("budget", {}).get("usage", {})
            out.append({"run_id": d.name, "scenario_id": st.get("scenario_id"), "mode": st.get("mode"),
                        "model": st.get("model"), "status": st.get("status"), "created": st.get("created"),
                        "seeded": bool(st.get("plant")), "calls": u.get("calls", 0), "cost_usd": u.get("cost_usd", 0),
                        "name": (st.get("brief") or {}).get("name")})
        return out

    def gate_screen(self, run_id, gate):
        f = self.run_dir(run_id) / f"gate{gate}.txt"
        if not f.is_file():
            return None
        raw = f.read_text(encoding="utf-8")
        m = re.search(r"\n\nsha256 ([0-9a-f]{64})\n?$", raw)
        if not m:
            return None
        return {"text": raw[:m.start()], "sha256": m.group(1)}

    def events(self, run_id):
        f = self.run_dir(run_id) / "events.jsonl"
        if not f.is_file():
            return []
        out = []
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
        return out

    def view(self, run_id):
        """Everything the run page needs, read from the backend's own files."""
        st = self.state(run_id)
        d = self.run_dir(run_id)
        job = self.jobs.get(run_id)
        status = st.get("status")
        view = {
            "run_id": run_id,
            "state": {k: st.get(k) for k in ("scenario_id", "mode", "model", "status", "stop_reason", "created", "finished",
                                             "steps_done", "plant", "planted", "budget", "sections", "downgrades", "revisions",
                                             "issues", "issues_history", "section_errors", "incomplete", "calls", "brief",
                                             "productlens_version", "prompts", "live_confirmations")},
            "gates": {g: _public_gate(st.get("gates", {}).get(g)) for g in ("gate1", "gate2")},
            "gate_history": [_public_gate(r) for r in st.get("gate_history", [])],
            "events": self.events(run_id),
            "job": ({"running": job["running"], "action": job["action"], "started": job["started"],
                     "result": job["result"]} if job else None),
            "steps": list(STEPS),
            "gate_screen": None,
            "partial": None,
            "exports": [],
            "verify": None,
        }
        view["state"]["live_confirmations"] = [{"ts": c.get("ts"), "model_alias": c.get("model_alias")}
                                               for c in (st.get("live_confirmations") or [])]
        if status in ("paused_gate1", "paused_gate2"):
            view["gate_screen"] = self.gate_screen(run_id, 1 if status == "paused_gate1" else 2)
            if view["gate_screen"]:
                view["gate_screen"]["gate"] = 1 if status == "paused_gate1" else 2
        if (d / "partial.md").is_file():
            view["partial"] = (d / "partial.md").read_text(encoding="utf-8")
        out = self.root / "out" / run_id
        view["exports"] = [n for n in EXPORTS if (out / n).is_file()]
        if status == "succeeded" and view["exports"] and not (job and job["running"]):
            view["verify"] = self.verify(run_id)
        return view

    def export_file(self, run_id, name):
        self._check_id(run_id)
        if name not in EXPORTS:
            raise WebError("unknown export", 404)
        f = self.root / "out" / run_id / name
        if not f.is_file():
            raise WebError("not exported (Gate 2 not approved)", 404)
        return f.read_bytes(), EXPORTS[name]


def _public_gate(record):
    if not record:
        return None
    return {k: record.get(k) for k in ("gate", "decision", "operator", "reason", "ts", "expires", "seen_hash")}
