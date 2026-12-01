"""Plausible-but-WRONG stores, for tools/store_vs_wrong_stubs.py only.

NoLockStore: compares the version and replaces, but without the flock (the
  PLAN.md first draft, taken literally - revision R2).
LastWriterWinsStore: never rejects; bumps the version and overwrites (the
  "silently overwritten" failure the assignment names).
"""
from js4 import store


class NoLockStore(store.VersionedStore):
    def write(self, data, expected_version, writer):
        actual, _ = self._load()
        if actual != expected_version:
            self._event(event="stale_write_rejected", writer=writer, expected=expected_version, actual=actual)
            raise store.StaleWrite(self.path, expected_version, actual, writer)
        if self._hook:
            self._hook()
        new = {**data, "version": actual + 1, "written_at": store._now(), "written_by": writer}
        import json
        blob = (json.dumps(new) + "\n").encode()
        self.policy.write_bytes(self.path, blob)
        self.policy.write_bytes(self.history_dir / f"v{actual + 1}.json", blob)  # same as the real store
        self._event(event="write", writer=writer, version=actual + 1)
        return actual + 1


class LastWriterWinsStore(store.VersionedStore):
    def write(self, data, expected_version, writer):
        actual, _ = self._load()
        return NoLockStore.write(self, data, actual, writer)
