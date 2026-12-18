"""The split approval (decision by Nishant U, 2026-12-12, before the controlled-failure trigger):

  python -m agent5 approve  records the decision only: approved/decisions/<id>.json, bound to the batch
                            fingerprint the approver typed. It writes no approved/<id>.md.
  python -m agent5 apply --decision <id>
                            rebuilds the batch from CURRENT memory and runs the gate at the effect
                            boundary: writes approved/<id>.md, or refuses with the gate's reasons.

Every test drives agent5.cli.main in a temporary folder with CONSTRUCTED memory, a CONSTRUCTED run and
SIMULATED decisions; every time is passed in (2099), and nothing touches the network.

Since CONTRACT-FINAL.md item 1 (2026-12-17), apply re-checks every approved posting live before it takes
effect. These tests are about the gate, so apply() serves that re-check from a replay of the CONSTRUCTED
postings, unchanged (replay_unchanged); the re-check itself is tested in test_final_apply_recheck.py.
"""
import contextlib
import io
import json
import shutil
import unittest
from pathlib import Path
from datetime import timedelta

from tests.js5_helpers import (BEFORE_EXPIRY, CREATED, EXPIRES, GH_FAIRE, gate, key, memory, mod, tmp)

RUN_ID = "2099-01-01-r9"


def cli(root, *args):
    """Run the CLI; return (exit code, parsed JSON stdout or raw text, stderr-ish SystemExit message)."""
    out = io.StringIO()
    code, msg = 0, None
    with contextlib.redirect_stdout(out):
        try:
            mod("cli").main(["--root", str(root), *args])
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            msg = None if isinstance(e.code, int) else str(e.code)
    text = out.getvalue()
    try:
        return code, json.loads(text), msg
    except ValueError:
        return code, text, msg


FOLDER = Path(__file__).resolve().parents[1]


def replay_unchanged(root):
    """A re-check replay manifest serving every posting in the root's CURRENT memory, unchanged."""
    m = json.loads((root / "memory" / "memory.json").read_text(encoding="utf-8"))
    folder = root / "replay-unchanged"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    manifest, ashby = {}, {}
    for n, (k, rec) in enumerate(sorted(m["postings"].items())):
        system, board, jid = k.split(":", 2)
        loc = next((f.get("value") for f in rec.get("facts") or [] if f.get("claim") == "location"), None)
        if system == "greenhouse":
            url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}"
            job = {"id": int(jid) if jid.isdigit() else jid, "title": rec.get("title"), "location": {"name": loc}}
            (folder / f"{n}.body").write_text(json.dumps(job), encoding="utf-8")
            manifest[url] = {"status": 200, "body": f"{n}.body"}
        else:
            ashby.setdefault(board, []).append({"id": jid, "title": rec.get("title"), "location": loc})
    for board, jobs in ashby.items():
        (folder / f"ashby-{board}.body").write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
        manifest[f"https://api.ashbyhq.com/posting-api/job-board/{board}"] = {"status": 200, "body": f"ashby-{board}.body"}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder / "manifest.json"


def make_root(testcase):
    root = tmp(testcase)
    for rel in ("config/budgets.json", "PLAN.md"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FOLDER / rel, root / rel)
    (root / "memory").mkdir()
    (root / "memory" / "memory.json").write_text(json.dumps(memory()), encoding="utf-8")
    raw = root / "runs" / RUN_ID / "W-GH" / "raw"
    raw.mkdir(parents=True)
    (raw / "01-greenhouse-faire.meta.json").write_text(json.dumps({
        "url": GH_FAIRE, "sha256": "a" * 64, "http_status": 200, "fetched_at": "2099-01-01T11:00:00+00:00",
        "mode": "constructed"}), encoding="utf-8")
    return root


class Setup(unittest.TestCase):
    def setUp(self):
        self.root = make_root(self)
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID, "--created-at", CREATED.isoformat())
        self.assertEqual(code, 0, msg)
        self.proposal = self.root / out["proposal"]
        p = json.loads(self.proposal.read_text(encoding="utf-8"))
        self.batch_fp = gate().fingerprint(mod("attention").batch(p))

    def approve(self, decision_id="d-0001", approver="Nishant U", typed=None, now=CREATED):
        return cli(self.root, "approve", "--proposal", str(self.proposal), "--decision-id", decision_id,
                   "--approver", approver, "--typed-prefix", typed if typed is not None else self.batch_fp[:12],
                   "--now", now.isoformat())

    def apply(self, decision_id="d-0001", now=BEFORE_EXPIRY):
        return cli(self.root, "apply", "--decision", decision_id, "--now", now.isoformat(),
                   "--recheck-replay", str(replay_unchanged(self.root)))

    def approved_md(self, decision_id="d-0001"):
        return self.root / "approved" / f"{decision_id}.md"

    def touch_memory(self, fn):
        path = self.root / "memory" / "memory.json"
        m = json.loads(path.read_text(encoding="utf-8"))
        fn(m)
        path.write_text(json.dumps(m), encoding="utf-8")


