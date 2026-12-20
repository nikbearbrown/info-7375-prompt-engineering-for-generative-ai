"""A small, read-only reader for .xlsx workbooks (PERSONAL.md, Past applications). Standard library only.

An .xlsx file is a zip of XML parts. This reads the sheet names, one sheet's cells as text (shared strings,
inline strings, numbers and booleans; for a formula, its saved value), and each cell's link: from the sheet's
hyperlink relationships (how the tracker was written), or from a HYPERLINK("url", ...) formula (how Google Sheets
writes links). It never writes, and it refuses a part larger than MAX_PART bytes or a workbook with no sheets.
"""

from __future__ import annotations

import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

from ..errors import BrokenInput
from .text import MONTHS

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
OFFICE_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PACKAGE_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_PART = 64 * 1024 * 1024
_HYPERLINK = re.compile(r'^\s*HYPERLINK\(\s*"((?:[^"]|"")*)"', re.IGNORECASE)
EXCEL_EPOCH = date(1899, 12, 30)  # serial day 1 is 1900-01-01 in Excel's 1900 date system (with its 1900 leap day)


class Workbook:
    def __init__(self, path: Path):
        try:
            self._zip = zipfile.ZipFile(Path(path))
        except (OSError, zipfile.BadZipFile) as exc:
            raise BrokenInput(f"the spreadsheet could not be opened as an .xlsx file ({type(exc).__name__})") from None
        self.sheets = self._sheet_parts()
        if not self.sheets:
            raise BrokenInput("the spreadsheet has no sheets")
        self.shared = self._shared_strings()

    def close(self):
        self._zip.close()

    def rows(self, sheet: str) -> list:
        """Each row that has a cell: {"row": number, "cells": {"A": text}, "links": {"A": url}}."""
        if sheet not in self.sheets:
            raise BrokenInput(f'the spreadsheet has no sheet named "{sheet}" (it has {", ".join(self.sheets)})')
        part = self.sheets[sheet]
        root = self._xml(part)
        links = self._links(root, part)
        out = []
        for row in root.iter(f"{MAIN}row"):
            cells, found = {}, {}
            for cell in row.findall(f"{MAIN}c"):
                ref = cell.get("r") or ""
                column = re.match(r"[A-Z]+", ref)
                if not column:
                    continue
                column = column.group(0)
                cells[column] = self._text(cell)
                formula = cell.find(f"{MAIN}f")
                link = links.get(ref)
                if link is None and formula is not None and formula.text:
                    match = _HYPERLINK.match(formula.text)
                    if match:
                        link = match.group(1).replace('""', '"')
                if link:
                    found[column] = link
            if cells:
                out.append({"row": int(row.get("r") or len(out) + 1), "cells": cells, "links": found})
        return out

    def _text(self, cell) -> str:
        kind = cell.get("t")
        if kind == "inlineStr":
            return "".join(t.text or "" for t in cell.iter(f"{MAIN}t"))
        value = cell.find(f"{MAIN}v")
        raw = (value.text or "") if value is not None else ""
        if kind == "s":
            try:
                return self.shared[int(raw)]
            except (ValueError, IndexError):
                raise BrokenInput(f"cell {cell.get('r')} points at a shared string that is not there") from None
        if kind == "b":
            return "TRUE" if raw == "1" else "FALSE"
        return raw

    def _sheet_parts(self) -> dict:
        workbook = self._xml("xl/workbook.xml")
        targets = {}
        rels_part = "xl/_rels/workbook.xml.rels"
        if rels_part in self._zip.namelist():
            for rel in self._xml(rels_part).iter(f"{PACKAGE_REL}Relationship"):
                targets[rel.get("Id")] = _resolve("xl", rel.get("Target") or "")
        sheets = {}
        for sheet in workbook.iter(f"{MAIN}sheet"):
            target = targets.get(sheet.get(f"{OFFICE_REL}id"))
            if target:
                sheets[sheet.get("name")] = target
        return sheets

    def _shared_strings(self) -> list:
        if "xl/sharedStrings.xml" not in self._zip.namelist():
            return []
        return ["".join(t.text or "" for t in item.iter(f"{MAIN}t"))
                for item in self._xml("xl/sharedStrings.xml").iter(f"{MAIN}si")]

    def _links(self, root, part: str) -> dict:
        folder, name = posixpath.split(part)
        rels_part = posixpath.join(folder, "_rels", name + ".rels")
        targets = {}
        if rels_part in self._zip.namelist():
            for rel in self._xml(rels_part).iter(f"{PACKAGE_REL}Relationship"):
                if (rel.get("Type") or "").endswith("/hyperlink"):
                    targets[rel.get("Id")] = rel.get("Target")
        links = {}
        for link in root.iter(f"{MAIN}hyperlink"):
            target = targets.get(link.get(f"{OFFICE_REL}id"))
            ref = (link.get("ref") or "").split(":")[0]
            if target and ref:
                links[ref] = target
        return links

    def _xml(self, part: str):
        try:
            info = self._zip.getinfo(part)
        except KeyError:
            raise BrokenInput(f"the spreadsheet has no part {part}") from None
        if info.file_size > MAX_PART:
            raise BrokenInput(f"the spreadsheet part {part} is larger than {MAX_PART // (1024 * 1024)} MB")
        try:
            return ET.fromstring(self._zip.read(info))
        except ET.ParseError as exc:
            raise BrokenInput(f"the spreadsheet part {part} is not well-formed XML ({exc})") from None


def _resolve(base: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(base, target))


def as_date(text: str):
    """An ISO date from a cell: an Excel serial day number, or text such as 2026-11-16, 11/16/2026 or Nov 16, 2026."""
    text = (text or "").strip()
    if not text:
        return None
    if re.fullmatch(r"\d{4,5}(?:\.\d+)?", text):
        serial = int(float(text))
        if 30000 <= serial <= 80000:  # 1982 to 2119: anything else is not a date someone applied on
            return (EXCEL_EPOCH + timedelta(days=serial)).isoformat()
        return None
    match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if match:
        return _iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", text)
    if match:
        year = int(match.group(3))
        return _iso(year + 2000 if year < 100 else year, int(match.group(1)), int(match.group(2)))
    match = re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})", text)
    if match:
        month = MONTHS.get(match.group(1).lower())
        return _iso(int(match.group(3)), month, int(match.group(2))) if month else None
    return None


def _iso(year: int, month: int, day: int):
    try:
        return date(year, month, day).isoformat()
    except (TypeError, ValueError):
        return None
