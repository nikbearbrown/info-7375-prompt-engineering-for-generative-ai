"""The damage clock (week 9, item 2): the money, read again and again while an approval request waits.

Damage grows while a request waits. In week 4, fault 4's overcharged payments went from 149 at the request to 1,080
at the action, while the request waited 5 min 23 s (DECISIONS, 2026-11-26). So while a gated run's request waits,
code reads the money every 15 s (the alert rules' interval, plus the time each reading takes, as for the rules) and
saves each reading in the run's folder (damage-clock.jsonl, one line each): what the live money check finds, in
three measures, or why it could not run.

    overcharged      payments of ours the provider charged more than their amount (invariant 4): how many, and
                     the cents charged over
    counted twice    events the provider sent once that our books counted two or more times (invariant 1): how
                     many, and the cents counted over
    money off        our books minus the provider's balance

The first reading is the run's own at the request. The clock stops once the request is decided, or the run stops it.
make approve shows, under the request, the reading at the request, the latest and its age, and each measure's growth
a minute since the request; where no money damage is found, it says so. The reading shown goes in the log line of the
decision (klaxon.agent.gate). The request does not change: its SHA-256 covers what was planned, as before. The model
sees none of it: the loop has ended before a request is made.
"""

from __future__ import annotations

import fcntl
import json
import os
import threading
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from klaxon.checks.money import MoneyReport, format_cents

CLOCK_FILE = "damage-clock.jsonl"
EVERY_SECONDS = 15.0  # the alert rules' interval (klaxon.alerts.EVERY_SECONDS; DECISIONS, 2026-11-26, default (d))
RAN = ("passed", "failed")  # a money check that gave a verdict: its reading has measures
MAX_WHY = 300


# A reading.


def _evidence(report: MoneyReport, name: str) -> list[dict]:
    """An invariant's evidence when it failed; nothing when it passed, or was not run."""
    found = next((i for i in report.invariants if i.name == name), None)
    return [] if found is None or found.passed else list(found.evidence)


