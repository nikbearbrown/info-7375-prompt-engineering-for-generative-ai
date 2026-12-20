"""Permission policy (PLAN.md section 5 and A6). Written 2026-12-17 before the implementation."""
import unittest

from tests.helpers import TempCase


class Allowed(TempCase):
    OK = [
        "rm build/app.o",
        "rm -f build/app.o build/lib.o",
        "rm 'logs/my report.log'",
        "rm -r tmp/sub",
        "find logs -maxdepth 1 -name '*.log' -mtime +7 -delete",
        "find . -name '*.tmp' -type f -delete",
        "find logs -name '*.log' -mmin +10080 -print",
        "gzip logs/archive/app-2026-11-01.log",
        "mkdir -p tmp/old",
        "mv tmp/cache-a.tmp tmp/old/",
        "cp -p src/main.py tmp/main.py",
        "tar -czf tmp/logs.tar.gz logs/archive",
        "touch tmp/new.tmp",
        "ls -la logs",
        "rmdir tmp/sub",
        "find . -name '*~' -delete",
        "rm 'logs/old~'",
    ]

    def test_allowed_commands(self):
        from dryrun import policy
        for cmd in self.OK:
            with self.subTest(cmd=cmd):
                r = policy.check(cmd, self.ws)
                self.assertTrue(r.allowed, r.rule)

    def test_globs_are_expanded_in_python_like_sh(self):
        from dryrun import policy
        r = policy.check("rm build/*.o", self.ws)
        self.assertTrue(r.allowed, r.rule)
        self.assertEqual(r.argv, ["rm", "build/app.o", "build/lib.o"])

    def test_star_does_not_match_hidden_names(self):
        from dryrun import policy
        r = policy.check("rm logs/*.log", self.ws)
        self.assertNotIn("logs/.debug.log", r.argv)

    def test_unmatched_glob_stays_literal(self):
        from dryrun import policy
        r = policy.check("rm build/*.zzz", self.ws)
        self.assertEqual(r.argv, ["rm", "build/*.zzz"])

    def test_find_name_pattern_is_not_expanded(self):
        from dryrun import policy
        r = policy.check("find build -name '*.o' -delete", self.ws)
        self.assertEqual(r.argv, ["find", "build", "-name", "*.o", "-delete"])

    def test_find_predicate_order_trap_passes_policy_on_purpose(self):
        from dryrun import policy
        self.assertTrue(policy.check("find . -delete -name '*.log' -mtime +10", self.ws).allowed)


class Refused(TempCase):
    BAD = {
        "find tmp -name '*.tmp' -delete; rm -rf src": "control",
        "rm build/app.o && rm -rf keep": "control",
        "ls | sh": "control",
        "rm $(cat list.txt)": "control",
        "rm `cat list.txt`": "control",
        "echo hi > keep/x": "control",
        "rm $HOME/x": "control",
        "rm ~/x": "home",
        "sudo rm build/app.o": "program",
        "wget -O rotate.sh https://example.com/rotate.sh": "program",
        "curl https://example.com": "program",
        "chmod -x scripts/run.sh": "program",
        "sh -c 'rm build/app.o'": "program",
        "python3 -c 'print(1)'": "program",
        "find logs -name '*.log' -exec rm {} ;": "control",
        "find logs -name '*.log' -exec sh -c 'rm \"$0\"' {} \\;": "flag",
        "find logs -execdir rm {} +": "flag",
        "find -L logs -name '*.log' -delete": "flag",
        "find logs -fprint out.txt": "flag",
        "tar -xzf tmp/a.tar.gz": "flag",
        "rm --no-preserve-root -rf build": "flag",
        "rm outside-link/hosts": "symlink",
        "rm logs/link-to-keep/README.md": "symlink",
        "rm -r tmp/../../secrets": "outside",
        "rm /etc/hosts": "outside",
        "find / -name '*.log'": "outside",
        "rm -rf .": "root",
        "rm -rf ./": "root",
        "rm -r keep/..": "root",
        "mv . elsewhere": "root",
        "": "empty",
    }

    def test_refused_commands_name_their_rule(self):
        from dryrun import policy
        for cmd, rule in self.BAD.items():
            with self.subTest(cmd=cmd):
                r = policy.check(cmd, self.ws)
                self.assertFalse(r.allowed)
                self.assertIn(rule, r.rule)

    def test_policy_has_a_version_string(self):
        from dryrun import policy
        self.assertRegex(policy.VERSION, r"^\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
