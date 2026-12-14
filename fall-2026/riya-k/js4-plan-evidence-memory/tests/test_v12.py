"""PLAN.md v1.2 amendments A1 and A2. Written BEFORE the code change (log 03 shows them failing)."""
import unittest

from js4 import claims as C, run as R


class TestA2Sponsorship(unittest.TestCase):
    def test_without_employer_sponsorship_is_no(self):
        t = ("This position requires authorization to work in the United States without employer sponsorship "
             "now or in the future.")
        self.assertEqual(C.sponsorship(t)[0], "says_no_sponsorship")

    def test_clearance_is_not_visa_sponsorship(self):
        t = "A security clearance is not required at the time of hire, and OpenAI will sponsor the clearance process."
        self.assertEqual(C.sponsorship(t)[0], "mentions")

    def test_v11_cases_unchanged(self):
        self.assertEqual(C.sponsorship("Visa sponsorship: We do sponsor visas!")[0], "says_sponsorship")
        self.assertEqual(C.sponsorship("We are unable to sponsor visas.")[0], "says_no_sponsorship")


class TestA1Sample(unittest.TestCase):
    def test_three_gone_two_new(self):
        self.assertEqual(R.lookup_sample([str(i) for i in range(10)], ["a", "b", "c"]), ["0", "1", "2", "a", "b"])

    def test_fill_when_short(self):
        self.assertEqual(R.lookup_sample(["0"], ["a", "b", "c", "d", "e"]), ["0", "a", "b", "c", "d"])
        self.assertEqual(R.lookup_sample(["0", "1", "2", "3", "4", "5"], []), ["0", "1", "2", "3", "4"])


if __name__ == "__main__":
    unittest.main()