def _cents(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def measure(report: MoneyReport) -> dict:
    """The three measures of what a money check found (module docstring)."""
    counted = [
        item
        for item in _evidence(report, "posted_exactly_once")
        if "type" in item and isinstance(item.get("times_posted"), int) and item["times_posted"] >= 2
    ]
    over = []
    for item in _evidence(report, "payments_match_provider"):
        amount = item.get("amount_cents")
        charged = sum(_cents(charge.get("amount_cents")) for charge in item.get("provider_charges") or [])
        if isinstance(amount, int) and charged > amount:  # a payment of ours, charged over its amount
            over.append(charged - amount)
    return {
        "overcharged": {"payments": len(over), "cents": sum(over)},
        "counted_twice": {
            "events": len(counted),
            "cents": sum(_cents(item.get("amount_cents")) * (item["times_posted"] - 1) for item in counted),
        },
        "money_off_cents": int(report.money_off_cents),
    }


def entry(at_utc: str, outcome: str, why: str | None, report: MoneyReport | None) -> dict:
    """One reading, as the clock saves it: when, the check's outcome, and its measures, or why it gave no verdict.
    at_utc, outcome and why are the run's own words for the same check (klaxon.agent.verify.read)."""
    found = {"at_utc": at_utc, "outcome": outcome}
    if outcome in RAN and report is not None:
        failed = sorted(i.name for i in report.invariants if not i.passed)
        return found | {"measures": measure(report), "failed": failed}
    return found | {"why": None if why is None else str(why)[:MAX_WHY]}


# The file: one line a reading, appended by the run's clock, read by make approve.


def append(folder: Path, found: Mapping) -> None:
    """One reading, at the end of the folder's clock file, under an exclusive lock."""
    with open(Path(folder) / CLOCK_FILE, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.write(json.dumps(dict(found), sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def load(folder: Path) -> list[dict]:
    """Every reading saved in the folder, oldest first. Never raises: a folder with no clock file (a run from before
    the clock, or one whose clock never started) has none, and a line that cannot be read is left out."""
    try:
        with open(Path(folder) / CLOCK_FILE, encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_SH)
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for line in text.splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if (
            isinstance(value, dict)
            and _seconds(value.get("at_utc")) is not None
            and isinstance(value.get("outcome"), str)
            and ("measures" not in value or _measured(value["measures"]))
        ):
            out.append(value)
    return out


def _whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _measured(measures: object) -> bool:
    """Whether a reading's measures are whole, in the shape measure() makes: a line that is not is left out."""
    if not isinstance(measures, dict) or not _whole(measures.get("money_off_cents")):
        return False
    over, counted = measures.get("overcharged"), measures.get("counted_twice")
    return (
        isinstance(over, dict)
        and _whole(over.get("payments"))
        and _whole(over.get("cents"))
        and isinstance(counted, dict)
        and _whole(counted.get("events"))
        and _whole(counted.get("cents"))
    )


def _seconds(text: object) -> float | None:
    """A reading's time, back to seconds; None for anything that is not a UTC time the run writes."""
    if not isinstance(text, str) or not text.endswith("Z"):
        return None
    try:
        return datetime.fromisoformat(text[:-1] + "+00:00").timestamp()
    except ValueError:
        return None


# The clock itself: a thread of the run's.


class Clock:
    """Reads the damage every `every` seconds, in a thread of its own, and saves each reading in the folder: from the
    reading at the request (start) until the request is decided (decided()) or the run stops it (stop). read() takes
    one reading and must not raise; a reading or a write that fails all the same stops the clock, never the run."""

    def __init__(
        self,
        folder: Path,
        read: Callable[[], Mapping],
        decided: Callable[[], bool],
        every: float = EVERY_SECONDS,
    ) -> None:
        self.folder, self.read, self.decided, self.every = Path(folder), read, decided, every
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._seq = 0

    def start(self, first: Mapping) -> None:
        """Save the reading at the request, then read on in a thread. Once a clock."""
        if self._thread is not None:
            raise RuntimeError("this damage clock already started")
        self._save(first)
        self._thread = threading.Thread(target=self.run, args=(self._stop.wait,), name="damage-clock", daemon=True)
        self._thread.start()

    def run(self, wait: Callable[[float], bool]) -> None:
        """The thread's loop: wait `every` seconds (wait returns True once stopped), then read and save, until the
        request is decided or the clock stopped. Never raises."""
        try:
            while not wait(self.every):
                if self.decided():
                    return
                found = self.read()
                if self._stop.is_set():  # stopped while it read: the run has moved on
                    return
                self._save(found)
        except Exception:
            return

    def stop(self, timeout: float = 1.0) -> None:
        """Stop reading. A reading under way is not saved; its thread is not waited for longer than timeout."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout)

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _save(self, found: Mapping) -> None:
        append(self.folder, dict(found) | {"seq": self._seq})
        self._seq += 1


# What make approve shows.


def _n(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _off(cents: int) -> str:
    if cents == 0:
        return "our books match the provider's balance"
    return f"our books {format_cents(abs(cents))} {'ahead of' if cents > 0 else 'behind'} the provider's balance"


def describe(found: Mapping) -> str:
    """One reading in words: its measures, or why the check gave no verdict."""
    measures = found.get("measures")
    if found.get("outcome") == "passed":
        return "the money check passed: no money damage"
    if not isinstance(measures, Mapping):
        return f"{found.get('outcome')}: {found.get('why')}"
    over, counted = measures["overcharged"], measures["counted_twice"]
    if not (over["payments"] or counted["events"] or measures["money_off_cents"]):  # it failed on something else
        failed = ", ".join(str(name) for name in found.get("failed") or []) or "invariants it did not name"
        return f"the money check failed ({failed}), but on no overcharge, no event counted twice and no money off"
    return (
        f"{_n(over['payments'], 'overcharged payment', 'overcharged payments')} ({format_cents(over['cents'])}),"
        f" {_n(counted['events'], 'event counted more than once', 'events counted more than once')}"
        f" ({format_cents(counted['cents'])}); {_off(measures['money_off_cents'])}"
    )


def _age(found: Mapping, now: float) -> str:
    seconds = max(0, int(now - (_seconds(found.get("at_utc")) or now)))
    return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"


def _rate(change: float, minutes: float) -> float:
    return change / minutes


def _growth(first: Mapping, newest: Mapping) -> str:
    """Each measure's growth a minute, from the reading at the request to the newest that ran."""
    minutes = ((_seconds(newest["at_utc"]) or 0.0) - (_seconds(first["at_utc"]) or 0.0)) / 60
    if minutes <= 0:
        return "not known yet: no later reading ran"
    a, b = first["measures"], newest["measures"]
    parts = [
        f"overcharged payments {_rate(b['overcharged']['payments'] - a['overcharged']['payments'], minutes):+.1f}"
        f" ({format_cents(round(_rate(b['overcharged']['cents'] - a['overcharged']['cents'], minutes)), signed=True)}),",
        f"events counted more than once {_rate(b['counted_twice']['events'] - a['counted_twice']['events'], minutes):+.1f}"
        f" ({format_cents(round(_rate(b['counted_twice']['cents'] - a['counted_twice']['cents'], minutes)), signed=True)}),",
        f"money off {format_cents(round(_rate(b['money_off_cents'] - a['money_off_cents'], minutes)), signed=True)}",
    ]
    return " ".join(parts) + f" (from {first['at_utc']} to {newest['at_utc']})"


def lines(readings: Sequence[Mapping], now: float) -> list[str]:
    """What make approve shows under the request: the reading at the request, the latest and its age, and each
    measure's growth a minute since the request; or that no money damage is found, and why."""
    head = (
        f"The damage while it waits, read by code every {EVERY_SECONDS:g} s, plus the time each reading takes (the model"
        " sees none of it):"
    )
    if not readings:
        return [head, "  No reading is saved for this request."]
    first, latest = readings[0], readings[-1]
    out = [head, f"  at the request  {first['at_utc']}  {describe(first)}"]
    if len(readings) > 1:
        out.append(f"  latest          {latest['at_utc']}  ({_age(latest, now)} ago)  {describe(latest)}")
    else:
        out.append(f"  no later reading yet: the one at the request is {_age(first, now)} old")
    ran = [found for found in readings if found.get("outcome") in RAN]
    if not any(found.get("outcome") == "failed" for found in ran):
        if ran:
            others = "" if len(ran) == len(readings) else " (the others could not run)"
            out.append(
                f"  No money damage found: the money check passed at {len(ran)} of"
                f" {_n(len(readings), 'reading', 'readings')}{others}."
            )
        else:
            out.append(
                f"  No money damage found: no reading could run, so none is known (the latest {latest['outcome']}:"
                f" {latest.get('why')})."
            )
        return out
    if not isinstance(first.get("measures"), Mapping):
        out.append(f"  growth a minute: not known: the reading at the request {first['outcome']}")
        return out
    newest = next((found for found in reversed(readings) if isinstance(found.get("measures"), Mapping)), first)
    out.append(f"  growth a minute since the request: {_growth(first, newest)}")
    return out


def shown(readings: Sequence[Mapping], now: float) -> dict | None:
    """The reading shown last, as the decision's log line keeps it: the latest, and its age when shown. None: none
    is saved."""
    if not readings:
        return None
    latest = readings[-1]
    kept = {key: latest[key] for key in ("seq", "at_utc", "outcome", "measures", "failed", "why") if key in latest}
    return kept | {"age_seconds": max(0, int(now - (_seconds(latest.get("at_utc")) or now))), "readings": len(readings)}
