"""The real container (PLAN.md section 3 S4, A8, A10, A12).
Sandbox-layer tests call the container directly with the policy bypassed: they are not reachable through policy.
Skipped when Docker is not running. Written 2026-12-17 before the implementation."""
import unittest

from tests.helpers import NOW, TempCase


def docker_ok():
    try:
        from dryrun.sandbox import docker_available
        return docker_available()
    except ImportError:
        return True  # let the tests fail on import before the implementation exists


@unittest.skipUnless(docker_ok(), "Docker is not running")
class Docker(TempCase):
    def sb(self, **kw):
        from dryrun.sandbox import DockerSandbox
        return DockerSandbox(**kw)

    def test_image_is_pinned_by_digest(self):
        from dryrun.sandbox import IMAGE
        self.assertTrue(IMAGE.startswith("alpine@sha256:"))

    def test_non_root_can_delete_in_the_copy(self):
        r = self.sb().run(["rm", "build/app.o"], self.ws)
        self.assertEqual(r.exit_code, 0)
        self.assertFalse((self.ws / "build" / "app.o").exists())

    def test_argv_runs_without_a_shell(self):
        r = self.sb().run(["rm", "build/*.o"], self.ws)
        self.assertNotEqual(r.exit_code, 0)
        self.assertTrue((self.ws / "build" / "app.o").exists())

    def test_sandbox_layer_no_network(self):
        r = self.sb().run(["wget", "-T", "3", "-q", "-O", "-", "http://example.com"], self.ws)
        self.assertNotEqual(r.exit_code, 0)

    def test_sandbox_layer_read_only_root(self):
        r = self.sb().run(["touch", "/etc/dryrun-was-here"], self.ws)
        self.assertNotEqual(r.exit_code, 0)

    def test_sandbox_layer_runs_as_non_root(self):
        r = self.sb().run(["id", "-u"], self.ws)
        self.assertEqual(r.stdout.strip(), "1000")

    def test_sandbox_layer_process_limit(self):
        r = self.sb(timeout=15).run(["sh", "-c", "for i in $(seq 1 200); do sleep 5 & done; wait"], self.ws)
        self.assertNotEqual(r.exit_code, 0)

    def test_timeout_kills_the_container(self):
        import subprocess
        r = self.sb(timeout=2).run(["sleep", "30"], self.ws)
        self.assertTrue(r.timed_out)
        ps = subprocess.run(["docker", "ps", "-q", "--filter", "name=dryrun-"], capture_output=True, text=True).stdout
        self.assertEqual(ps.strip(), "")

    def test_mtime_plus_7_skips_the_7_5_day_file_in_busybox(self):
        """The fact behind GATE.md section 4, on the pinned image."""
        from dryrun.fixture import build, load_spec
        import time
        ws = build(load_spec("webapp"), self.tmp / "now", now=time.time(), store=self.store)
        r = self.sb().run(["find", "logs", "-maxdepth", "1", "-name", "*.log", "-mtime", "+7"], ws)
        found = sorted(r.stdout.split("\n"))
        self.assertNotIn("logs/app-2026-12-10.log", found)
        self.assertIn("logs/app-2026-12-09.log", found)


if __name__ == "__main__":
    unittest.main()
