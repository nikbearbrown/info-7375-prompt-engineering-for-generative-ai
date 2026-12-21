"""Held-out evaluation, scored exactly once (CONTRACT.md §11).

Approval covers canonical JSON of {split_sha256, rubric_v0_sha256, rubric_v1_sha256}. The
lock <out-root>/heldout.lock is reserved (O_EXCL) before any judge is called; a second
start is refused with HeldoutAlreadyStarted, including after a partial run. Then judges A and
B score each clause that differs between v0 and v1, under both versions, on the held-out
items. No probing and no cards: this only measures agreement.

v0 is the dataset's rubric-v0.md unless --rubric-v0 names another base (a planted variant).
Either way the ledger beside the v1 file must record a gate approval from exactly this v0 to
exactly this v1, or the run is refused before the lock is taken.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

from .attribution import agreement
from .canon import canonical, sha256_hex
from .inputs import InputError, load_dataset, load_rubric, project_relative
from .ledger import Ledger, LedgerError
from .loop import BudgetExhausted, BUDGET, Engine, Refused, default_live_cap
from .policy import GuardedReader, GuardedWriter, PolicyDenied
from .providers import make_provider


class HeldoutAlreadyStarted(Exception):
    pass


def manifest(ds, v1, v0=None):
    v0 = v0 or ds.rubric
    return {"split_sha256": ds.split_sha256, "rubric_v0_sha256": v0.sha256, "rubric_v1_sha256": v1.sha256}


def require_gated_pair(v0, v1, rubric_v1_path):
    """Refuse unless the ledger beside the v1 file verifies and records a gate approval that
    turned exactly this v0 into exactly this v1, so held-out scores only a pair the PM gated."""
    led = Path(rubric_v1_path).resolve().parent / "ledger.jsonl"
    if not led.is_file() or not Ledger.verify(led):
        raise Refused("no verifying ledger.jsonl beside %s, so its gate approval cannot be checked" % rubric_v1_path)
    for e in Ledger.read(led):
        p = e["payload"]
        if (e["type"] == "gate.decision" and p.get("result") == "applied"
                and p.get("rubric_sha256") == v1.sha256 and p.get("base_rubric_sha256") == v0.sha256):
            return e["seq"]
    raise Refused("the ledger beside %s records no gate approval from this v0 (%s) to this v1 (%s)" % (
        rubric_v1_path, v0.sha256[:12], v1.sha256[:12]))


def reserve_lock(writer, body):
    path = writer.path("heldout.lock")
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError:
        raise HeldoutAlreadyStarted("%s exists: the held-out set has already been started" % project_relative(path))
    with os.fdopen(fd, "wb") as f:
        f.write(canonical(body) + b"\n")
        f.flush()
        os.fsync(f.fileno())
    return path


def run_heldout(data, provider, rubric_v1, approve_sha, out_root, budget=BUDGET, out=None, rubric_v0=None):
    """rubric_v0 defaults to the dataset's rubric-v0.md; a planted variant may be named instead."""
    out = out or sys.stdout
    try:
        ds = load_dataset(data)
        v0 = load_rubric(rubric_v0) if rubric_v0 else ds.rubric
        v1 = load_rubric(rubric_v1)
        gate_seq = require_gated_pair(v0, v1, rubric_v1)
        man = manifest(ds, v1, v0)
        out.write("Held-out manifest (approve this):\n%s\napprove_sha256: %s\n" % (
            canonical(man).decode("utf-8"), sha256_hex(canonical(man))))
        if approve_sha != sha256_hex(canonical(man)):
            raise Refused("--approve-sha does not match the manifest above")
        if v1.ids != v0.ids:
            raise Refused("v1 must have the same clause IDs as v0")
        changed = [c for c in v0.ids if v0.clause(c).text != v1.clause(c).text]
        if not changed:
            raise Refused("v1 changes no clause")
        prov = make_provider(provider, "default")
        writer = GuardedWriter(out_root)
        reserve_lock(writer, {"manifest": man, "approve_sha256": approve_sha, "provider": provider,
                              "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    except HeldoutAlreadyStarted as e:
        out.write("refused: %s\n" % e)
        return 2
    except (Refused, InputError, ValueError, PolicyDenied, LedgerError) as e:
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
                                "label": label, "manifest": man, "approve_sha256": approve_sha, "clauses": changed,
                                "rubric_v0": project_relative(rubric_v0) if rubric_v0 else None,
                                "rubric_v1": project_relative(rubric_v1),
                                "gate_approval": {"ledger": project_relative(Path(rubric_v1).resolve().parent / "ledger.jsonl"),
                                                  "seq": gate_seq}})
    reader = GuardedReader(ds.root, ledger.record, items=ds.items, policy=ds.policy)
    engine = Engine(ds, prov, ledger, reader, budget, writer.root / "cache", None,
                    default_live_cap() if provider != "fixture" else None)
    result = {"label": label, "manifest": man, "items": items, "clauses": {}, "complete": False}
    reason, code = "all_clauses_agree", 0
    try:
        for tag, rub in (("v0", v0), ("v1", v1)):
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
