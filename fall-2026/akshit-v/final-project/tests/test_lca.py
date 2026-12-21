"""TC-12 .. TC-18, TC-49, TC-61: legal-name matching, the R rule, and the LCA extract."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from sponsorscout import lca, mask, names
from tests.helpers import lca_row

NEWEST = "2026-09-30"


def r_for(company, rows, newest=NEWEST):
    return lca.recent_filings(lca.rows_for(company, rows), newest)


class Names(unittest.TestCase):
    def test_TC12_endings_removed(self):
        self.assertTrue(names.same_company("Alder Analytics", "Alder Analytics, Inc."))
        self.assertTrue(names.same_company("Alder Analytics", "Alder Analytics Holdings, LLC"))
        self.assertTrue(names.same_company("Alder", "Alder Co"))

    def test_TC13_only_whole_trailing_words(self):
        self.assertFalse(names.same_company("Alder Analytics", "Alder Analytics Labs Inc"))
        self.assertFalse(names.same_company("Alder", "Alderco Inc"))

    def test_TC61_known_limit_legal_name_adds_a_word(self):
        # Known limit (CASES.md TC-61, reported in §9): exact matching misses "Birch Technologies Corp" for "Birch".
        self.assertEqual(r_for("Birch", [lca_row("Birch Technologies Corp")]), [])


class RecentFiling(unittest.TestCase):
    def test_TC14_only_certified_statuses(self):
        rows = [lca_row("Alder", status=s, case=f"C{i}") for i, s in
                enumerate(["Certified - Withdrawn", "Denied", "Withdrawn"])]
        self.assertEqual([r["CASE_STATUS"] for r in r_for("Alder", rows)], ["Certified - Withdrawn"])

    def test_TC15_only_h1b(self):
        rows = [lca_row("Alder", visa="E-3 Australian"), lca_row("Alder", visa="H-1B1 Chile")]
        self.assertEqual(r_for("Alder", rows), [])

    def test_TC16_window_comes_from_the_data_not_the_clock(self):
        rows = [lca_row("Alder", date="2026-06-30", case="A"), lca_row("Alder", date="2026-06-29", case="B")]
        got = r_for("Alder", rows + [lca_row("Other", date=NEWEST)], newest=lca.newest_date(rows + [lca_row("Other", date=NEWEST)]))
        self.assertEqual([r["CASE_NUMBER"] for r in got], ["A"])
        # the system clock (2027-03-01 in CASES.md) is never read: recent_filings takes only the data's newest date
        self.assertEqual(lca.months_back("2026-09-30", 3), "2026-06-30")

    def test_TC17_fy2025_only_is_not_r(self):
        self.assertEqual(r_for("Alder", [lca_row("Alder", date="2025-08-15")]), [])


def write_xlsx(path, header, rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    ws.append([None] * len(header))      # trailing blank rows, as in the real files
    wb.save(path)


FULL_HEADER = lca.KEEP + ["EMPLOYER_POC_FIRST_NAME", "EMPLOYER_POC_LAST_NAME", "EMPLOYER_POC_EMAIL",
                          "EMPLOYER_POC_PHONE", "AGENT_ATTORNEY_LAST_NAME", "AGENT_ATTORNEY_EMAIL_ADDRESS",
                          "EMPLOYER_PHONE"]


class Extract(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ss-lca-"))
        self.out = self.tmp / "out"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_TC18_missing_visa_class_fails_the_build(self):
        header = [c for c in lca.KEEP if c != "VISA_CLASS"]
        src = self.tmp / "no_visa.xlsx"
        write_xlsx(src, header, [["I-1", "Certified", "2026-08-15", "ALDER", "Data Analyst", "x", "1", "Year", "NY", "NY"]])
        with self.assertRaises(lca.ExtractError):
            lca.build_extract([src], self.out / "extract" / "x.csv", self.out, expected_sha={})
        self.assertFalse((self.out / "extract" / "x.csv").exists())

    def test_TC49_only_the_11_columns_and_a_clean_scan(self):
        src = self.tmp / "full.xlsx"
        row = ["I-200-26227-000001", "Certified", "2026-08-15", "H-1B", "ALDER ANALYTICS, INC.", "Data Analyst",
               "Data Scientists", "85000", "Year", "New York", "NY",
               "Jordan", "Fictional", "jordan.fictional@alder.example", "+1 (212) 555-0147", "Counsel",
               "counsel@lawfirm.example", "212-555-0100"]
        write_xlsx(src, FULL_HEADER, [row])
        m = lca.build_extract([src], self.out / "extract" / "lca.csv", self.out, expected_sha={})
        with open(self.out / "extract" / "lca.csv", encoding="utf-8") as f:
            got = list(csv.reader(f))
        self.assertEqual(got[0], lca.KEEP)
        self.assertEqual(len(got[0]), 11)
        self.assertEqual(m["rows"], 1)
        self.assertEqual(mask.scan_paths([self.out / "extract"]), [])

    def test_extract_refuses_a_file_whose_sha_differs_from_provenance(self):
        src = self.tmp / "LCA_Disclosure_Data_FY2026_Q4.xlsx"
        write_xlsx(src, lca.KEEP, [])
        with self.assertRaises(lca.ExtractError):
            lca.build_extract([src], self.out / "extract" / "x.csv", self.out)


if __name__ == "__main__":
    unittest.main()
