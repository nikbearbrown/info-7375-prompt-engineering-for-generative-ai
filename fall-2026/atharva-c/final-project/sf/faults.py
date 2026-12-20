"""The fault catalogue and the injector (CONTRACT.md; faults/catalogue.json).

catalogue(policy) gives the loop only dev faults; evaluate sees all 16.
apply() copies a clean table inside the in-memory sandbox and plants one fault,
choosing rows with random.Random(fault seed), so the same fault always gives the same table.
"""

from __future__ import annotations

import hashlib
import json
import random

from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy

CATALOGUE = "faults/catalogue.json"
ORACLES = "faults/oracles.json"


def catalogue(policy: Policy) -> list[dict]:
    data = json.loads(policy.check_read(CATALOGUE).read_text())
    faults = data["faults"]
    return faults if policy.sees_heldout() else [f for f in faults if f["split"] == "dev"]


def oracles(policy: Policy) -> dict:
    """{fault id: oracle spec}. Role 'loop' cannot read this file (sf.policy LOOP_READ)."""
    return json.loads(policy.check_read(ORACLES).read_text())["oracles"]


def reseeded(fault: dict, k: int) -> dict:
    """Seed k of a fault for the multi-seed spread: k = 0 is the catalogue itself."""
    return fault if k == 0 else {**fault, "seed": fault["seed"] + 7919 * k}


def digest(faults: list[dict]) -> str:
    return hashlib.sha256(json.dumps(sorted(faults, key=lambda f: f["id"]), sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def _lit(v) -> str:
    if isinstance(v, str):
        if not SP.STR_RE.match(v):
            raise ValueError(f"fault value {v!r} not allowed")
        return "'" + v + "'"
    return repr(float(v)) if isinstance(v, float) else str(int(v))


def apply(sb: Sandbox, base: str, dest: str, fault: dict) -> None:
    rng = random.Random(fault["seed"])
    B, D = SP._q(base), SP._q(dest)
    sb._exec(f"create or replace table {D} as select * from {B}")
    rids = sb.rids(base)
    kind, col, p = fault["kind"], fault.get("column"), fault.get("params") or {}
    C = SP._q(col) if col else None
    if kind == "drop_rows":
        chosen = rng.sample(rids, int(len(rids) * p["fraction"]))
    else:
        chosen = rng.sample(rids, fault["rows"])
    ids = ", ".join(str(i) for i in sorted(chosen))
    where = f"where _rid in ({ids})"
    if kind == "null_burst":
        sb._exec(f"update {D} set {C} = null {where}")
    elif kind == "duplicate_rows":
        sb._exec(f"insert into {D} select * replace (_rid + 10000000 as _rid) from {B} {where}")
    elif kind == "swap_columns":
        W = SP._q(p["with"])
        sb._exec(f"update {D} set {C} = {W}, {W} = {C} {where}")
    elif kind == "set_value":
        sb._exec(f"update {D} set {C} = {_lit(p['value'])} {where}")
    elif kind == "shift_time":
        sb._exec(f"update {D} set {C} = {C} + to_days({int(p['days'])}) {where}")
    elif kind == "negate":
        sb._exec(f"update {D} set {C} = -({C} + {float(p.get('offset', 0))}) {where}")
    elif kind == "scale":
        sb._exec(f"update {D} set {C} = {C} * {float(p['factor'])} {where}")
    elif kind == "drop_rows":
        sb._exec(f"delete from {D} {where}")
    elif kind == "shuffle":
        order = sorted(chosen)
        vals = [sb._exec(f"select {C} from {B} where _rid = ?", [r]).fetchone()[0] for r in order]
        perm = vals[1:] + vals[:1]                       # rotate: every chosen row gets another row's value
        for r, v in zip(order, perm):
            sb._exec(f"update {D} set {C} = ? where _rid = ?", [v, r])
    else:
        raise ValueError(f"unknown fault kind {kind!r}")