class ApproveRecordsOnly(Setup):
    def test_approve_writes_the_decision_record(self):
        code, out, msg = self.approve()
        self.assertEqual(code, 0, msg)
        rec = json.loads((self.root / "approved" / "decisions" / "d-0001.json").read_text(encoding="utf-8"))
        self.assertIs(rec["approved"], True)
        self.assertEqual(rec["approver"], "Nishant U")
        self.assertEqual(rec["typed_prefix"], self.batch_fp[:12])
        self.assertEqual(rec["fingerprint"], self.batch_fp)
        self.assertEqual(rec["recorded_at"], CREATED.isoformat())
        self.assertEqual(rec["run_id"], RUN_ID)
        self.assertEqual(rec["created_at"], CREATED.isoformat())
        self.assertEqual(rec["budget"], 8)

    def test_approve_writes_no_approved_shortlist(self):
        self.approve()
        self.assertFalse(self.approved_md().exists())
        log = self.root / "approved" / "outcomes.jsonl"
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        self.assertFalse(any(json.loads(x)["outcome"] == "approve" for x in lines if x.strip()))

    def test_a_decision_id_is_recorded_once(self):
        self.approve()
        path = self.root / "approved" / "decisions" / "d-0001.json"
        before = path.read_bytes()
        code, _, _ = self.approve(typed="0" * 12)
        self.assertNotEqual(code, 0)
        self.assertEqual(path.read_bytes(), before)

    def test_an_unsafe_decision_id_is_not_recorded(self):
        code, _, _ = self.approve(decision_id="../escape")
        self.assertNotEqual(code, 0)
        self.assertFalse((self.root / "approved" / "escape.json").exists())
        self.assertFalse((self.root / "escape.json").exists())


class ApplyAtTheEffectBoundary(Setup):
    def test_unchanged_memory_writes_the_approved_file(self):
        self.approve()
        code, out, msg = self.apply()
        self.assertEqual(code, 0, msg)
        self.assertEqual(out["outcome"], "approved")
        self.assertTrue(self.approved_md().is_file())
        text = self.approved_md().read_text(encoding="utf-8")
        self.assertIn(key(1), text)
        self.assertIn(key(2), text)

    def test_a_changed_batch_posting_in_memory_is_refused(self):
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(1)].update(last_seen="2099-01-01T12:30:00+00:00"))
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("fingerprint", out["reasons"])
        self.assertFalse(self.approved_md().exists())

    def test_a_posting_that_left_the_list_is_refused(self):
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(2)].update(status="unconfirmed"))
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("fingerprint", out["reasons"])
        self.assertFalse(self.approved_md().exists())

    def test_a_wrong_typed_prefix_is_refused(self):
        wrong = "0" * 12 if self.batch_fp[:12] != "0" * 12 else "1" * 12
        self.approve(typed=wrong)
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        self.assertEqual(out["reasons"], ["prefix"])

    def test_another_approver_is_refused(self):
        self.approve(approver="Claude")
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        self.assertEqual(out["reasons"], ["approver"])

    def test_apply_after_expiry_is_refused(self):
        self.approve()
        code, out, _ = self.apply(now=EXPIRES + timedelta(seconds=1))
        self.assertNotEqual(code, 0)
        self.assertEqual(out["reasons"], ["expired"])

    def test_apply_twice_is_refused_the_second_time(self):
        self.approve()
        self.assertEqual(self.apply()[0], 0)
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("used", out["reasons"])

    def test_apply_while_paused_is_refused(self):
        self.approve()
        (self.root / "PAUSE").write_text("", encoding="utf-8")
        code, out, msg = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("paused", json.dumps(out) + str(msg))
        self.assertFalse(self.approved_md().exists())

    def test_apply_with_no_recorded_decision_is_refused(self):
        code, _, _ = self.apply(decision_id="d-missing")
        self.assertNotEqual(code, 0)
        self.assertFalse(self.approved_md("d-missing").exists())


if __name__ == "__main__":
    unittest.main()
