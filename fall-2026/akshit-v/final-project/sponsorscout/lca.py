"""CONTRACT §3.1 (R) and §6 (Personal data): the DOL LCA extract and the recent-filing rule.

The extract keeps only the 11 allowed columns; every person's name, email, phone number and address is dropped.
It is built from the browser-downloaded files in data/raw/, checked against data/PROVENANCE.md's SHA-256s,
and written under out/ (never committed: it is rebuilt from the public files).
"""
import csv
import datetime as dt
import io
from pathlib import Path

from sponsorscout import mask, names, util

KEEP = ["CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "VISA_CLASS", "EMPLOYER_NAME", "JOB_TITLE", "SOC_TITLE",
        "WAGE_RATE_OF_PAY_FROM", "WAGE_UNIT_OF_PAY", "WORKSITE_CITY", "WORKSITE_STATE"]
R_STATUSES = frozenset({"Certified", "Certified - Withdrawn"})   # F2
R_VISA = "H-1B"                                                   # 2026-12-19
WINDOW_MONTHS = 3                                                 # F1

# data/PROVENANCE.md (measured 2026-12-16)
SOURCES = {
    "LCA_Disclosure_Data_FY2026_Q4.xlsx": "525a090def156e650a33797dde22bcb2307f51bf6b1b46a52ef84cb01af67c03",
    "LCA_Disclosure_Data_FY2025_Q4.xlsx": "81ebf97d471014b91ae685cb7eb505369d7c80af2de67944ddd7531814976370",
}


class ExtractError(Exception):
    pass


def _cell(v):
    if isinstance(v, dt.datetime):
        return v.date().isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    return "" if v is None else str(v).strip()


def build_extract(source_paths, out_csv, out_root, expected_sha=None) -> dict:
    """Read each xlsx (streaming), keep only KEEP, fail on a missing column (TC-18) or a leaked contact (TC-49)."""
    import openpyxl
    expected = SOURCES if expected_sha is None else expected_sha
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(KEEP)
    manifest = {"columns": KEEP, "sources": [], "rows": 0, "newest_decision_date": None}
    newest = None
    for src in source_paths:
        src = Path(src)
        digest = util.sha256_file(src)
        if src.name in expected and expected[src.name] != digest:
            raise ExtractError(f"{src.name}: SHA-256 {digest} does not match data/PROVENANCE.md")
        wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
        try:
            rows = wb.worksheets[0].iter_rows(values_only=True)
            header = [str(h) if h is not None else "" for h in next(rows)]
            missing = [c for c in KEEP if c not in header]
            if missing:
                raise ExtractError(f"{src.name}: missing column(s) {missing}; rows are never given a default")
            ix = [header.index(c) for c in KEEP]
            st = header.index("CASE_STATUS")
            n = 0
            for r in rows:
                if r[st] is None:      # the trailing blank rows (PROVENANCE.md)
                    continue
                vals = [_cell(r[i]) for i in ix]
                w.writerow(vals)
                n += 1
                d = vals[KEEP.index("DECISION_DATE")]
                if d and (newest is None or d > newest):
                    newest = d
        finally:
            wb.close()
        manifest["sources"].append({"file": src.name, "sha256": digest, "rows": n})
        manifest["rows"] += n
    text = buf.getvalue()
    leaks = mask.find(text)
    if leaks:
        raise ExtractError(f"contact-detail pattern(s) in the extract, build refused: {leaks[:3]}")
    manifest["newest_decision_date"] = newest
    util.write_bytes(out_csv, text.encode("utf-8"), out_root)
    manifest["extract_sha256"] = util.sha256_bytes(text.encode("utf-8"))
    util.write_json(Path(out_csv).with_suffix(".manifest.json"), manifest, out_root)
    return manifest


def load_rows(csv_path) -> list:
    with open(csv_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if rows and "VISA_CLASS" not in rows[0]:
        raise ExtractError("extract has no VISA_CLASS column")
    return rows


def newest_date(rows) -> str | None:
    ds = [r["DECISION_DATE"] for r in rows if r.get("DECISION_DATE")]
    return max(ds) if ds else None


def rows_for(company: str, rows) -> list:
    """Every extract row whose EMPLOYER_NAME matches the company exactly after cleaning (all statuses: shown on cards).
    `rows` is a list of rows, or an index from index_by_name (same result, fast)."""
    key = names.norm_name(company)
    if isinstance(rows, dict):
        return list(rows.get(key, [])) if key else []
    return [r for r in rows if names.norm_name(r["EMPLOYER_NAME"]) == key]


def index_by_name(rows) -> dict:
    """cleaned EMPLOYER_NAME -> rows, so 150 companies are matched in one pass over 237k rows."""
    idx = {}
    for r in rows:
        idx.setdefault(names.norm_name(r["EMPLOYER_NAME"]), []).append(r)
    return idx


def months_back(day: str, months: int) -> str:
    d = dt.date.fromisoformat(day)
    y, m = d.year, d.month - months
    while m <= 0:
        m += 12
        y -= 1
    import calendar
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1])).isoformat()


def recent_filings(company_rows: list, newest: str) -> list:
    """R: H-1B, Certified or Certified - Withdrawn, decided within 3 months back from the newest date in the data
    (the window comes from the data, never the clock: TC-16)."""
    if not newest:
        return []
    cutoff = months_back(newest, WINDOW_MONTHS)
    return sorted([r for r in company_rows
                   if r.get("VISA_CLASS") == R_VISA and r.get("CASE_STATUS") in R_STATUSES
                   and cutoff <= (r.get("DECISION_DATE") or "") <= newest],
                  key=lambda r: r["DECISION_DATE"], reverse=True)
