"""Shared loaders for the experiment scripts: my hand labels, the sealed split, the baseline postings."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "experiment"
RAW = ROOT / "runs" / "2026-10-29-1" / "raw.json"
RAW_SHA256 = "3c10b536e3805bb5a4fca46800ac5caf4c521fa84c9beec30a8ab0beb995c2b7"
# Redaction of 2026-12-17 (REDACTION.md): one Faire employee's email in raw.json was replaced by
# "[email removed]" (TA ruling), which changed the file's hash. The recorded baseline hash above is kept;
# this old -> new mapping is the only other hash accepted. Any other content is still refused.
REDACTED_SHA256 = {
    "3c10b536e3805bb5a4fca46800ac5caf4c521fa84c9beec30a8ab0beb995c2b7":
        "e0a197ad69bdeeef1175723095eae03bf1fa7e112aa95bfa978e3bedb5deb7e9",
}
HELDOUT_SHA256 = "1cc26d9d144abe6ecfd2862f17fa39ceec331d6cb3d349ec3bb486aec163b5cc"


def split():
    """(dev ids, held-out ids); refuses a held-out file that doesn't match the sealed hash."""
    heldout_bytes = (HERE / "heldout_ids.json").read_bytes()
    if hashlib.sha256(heldout_bytes).hexdigest() != HELDOUT_SHA256:
        raise SystemExit("refused: heldout_ids.json does not match the sealed sha256")
    dev = json.loads((HERE / "dev_ids.json").read_text(encoding="utf-8"))
    return dev, json.loads(heldout_bytes)


def postings():
    """The baseline postings by id; refuses a raw.json that matches neither the baseline sha256 nor its
    recorded redacted sha256 (REDACTION.md)."""
    body = RAW.read_bytes()
    if hashlib.sha256(body).hexdigest() not in (RAW_SHA256, REDACTED_SHA256[RAW_SHA256]):
        raise SystemExit("refused: raw.json matches neither the baseline sha256 nor its redacted sha256")
    return {job["id"]: job for job in json.loads(body.decode("utf-8"))["jobs"]}


def hand_labels():
    """My labels by posting id: {"set", "my_label", "my_failed_check"} (notes are not read)."""
    with open(HERE / "labeling" / "labels.csv", encoding="utf-8-sig", newline="") as f:
        return {int(row["posting_id"]): {"set": row["set"], "my_label": row["my_label"].strip(),
                                         "my_failed_check": row["my_failed_check"].strip() or None}
                for row in csv.DictReader(f)}
