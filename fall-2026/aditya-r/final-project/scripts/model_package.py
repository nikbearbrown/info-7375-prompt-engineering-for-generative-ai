#!/usr/bin/env python3
"""Package or install the fine-tuned DayThread checker (the weights are never committed to Git).

    .venv/bin/python -B scripts/model_package.py pack --out <folder outside the repository>
    .venv/bin/python -B scripts/model_package.py install <archive.tar>  [--sha256 <expected>]
    .venv/bin/python -B scripts/model_package.py verify

pack:    writes daythread-checker-<run_id>.tar (uncompressed: safetensors do not compress) holding
         the five files of models/daythread-checker/ plus MANIFEST.json, and prints the archive's
         SHA-256. The archive is deterministic (sorted names, fixed mtime, no owner names).
install: checks the archive's SHA-256 if --sha256 is given, extracts only the expected plain files
         into models/daythread-checker/, and checks every file against the SHA-256 recorded in
         eval/FREEZE.json (the hashes frozen before the held-out evaluation). Refuses to overwrite
         a model directory that differs.
verify:  checks models/daythread-checker/ against eval/FREEZE.json.

Standard library only. Written by Claude (Opus 5.5), 2026-12-19.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

FP = Path(__file__).resolve().parents[1]
MODEL = FP / "models" / "daythread-checker"
FREEZE = FP / "eval" / "FREEZE.json"
MTIME = 1797638400            # fixed timestamp for reproducible archives


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def frozen() -> dict[str, str]:
    return json.loads(FREEZE.read_text(encoding="utf-8"))["model_files"]


def check_dir(folder: Path) -> list[str]:
    want = frozen()
    have = {f.name for f in folder.iterdir() if f.is_file()} if folder.is_dir() else set()
    problems = [f"missing {n}" for n in sorted(set(want) - have)]
    problems += [f"unexpected {n}" for n in sorted(have - set(want))]
    problems += [f"hash differs {n}" for n in sorted(set(want) & have) if sha(folder / n) != want[n]]
    return problems


def pack(out: Path) -> int:
    problems = check_dir(MODEL)
    if problems:
        print("STOP: models/daythread-checker does not match eval/FREEZE.json:", problems)
        return 2
    info = json.loads((MODEL / "checker.json").read_text())
    want = frozen()
    manifest = {"schema": "daythread.model-package/1", "model_revision": info["model_revision"],
                "threshold": info["threshold"], "run_id": info["run_id"], "files": want,
                "install": ".venv/bin/python -B scripts/model_package.py install <this archive>"}
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"daythread-checker-{info['run_id']}.tar"
    with tarfile.open(archive, "w", format=tarfile.PAX_FORMAT) as tar:
        def add(name: str, data: bytes | None, path: Path | None = None):
            ti = tarfile.TarInfo(f"daythread-checker/{name}")
            ti.size = len(data) if data is not None else path.stat().st_size
            ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname = MTIME, 0o644, 0, 0, "", ""
            if data is not None:
                tar.addfile(ti, io.BytesIO(data))
            else:
                with path.open("rb") as f:
                    tar.addfile(ti, f)
        add("MANIFEST.json", (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
        for name in sorted(want):
            add(name, None, MODEL / name)
    digest = sha(archive)
    (out / (archive.name + ".sha256")).write_text(f"{digest}  {archive.name}\n")
    print(f"{archive}\nbytes {archive.stat().st_size}\nsha256 {digest}")
    return 0


def install(archive: Path, expected: str | None) -> int:
    if expected and sha(archive) != expected.lower():
        print("STOP: archive SHA-256 does not match", expected)
        return 2
    want = frozen()
    allowed = {f"daythread-checker/{n}" for n in want} | {"daythread-checker/MANIFEST.json"}
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(archive, "r") as tar:
        members = tar.getmembers()
        bad = [m.name for m in members if m.name not in allowed or not m.isfile()]
        if bad:
            print("STOP: unexpected archive members:", bad)
            return 2
        tar.extractall(tmp, members=members, filter="data")
        staged = Path(tmp) / "daythread-checker"
        (staged / "MANIFEST.json").unlink(missing_ok=True)
        problems = check_dir(staged)
        if problems:
            print("STOP: archive contents do not match eval/FREEZE.json:", problems)
            return 2
        if MODEL.exists():
            if not check_dir(MODEL):
                print("already installed and verified:", MODEL.relative_to(FP))
                return 0
            print("STOP: models/daythread-checker exists and differs; move it aside first")
            return 2
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staged, MODEL)
    print("installed and verified against eval/FREEZE.json:", MODEL.relative_to(FP))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--out", required=True, type=Path)
    i = sub.add_parser("install")
    i.add_argument("archive", type=Path)
    i.add_argument("--sha256")
    sub.add_parser("verify")
    a = ap.parse_args(argv)
    if a.cmd == "pack":
        return pack(a.out.expanduser().resolve())
    if a.cmd == "install":
        return install(a.archive.expanduser(), a.sha256)
    problems = check_dir(MODEL)
    print("OK: matches eval/FREEZE.json" if not problems else f"MISMATCH: {problems}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
