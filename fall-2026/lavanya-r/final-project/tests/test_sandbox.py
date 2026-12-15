"""Runner safety tests, written before checker/sandbox.py exists.

Source of each requirement: Lavanya R's October brief
(../final-project-film/PROJECT-BRIEF.md, section 6): "every step runs only inside a
disposable container with no secrets and no access to my files. The container is
deleted after each run." Section 5 adds: every step records its real exit code.

These tests need a running Docker daemon. Without one they are skipped, and the
skip is printed, so a skipped run is never reported as a pass.
"""
import os
import shutil
import subprocess
import unittest

from checker.sandbox import Sandbox, SandboxError  # does not exist yet: tests come first

IMAGE = "python:3.11-slim"
LABEL = "readme-checker=1"


def docker_up():
    if shutil.which("docker") is None:
        return False
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def containers_with_label():
    out = subprocess.run(
        ["docker", "ps", "-a", "-q", "--filter", f"label={LABEL}"],
        capture_output=True, text=True, check=True,
    ).stdout
    return [line for line in out.splitlines() if line.strip()]


@unittest.skipUnless(docker_up(), "Docker is not running: sandbox tests SKIPPED, not passed")
class SandboxSafety(unittest.TestCase):

    def test_receipt_records_command_and_real_exit_code(self):
        with Sandbox(IMAGE) as box:
            ok = box.run("echo hello", readme_line=12)
            bad = box.run("exit 3", readme_line=13)
        self.assertEqual(ok.command, "echo hello")
        self.assertEqual(ok.readme_line, 12)
        self.assertEqual(ok.exit_code, 0)
        self.assertIn("hello", ok.stdout)
        self.assertEqual(bad.exit_code, 3)
        self.assertFalse(ok.timed_out)

    def test_stderr_is_kept_separately(self):
        with Sandbox(IMAGE) as box:
            r = box.run("echo oops 1>&2; exit 1")
        self.assertIn("oops", r.stderr)
        self.assertEqual(r.exit_code, 1)

    def test_no_access_to_host_files(self):
        with Sandbox(IMAGE) as box:
            mounts = box.inspect()["Mounts"]
            r = box.run(f"ls {os.path.expanduser('~')}")
        self.assertEqual(mounts, [], "no host folder may be mounted")
        self.assertNotEqual(r.exit_code, 0, "the host home folder must not exist inside")

    def test_no_secrets_from_host_environment(self):
        os.environ["README_CHECKER_CANARY"] = "should-never-appear"
        try:
            with Sandbox(IMAGE) as box:
                r = box.run("env")
        finally:
            del os.environ["README_CHECKER_CANARY"]
        self.assertNotIn("should-never-appear", r.stdout)

    def test_no_network_by_default(self):
        with Sandbox(IMAGE) as box:
            self.assertEqual(box.inspect()["HostConfig"]["NetworkMode"], "none")
            r = box.run(
                "python -c \"import urllib.request;"
                "urllib.request.urlopen('http://example.com', timeout=5)\""
            )
        self.assertNotEqual(r.exit_code, 0)

    def test_container_deleted_after_run(self):
        before = set(containers_with_label())
        with Sandbox(IMAGE) as box:
            cid = box.container_id
            self.assertIn(cid[:12], [c[:12] for c in containers_with_label()])
        after = set(containers_with_label())
        self.assertFalse(after - before, "a container was left behind")

    def test_container_deleted_even_when_a_step_raises(self):
        before = set(containers_with_label())
        with self.assertRaises(RuntimeError):
            with Sandbox(IMAGE):
                raise RuntimeError("simulated crash mid-run")
        self.assertFalse(set(containers_with_label()) - before)

    def test_timeout_is_recorded_not_hung(self):
        with Sandbox(IMAGE) as box:
            r = box.run("sleep 30", timeout_s=2)
        self.assertTrue(r.timed_out)
        self.assertNotEqual(r.exit_code, 0)

    def test_later_steps_see_earlier_files_and_directory(self):
        # README steps build on each other: clone, then cd, then install.
        with Sandbox(IMAGE) as box:
            box.run("mkdir -p /work/project && echo x > /work/project/f.txt")
            box.run("cd /work/project")
            r = box.run("pwd && cat f.txt")
        self.assertEqual(r.exit_code, 0)
        self.assertIn("/work/project", r.stdout)

    def test_copy_in_copies_only_the_named_folder(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "README.md"), "w") as f:
                f.write("# x\n")
            with Sandbox(IMAGE) as box:
                box.copy_in(d)
                r = box.run("ls /work")
                mounts = box.inspect()["Mounts"]
        self.assertIn("README.md", r.stdout)
        self.assertEqual(mounts, [], "copying in must not mount the host folder")

    def test_output_is_capped(self):
        with Sandbox(IMAGE) as box:
            r = box.run("python -c \"print('a' * 2_000_000)\"")
        self.assertLessEqual(len(r.stdout), Sandbox.MAX_OUTPUT_CHARS + 200)
        self.assertTrue(r.output_truncated)


class SandboxWithoutDocker(unittest.TestCase):
    def test_missing_image_raises_clear_error(self):
        if not docker_up():
            self.skipTest("Docker is not running")
        with self.assertRaises(SandboxError):
            with Sandbox("readme-checker/no-such-image:never"):
                pass


if __name__ == "__main__":
    unittest.main()
