"""Assemble the Canvas-only video and the checked Git archive."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "Thankachan_Ashwin_INFO7375_FinalProject.zip"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1048576), b""):
        h.update(chunk)
    return h.hexdigest()


def validate(video, record):
    fields = dict(re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", record, re.M))
    require(video.is_file() and video.suffix.lower() == ".mp4", "Provide an MP4 file")
    require(fields.get("Filename") == video.name, "Check the recording filename")
    require(fields.get("Size in bytes") == str(video.stat().st_size), "Check byte count")
    with video.open("rb") as src:
        checksum = digest(src)
    require(fields.get("SHA-256") == checksum, "Recording hash mismatch")
    require(re.fullmatch(r"https://[^\s]+", fields.get("Link", "")), "Check sharing link")
    rev = fields.get("Recorded against commit", "")
    require(re.fullmatch("[0-9a-f]{40}", rev), "Provide the full recording commit")
    command("git", "merge-base", "--is-ancestor", rev, "HEAD")
    info = json.loads(command("ffprobe", "-v", "error", "-show_entries",
                              "format=duration:stream=codec_type", "-of", "json", str(video)))
    require({"video", "audio"} <= {s["codec_type"] for s in info["streams"]},
            "Both video and narration tracks are required")
    seconds = float(info["format"]["duration"])
    require(0 < seconds <= 300, "Duration must be positive and at most 300 seconds")
    minutes, remainder = divmod(round(seconds), 60)
    require(fields.get("Duration") == f"{minutes}:{remainder:02d}", "Check M:SS duration")
    return checksum


def main():
    require(len(sys.argv) == 2, "Usage: python3 scripts/package_canvas.py path/to/demo.mp4")
    video = Path(sys.argv[1]).expanduser().resolve()
    require(ROOT not in video.parents, "Keep the video outside the project")
    require(not command("git", "status", "--porcelain", "--", "."), "Commit project changes first")
    head = command("git", "rev-parse", "HEAD")
    require(head == command("git", "rev-parse", "origin/main"), "Check pushed commit")
    dest = video.parent / NAME
    require(not dest.exists(), "Move the previous ZIP aside first")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp) / NAME
        command("git", "archive", "--format=zip", "--prefix=tracecase/", "-o", str(path), head)
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            require("tracecase/SIGNOFF.md" in names, "Missing committed SIGNOFF.md")
            require(b"Decision pending" not in archive.read("tracecase/SIGNOFF.md"), "Review sign-off first")
            require(not any(n.lower().endswith((".mp4", ".mov")) for n in names),
                    "Remove tracked videos from the submission")
            checksum = validate(video, archive.read("tracecase/docs/RECORDING.md").decode())
        subprocess.run([sys.executable, "scripts/privacy_check.py", "--zip", str(path)],
                       cwd=ROOT, check=True)
        with zipfile.ZipFile(path, "a") as archive:
            archive.write(video, video.name)
        with zipfile.ZipFile(path) as archive:
            require(archive.namelist() == names + [video.name], "Unexpected archive members")
            with archive.open(video.name) as src:
                require(digest(src) == checksum, "Archived video differs")
            require(archive.testzip() is None, "ZIP corruption")
        path.rename(dest)
    megabytes = dest.stat().st_size / 1048576
    print(dest, head, checksum)
    print("archive %.1f MB (project files + the recording)" % megabytes)
    if megabytes > 500:
        print("WARNING: %.0f MB may exceed the Canvas upload limit. Check before "
              "the deadline rather than at 23:50; the GitHub folder is unaffected "
              "either way, and docs/RECORDING.md carries the link and the hash."
              % megabytes)


if __name__ == "__main__":
    main()
