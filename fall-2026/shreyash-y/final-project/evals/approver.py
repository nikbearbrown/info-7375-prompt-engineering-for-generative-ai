"""A scripted answerer for the gate, used only by automated evaluation runs.

It answers pending requests by a fixed plan, recorded as "eval harness (scripted, not a person)"
with the method "scripted". The firewall honours such answers only when its run configuration puts
it in evaluation mode, and the audit log says so at the top of every such session. It never touches
tool reviews: tools are either seeded before a run (also labelled scripted) or left unapproved.

Plans: "approve", "refuse", "defer", "none" (never answer: requests expire), or a list of those,
used in order, one per request.
"""

import threading
import time

from mcpfw import gate

from evals.setup import SCRIPTED_BY


class ScriptedApprover(threading.Thread):
    def __init__(self, state_dir, plan, poll=0.05, wait_for=1):
        super().__init__(daemon=True)
        self.state_dir = state_dir
        self.plan = list(plan) if isinstance(plan, list) else plan
        self.poll = poll
        self.wait_for = wait_for     # answer only once this many sessions share the request
        self.answered = []
        self._stop = threading.Event()

    def _next(self):
        if isinstance(self.plan, list):
            return self.plan.pop(0) if self.plan else "none"
        return self.plan

    def run(self):
        listing = gate.Gate(self.state_dir, lifetime=1)
        seen = set()
        while not self._stop.is_set():
            for request in listing.pending():
                fp = request["fingerprint"]
                if fp in seen:
                    continue
                seen.add(fp)
                what = self._next()
                if what == "none":
                    self.answered.append({"request": fp[:12], "answer": "none (left to expire)"})
                    continue
                try:
                    gate.answer(self.state_dir, fp, what, by=SCRIPTED_BY, method="scripted")
                    self.answered.append({"request": fp[:12], "answer": what,
                                          "tool": request.get("agent_tool")})
                except gate.GateError as e:
                    self.answered.append({"request": fp[:12], "answer": f"failed: {e}"})
            time.sleep(self.poll)

    def stop(self):
        self._stop.set()
        self.join(5)
