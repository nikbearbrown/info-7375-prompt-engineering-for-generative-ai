#!/usr/bin/env python3
"""Run gate commands against a throwaway copy of the evidence tree.

Why this exists
---------------
``agent/gate.py`` appends to ``evidence/approvals/gate-log.jsonl`` on every
``show``, ``approve`` and ``release``.  That is correct: an append-only record
of what was asked of the gate and what the gate answered is the whole point.

The problem is who is asking.  On 2026-12-19 an automated pass ran the
README's gate walkthrough against the real evidence tree to check that the
commands and exit codes the README claims are the ones you get.  Seven entries
landed in the committed log -- three ``show``, four ``refused`` -- written by a
tool, in real time, by the same binary a person uses.  Nothing in the bytes
distinguishes them from a reviewer.  They are preserved and annotated by hand
in ``evidence/approvals/gate-log-provenance.json`` (C-025), because the log is
append-only and tidying it would make it worthless.  But it must not happen
twice.

``agent/gate.py`` cannot be fixed to prevent it.  Its public functions all take
``root=``, but ``main()`` does not thread one through -- it uses
``PROJECT_ROOT``, computed from the module's own location.  ``agent/gate.py``
is inside ``freeze-1-2026-12-18``; editing it would change the fingerprint that
every report in the packet shares.

So the sandbox works with that, not against it.  ``PROJECT_ROOT`` is
``dirname(dirname(abspath(agent/gate.py)))``.  Stand up a temporary directory
holding a symlink to ``agent/`` and a real, writable copy of the evidence the
gate touches, and ``PROJECT_ROOT`` resolves to the temporary directory.  The
gate behaves normally and logs normally -- into the copy.

This is for *verification*.  A person reviewing a real proposal should run the
real ``python3 -m agent.gate`` against the real tree; that is what the log is
for.  The rule is narrow and it is the one Ashwin set on 2026-12-19:
automated walkthroughs operate on isolated temporary copies, and automated
verification never again modifies the submission's audit history.

Usage
-----
    python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
    python3 scripts/gate_sandbox.py evidence demo-integration
    python3 scripts/gate_sandbox.py --keep show demo-integration

Exit code is the gate's own CONTRACT 3.5 code, so this is a drop-in for the
real CLI in any script that checks exit codes.  It is ``5`` -- outside the
contract's range, deliberately -- if the real log changed, which must never
happen and is checked byte for byte on the way out.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE_LOG = os.path.join("evidence", "approvals", "gate-log.jsonl")

#: Not a CONTRACT 3.5 code.  The contract describes what the gate says about a
#: proposal; this says the harness around it broke its own promise.
EXIT_TREE_MUTATED = 5

#: Code the gate needs on the import path.  Symlinked, never copied: a copy
#: could drift from the frozen original and then the sandbox would be testing
#: something other than what ships.
CODE = ("agent", "eval", "contracts", "faults")

#: Evidence the gate reads or writes.  Copied for real, because the point is
#: that writes land here.
EVIDENCE = (
    os.path.join("evidence", "runs"),
    os.path.join("evidence", "approvals"),
)


def _sha256(path):
    if not os.path.exists(path):
        return "absent"
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _build(sandbox, run_id):
    """Populate ``sandbox`` so PROJECT_ROOT resolves to it."""
    for name in CODE:
        source = os.path.join(ROOT, name)
        if os.path.exists(source):
            os.symlink(source, os.path.join(sandbox, name))

    for relative in EVIDENCE:
        source = os.path.join(ROOT, relative)
        if not os.path.isdir(source):
            continue
        target = os.path.join(sandbox, relative)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if relative.endswith("runs") and run_id:
            # 61 run folders is 11 MB and the gate reads one.  Copy that one.
            os.makedirs(target, exist_ok=True)
            one = os.path.join(source, run_id)
            if os.path.isdir(one):
                shutil.copytree(one, os.path.join(target, run_id))
        else:
            shutil.copytree(source, target)


class _Parser(argparse.ArgumentParser):
    """Exit 3 on a usage error, as the real gate does.

    argparse exits 2, and 2 is the gate's EXIT_REFUSED. A wrapper that reports
    its own typo with the same code the gate uses for "the gate said no" would
    make the README's exit-code table unreadable, which is what the wrapper is
    for. ``agent/gate.py`` returns EXIT_NOT_READY for a usage error; so does
    this.
    """

    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("%s: error: %s\n" % (self.prog, message))
        raise SystemExit(3)


def main(argv=None):
    parser = _Parser(
        description="Run a gate command against a throwaway copy of the evidence tree.",
    )
    parser.add_argument("command", choices=("show", "evidence", "approve", "release"))
    parser.add_argument("run_id")
    parser.add_argument(
        "--keep",
        action="store_true",
        help="leave the sandbox on disk and print its path, to inspect what was written",
    )
    parser.add_argument(
        "--quiet", action="store_true", help="only the gate's own output",
    )
    args = parser.parse_args(argv)

    real_log = os.path.join(ROOT, GATE_LOG)
    before = _sha256(real_log)

    sandbox = tempfile.mkdtemp(prefix="tracecase-gate-sandbox-")
    try:
        _build(sandbox, args.run_id)

        if not args.quiet:
            sys.stderr.write(
                "sandbox: %s\n  the real gate log is NOT the one being written\n\n"
                % sandbox
            )

        environment = dict(os.environ)
        environment["PYTHONPATH"] = sandbox + os.pathsep + environment.get("PYTHONPATH", "")
        completed = subprocess.run(
            [sys.executable, "-m", "agent.gate", args.command, args.run_id],
            cwd=sandbox,
            env=environment,
            capture_output=True,
            text=True,
        )
        sys.stdout.write(completed.stdout)
        sys.stderr.write(completed.stderr)

        if not args.quiet:
            sandbox_log = os.path.join(sandbox, GATE_LOG)
            written = 0
            if os.path.exists(sandbox_log):
                with open(sandbox_log) as handle:
                    written = sum(1 for line in handle if line.strip())
            with open(real_log) as handle:
                real_lines = sum(1 for line in handle if line.strip())
            sys.stderr.write(
                "\ngate log: %d entries in the sandbox, %d in the real tree "
                "(%+d written here, 0 written there)\n"
                % (written, real_lines, written - real_lines)
            )

        exit_code = completed.returncode
    finally:
        if args.keep:
            sys.stderr.write("sandbox kept: %s\n" % sandbox)
        else:
            shutil.rmtree(sandbox, ignore_errors=True)

    after = _sha256(real_log)
    if before != after:
        sys.stderr.write(
            "\nFAILED: the real gate log changed during a sandboxed run.\n"
            "  before %s\n  after  %s\n"
            "This is the exact thing the sandbox exists to prevent. Do not\n"
            "delete the new entries -- the log is append-only. Record them in\n"
            "evidence/approvals/gate-log-provenance.json and find out how the\n"
            "sandbox leaked.\n" % (before, after)
        )
        return EXIT_TREE_MUTATED

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
