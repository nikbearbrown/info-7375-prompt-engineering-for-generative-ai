"""Held-out evaluation, scored exactly once (CONTRACT.md §11).

Approval covers canonical JSON of {split_sha256, rubric_v0_sha256, rubric_v1_sha256}. The
lock <out-root>/heldout.lock is reserved (O_EXCL) before any judge is called; a second
start is refused with HeldoutAlreadyStarted, including after a partial run. Then judges A and
B score each clause that differs between v0 and v1, under both versions, on the held-out
items. No probing and no cards: this only measures agreement.
"""
import datetime as dt
import json
import os
import sys

from .attribution import agreement
from .canon import canonical, sha256_hex
from .inputs import InputError, load_dataset, load_rubric, project_relative
from .ledger import Ledger, LedgerError
from .loop import BudgetExhausted, BUDGET, Engine, Refused, default_live_cap
from .policy import GuardedReader, GuardedWriter, PolicyDenied
from .providers import make_provider


class HeldoutAlreadyStarted(Exception):
    pass


def manifest(ds, v1):
    return {"split_sha256": ds.split_sha256, "rubric_v0_sha256": ds.rubric.sha256, "rubric_v1_sha256": v1.sha256}


def reserve_lock(writer, body):
    path = writer.path("heldout.lock")
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError:
        raise HeldoutAlreadyStarted("%s exists: the held-out set has already been started" % path)
    with os.fdopen(fd, "wb") as f:
        f.write(canonical(body) + b"\n")
        f.flush()
        os.fsync(f.fileno())
    return path


def run_heldout(data, provider, rubric_v1, approve_sha, out_root, budget=BUDGET, out=None):
    out = out or sys.stdout
    try:
        ds = load_dataset(data)
        v1 = load_rubric(rubric_v1)
        man = manifest(ds, v1)
        out.write("Held-out manifest (approve this):\n%s\napprove_sha256: %s\n" % (
            canonical(man).decode("utf-8"), sha256_hex(canonical(man))))
        if approve_sha != sha256_hex(canonical(man)):
            raise Refused("--approve-sha does not match the manifest above")
        if v1.ids != ds.rubric.ids:
            raise Refused("v1 must have the same clause IDs as v0")
        changed = [c for c in ds.rubric.ids if ds.rubric.clause(c).text != v1.clause(c).text]
        if not changed:
            raise Refused("v1 changes no clause")
        prov = make_provider(provider, "default")
        writer = GuardedWriter(out_root)
        reserve_lock(writer, {"manifest": man, "approve_sha256": approve_sha, "provider": provider,
                              "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    except HeldoutAlreadyStarted as e:
        out.write("refused: %s\n" % e)
        return 2
    except (Refused, InputError, ValueError, PolicyDenied) as e:
        out.write("refused: %s\n" % e)
        return 2

    run_dir = writer.path("heldout-eval")
    try:
        ledger = Ledger(run_dir / "ledger.jsonl", "heldout-eval")
    except LedgerError as e:
        out.write("integrity error: %s\n" % e)
        return 1
    writer.record = ledger.record
    items = ds.split_ids("heldout")
    label = "FIXTURE" if provider == "fixture" else "LIVE"
    ledger.append("run.start", {"data_root": project_relative(ds.root), "split": "heldout", "items": items, "provider": provider,
                                "label": label, "manifest": man, "approve_sha256": approve_sha, "clauses": changed})
    reader = GuardedReader(ds.root, ledger.record, items=ds.items, policy=ds.policy)
    engine = Engine(ds, prov, ledger, reader, budget, writer.root / "cache", None,
                    default_live_cap() if provider != "fixture" else None)
    result = {"label": label, "manifest": man, "items": items, "clauses": {}, "complete": False}
    reason, code = "all_clauses_agree", 0
    try:
        for tag, rub in (("v0", ds.rubric), ("v1", v1)):
            res = engine.score(rub, changed, items, "grade", "heldout-" + tag)
            for c in changed:
                pairs = {i: (res[(c, i, "A")]["verdict"], res[(c, i, "B")]["verdict"]) for i in items}
                st = agreement(pairs, items)
                ledger.append("agreement", dict(st, clause=c, round="heldout-" + tag))
                result["clauses"].setdefault(c, {})[tag] = st
        result["complete"] = True
    except BudgetExhausted as e:
        reason = "budget_exhausted"
        out.write("budget: %s (partial result; the lock stays, held-out cannot be rescored)\n" % e)
    except (LedgerError, OSError, InputError, PolicyDenied) as e:
        reason, code = "run_error", 1
        out.write("run error: %s\n" % e)
    ledger.append("stop", {"reason": reason, "round": "heldout", "calls_used": engine.calls, "budget": budget})
    result["stop"] = reason
    result["calls_used"] = engine.calls
    writer.write_json(run_dir / "result.json", result)
    out.write("Held-out (%s, %d items, scored once):\n" % (label, len(items)))
    for c, r in result["clauses"].items():
        fmt = lambda s: "N/A" if s["agreement"] is None else "%.2f (coverage %.2f)" % (s["agreement"], s["coverage"])
        out.write("  %s  v0 %s  ->  v1 %s\n" % (c, fmt(r["v0"]) if "v0" in r else "-", fmt(r["v1"]) if "v1" in r else "-"))
    out.write("stop: %s\n" % reason)
    return code
