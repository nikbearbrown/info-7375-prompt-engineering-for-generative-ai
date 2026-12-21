"""S1: read the bill and mask what must not leave the computer (D8: account number, name, address).

PDFs with their own text are read with pdftotext; photos (and PDFs without text) with Tesseract.
Masking is pattern-based and tuned to how bills print these lines. It can miss a name on a real
bill, which is why Gate 1 shows the exact masked text before anything is sent (data-boundary.md).
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

STREET = re.compile(r"^\s*\d+\s+[A-Za-z0-9 .'-]*\b(Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Drive|Dr|Way|Court|Ct|"
                    r"Place|Pl|Boulevard|Blvd|Terrace|Ter|Circle|Cir)\b\.?\s*$", re.I)
CITY = re.compile(r"^\s*[A-Za-z .'-]+,\s*[A-Z]{2}\s+\d{5}(-\d{4})?\s*$")
ACCOUNT = re.compile(r"(?i)\b(account\s*(?:number|no\.?|#)?|acct\.?\s*(?:no\.?|#)?)(\s*[:#]?\s*)([0-9][0-9 \-]{5,}[0-9])")
NAMEISH = re.compile(r"^\s*[A-Za-z.' -]{3,40}\s*$")
NOT_NAME = ("bill", "company", "electric", "grid", "eversource", "unitil", "edison", "synthetic", "service", "rate")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract_text(path: Path) -> tuple[str, str]:
    """Returns (text, method). Method is 'pdftotext' or 'tesseract'."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
        if out.strip():
            return out, "pdftotext"
        with tempfile.TemporaryDirectory() as tmp:  # a scanned PDF: rasterize, then OCR
            stem = Path(tmp) / "page"
            subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", str(path), str(stem)], check=True)
            return _ocr(Path(f"{stem}.png")), "tesseract"
    return _ocr(path), "tesseract"


def _ocr(image: Path) -> str:
    """Even out the lighting first (phone photos are darker on one side), then Tesseract.
    On the 75 practice photos this raised exact kWh-and-charge reads from 56 to 71 and masking
    leaks fell from 3 to 0 (tuned on practice bills only; the test set stays sealed)."""
    from PIL import Image, ImageChops, ImageFilter, ImageOps
    img = Image.open(image).convert("L")
    background = img.filter(ImageFilter.GaussianBlur(30))
    flat = Image.eval(ImageChops.subtract(background, img), lambda v: 255 - v)
    flat = ImageOps.autocontrast(flat, cutoff=1)
    flat = flat.resize((int(flat.width * 1.5), int(flat.height * 1.5)), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "page.png"
        flat.save(png)
        return subprocess.run(["tesseract", str(png), "-", "--psm", "4"], capture_output=True, text=True,
                              check=True).stdout


NOISE = re.compile(r"^[\s|!:;'\"`~.,_\-]*(?:[il|!]\s+)?")  # OCR debris before a line, e.g. "| " or "i "


def clean(line: str) -> str:
    return NOISE.sub("", line)


def mask(text: str) -> tuple[str, list[str]]:
    """Mask the account number, the street and city lines, and the name line above the street.
    Lines are matched after removing OCR debris at their start (seen on practice bill P059)."""
    applied: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        new, n = ACCOUNT.subn(lambda m: m.group(1) + m.group(2) + "[ACCOUNT]", line)
        if n:
            lines[i] = new
            applied.append("account")
    street_rows = [i for i, l in enumerate(lines) if STREET.match(clean(l))]
    for i in street_rows:
        lines[i] = "[ADDRESS]"
        applied.append("street")
        j = i - 1
        while j >= 0 and not clean(lines[j]).strip():
            j -= 1
        if j >= 0 and NAMEISH.match(clean(lines[j])) and not any(w in lines[j].lower() for w in NOT_NAME):
            lines[j] = "[NAME]"
            applied.append("name")
    for i, line in enumerate(lines):
        if CITY.match(clean(line)):
            lines[i] = "[ADDRESS]"
            applied.append("city")
    return "\n".join(lines), applied


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()
