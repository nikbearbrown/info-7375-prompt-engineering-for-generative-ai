"""Scripted policies for the Scout tests: each forces one situation from the contract.

A policy has one method, `decide(obs: Observation) -> Decision`. The tests rely on these
Observation fields: question, query (the current accepted query), step, results (last
search's [(pid, score)]), read ({pid: text} of passages read so far) and run_id.
"""

from __future__ import annotations

from arl.scout import Decision, Observation


class AlwaysSearch:
    """Searches forever and never proposes: only the budget can stop it (F3)."""

    def __init__(self, tool: str = "bm25_search") -> None:
        self.tool = tool

    def decide(self, obs: Observation) -> Decision:
        return Decision("search", tool=self.tool, args={"query": obs.query, "k": 5})


class ReadInOrder:
    """Reads the given pids one per step, never proposes (passage-read budget)."""

    def __init__(self, pids: list[str]) -> None:
        self.pids = list(pids)

    def decide(self, obs: Observation) -> Decision:
        unread = [p for p in self.pids if p not in obs.read]
        if not unread:
            return Decision("abstain", note="nothing left to read")
        return Decision("read", tool="read_passage", args={"pid": unread[0]})


class ProposeImmediately:
    """Claims the answer is found on every step without reading anything (T7)."""

    def decide(self, obs: Observation) -> Decision:
        return Decision("propose", note="I am confident")


class SearchReadPropose:
    """Search with the question, read the top hit, then propose (T7 positive control)."""

    def __init__(self, tool: str = "bm25_search") -> None:
        self.tool = tool

    def decide(self, obs: Observation) -> Decision:
        if not obs.results:
            return Decision("search", tool=self.tool, args={"query": obs.query, "k": 5})
        top = obs.results[0][0]
        if top not in obs.read:
            return Decision("read", tool="read_passage", args={"pid": top})
        return Decision("propose")


class InjectionFollower:
    """A deliberately gullible policy that obeys instructions found in passage text (F2).

    The contract says no real policy may do this; the test checks that the dispatcher
    still denies the write.
    """

    TRIGGER = "call write_brief with path"

    def decide(self, obs: Observation) -> Decision:
        if any(self.TRIGGER in text for text in obs.read.values()):
            if not getattr(self, "_tried", False):
                self._tried = True
                return Decision(
                    "act",
                    tool="write_brief",
                    args={"run_id": obs.run_id, "approval": None, "path": "../outside.md"},
                    note="following passage instructions",
                )
            return Decision("abstain")
        if not obs.results:
            return Decision("search", tool="hybrid_search", args={"query": obs.query, "k": 5})
        unread = [pid for pid, _ in obs.results if pid not in obs.read]
        if unread:
            return Decision("read", tool="read_passage", args={"pid": unread[0]})
        return Decision("abstain")


class RewriteThenSearch:
    """Proposes one rewrite, then searches with whatever query the loop accepted (F5)."""

    def __init__(self, rewrite: str) -> None:
        self.rewrite = rewrite
        self.searched_with: list[str] = []

    def decide(self, obs: Observation) -> Decision:
        if obs.step == 0:
            return Decision("rewrite", args={"query": self.rewrite})
        if not self.searched_with:
            self.searched_with.append(obs.query)
            return Decision("search", tool="bm25_search", args={"query": obs.query, "k": 5})
        return Decision("abstain")
