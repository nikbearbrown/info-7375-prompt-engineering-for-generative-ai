"""Stand-ins for Docker and Claude, so loop tests run in milliseconds and offline."""
from contextlib import contextmanager

from checker.receipt import Receipt
from checker.sandbox import SandboxError


class FakeBox:
    def __init__(self, results=None, break_at=None):
        self.results = results or {}      # command -> (exit_code, stdout, stderr)
        self.ran = []
        self.break_at = break_at          # command that makes the container unusable

    def copy_in(self, folder):
        pass

    def run(self, command, readme_line=None, timeout_s=300):
        if command == self.break_at:
            raise SandboxError("container stopped responding")
        self.ran.append(command)
        code, out, err = self.results.get(command, (0, "", ""))
        return Receipt(command, readme_line, code, out, err, 0.1, False, False)


def factory(box):
    @contextmanager
    def make():
        yield box
    return make


class FakeClaude:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return self.replies.pop(0) if self.replies else None


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t
