"""The documentation corpus behind search_docs (step 8): built from the TLC PDFs downloaded by hand and from the installed
pandera's own docstrings. Written before build_docs.py.
"""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDX = ROOT / "docs_index"


def chunks(table):
    return json.loads((IDX / table / "chunks.json").read_text())


class TestCorpus(unittest.TestCase):
    def test_every_passage_has_a_unique_id_a_source_and_text(self):
        for table in ("yellow", "green"):
            c = chunks(table)
            ids = [x["id"] for x in c]
            self.assertEqual(len(ids), len(set(ids)), table)
            self.assertTrue(all(x["source"] and x["text"].strip() for x in c), table)

    def test_each_used_column_has_its_dictionary_passage(self):
        for table, p in (("yellow", "tpep"), ("green", "lpep")):
            ids = {x["id"] for x in chunks(table)}
            for col in (f"{p}_pickup_datetime", f"{p}_dropoff_datetime", "passenger_count", "trip_distance",
                        "fare_amount", "payment_type"):
                self.assertIn(f"{table}-dd-{col.lower()}", ids)

    def test_a_dictionary_passage_says_what_the_pdf_says(self):
        by = {x["id"]: x["text"] for x in chunks("yellow")}
        self.assertIn("elapsed trip distance in miles", by["yellow-dd-trip_distance"])
        self.assertIn("time-and-distance fare", by["yellow-dd-fare_amount"])

    def test_the_yellow_corpus_has_no_green_dictionary_and_both_share_the_guide_and_pandera(self):
        y, g = {x["id"] for x in chunks("yellow")}, {x["id"] for x in chunks("green")}
        self.assertFalse(any(i.startswith("green-dd-") for i in y))
        for i in ("pandera-greater_than_or_equal_to", "pandera-in_range", "pandera-isin"):
            self.assertIn(i, y)
            self.assertIn(i, g)
        self.assertTrue(any(i.startswith("guide-") for i in y & g))

    def test_the_manifest_records_each_source_and_its_hash(self):
        m = json.loads((IDX / "MANIFEST.json").read_text())
        self.assertEqual({s["file"] for s in m["sources"]}, {"data_dictionary_trip_records_yellow.pdf",
                                                             "data_dictionary_trip_records_green.pdf",
                                                             "trip_record_user_guide.pdf"})
        for s in m["sources"]:
            f = ROOT / "docs_source" / s["file"]
            if f.exists():
                self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(), s["sha256"])


if __name__ == "__main__":
    unittest.main()
