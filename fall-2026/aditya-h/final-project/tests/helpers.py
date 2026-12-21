"""Shared fixtures: a tiny synthetic corpus and scripted models. Offline, deterministic."""

import json
import shutil
import tempfile
from pathlib import Path

from productlens.loop import Run
from productlens.models import MockModel, ModelResult

SOURCES = [
    {"id": "T-A1", "publisher": "Test Institute", "title": "Checkout study", "url": "https://example.org/a1", "accessed": "2026-12-17",
     "excerpt": "17% of surveyed shoppers abandoned a checkout because it was too long or complicated."},
    {"id": "T-A2", "publisher": "Test Lab", "title": "Completion data", "url": "https://example.org/a2", "accessed": "2026-12-17",
     "excerpt": "Sites that simplified checkout saw completion rise from 40% to 46% in our sample."},
    {"id": "T-A3", "publisher": "Test Review Site", "title": "Shopper comments", "url": "https://example.org/a3", "accessed": "2026-12-17",
     "excerpt": "Shoppers say guest checkout matters to them."},
]


def scenario(sid="S91", sources=None, **kw):
    base = {"scenario": sid, "name": "Test checkout", "feature": "One-page checkout in an existing online store",
            "objective": "Increase completed purchases", "sources": sources if sources is not None else SOURCES}
    base.update(kw)
    return base


class Env:
    """Temporary base dir (runs/, out/) and corpus root."""

    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="productlens-test-"))
        self.corpus = self.tmp / "corpus"
        self.add(scenario())

    def add(self, sc):
        d = self.corpus / sc["scenario"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "sources.json").write_text(json.dumps(sc))
        return sc

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def answers(*items):
    """A scripted `ask`: returns the given answers in order."""
    it = iter(items)
    return lambda prompt="": next(it)


APPROVE = ("a", "Tester", "")
APPROVE2 = ("a", "Tester", "")
DEFER = ("d", "Tester", "")
REFUSE = ("r", "Tester", "not what I asked for")


def silent(*_a, **_k):
    pass


def start(env, sid="S91", model=None, gate_answers=APPROVE + APPROVE2, **kw):
    model = model or MockModel()
    run = Run.start(sid, model, base=env.tmp, corpus_root=env.corpus, ask=answers(*gate_answers), say=silent, **kw)
    return run, model


class CostModel(MockModel):
    """Mock that reports a cost per call, to exercise spend limits."""

    def __init__(self, cost, mode="mock", **kw):
        super().__init__(**kw)
        self.cost, self.mode = cost, mode

    def complete(self, role, system, prompt):
        r = super().complete(role, system, prompt)
        return ModelResult(r.text, self.mode, self.model, cost_usd=self.cost)


class FakeLive(CostModel):
    def __init__(self, **kw):
        super().__init__(0.0, mode="live", **kw)
        self.model_alias = "fake-live"
