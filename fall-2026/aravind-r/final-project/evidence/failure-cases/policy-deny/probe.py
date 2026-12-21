"""FIXTURE probe: the real `run` loop with a stub judge B that cites the AMI summary on C2.

policy.json grants `summary` to C1 only, so the quote check's read of `summary` for C2 must be
denied (policy.deny), the verdict quarantined and rerun. Usage, from the project folder:
    python3 evidence/failure-cases/policy-deny/probe.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from readback import loop  # noqa: E402
from readback.providers import FixtureProvider  # noqa: E402


class SummaryCitingJudge(FixtureProvider):
    def judge(self, judge, clause, item, purpose, attempt, clause_text, sources, prompt):
        raw = FixtureProvider.judge(self, judge, clause, item, purpose, attempt, clause_text, sources, prompt)
        if (judge, clause, item, purpose, attempt) == ("B", "C2", "ES2007a", "grade", 1):
            obj = json.loads(raw)
            obj["cites"] = [{"source": "summary", "quote": "FIXTURE probe: judge B cites the summary under C2."}]
            return json.dumps(obj)
        return raw


loop.make_provider = lambda name, scenario="default", **kw: SummaryCitingJudge(scenario)
sys.exit(loop.run("data/ami", "dev", "fixture", "evidence/failure-cases/policy-deny", "run", budget=150))
