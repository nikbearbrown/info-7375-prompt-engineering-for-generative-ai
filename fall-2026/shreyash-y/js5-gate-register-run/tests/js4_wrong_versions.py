"""Deliberately wrong versions (PLAN.md section 9, WV1-WV6). The tests run them to show that each
mistake is real and that the checks catch it. None of them is used by the agent."""
from js4 import store


class LastWriterWins(store.Store):
    """WV1: catches the stale write and writes again at the fresh version number, without re-reading
    what changed: its proposal is still the old base plus its own changes. This is last-writer-wins in
    disguise (Chapter 12), and it loses the other writer's update."""

    def commit(self, base_version, base_sha256, changes, writer, owned_boards, run, mode):
        try:
            k = self.propose(base_version, base_sha256, changes, writer, owned_boards, run, mode)
            return {"result": "accepted", "version": k}
        except store.StaleWrite:
            newest, _, _ = self.newest()
            old_notes, _ = self.load(base_version)
            notes = store.apply(old_notes, changes)  # the mistake: built on the old base, not the newest
            k = self._create(newest, notes, changes, writer, run, mode, self.load(newest)[1])
            return {"result": "accepted-after-reread", "version": k}


def failed_board_means_gone(notes, token):
    """WV2: a watcher that reads a failed board as "every posting on it is gone"."""
    postings = {}
    for k, r in notes["postings"].items():
        if r["board"] == token:
            r = dict(r, status={"value": "gone", "source": r["status"]["source"], "misses": 0, "reason": "board failed"})
            postings[k] = r
    return {"postings": postings, "boards": {}, "sources": {}}
