"""Build the Canvas zip: ../Kommuri_Siddi_INFO7375_MakeUp1_Option1.zip

Includes the video, captions, every document, the demo, the evidence, and the video
build scripts. Leaves out what the scripts regenerate (card PNGs, per-line WAVs,
QC frame grabs). Run: python -I make_zip.py
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "Kommuri_Siddi_INFO7375_MakeUp1_Option1"
OUT = ROOT.parent / f"{NAME}.zip"
SKIP_DIRS = {"__pycache__", "cards"}
SKIP = [lambda p: p.parts[0] == "video" and p.parts[1] == "audio" and p.suffix == ".wav",
        lambda p: p.parts[0] == "video" and p.parts[1] == "qc" and p.suffix == ".jpg",
        lambda p: p.name == "cards.ffconcat"]

files = []
for p in sorted(ROOT.rglob("*")):
    rel = p.relative_to(ROOT)
    if p.is_dir() or SKIP_DIRS & set(rel.parts) or any(f(rel) for f in SKIP):
        continue
    files.append(rel)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for rel in files:
        z.write(ROOT / rel, f"{NAME}/{rel.as_posix()}")

assert any(r.suffix == ".mp4" for r in files), "no MP4 in the zip"
print(f"{OUT.name}: {len(files)} files, {OUT.stat().st_size / 1e6:.1f} MB")
