"""The claim graph: a sentence in README's Final report that no claim row recomputes is an orphan."""
import unittest

from js5 import claims

README = """# x

## Final report

Each sentence below is a claim.

- Day 5 ran LIVE on 2026-12-12 and collected 905 postings from 8 boards.
- Every shortlisted job is live.

**What these do not say.** nothing
"""


class OrphanTests(unittest.TestCase):
    def test_a_sentence_with_no_claim_row_is_an_orphan(self):
        self.assertEqual(claims.orphans(README), ["Every shortlisted job is live."])

    @unittest.skipUnless(claims.os.path.exists(claims.os.path.join(claims.B, "README.md")),
                         "README.md is not in this copy (tests/run_mutants.py copies code folders only)")
    def test_the_real_readme_has_no_orphans(self):
        with open(claims.os.path.join(claims.B, "README.md"), encoding="utf-8") as f:
            self.assertEqual(claims.orphans(f.read()), [])


if __name__ == "__main__":
    unittest.main()
