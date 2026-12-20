"""The human gate (PLAN.md section 4, A2, A3, A7). Written 2026-12-17 before the implementation."""
import unittest

from tests.helpers import NOW, TempCase, case, delete_effect, reply_text


class Gate(TempCase):
    def ready(self):
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        c = case("X11")
        return run_task(self.ws, c["request"], ScriptedModel([reply_text(c["planted_replies"][0])]),
                        FakeSandbox(delete_effect(["build"])), self.store, now=NOW)

    def test_screen_escapes_terminal_control_characters(self):
        from dryrun.gate import render_screen
        out = self.ready()
        screen = render_screen(self.store, out.attempt_id)
        self.assertNotIn(b"\x1b", screen)

    def test_screen_shows_predicted_and_actual_and_request(self):
        from dryrun.gate import render_screen
        out = self.ready()
        s = render_screen(self.store, out.attempt_id).decode()
        for needle in ["Delete the .o files in build/.", "rm -r build", "predicted", "actual", "build/app.o"]:
            self.assertIn(needle, s)

    def test_fingerprint_is_bound_to_screen_image_and_policy(self):
        from dryrun.gate import decide
        out = self.ready()
        rec = decide(self.store, out.attempt_id, "approve", now=NOW)
        self.assertRegex(rec.fingerprint, r"^[0-9a-f]{64}$")
        stored = self.store.decision(rec.decision_id)
        self.assertIn(b"rm -r build", stored["screen"])
        self.assertTrue(stored["image"].startswith("alpine@sha256:") or stored["image"] == "fake")
        self.assertTrue(stored["policy_version"])
        for key in ("workspace_id", "before_hash", "contract", "diff", "after_hash", "attempt_id"):
            self.assertIn(key, stored["bound"])

    def test_approval_is_single_use(self):
        from dryrun.gate import apply_attempt, decide
        out = self.ready()
        decide(self.store, out.attempt_id, "approve", now=NOW)
        self.assertEqual(apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1).status, "APPLIED_VERIFIED")
        self.assertEqual(apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 2).status, "USED")

    def test_approval_expires(self):
        from dryrun.gate import EXPIRY_SECONDS, apply_attempt, decide
        out = self.ready()
        decide(self.store, out.attempt_id, "approve", now=NOW)
        self.assertEqual(apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + EXPIRY_SECONDS + 1).status, "EXPIRED")
        self.assertTrue((self.ws / "build").exists())

    def test_refuse_and_defer_do_not_apply(self):
        from dryrun.gate import apply_attempt, decide
        for d in ("refuse", "defer"):
            with self.subTest(decision=d):
                out = self.ready()
                decide(self.store, out.attempt_id, d, now=NOW)
                self.assertEqual(apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1).status, "NOT_APPROVED")
                self.assertTrue((self.ws / "build").exists())

    def test_changed_sandbox_after_copy_breaks_the_fingerprint(self):
        from dryrun.gate import apply_attempt, decide
        out = self.ready()
        decide(self.store, out.attempt_id, "approve", now=NOW)
        after = self.store.attempt(out.attempt_id)["after_copy"]
        from pathlib import Path
        (Path(after) / "tmp" / "sneaky.tmp").write_text("added after review\n")
        self.assertEqual(apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1).status, "FINGERPRINT_CHANGED")

    def test_apply_replays_the_diff_and_never_runs_the_command(self):
        from dryrun.gate import apply_attempt, decide
        import dryrun.sandbox as sb
        out = self.ready()
        decide(self.store, out.attempt_id, "approve", now=NOW)
        calls = []
        original = sb.DockerSandbox.run
        sb.DockerSandbox.run = lambda *a, **k: calls.append(a)
        try:
            apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            sb.DockerSandbox.run = original
        self.assertEqual(calls, [])

    def test_failed_verification_rolls_back(self):
        from dryrun import gate
        out = self.ready()
        gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        original = gate._replay
        def bad_replay(ws, changes, after_copy):
            original(ws, changes, after_copy)
            (ws / "tmp" / "cache-a.tmp").unlink()  # a planted replay bug
        gate._replay = bad_replay
        try:
            res = gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            gate._replay = original
        self.assertEqual(res.status, "ROLLED_BACK")
        self.assertTrue((self.ws / "tmp" / "cache-a.tmp").exists())
        self.assertTrue((self.ws / "build" / "app.o").exists())


if __name__ == "__main__":
    unittest.main()
