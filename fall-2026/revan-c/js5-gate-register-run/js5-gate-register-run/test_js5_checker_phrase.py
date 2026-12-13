"""Claude's tests for reviewer finding 3 (2026-12-13): a blanked reviewed phrase.

The attack: blank A07's reviewed_phrase in snapshot.jsonl, drop its caveat, and
re-hash inputs.sha256 and before-v2.sha256 so every pin matches. JS4 memory has no
record of the phrase, so only the checker's own copy (REVIEWED) can notice.
"""
from hashlib import sha256
from pathlib import Path
import json
import shutil

import pytest

import js5_gate
import js5_independent as checker

ROOT = Path(__file__).resolve().parent
A07 = "klaviyo:8041054003"
PHRASE = checker.REVIEWED[A07]


def _lines(path):
    return [l for l in path.read_text(encoding="utf-8").splitlines() if l]


@pytest.fixture
def isolated(tmp_path):
    root = tmp_path / ROOT.name
    root.mkdir()
    for line in _lines(ROOT / "inputs.sha256"):
        name = line.split(maxsplit=1)[1]
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    for line in _lines(ROOT / "before-v2.sha256"):
        shutil.copyfile(ROOT / line.split(maxsplit=1)[1], root / line.split(maxsplit=1)[1])
    shutil.copyfile(ROOT / "before-v2.sha256", root / "before-v2.sha256")
    return root


def _rehash(root, manifest):
    out = []
    for line in _lines(root / manifest):
        name = line.split(maxsplit=1)[1]
        out.append(sha256((root / name).read_bytes()).hexdigest() + "  " + name)
    (root / manifest).write_text("\n".join(out) + "\n", encoding="utf-8")


def _blank_phrase(root):
    snapshot = root / "snapshot.jsonl"
    rows = []
    for line in _lines(snapshot):
        row = json.loads(line)
        if row["id"] == A07:
            row["reviewed_phrase"] = None
        rows.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    snapshot.write_text("\n".join(rows) + "\n", encoding="utf-8")
    _rehash(root, "inputs.sha256")
    _rehash(root, "before-v2.sha256")


def _proposal(root):
    p = js5_gate.build(ROOT / "snapshot.jsonl", seeded=False)
    p["sources"] = {l.split(maxsplit=1)[1]: l.split()[0] for l in _lines(root / "inputs.sha256")}
    return p


def test_clean_copy_passes(isolated):
    assert checker.check(_proposal(isolated), root=isolated) == []


def test_blanked_phrase_with_rehashed_pins_is_caught(isolated):
    _blank_phrase(isolated)
    p = _proposal(isolated)
    card = next(i for i in p["items"] if i["id"] == A07)
    card["reviewed_phrase"] = None
    card["caveats"] = [c for c in card["caveats"] if PHRASE not in c]
    failures = checker.check(p, root=isolated)
    # Every pin matches, so the old checker returned []; now three codes fire.
    assert not [c for c in failures if c.endswith("hash_mismatch") or c == "manifest_mismatch"]
    assert {"reviewed_phrase_mismatch", "caveat_missing", "snapshot_row_mismatch"} <= set(failures)


def test_snapshot_blanked_but_card_intact_is_caught(isolated):
    _blank_phrase(isolated)
    assert "snapshot_row_mismatch" in checker.check(_proposal(isolated), root=isolated)


@pytest.mark.parametrize("needle", [PHRASE, "sponsorship unknown", "2026-11-29T04:07:22Z"])
def test_dropped_caveat_is_caught(isolated, needle):
    p = _proposal(isolated)
    card = next(i for i in p["items"] if i["id"] == A07)
    card["caveats"] = [c for c in card["caveats"] if needle not in c]
    assert checker.check(p, root=isolated) == ["caveat_missing"]


def test_phrase_on_wrong_card_is_caught(isolated):
    p = _proposal(isolated)
    other = next(i for i in p["items"] if i["id"] != A07)
    other["reviewed_phrase"] = PHRASE
    assert "reviewed_phrase_mismatch" in checker.check(p, root=isolated)


def test_blanked_card_against_real_files(isolated):
    p = js5_gate.build(ROOT / "snapshot.jsonl", seeded=False)
    card = next(i for i in p["items"] if i["id"] == A07)
    card["reviewed_phrase"] = None
    card["caveats"] = [c for c in card["caveats"] if PHRASE not in c]
    assert "reviewed_phrase_mismatch" in checker.check(p, root=ROOT)
