"""The web page (app.py) and its person-at-the-gates bridge (fairrate/webgates.py).
No API key, no network, no browser: a fake client stands in for Claude."""
from __future__ import annotations

import json
import time

import pytest

from fairrate import ROOT, generator
from fairrate.gates import Decision
from fairrate.webgates import WebRun
from test_fairrate import SPEC, FakeClient, fields_for


@pytest.fixture
def bill(tmp_path):
    p = tmp_path / "X1.pdf"
    generator.draw_pdf(SPEC, p)
    return p


def wait_for(w: WebRun, gate: str, not_fp: str = "", secs: float = 10.0):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        a = w.pending
        if a is not None and a.gate == gate and a.fp != not_fp:
            return a
        time.sleep(0.02)
    pytest.fail(f"{gate} never came up")


def test_page_buttons_reach_both_gates_and_a_fix_needs_a_new_approval(bill, tmp_path):
    f = fields_for(kwh={"value": "600", "quote": "Generation Charge §J00 kWh x $0.21000"})     # like CF1
    words = {"explanation": "Your supplier charged $126.00. Basic service would have cost $97.48. You paid $28.52 more."}
    fake = FakeClient([f, f, words])
    w = WebRun(bill, lambda pol: fake, runs_root=tmp_path / "runs").start()

    g1 = wait_for(w, "gate1")
    assert "[NAME]" in g1.masked
    assert not w.answer("not-this-screen", Decision("approve", "person"))     # a stale button is refused
    assert w.answer(g1.fp, Decision("approve", "person"))
    assert not w.answer(g1.fp, Decision("approve", "person"))                 # a double click counts once

    g2 = wait_for(w, "gate2")
    assert g2.view["flagged"] == ["kwh"] and g2.bill.exists()
    assert w.answer(g2.fp, Decision("fix", "person", "kwh", "600"))
    g2b = wait_for(w, "gate2", not_fp=g2.fp)                                  # shown again, new fingerprint
    assert g2b.view["flagged"] == []
    assert not w.answer(g2.fp, Decision("approve", "person"))                 # the old screen can't approve
    assert w.answer(g2b.fp, Decision("approve", "person"))

    w.thread.join(10)
    assert w.result.outcome == "done" and w.result.claims["difference"] == "28.52"
    recs = [json.loads(l) for l in open(w.run.dir / "approvals.jsonl")]
    assert [(r["gate"], r["choice"], r["who"]) for r in recs] == [
        ("gate1", "approve", "person"), ("gate2", "fix", "person"), ("gate2", "approve", "person")]
    assert not list(w.run.dir.glob("bill.*"))                                 # the copy is deleted


def test_nobody_at_the_gate_ends_stopped_and_deletes_the_bill_copy(bill, tmp_path):
    ended = []
    w = WebRun(bill, lambda pol: FakeClient([]), runs_root=tmp_path / "runs", timeout=0.3,
               on_end=ended.append).start()
    w.thread.join(10)
    assert w.result.outcome == "stopped" and "Gate 1" in w.result.detail
    assert not list(w.run.dir.glob("bill.*")) and bill.exists()
    assert ended == [w]                                                       # the page's cleanup ran


def test_the_page_loads():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "Fair Rate"
    assert any("Check this bill" == b.label for b in at.button)
