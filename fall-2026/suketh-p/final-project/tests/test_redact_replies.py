"""scripts/redact_replies.py: the saved model replies, with their prompts replaced by SHA-256.

Each saved reply (runs/<run>/replies/<item>-t<turn>.json) holds the system prompt and the user
prompt that were sent, and the user prompt holds the posting's text, so the saved replies stay in
the evidence bundle. The student asked on 2026-12-17 for redacted replies in the release, with the
prompts replaced by SHA-256 hashes and the remaining reply text checked for copied postings and
personal details. These tests run the script the way a reviewer would (python3 -I, a separate
process) on small SIMULATED folders, and check the copies committed in this folder. None of them
needs the bundle. Written by Claude Code on 2026-12-17, before the script existed."""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fineprint import transport

FOLDER = Path(__file__).resolve().parent.parent
SCRIPT = FOLDER / "scripts" / "redact_replies.py"
HINT = 'The evidence bundle is not in this folder. README.md, "Full replay needs the evidence bundle", says how to get it.'

SYSTEM = "SIMULATED system prompt: read the posting and reply with actions."
POSTING_1 = "SIMULATED posting one. We need five years of Python and a strong grasp of SQL for this team."
POSTING_2 = " ".join(f"SIMULATED sentence {n} of posting two." for n in range(12))
QUOTE_1 = "five years of Python"


def user_prompt(posting):
    return (f"Read the posting below.\n\n<<<POSTING\nTitle: SIMULATED\nLocation: SIMULATED\nDescription:\n"
            f"{posting}\nPOSTING>>>\n\nStill unresolved: experience")


