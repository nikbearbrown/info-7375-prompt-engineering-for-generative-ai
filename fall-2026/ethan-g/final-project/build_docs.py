"""Step 8: build the documentation corpus that search_docs searches (BM25 over passages).

  .venv/bin/python build_docs.py

Reads only local files, never the network:
  docs_source/data_dictionary_trip_records_yellow.pdf   downloaded by hand in a browser from nyc.gov (the URLs are in
  docs_source/data_dictionary_trip_records_green.pdf    docs_index/MANIFEST.json, with each file's sha256)
  docs_source/trip_record_user_guide.pdf
  the installed pandera's own docstrings                 the exact version the checks use

Passages: one per data-dictionary field (<table>-dd-<field>), the user guide in paragraphs of about 60+ words
(guide-NN), one per pandera built-in check (pandera-<check>) and the Column / DataFrameSchema parameters. The yellow
corpus is the yellow dictionary + the guide + pandera; the green corpus the same with the green dictionary.
"""
import hashlib
import inspect
import json
import re
from pathlib import Path

import pandera
import pandera.pandas as pa
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
SRC = HERE / "docs_source"
OUT = HERE / "docs_index"
URL = "https://www.nyc.gov/assets/tlc/downloads/pdf/"
FIELDS = {f.lower() for f in [
    "VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime", "lpep_pickup_datetime", "lpep_dropoff_datetime",
    "passenger_count", "trip_distance", "RatecodeID", "store_and_fwd_flag", "PULocationID", "DOLocationID",
    "payment_type", "fare_amount", "extra", "mta_tax", "tip_amount", "tolls_amount", "ehail_fee",
    "improvement_surcharge", "total_amount", "congestion_surcharge", "airport_fee", "cbd_congestion_fee",
    "request_source", "trip_type"]}
CHECKS = ["greater_than_or_equal_to", "greater_than", "less_than_or_equal_to", "less_than", "in_range", "isin",
          "notin", "equal_to", "not_equal_to", "str_matches", "str_contains", "str_length", "unique_values_eq"]


def pdf_text(f):
    return "\n".join(p.extract_text() for p in PdfReader(f).pages)


def dictionary_passages(table, text, source):
    out, cur, intro = [], None, []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("Data Dictionary") or s in ("Field Name", "Description"):
            continue
        tok = s.split()[0]
        if tok.lower() in FIELDS:
            cur = {"id": f"{table}-dd-{tok.lower()}", "source": source, "field": tok, "text": s}
            out.append(cur)
        elif cur:
            cur["text"] += " " + s
        else:
            intro.append(s)
    if intro:
        out.insert(0, {"id": f"{table}-dd-intro", "source": source, "text": " ".join(intro)})
    for p in out:
        p["text"] = re.sub(r"\s+", " ", p["text"]).strip()
    return out


def guide_passages(text, source):
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out, buf = [], []
    for p in paras:
        if re.fullmatch(r"\d+", p):          # page numbers
            continue
        buf.append(p)
        if len(" ".join(buf).split()) >= 60:
            out.append(" ".join(buf)); buf = []
    if buf:
        out.append(" ".join(buf))
    return [{"id": f"guide-{i:02d}", "source": source, "text": t} for i, t in enumerate(out, 1)]


def pandera_passages():
    src = f"pandera {pandera.__version__} (installed package docstrings)"
    out = []
    for name in CHECKS:
        doc = inspect.getdoc(getattr(pa.Check, name)) or ""
        out.append({"id": f"pandera-{name}", "source": src, "text": f"pa.Check.{name}: " + re.sub(r"\s+", " ", doc)})
    for obj, name in ((pa.Column, "Column"), (pa.DataFrameSchema, "DataFrameSchema")):
        doc = inspect.getdoc(obj.__init__) or ""
        out.append({"id": f"pandera-{name.lower()}-parameters", "source": src,
                    "text": f"pa.{name} parameters: " + re.sub(r"\s+", " ", doc)})
    return out


def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def main():
    files = {"yellow": "data_dictionary_trip_records_yellow.pdf", "green": "data_dictionary_trip_records_green.pdf",
             "guide": "trip_record_user_guide.pdf"}
    missing = [f for f in files.values() if not (SRC / f).exists()]
    if missing:
        raise SystemExit(f"missing in docs_source/: {missing}. Download them in a browser from {URL}<file>.")
    guide = guide_passages(pdf_text(SRC / files["guide"]), "TLC Trip Records User Guide (PDF)")
    pd_ = pandera_passages()
    counts = {}
    for table in ("yellow", "green"):
        dd = dictionary_passages(table, pdf_text(SRC / files[table]), f"TLC data dictionary, {table} taxi (PDF)")
        corpus = dd + guide + pd_
        (OUT / table).mkdir(parents=True, exist_ok=True)
        (OUT / table / "chunks.json").write_text(json.dumps(corpus, indent=1, ensure_ascii=False) + "\n")
        counts[table] = {"dictionary": len(dd), "guide": len(guide), "pandera": len(pd_), "total": len(corpus)}
    m = {"what": "the documentation corpus searched by search_docs (BM25); public documents only",
         "sources": [{"file": f, "url": URL + f, "sha256": sha(SRC / f),
                      "obtained": "downloaded by hand in a browser on 2026-12-17"} for f in files.values()],
         "pandera": pandera.__version__, "passages": counts}
    (OUT / "MANIFEST.json").write_text(json.dumps(m, indent=1) + "\n")
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
