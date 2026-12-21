"""What every step shares: the folder, the recorded hashes, the source labels, and how a step stops."""

import gzip
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# PLAN.md section 3, "Which code runs": the copies and the SHA-256 of JS2's (and JS3's) originals at 5e876a39.
COPIES = {
    "agent/__init__.py": "1a3c673f4eb211a8096691e66c1244022e7817a0c8374936680dd4c9dd13c243",
    "agent/boards.py": "f17c20cc6217c8abd2a77c47e9392363ed4a6a6387528471be69669ab846bc07",
    "agent/loop.py": "b523d56d84559de92b7aacc61c9b8eda69fa843e308e28266623384f45ddd22a",
    "agent/policy.py": "0dabea8a20d3bbe173163672b0cc8f7cc9c13a336f844b5bdf610956fde2cff5",
    "agent/resume.py": "200667127e94edebb8ebc1676a20404b3bd4dc62d6f8498b771db10233b51e68",
    "agent/rule.py": "2aa42900136991c306a361f61256212508bc37429ead2ffe5dd38680c2c580a5",
    "agent/tools.py": "ba14859c8a1baa4db1e94e3d68f205e6b7209f94f290bfea53d7a2b7f6ef52d3",
    # Also copied (JS3 filter v1.1 and JS1's judge as JS3 kept them; the config and persona JS2 used).
    "js3/__init__.py": "aa17b7fa0796dd75c6f4704efd9a5ad33a4827de31a23bc8a82f9e6a2402d6df",
    "js3/rule.py": "2aa42900136991c306a361f61256212508bc37429ead2ffe5dd38680c2c580a5",
    "js3/filter.py": "387c7dd0538249a014ebaa4f09325e4a9c4b10feae7c35ab4fbe848607ce26bd",
    "js3/claude_judge.py": "f93320f42a6d2c0d3b976f893531ff15f35d13280b16feb03b294a99c7222b0d",
    "prompts/baseline-v1.txt": "058a07429857a426e1f4f56b102a02c90d796b1d9e8a176413a3c4d1ad870233",
    "config/boards.json": "6f849be36183bc2a21484fb03f06ab7f488cd0bfb17e8927d91e54f2b9bac4b1",
    "persona/aarav-patel.resume.example.json": "f6ee24e4174370794da5a8c43167020e012821a9dcbfc04a99874ec379495c6e",
}

DAY1_RUN = "2026-11-10T215306Z"
DAY1_DATE = "2026-11-10"
DAY1_LABEL = "historical: JS2 live run 2026-11-10T215306Z"
# PLAN.md section 8, row S1: the body hashes JS2 recorded, and the posting counts.
DAY1 = {
    "greenhouse/anthropic": ("data/day1/2026-11-10T215306Z--greenhouse-anthropic--r1.body.gz",
                             "ff2a4167a32ba76ee3260d681a38c45c4d978d4cd871fca30957a686fb22a48c", 677, "Anthropic"),
    "lever/palantir": ("data/day1/2026-11-10T215306Z--lever-palantir--r2.body.gz",
                       "68278bad3008de2fe332541f2ee624aa4ff2e2029e1362e5285d14c04d6c4552", 304, "Palantir"),
    "ashby/linear": ("data/day1/2026-11-10T215306Z--ashby-linear--r3.body.gz",
                     "ac2e34215a8b41df85b357494c444e8df2505cc8d762cfd6951d7f9bd2e3d35a", 33, "Linear"),
}
REAL_BOARDS = tuple(DAY1)


def day2_label(run_id):
    return "live: JS4 run %s" % run_id


class StopRun(Exception):
    """A stop from PLAN.md section 8: the edge that failed and the report it names."""

    def __init__(self, edge, report):
        super().__init__("%s: %s" % (edge, report))
        self.edge, self.report = edge, report


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_body(path):
    """The decompressed body of a stored *.body.gz (PLAN.md section 2: the hash is of the decompressed body)."""
    return gzip.decompress(Path(path).read_bytes())


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_copies(root=ROOT, copies=COPIES):
    """Section 8, first row: every copy hashes to its original, or the run stops before any request."""
    for rel, expected in copies.items():
        path = Path(root) / rel
        found = sha256(path.read_bytes()) if path.exists() else "missing"
        if found != expected:
            raise StopRun("Copies -> S2", "copy differs from JS2: %s, %s, %s" % (rel, expected, found))
    return {"copies_checked": len(copies)}
