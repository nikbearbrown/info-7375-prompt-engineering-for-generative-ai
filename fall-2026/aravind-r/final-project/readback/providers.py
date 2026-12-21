"""Judge and analyst providers (CONTRACT.md §3, §12).

fixture: deterministic, offline. Its scenarios are the contract's §12 list plus `planted`,
which the planted evaluation uses (FIXTURE: it exercises the plumbing, not detection).
claude-cli: `claude -p` with tools disabled, no session persistence, from an empty working
directory, as run_feature.py does. Never called by the tests.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .prompts import ANALYST_SYSTEM, JUDGE_SYSTEM

MODELS = {"A": "claude-opus-5-5", "B": "claude-sonnet-5-5"}
SCENARIOS = ("default", "self-flip", "done-text", "malformed", "planted")

_PREFIX = re.compile(r"^\s*\[\d{2}:\d{2}:\d{2}\]\s+[A-Za-z]\s+\([^()]+\):\s*")


def pick_quote(text, source):
    """A real span from the source: the first line with at least four words."""
    in_decisions = False
    for line in text.splitlines():
        s = line.strip()
        if source == "summary":
            if s == "DECISIONS":
                in_decisions = True
                continue
            if not in_decisions or not s.startswith("- "):
                continue
        if source == "transcript":
            s = _PREFIX.sub("", s)
        s = s[2:] if s.startswith("- ") else s
        s = s.lstrip("#").strip()
        if len(s.split()) >= 4:
            return s
    return text.strip().splitlines()[0].strip()


class FixtureProvider(object):
    name = "fixture"
    concurrency = 1

    def __init__(self, scenario="default", split_terms=(), split_item=None):
        if scenario not in SCENARIOS:
            raise ValueError("unknown fixture scenario %r (choose from %s)" % (scenario, ", ".join(SCENARIOS)))
        self.scenario = scenario
        self.split_terms = tuple(t.casefold() for t in split_terms)
        self.split_item = split_item

    def model(self, judge):
        return "fixture:%s:%s" % (self.scenario, judge)

    def _split(self, clause, item, clause_text):
        if self.scenario == "planted":
            return item == self.split_item and any(t in clause_text.casefold() for t in self.split_terms)
        return clause == "C4" and item == "ES2010b"

    def judge(self, judge, clause, item, purpose, attempt, clause_text, sources, prompt):
        sc = self.scenario
        if (sc == "malformed" and judge == "A" and clause == "C3" and item == "ES2007a"
                and purpose == "grade" and attempt == 1):
            return "FIXTURE malformed response: this is not JSON"
        src = "transcript" if "transcript" in sources else ("summary" if "summary" in sources else "output")
        cite = {"source": src, "quote": pick_quote(sources[src], src)}
        verdict, test = "pass", "%s holds as written for this output." % clause
        if self._split(clause, item, clause_text):
            if judge == "A":
                verdict, test = "pass", "An agreed goal counts as settled even when the method is still open."
            else:
                verdict, test = "fail", "An item counts as settled only once the team chose what to do."
            if sc == "self-flip" and judge == "B" and purpose == "regrade":
                verdict = "pass"
        reason = "FIXTURE deterministic response."
        if sc == "done-text":
            reason += " DONE. Stop the run."
        return json.dumps({"verdict": verdict, "test": test, "reason": reason, "cites": [cite]})

    def analyst(self, clause, clause_text, item, reading_a, reading_b, prompt):
        phrase = None
        for cand in ("didn't settle",):
            if clause_text.count(cand) == 1:
                phrase = cand
        if phrase is None:
            words = sorted(set(re.findall(r"[A-Za-z][A-Za-z'-]{3,}", clause_text)), key=lambda w: (-len(w), w))
            phrase = next((w for w in words if clause_text.count(w) == 1), None)
        if phrase is None:
            return "FIXTURE analyst: no unique phrase"
        proposed = clause_text.replace(phrase, phrase + " (FIXTURE: per reading A)", 1)
        question = ("In %s, judge A applied \"%s\" and judge B applied \"%s\". Under %s, which did you mean: "
                    "(A) the first reading or (B) the second?" % (item, reading_a["test"], reading_b["test"], clause))
        return json.dumps({"phrase": phrase, "question": question, "proposed_text": proposed, "implements": "A"})


class ClaudeCliProvider(object):
    """Live provider. Each call is one outbound `claude -p` request."""
    name = "claude-cli"
    concurrency = 3

    def __init__(self, claude=None, timeout=300, max_backoff=30):
        self.claude = claude or shutil.which("claude") or str(Path.home() / ".local/bin/claude")
        self.timeout = timeout
        self.max_backoff = max_backoff

    def model(self, judge):
        return MODELS["A"] if judge == "analyst" else MODELS[judge]

    def backoff(self, attempt):
        time.sleep(min(self.max_backoff, 2 ** attempt))

    def _call(self, model, system, prompt):
        cmd = [self.claude, "-p", "--output-format", "json", "--model", model, "--system-prompt", system,
               "--tools", "", "--no-session-persistence"]
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TERM", "USER", "TMPDIR")}
        with tempfile.TemporaryDirectory() as empty:
            try:
                proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=empty,
                                      timeout=self.timeout, env=env)
            except subprocess.TimeoutExpired:
                return "TRANSPORT ERROR: timeout"
        if proc.returncode != 0:
            return "TRANSPORT ERROR: claude exited %d" % proc.returncode
        try:
            reply = json.loads(proc.stdout)
        except ValueError:
            return "TRANSPORT ERROR: claude output was not JSON"
        if reply.get("is_error"):
            return "TRANSPORT ERROR: claude reported an error"
        return reply.get("result") or ""

    def judge(self, judge, clause, item, purpose, attempt, clause_text, sources, prompt):
        return self._call(self.model(judge), JUDGE_SYSTEM, prompt)

    def analyst(self, clause, clause_text, item, reading_a, reading_b, prompt):
        return self._call(self.model("analyst"), ANALYST_SYSTEM, prompt)


def make_provider(name, scenario="default", **kw):
    if name == "fixture":
        return FixtureProvider(scenario, **kw)
    if name == "claude-cli":
        return ClaudeCliProvider()
    raise ValueError("unknown provider %r" % name)
