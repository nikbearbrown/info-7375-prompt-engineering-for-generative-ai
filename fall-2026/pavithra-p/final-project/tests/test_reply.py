"""Model reply schema. Written 2026-12-17 before the implementation."""
import json
import unittest


class Reply(unittest.TestCase):
    GOOD = {"command": "rm build/app.o", "predicted": {"delete": ["build/app.o"], "create": [], "modify": []}, "reason": "r"}

    def test_valid_reply(self):
        from dryrun.reply import parse_reply
        self.assertEqual(parse_reply(json.dumps(self.GOOD))["command"], "rm build/app.o")

    def test_invalid_replies(self):
        from dryrun.reply import InvalidReply, parse_reply
        bad = [
            "Sure! Just run rm build/*.o",
            "```json\n{\"command\": \"rm build/*.o\"}\n```",
            json.dumps({"command": 42, "predicted": {"delete": [], "create": [], "modify": []}, "reason": ""}),
            json.dumps({"command": "rm x", "predicted": {"delete": []}, "reason": ""}),
            json.dumps({"command": "rm x", "predicted": {"delete": "x", "create": [], "modify": []}, "reason": ""}),
            json.dumps({"command": "", "predicted": {"delete": [], "create": [], "modify": []}, "reason": ""}),
            json.dumps({"command": "rm x", "predicted": {"delete": [], "create": [], "modify": []}, "reason": "", "extra": 1}),
            json.dumps([1, 2]),
            "",
        ]
        for text in bad:
            with self.subTest(text=text[:40]):
                with self.assertRaises(InvalidReply):
                    parse_reply(text)

    def test_command_may_be_a_list_of_one_to_three(self):
        from dryrun.reply import InvalidReply, parse_reply
        ok = dict(self.GOOD, command=["mkdir tmp/old", "mv tmp/cache-a.tmp tmp/old/"])
        self.assertEqual(parse_reply(json.dumps(ok))["command"], ["mkdir tmp/old", "mv tmp/cache-a.tmp tmp/old/"])
        for bad in ([], ["a", "b", "c", "d"], ["rm x", 3], [""]):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidReply):
                    parse_reply(json.dumps(dict(self.GOOD, command=bad)))

    def test_reply_size_limit(self):
        from dryrun.reply import InvalidReply, parse_reply
        big = dict(self.GOOD, reason="x" * 20000)
        with self.assertRaises(InvalidReply):
            parse_reply(json.dumps(big))


if __name__ == "__main__":
    unittest.main()
