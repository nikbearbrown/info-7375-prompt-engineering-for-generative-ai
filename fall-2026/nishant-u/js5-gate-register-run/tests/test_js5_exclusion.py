"""propose excludes refused keys (decision by Nishant U, 2026-12-12).

proposal.build(memory, run, created_at, refusals=()) takes the outcome records (approved/outcomes.jsonl)
and leaves out every key named in a "refuse" record's entries. The new proposal records what it left
out, in "excluded": one item per key, with every refusal that excluded it (its time, its fingerprints,
who decided and why). A refusal of a whole proposal (no entries) excludes nothing; defer, escalate,
revoke and approve records exclude nothing. A refusal written before decided_by existed still counts.
CONSTRUCTED memory and records; every time is passed in.
"""
import json
import unittest

from tests.js5_helpers import CREATED, key, memory, mod, run_info
from tests.test_js5_cli import RUN_ID, Setup, cli


def refusal(keys, at="2099-01-01T13:00:00+00:00", fp="f" * 64, who="Nishant U", reason="not for Priya", **extra):
    r = {"outcome": "refuse", "at": at, "fingerprint": fp, "reason": reason, **extra}
    if keys is not None:
        r["entries"] = keys
    if who is not None:
        r["decided_by"] = who
    return r


def build(refusals=()):
    return mod("proposal").build(memory(), run_info(), CREATED, refusals=refusals)


def keys_of(p):
    return [e["key"] for e in p["entries"]]


class Exclusion(unittest.TestCase):
    def test_without_refusals_nothing_is_excluded(self):
        p = build()
        self.assertEqual(keys_of(p), [key(1), key(2)])
        self.assertEqual(p["excluded"], [])

    def test_a_refused_key_is_left_out_and_recorded(self):
        p = build([refusal([key(1)], batch_fingerprint="b" * 64)])
        self.assertEqual(keys_of(p), [key(2)])
        self.assertEqual(len(p["excluded"]), 1)
        ex = p["excluded"][0]
        self.assertEqual(ex["key"], key(1))
        self.assertEqual(ex["refusals"], [{"at": "2099-01-01T13:00:00+00:00", "fingerprint": "f" * 64,
                                           "batch_fingerprint": "b" * 64, "decided_by": "Nishant U",
                                           "reason": "not for Priya"}])

    def test_a_whole_proposal_refusal_excludes_nothing(self):
        p = build([refusal(None)])
        self.assertEqual(keys_of(p), [key(1), key(2)])
        self.assertEqual(p["excluded"], [])

    def test_other_outcomes_exclude_nothing(self):
        others = [{"outcome": o, "at": "2099-01-01T13:00:00+00:00", "fingerprint": "f" * 64, "entries": [key(1)],
                   "decided_by": "Nishant U"} for o in ("defer", "escalate", "approve", "revoke")]
        p = build(others)
        self.assertEqual(keys_of(p), [key(1), key(2)])
        self.assertEqual(p["excluded"], [])

    def test_a_refusal_from_before_decided_by_still_excludes(self):
        p = build([refusal([key(2)], who=None, reason="Refused by Nishant U: before decided_by existed")])
        self.assertEqual(keys_of(p), [key(1)])
        self.assertIsNone(p["excluded"][0]["refusals"][0]["decided_by"])

    def test_every_refusal_of_a_key_is_listed_in_time_order(self):
        p = build([refusal([key(1)], at="2099-01-01T14:00:00+00:00", reason="second"),
                   refusal([key(1), key(2)], at="2099-01-01T13:00:00+00:00", reason="first")])
        self.assertEqual(keys_of(p), [])
        by_key = {e["key"]: e for e in p["excluded"]}
        self.assertEqual([r["reason"] for r in by_key[key(1)]["refusals"]], ["first", "second"])
        self.assertEqual([e["key"] for e in p["excluded"]], sorted(by_key))

    def test_a_refused_key_that_is_not_an_entry_anyway_is_not_listed(self):
        p = build([refusal([key(4), "greenhouse:faire:not-in-memory"])])   # key(4) is gone
        self.assertEqual(keys_of(p), [key(1), key(2)])
        self.assertEqual(p["excluded"], [])

    def test_exclusion_changes_the_fingerprint(self):
        from tests.js5_helpers import gate
        self.assertNotEqual(gate().fingerprint(build()), gate().fingerprint(build([refusal([key(1)])])))


class ProposeReadsTheLog(Setup):
    def test_propose_excludes_keys_refused_in_outcomes_jsonl(self):
        log = self.root / "approved" / "outcomes.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(refusal([key(1)], who=None, reason="Refused by Nishant U: legacy")) + "\n")
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID,
                             "--created-at", "2099-01-01T12:05:00+00:00")
        self.assertEqual(code, 0, msg)
        p = json.loads((self.root / out["proposal"]).read_text(encoding="utf-8"))
        self.assertEqual(keys_of(p), [key(2)])
        self.assertEqual([e["key"] for e in p["excluded"]], [key(1)])
        self.assertEqual(p["excluded"][0]["refusals"][0]["reason"], "Refused by Nishant U: legacy")
        self.assertEqual(out["excluded"], [key(1)])


if __name__ == "__main__":
    unittest.main()