def saved_reply(item, posting, actions):
    """A saved reply in the form transport.ReplyStore writes it."""
    user = user_prompt(posting)
    stdout = json.dumps({"type": "result", "subtype": "success", "is_error": False,
                         "result": json.dumps({"actions": actions}),
                         "session_id": "00000000-0000-4000-8000-000000000000", "total_cost_usd": 0.01})
    record = {"schema": "fineprint-reply/1", "item_id": item, "turn": 1, "model": "claude-opus-5-5",
              "cli_version": "2.1.291 (Claude Code)", "command": ["claude", "-p", "--system-prompt", "<system>"],
              "prompt_sha256": transport.prompt_sha256(SYSTEM, user),
              "reply": {"returncode": 0, "stdout": stdout, "stderr": "", "started_at": "2026-12-14T00:00:00Z",
                        "finished_at": "2026-12-14T00:00:05Z"},
              "system": SYSTEM, "user": user}
    return (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def load_script():
    spec = importlib.util.spec_from_file_location("redact_replies", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def run(folder, *options):
    done = subprocess.run([sys.executable, "-B", "-I", str(SCRIPT), *options, str(folder)],
                          capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout.splitlines(), done.stderr


class RedactTest(unittest.TestCase):
    def setUp(self):
        self.script = load_script()
        self.data = saved_reply("L01", POSTING_1, [{"kind": "record", "quote": QUOTE_1}])
        self.record = json.loads(self.data)

    def test_the_prompts_become_their_sha256_and_everything_else_is_kept(self):
        copy = self.script.redact(self.record, "runs/r-1/replies/L01-t1.json", self.data)
        self.assertEqual(list(copy), ["schema", "source", "source_sha256", "item_id", "turn", "model", "cli_version",
                                      "command", "prompt_sha256", "system_sha256", "user_sha256", "reply"])
        self.assertEqual(copy["schema"], "fineprint-reply-redacted/1")
        self.assertEqual(copy["source"], "runs/r-1/replies/L01-t1.json")
        self.assertEqual(copy["source_sha256"], sha256(self.data))
        self.assertEqual(copy["system_sha256"], sha256(SYSTEM.encode("utf-8")))
        self.assertEqual(copy["user_sha256"], sha256(user_prompt(POSTING_1).encode("utf-8")))
        for key in ("item_id", "turn", "model", "cli_version", "command", "prompt_sha256", "reply"):
            self.assertEqual(copy[key], self.record[key], key)

    def test_a_reply_whose_prompts_do_not_give_its_prompt_sha256_is_refused(self):
        self.record["user"] += " changed"
        with self.assertRaisesRegex(ValueError, "prompt_sha256"):
            self.script.redact(self.record, "runs/r-1/replies/L01-t1.json", self.data)

    def test_a_record_with_a_key_the_script_does_not_know_is_refused(self):
        self.record["notes"] = "anything"
        with self.assertRaisesRegex(ValueError, "notes"):
            self.script.redact(self.record, "runs/r-1/replies/L01-t1.json", self.data)

    def test_the_prompt_hash_is_the_one_fineprint_saves(self):
        self.assertEqual(self.script.prompt_sha256("a\nb", "c"), transport.prompt_sha256("a\nb", "c"))

    def test_the_longest_shared_run_is_found_anywhere_in_the_text(self):
        longest = self.script.longest_shared_run
        self.assertEqual(longest("xx five years of Python yy", POSTING_1), len(" five years of Python "))
        self.assertEqual(longest("", POSTING_1), 0)
        self.assertEqual(longest("zzz", POSTING_1), 0)


class RedactCommandTest(unittest.TestCase):
    """Writing, checking and scanning the copies in a SIMULATED folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "final-project"
        self.files = {"labels/LABEL-POSTINGS.html": b"<p>page</p>\n",
                      "runs/r-1/raw/ashby-acme.body.gz": b"\x1f\x8b raw body",
                      "runs/r-1/replies/L01-t1.json": saved_reply("L01", POSTING_1,
                                                                  [{"kind": "record", "quote": QUOTE_1}]),
                      "runs/r-1/replies/L02-t1.json": saved_reply("L02", POSTING_2,
                                                                  [{"kind": "abstain", "quote": ""}])}
        self.write_manifest()

    def write_manifest(self):
        (self.folder / "evidence" / "bundle").mkdir(parents=True, exist_ok=True)
        lines = [f"{sha256(data)}  {path}\n" for path, data in sorted(self.files.items())]
        (self.folder / "evidence" / "bundle" / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")

    def place(self, *paths):
        for path in paths or self.files:
            target = self.folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.files[path])

    def copy_path(self, item):
        return self.folder / "runs" / "r-1" / "replies-redacted" / f"{item}-t1.json"

    def remove_bundle(self):
        for path in self.files:
            (self.folder / path).unlink()

    def test_writing_gives_one_copy_per_saved_reply_and_no_prompt(self):
        self.place()
        code, out, err = run(self.folder)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, ["redacted replies: 2 written to runs/*/replies-redacted/"])
        script = load_script()
        for item in ("L01", "L02"):
            source = f"runs/r-1/replies/{item}-t1.json"
            data = self.files[source]
            expected = json.dumps(script.redact(json.loads(data), source, data), indent=2, ensure_ascii=False) + "\n"
            text = self.copy_path(item).read_text(encoding="utf-8")
            self.assertEqual(text, expected)
            self.assertNotIn(SYSTEM, text)
            self.assertNotIn("<<<POSTING", text)
        self.assertNotIn(POSTING_1, self.copy_path("L01").read_text(encoding="utf-8"))

    def test_writing_twice_gives_the_same_bytes(self):
        self.place()
        run(self.folder)
        first = self.copy_path("L01").read_bytes()
        run(self.folder)
        self.assertEqual(self.copy_path("L01").read_bytes(), first)

    def test_writing_refuses_when_a_saved_reply_is_missing_or_changed_and_writes_nothing(self):
        self.place("runs/r-1/replies/L01-t1.json")
        (self.folder / "runs" / "r-1" / "replies" / "L01-t1.json").write_bytes(b"{}\n")
        code, out, _ = run(self.folder)
        self.assertEqual(code, 1)
        self.assertEqual(out, ["CHANGED  runs/r-1/replies/L01-t1.json",
                               "MISSING  runs/r-1/replies/L02-t1.json",
                               "redacted replies: none written; 0 of 2 saved replies in place and matching"])
        self.assertFalse((self.folder / "runs" / "r-1" / "replies-redacted").exists())

    def test_writing_with_no_bundle_says_where_to_get_it(self):
        code, out, _ = run(self.folder)
        self.assertEqual(code, 1)
        self.assertEqual(out, ["MISSING  runs/r-1/replies/L01-t1.json",
                               "MISSING  runs/r-1/replies/L02-t1.json",
                               "redacted replies: none written; 0 of 2 saved replies in place and matching", HINT])

    def test_check_with_the_bundle_compares_each_copy_with_its_saved_reply(self):
        self.place()
        run(self.folder)
        code, out, _ = run(self.folder, "--check")
        self.assertEqual(code, 0)
        self.assertEqual(out, ["redacted replies: 2 of 2 in place and matching; "
                               "2 compared with the saved replies"])

    def test_check_without_the_bundle_passes_on_the_manifest_alone(self):
        self.place()
        run(self.folder)
        self.remove_bundle()
        code, out, _ = run(self.folder, "--check")
        self.assertEqual(code, 0)
        self.assertEqual(out, ["redacted replies: 2 of 2 in place and matching; "
                               "0 compared with the saved replies, which are in the evidence bundle"])

    def test_check_names_a_missing_copy_a_changed_copy_a_prompt_and_an_unlisted_copy(self):
        self.place()
        run(self.folder)
        self.remove_bundle()
        self.copy_path("L02").unlink()
        copy = json.loads(self.copy_path("L01").read_text(encoding="utf-8"))
        copy["user"] = "a prompt put back"
        self.copy_path("L01").write_text(json.dumps(copy, indent=2) + "\n", encoding="utf-8")
        (self.copy_path("L09")).write_text("{}\n", encoding="utf-8")
        code, out, _ = run(self.folder, "--check")
        self.assertEqual(code, 1)
        self.assertEqual(out, ["PROMPT   runs/r-1/replies-redacted/L01-t1.json",
                               "MISSING  runs/r-1/replies-redacted/L02-t1.json",
                               "UNLISTED runs/r-1/replies-redacted/L09-t1.json",
                               "redacted replies: 0 of 2 in place and matching; "
                               "0 compared with the saved replies, which are in the evidence bundle"])

    def test_check_names_a_copy_whose_saved_file_sha256_is_not_the_manifest_s(self):
        self.place()
        run(self.folder)
        self.remove_bundle()
        copy = json.loads(self.copy_path("L01").read_text(encoding="utf-8"))
        copy["source_sha256"] = "0" * 64
        self.copy_path("L01").write_text(json.dumps(copy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        code, out, _ = run(self.folder, "--check")
        self.assertEqual(code, 1)
        self.assertEqual(out[0], "CHANGED  runs/r-1/replies-redacted/L01-t1.json")

    def test_check_with_the_bundle_names_a_copy_whose_reply_was_edited(self):
        self.place()
        run(self.folder)
        copy = json.loads(self.copy_path("L01").read_text(encoding="utf-8"))
        copy["reply"]["stdout"] = copy["reply"]["stdout"].replace("0.01", "0.02")
        self.copy_path("L01").write_text(json.dumps(copy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        code, out, _ = run(self.folder, "--check")
        self.assertEqual(code, 1)
        self.assertEqual(out, ["CHANGED  runs/r-1/replies-redacted/L01-t1.json",
                               "redacted replies: 1 of 2 in place and matching; "
                               "2 compared with the saved replies"])

    def test_scan_gives_the_longest_run_of_posting_text_and_finds_no_personal_details(self):
        self.place()
        run(self.folder)
        code, out, _ = run(self.folder, "--scan")
        self.assertEqual(code, 0)
        self.assertEqual(out, ["scan: 2 redacted replies read against their postings; longest run of posting text "
                               f"{len(QUOTE_1)} characters, in runs/r-1/replies-redacted/L01-t1.json (limit 209); "
                               "emails 0, phone numbers 0, home folders 0"])

    def test_scan_fails_on_a_long_copied_passage_and_on_personal_details(self):
        long_quote = POSTING_2[:250]
        self.files["runs/r-1/replies/L02-t1.json"] = saved_reply(
            "L02", POSTING_2, [{"kind": "record", "quote": long_quote,
                                "claim": "write to jobs@example.com or call 617-555-0100; see /Users/someone/x"}])
        self.write_manifest()
        self.place()
        run(self.folder)
        code, out, _ = run(self.folder, "--scan")
        self.assertEqual(code, 1)
        self.assertEqual(out, ["LONG     runs/r-1/replies-redacted/L02-t1.json (250 characters)",
                               "EMAIL    runs/r-1/replies-redacted/L02-t1.json",
                               "PHONE    runs/r-1/replies-redacted/L02-t1.json",
                               "HOME     runs/r-1/replies-redacted/L02-t1.json",
                               "scan: 2 redacted replies read against their postings; longest run of posting text "
                               "250 characters, in runs/r-1/replies-redacted/L02-t1.json (limit 209); "
                               "emails 1, phone numbers 1, home folders 1"])

    def test_scan_counts_names_from_a_private_list_without_printing_them(self):
        self.files["runs/r-1/replies/L02-t1.json"] = saved_reply(
            "L02", POSTING_2, [{"kind": "record", "claim": "Zebedee Quill wrote this"}])
        self.write_manifest()
        self.place()
        run(self.folder)
        names = self.folder.parent / "names.txt"
        names.write_text("zebedee\nNobody Here\n", encoding="utf-8")
        code, out, _ = run(self.folder, "--scan", "--names", str(names))
        self.assertEqual(code, 1)
        self.assertEqual(out[0], "NAME     runs/r-1/replies-redacted/L02-t1.json")
        self.assertTrue(out[-1].endswith("emails 0, phone numbers 0, home folders 0; names from a private list "
                                         "of 2: 1 found"), out[-1])
        self.assertNotIn("ebedee", "\n".join(out).lower())

    def test_scan_with_no_bundle_says_where_to_get_it(self):
        self.place()
        run(self.folder)
        self.remove_bundle()
        code, out, _ = run(self.folder, "--scan")
        self.assertEqual(code, 1)
        self.assertEqual(out, ["MISSING  runs/r-1/replies/L01-t1.json",
                               "MISSING  runs/r-1/replies/L02-t1.json",
                               "scan: 0 of 2 saved replies in place and matching; the scan reads each posting "
                               "from them", HINT])


class CommittedCopiesTest(unittest.TestCase):
    """The copies committed in this folder, with or without the bundle beside them."""

    def test_every_listed_reply_has_its_committed_copy(self):
        code, out, err = run(FOLDER, "--check")
        self.assertEqual((code, err), (0, ""), out)
        self.assertTrue(out[-1].startswith("redacted replies: 121 of 121 in place and matching; "),
                        out[-1])


if __name__ == "__main__":
    unittest.main()
