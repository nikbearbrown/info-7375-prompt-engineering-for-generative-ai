"""Versioned run state (contract section 11). T11."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from arl.scout import LedgerEntry, StaleVersionError, StateStore


@pytest.fixture()
def store(tmp_path: Path) -> StateStore:
    return StateStore(tmp_path / "state.json")


def test_fresh_state_starts_at_version_zero(store: StateStore) -> None:
    state = store.read()
    assert state.version == 0
    assert state.ledger == []


def test_each_write_increments_version(store: StateStore, tmp_path: Path) -> None:
    entry = LedgerEntry(pid="fx-p01", retriever="bm25_search", rank=1, query="boiling point")
    s1 = store.write(dataclasses.replace(store.read(), ledger=[entry]))
    assert s1.version == 1
    s2 = store.write(store.read())
    assert s2.version == 2
    on_disk = json.loads((tmp_path / "state.json").read_text())
    assert on_disk["version"] == 2
    assert on_disk["ledger"][0] == {
        "pid": "fx-p01",
        "retriever": "bm25_search",
        "rank": 1,
        "query": "boiling point",
    }
    assert "counters" in on_disk


def test_t11_stale_version_is_rejected(store: StateStore, tmp_path: Path) -> None:
    """T11: two readers take version 0; the second writer must be refused."""
    reader_a = store.read()
    reader_b = store.read()
    entry = LedgerEntry(pid="fx-p03", retriever="dense_search", rank=2, query="photosynthesis")
    store.write(dataclasses.replace(reader_a, ledger=[entry]))
    with pytest.raises(StaleVersionError):
        store.write(reader_b)
    on_disk = json.loads((tmp_path / "state.json").read_text())
    assert on_disk["version"] == 1
    assert on_disk["ledger"][0]["pid"] == "fx-p03"
