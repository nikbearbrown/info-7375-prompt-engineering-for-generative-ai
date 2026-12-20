"""From backend run PYTHONPATH=.:tests .venv/bin/python ../evidence/day2-check.py"""
import copy
import os
from unittest.mock import patch
from test_backend import ControlledFailure

case = ControlledFailure()
case.setUp()
trips = case.trips
trip = trips.TRIPS["cf"]
original = copy.deepcopy(trip["plan"])
for fault in ("edit_touches_other_day", ""):
    with patch.dict(os.environ, WAYPOINT_FAULT=fault), patch.object(trips, "_log"):
        result = trips.propose_edit("cf", 2, "make day 2 more relaxed", engine="rules")
    print(fault or "retry", trip["runs"][-1].get("fault_injected"), result["status"],
          [e["code"] for e in result.get("errors", [])], "gates", len(trips.GATES),
          "unchanged", original == trip["plan"], "version", trip["version"],
          "changed days", result.get("diff", {}).get("changed_days"))
    assert original == trip["plan"] and trip["version"] == 1
    if fault:
        assert result["status"] == "rejected_by_checks" and not trips.GATES
        assert any(e["code"] == "immutable_day_changed" for e in result["errors"])
    else:
        assert result["gate_id"] in trips.GATES
