"""python -m agent5 run --live --run-id <id> --label <text> (decision by Nishant U, 2026-12-12): a live JS4
run, with JS4's budgets and memory, that goes through agent5.run.run, so REGISTER.md's PAUSE is checked
before any request. No test here touches the network: requests are blocked, and the one test that gets
past the pause replaces agent5.run.run with a recorder."""
import contextlib
import io
import unittest
import urllib.request
from unittest import mock

from tests.js5_helpers import mod, tmp


def blocked(*args, **kwargs):
    raise AssertionError("a request was attempted")


def cli(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), mock.patch.object(urllib.request, "urlopen", blocked), \
            mock.patch.object(urllib.request.OpenerDirector, "open", blocked):
        try:
            mod("cli").main(["--root", str(root), *args])
        except SystemExit as e:
            return (e.code if isinstance(e.code, int) else 1), str(e.code), out.getvalue()
    return 0, None, out.getvalue()


class RunUnderPause(unittest.TestCase):
    def test_a_live_run_refuses_under_pause_before_any_request(self):
        root = tmp(self)
        (root / "PAUSE").write_text("paused by Nishant U", encoding="utf-8")
        code, msg, _ = cli(root, "run", "--live", "--run-id", "2099-01-01-paused", "--label", "LIVE test")
        self.assertNotEqual(code, 0)
        self.assertIn("paused", msg)
        self.assertFalse((root / "runs" / "2099-01-01-paused").exists())

    def test_without_live_it_refuses(self):
        root = tmp(self)
        code, msg, _ = cli(root, "run", "--run-id", "2099-01-01-x", "--label", "x")
        self.assertNotEqual(code, 0)
        self.assertFalse((root / "runs" / "2099-01-01-x").exists())

    def test_it_goes_through_agent5_run_with_the_live_client_and_label(self):
        root = tmp(self)
        calls = []

        def recorder(root_arg, run_id, client, clock, **kw):
            calls.append((root_arg, run_id, client, kw))
            return {"run_id": run_id, "label": kw.get("label"), "exit": "recorded-by-test", "failed_edge": None,
                    "step_reached": None, "withheld": False, "memory": {"before": 0, "after": 0}}

        with mock.patch.object(mod("run"), "run", recorder):
            code, msg, _ = cli(root, "run", "--live", "--run-id", "2099-01-01-r", "--label", "LIVE, test")
        self.assertEqual(code, 0, msg)
        self.assertEqual(len(calls), 1)
        root_arg, run_id, client, kw = calls[0]
        self.assertEqual(run_id, "2099-01-01-r")
        self.assertEqual(kw.get("label"), "LIVE, test")
        self.assertEqual(kw.get("mode"), "live")
        from agent4.http import live_get
        self.assertIs(client, live_get)


if __name__ == "__main__":
    unittest.main()
