# Watcher threads only save their board's prepared facts, so they share no request budget.

from dataclasses import dataclass
from threading import Event, Thread
from typing import Callable

from ..common.policy import PolicyError
from .claims import board_records
from .memory import FILES, MemoryError, Store


@dataclass(frozen=True)
class Work:
    """Pass each writer its own records and the exact capture that produced them."""

    board: str
    source: dict
    seen: dict
    notes: dict


# Merge only this board's updates, whether starting from Compare or a fresh reread.
def prepare(name: str, base: dict, work: Work) -> dict:
    if name == "seen":
        return prepare_seen(base, work)
    result = {**base, "records": {**base["records"], **work.notes}}
    for key, update in work.notes.items():
        old = base["records"].get(key, {})
        result["records"][key] = {
            **old, **update, "observations": old.get("observations", []) + update["observations"],
        }
    return result


# A concurrent capture of this board can introduce keys after Compare opened its snapshot.
def prepare_seen(base: dict, work: Work) -> dict:
    records = dict(base["records"])
    ats = "greenhouse" if work.board == "stripe" else "ashby"
    old_records = board_records(records, ats, work.board)
    listed = {key: record for key, record in work.seen.items() if record["status"] == "listed"}
    for key, record in listed.items():
        old = old_records.get(key)
        if old:
            record = {**record, "first_seen": old["first_seen"],
                      "first_seen_source": old.get("first_seen_source", old["source"])}
        records[key] = record
    for key in old_records.keys() - listed.keys():
        prior = old_records[key]
        if prior["status"] == "listed":
            records[key] = {**prior, "status": "missing", "source": work.source,
                            "listed_source": prior["source"]}
    return {**base, "records": records, "captures": {**base["captures"], work.board: work.source}}


# Read both files and make a single capture-time decision before either file can change.
def save(store: Store, work: Work, starting: dict, prepared: dict, stop: Event,
         left: Callable[[], float], gate: bool, confirmed: dict) -> dict:
    with store.locked(stop, left) as acquired:
        if not acquired:
            return {"status": "stopped", "files": confirmed}
        current = {name: store.read(name) for name in FILES}
        prior = current["seen"]["captures"].get(work.board)
        if prior and work.source["fetched_at"] <= prior["fetched_at"]:
            for name in FILES:
                store.log(work.source, work.board, name, starting[name]["version"],
                          current[name]["version"], "rejected", "stale_data",
                          prior_fetched_at=prior["fetched_at"],
                          incoming_fetched_at=work.source["fetched_at"])
                confirmed[name] = "stale_data"
            return {"status": "stale_data", "files": confirmed}
        for name in FILES:
            if stop.is_set() or left() <= 0:
                return {"status": "stopped", "files": confirmed}
            expected = starting[name]["version"]
            if store.write(name, expected, prepared[name], work.source, work.board, gate):
                confirmed[name] = "committed"
                continue
            if stop.is_set() or left() <= 0:
                return {"status": "stopped", "files": confirmed}
            fresh = store.read(name)
            merged = prepare(name, fresh, work)
            ok = store.write(name, fresh["version"], merged, work.source, work.board, gate, "merged")
            confirmed[name] = "committed" if ok else "final_rejection"
        status = "committed" if all(value == "committed" for value in confirmed.values()) else "final_rejection"
        return {"status": status, "files": confirmed}


# The report needs explicit outcomes even when a writer stops or misses the join deadline.
def run_watchers(store: Store, work: list[Work], starting: dict, stop: Event,
                 left: Callable[[], float], gate: bool,
                 before=None, after=None) -> dict:
    outcomes: dict = {}

    # Prepare from the shared starting copy before entering the write sequence.
    def worker(item: Work) -> None:
        confirmed = {}
        try:
            prepared = {name: prepare(name, starting[name], item) for name in FILES}
            if before:
                before(item.board)
            outcomes[item.board] = save(store, item, starting, prepared, stop, left, gate, confirmed)
            if after:
                after(item.board)
        except (MemoryError, OSError, PolicyError, RuntimeError) as exc:
            outcomes[item.board] = {"status": "error", "code": "003" if isinstance(exc, MemoryError) else "401",
                                    "reason": str(exc), "files": confirmed}
            stop.set()

    threads = {item.board: Thread(target=worker, args=(item,), daemon=True, name=item.board) for item in work}
    started = {}
    try:
        for board, thread in threads.items():
            thread.start()
            started[board] = thread
        for thread in started.values():
            thread.join(max(0, left()))
    except KeyboardInterrupt:
        stop.set()
        for thread in started.values():
            thread.join(max(0, left()))
    for board, thread in threads.items():
        if thread.is_alive() or board not in started:
            stop.set()
            outcomes[board] = {"status": "join_timeout", "files": dict.fromkeys(FILES, "unknown")}
    return outcomes.copy()
