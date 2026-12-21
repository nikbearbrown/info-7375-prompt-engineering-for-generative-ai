"""Incident tooling: cleaning, labeling, ablation (scripts/incident_lib.py). Added with the incident generator."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from incident_lib import clean, label, ablate          # noqa: E402
from scenarios import DB_SLOW, SCENARIOS              # noqa: E402

RAW = """gateway-1  | 2026-12-15T14:00:03.000000000Z WARNING upstream api returned 503 for GET /orders (attempt 1/3)
api-1  | 2026-12-15T14:00:02.000000000Z ERROR GET /orders 503 after 2001 ms: db query canceled: canceling statement due to statement timeout
api-1  | 2026-12-15T14:00:00.000000000Z INFO:     Started server process [7]
db-1  | 2026-12-15T14:00:01.500000000Z 2026-12-15 14:00:01.500 UTC [57] LOG:  process 57 still waiting for AccessShareLock on relation 16386 after 500.1 ms
gateway-1  | 2026-12-15T14:00:05.000000000Z WARNING upstream api returned 503 for GET /orders (attempt 2/3)
gateway-1  | 2026-12-15T14:00:06.000000000Z ERROR GET /orders -> 502 Bad Gateway after 3 attempt(s)
api-1  | 2026-12-15T14:00:01.000000000Z INFO GET /orders 200 in 2 ms
"""


def test_clean_orders_by_time_strips_prefixes_and_chatter():
    lines = clean(RAW)
    assert len(lines) == 6
    assert lines[0] == "14:00:01.000 api: INFO GET /orders 200 in 2 ms"
    assert lines[1].startswith("14:00:01.500 db: LOG:  process 57 still waiting")
    assert all("Started server process" not in l for l in lines)


def test_label_finds_decisive_and_symptom_lines_and_measures_kind():
    key = label(clean(RAW), "db_slow", DB_SLOW, "dev")
    assert key["decisive_lines"] == [2, 3]
    assert key["symptom_lines"] == [4, 5, 6]
    assert key["kind"] == "hard"


def test_label_refuses_when_the_fault_did_not_reproduce():
    with pytest.raises(ValueError):
        label(["12:00:00.000 api: INFO GET /orders 200 in 2 ms"], "db_slow", DB_SLOW, "dev")


def test_ablation_removes_every_cause_line():
    kept, key = ablate(clean(RAW), DB_SLOW)
    assert not any("statement timeout" in l or "still waiting" in l for l in kept)
    assert key["cause"] == "insufficient_evidence" and key["kind"] == "ablated" and key["decisive_lines"] == []
    assert len(kept) == 4


def test_split_is_fixed_seven_dev_five_heldout():
    splits = [s["split"] for s in SCENARIOS.values()]
    # decision 7: 7 dev + 5 held-out; decision 16 (2026-12-17): + 5 held-out (ho-06..ho-10)
    assert splits.count("dev") == 7 and splits.count("heldout") == 10
