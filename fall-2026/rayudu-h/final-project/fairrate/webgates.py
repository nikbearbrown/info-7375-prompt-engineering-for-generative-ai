"""The web page's person at the gates (app.py).

The page is one more front end for the same controller: `Run.execute()` runs in a background
thread, and its Gate 1 / Gate 2 callbacks wait here until the person presses a button on the page.
Same gates, same fingerprints, same records in runs/<id>/ as `python -m fairrate check`.

A button only counts for the screen it was pressed on: `answer()` takes the fingerprint the page
showed and refuses it if the gate now waiting has a different one, or was already answered.
If nobody answers a gate for 30 minutes (the tab was closed, the person walked away), the wait
raises KeyboardInterrupt, so the run ends `stopped` and its bill copy is deleted (controller.py).
"""
from __future__ import annotations

import atexit
import queue
import threading
import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .controller import RUNS, Result, Run
from .gates import Decision

GATE_TIMEOUT = 30 * 60          # seconds a gate waits for the person
_STOP = object()                # put in the queue when the server shuts down
_LIVE: "weakref.WeakSet[WebRun]" = weakref.WeakSet()


@dataclass
class Ask:
    """What the page shows while a gate waits."""
    gate: str                   # "gate1" or "gate2"
    fp: str                     # the fingerprint of exactly what is shown
    masked: str = ""            # Gate 1: the text that would be sent
    view: dict | None = None    # Gate 2: fields, quotes, flagged
    bill: Path | None = None    # Gate 2: the run's copy of the bill, for the image


class WebRun:
    def __init__(self, bill: Path, client_factory: Callable, runs_root: Path = RUNS, run_id: str | None = None,
                 timeout: float = GATE_TIMEOUT, on_end: Callable[["WebRun"], None] | None = None):
        self.timeout, self.on_end = timeout, on_end
        self.pending: Ask | None = None
        self.result: Result | None = None
        self.error = ""
        self._answers: queue.Queue = queue.Queue()
        self._lock = threading.Lock()
        self._taken = True
        self.run = Run(Path(bill), client_factory, self._gate1, self._gate2, runs_root=runs_root, run_id=run_id)
        self.thread = threading.Thread(target=self._go, name=f"fairrate-{self.run.run_id}", daemon=True)

    def start(self) -> "WebRun":
        _LIVE.add(self)
        self.thread.start()
        return self

    @property
    def alive(self) -> bool:
        return self.thread.is_alive()

    # ---- called by the page ----
    def answer(self, fp: str, decision: Decision) -> bool:
        """Deliver the person's decision for the screen with fingerprint `fp`. False if stale."""
        with self._lock:
            if self.pending is None or self._taken or self.pending.fp != fp:
                return False
            self._taken = True
            self._answers.put(decision)
            return True

    # ---- called by the controller's thread ----
    def _wait(self, ask: Ask) -> Decision:
        with self._lock:
            self.pending, self._taken = ask, False
        try:
            d = self._answers.get(timeout=self.timeout)
        except queue.Empty:
            raise KeyboardInterrupt(f"no decision at {ask.gate} for {self.timeout:.0f} s") from None
        finally:
            with self._lock:
                self.pending, self._taken = None, True
        if d is _STOP:
            raise KeyboardInterrupt("the web server is shutting down")
        return d

    def _gate1(self, masked, fp, policy) -> Decision:
        return self._wait(Ask("gate1", fp, masked=masked))

    def _gate2(self, view, fp, bill_copy, policy) -> Decision:
        return self._wait(Ask("gate2", fp, view=view, bill=Path(bill_copy)))

    def _go(self) -> None:
        try:
            self.result = self.run.execute()
        except BaseException as e:          # a bug: show it on the page instead of losing it
            self.error = f"{type(e).__name__}: {e}"
        finally:
            _LIVE.discard(self)
            if self.on_end:
                self.on_end(self)

    def stop(self, wait: float = 5.0) -> None:
        """End a waiting run as `stopped` (bill copy deleted). Used when the server shuts down."""
        self._answers.put(_STOP)
        self.thread.join(wait)


@atexit.register
def _stop_all() -> None:
    for w in list(_LIVE):
        w.stop()
