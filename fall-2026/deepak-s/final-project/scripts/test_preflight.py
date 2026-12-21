"""Tests for scripts/preflight.py's decisions. Run: python3 -m unittest -v scripts/test_preflight.py

The checks that ask the machine (lsof, openssl, gh, git, the API) are run by make preflight
itself; these cover what each answer is judged to mean."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight as pf

# Built from parts so this file does not itself hold an assignment the secret check refuses.
SET = pf.KEY_NAME + "="


class KeyLineTest(unittest.TestCase):
    def test_a_value_counts_with_quotes_spaces_or_export(self) -> None:
        for text in (SET + "abc", f'{SET}"abc"', f"export {SET}abc", "OTHER=1\n" + pf.KEY_NAME + " = abc\n"):
            self.assertTrue(pf.key_line_set(text), text)

    def test_an_empty_value_or_another_name_does_not(self) -> None:
        for text in ("", SET, SET + '""', SET + "   ", "#" + SET + "abc", "OTHER_" + SET + "abc"):
            self.assertFalse(pf.key_line_set(text), text)


class CertTest(unittest.TestCase):
    def test_names_and_addresses_come_from_the_san_line(self) -> None:
        text = ("X509v3 Subject Alternative Name: \n"
                "    DNS:Mac.local, DNS:localhost, IP Address:10.0.0.23, IP Address:127.0.0.1, IP Address:0:0:0:0:0:0:0:1\n")
        names = pf.cert_names(text)
        self.assertLessEqual({"Mac.local", "localhost", "10.0.0.23", "127.0.0.1"}, names)
        self.assertNotIn("192.168.1.11", names)


class PortTest(unittest.TestCase):
    def test_free_or_the_right_server_is_ok(self) -> None:
        self.assertTrue(pf.port_ok(8000, None))
        self.assertTrue(pf.port_ok(8000, ("Python", "1")))
        self.assertTrue(pf.port_ok(5173, ("node", "2")))
        self.assertTrue(pf.port_ok(8443, ("python3.11", "3")))

    def test_anything_else_on_a_demo_port_fails(self) -> None:
        self.assertFalse(pf.port_ok(5173, ("Python", "1")))
        self.assertFalse(pf.port_ok(8000, ("ControlCenter", "4")))


class FigureTest(unittest.TestCase):
    def test_a_published_sheet_with_regions_is_ok(self) -> None:
        ok, detail = pf.figure_detail(200, json.dumps({"regions": [{}, {}]}).encode())
        self.assertEqual((ok, detail), (True, "2 regions"))

    def test_an_error_no_json_or_no_regions_fails(self) -> None:
        self.assertFalse(pf.figure_detail(404, b'{"error": "not_published"}')[0])
        self.assertFalse(pf.figure_detail(0, b"connection refused")[0])
        self.assertFalse(pf.figure_detail(200, b"<html>")[0])
        self.assertFalse(pf.figure_detail(200, b"[]")[0])
        self.assertFalse(pf.figure_detail(200, b'{"regions": []}')[0])


class CreditsTest(unittest.TestCase):
    def test_enough_left_is_ok_and_too_little_fails(self) -> None:
        self.assertEqual(pf.credits_left(5.308, 150), (True, "$144.69 of $150 left (spent $5.31)"))
        self.assertFalse(pf.credits_left(145.0, 150)[0])


class LogTest(unittest.TestCase):
    def test_the_log_names_the_command_and_commit_and_is_redacted(self) -> None:
        import redact  # noqa: PLC0415

        mac = redact.Machine("/Users/me", ("Mac-Pro",), ("10.0.0.23",))
        output = "OK    phone certificate: for 10.0.0.23, Mac-Pro.local\nOK    key file: /Users/me/x\n"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(redact, "machine", return_value=mac):
            path = Path(tmp) / "raw" / "2026-12-19-abc1234-preflight.txt"
            pf.write_log(path, "2026-12-19", "abc1234", ["--log"], output)
            log = path.read_text("utf-8").splitlines()
        self.assertEqual(log[0], redact.header("2026-12-19"))
        self.assertEqual(log[1], "$ python3 scripts/preflight.py --log   (at abc1234, 2026-12-19)")
        self.assertEqual(log[2:], ["OK    phone certificate: for <LAN address>, <host name>.local",
                                   "OK    key file: ~/x"])

    def test_with_log_the_terminal_gets_every_line_and_the_log_a_redacted_copy(self) -> None:
        import final_verify  # noqa: PLC0415
        import redact  # noqa: PLC0415

        mac = redact.Machine("/Users/me", ("Mac-Pro",), ("10.0.0.23",))

        def checks(live: bool) -> int:
            print("OK    phone certificate: for 10.0.0.23, Mac-Pro.local", flush=True)
            return 1

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(redact, "machine", return_value=mac), \
                mock.patch.object(final_verify, "RAW", Path(tmp)), \
                mock.patch.object(final_verify, "revision", return_value="abc1234"), \
                mock.patch.object(pf, "run_checks", side_effect=checks), \
                mock.patch.object(pf, "REPO", Path(tmp).parent), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as terminal:
            self.assertEqual(pf.main(["--log"]), 1)
            logs = list(Path(tmp).glob("*-abc1234-preflight.txt"))
            self.assertEqual(len(logs), 1)
            text = logs[0].read_text("utf-8")
        self.assertIn("for 10.0.0.23, Mac-Pro.local", terminal.getvalue())
        self.assertIn("for <LAN address>, <host name>.local", text)
        self.assertNotIn("10.0.0.23", text)
        self.assertNotIn("Mac-Pro", text)


if __name__ == "__main__":
    unittest.main()
