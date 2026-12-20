"""Independent fingerprint checker (APPROVAL.md 3.2, 4.1).

Written separately from js5.canonical and imports nothing from js5. It re-implements the
canonical rules with its own serializer (no json.dumps(sort_keys=...) of the whole object),
so a bug in one implementation shows up as a disagreement with the other.

    python3 -m js5.check_fingerprint PROPOSAL.json [--expect HEX]

Exit codes: 0 fingerprint computed (and matches --expect if given), 1 mismatch,
2 the proposal breaks the canonical rules or cannot be read.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

DOMAIN = b"js5-proposal-v1\n"
TOP = ["approvers", "attention_budget", "candidate_ref", "created_at", "expires_at",
       "postings", "schema_version", "source_snapshot", "spec_sha256", "spec_version"]
POSTING = ["action", "ats", "board", "evidence", "flags", "id", "queue_position", "title", "url"]
ACTIONS = ["shortlist_for_manual_review"]
FLAGS = ["clearance_unverified", "gone_twin", "sponsorship_unverified"]
ATS_OF = {"databricks": "greenhouse", "stripe": "greenhouse", "spotify": "lever"}


class CheckError(Exception):
    pass


def _time_ok(s) -> bool:
    if type(s) is not str or len(s) != 20 or s[-1] != "Z":
        return False
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") == s
    except ValueError:
        return False


def _hex64(s) -> bool:
    return type(s) is str and re.fullmatch(r"[0-9a-f]{64}", s) is not None


def _id_ok(ats, pid) -> bool:
    if type(pid) is not str:
        return False
    if ats == "greenhouse":
        return pid.isdigit() and pid.isascii() and not pid.startswith("0")
    return re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", pid) is not None


def _emit(v, out: list, path: str) -> None:
    """Append the canonical text of v to out."""
    t = type(v)
    if v is None:
        out.append("null")
    elif t is bool:
        out.append("true" if v else "false")
    elif t is int:
        out.append(str(v))
    elif t is str:
        out.append(json.dumps(unicodedata.normalize("NFC", v), ensure_ascii=False))
    elif t is list:
        out.append("[")
        for i, x in enumerate(v):
            if i:
                out.append(",")
            _emit(x, out, path)
        out.append("]")
    elif t is dict:
        kept = {}
        for k, x in v.items():
            if type(k) is not str:
                raise CheckError(f"{path}: non-string key")
            if k[:1] == "_" or k == "recommendation":
                continue
            nk = unicodedata.normalize("NFC", k)
            if nk in kept:
                raise CheckError(f"{path}: key collision after NFC")
            if nk[-3:] == "_at" and not _time_ok(x):
                raise CheckError(f"{path}.{nk}: bad time")
            kept[nk] = x
        out.append("{")
        for i, k in enumerate(sorted(kept)):
            if i:
                out.append(",")
            out.append(json.dumps(k, ensure_ascii=False) + ":")
            _emit(kept[k], out, f"{path}.{k}")
        out.append("}")
    else:
        raise CheckError(f"{path}: type {t.__name__} not allowed (floats included)")


def _prepare(p: dict) -> dict:
    """Check the structure and apply the field-specific rules; returns a new object."""
    if type(p) is not dict:
        raise CheckError("not an object")
    q = {k: v for k, v in p.items() if k != "fingerprint" and k[:1] != "_"}
    if sorted(q) != TOP:
        raise CheckError(f"top-level fields {sorted(q)}")
    if q["schema_version"] != 1 or type(q["schema_version"]) is not int:
        raise CheckError("schema_version")
    if q["attention_budget"] != 10 or type(q["attention_budget"]) is not int:
        raise CheckError("attention_budget")
    if not _hex64(q["spec_sha256"]) or not all(type(q[f]) is str and q[f] for f in ("spec_version", "candidate_ref")):
        raise CheckError("spec or candidate_ref")
    ap = q["approvers"]
    if type(ap) is not list or not ap or not all(type(a) is str and a for a in ap):
        raise CheckError("approvers")
    ap = [unicodedata.normalize("NFC", a) for a in ap]
    if len(ap) != len(set(ap)):
        raise CheckError("approvers not distinct after NFC")
    q["approvers"] = sorted(ap)
    if not (_time_ok(q["created_at"]) and _time_ok(q["expires_at"])) or q["created_at"] >= q["expires_at"]:
        raise CheckError("created_at/expires_at")
    s = q["source_snapshot"]
    if type(s) is not dict or sorted(s) != ["files", "liveness_started_at"] or type(s["files"]) is not dict \
            or not s["files"] or not all(_hex64(h) for h in s["files"].values()):
        raise CheckError("source_snapshot")
    posts = q["postings"]
    if type(posts) is not list or not posts:
        raise CheckError("postings")
    keys, positions, new = set(), set(), []
    for x in posts:
        if type(x) is not dict:
            raise CheckError("posting not an object")
        x = {k: v for k, v in x.items() if k[:1] != "_" and k != "recommendation"}
        if sorted(x) != POSTING:
            raise CheckError(f"posting fields {sorted(x)}")
        if ATS_OF.get(x["board"]) != x["ats"] or not _id_ok(x["ats"], x["id"]):
            raise CheckError(f"board/ats/id {x['board']} {x['ats']} {x['id']!r}")
        if (x["board"], x["id"]) in keys:
            raise CheckError("duplicate posting")
        keys.add((x["board"], x["id"]))
        if type(x["title"]) is not str or not x["title"].split():
            raise CheckError("title")
        x["title"] = " ".join(x["title"].split())
        if type(x["url"]) is not str or not x["url"].startswith("https://"):
            raise CheckError("url")
        if x["action"] not in ACTIONS:
            raise CheckError("action")
        if type(x["evidence"]) is not dict:
            raise CheckError("evidence")
        fl = x["flags"]
        if type(fl) is not list or len(fl) != len(set(fl)) or any(f not in FLAGS for f in fl):
            raise CheckError("flags")
        x["flags"] = sorted(fl)
        qp = x["queue_position"]
        if type(qp) is not int or qp < 1 or qp in positions:
            raise CheckError("queue_position")
        positions.add(qp)
        new.append(x)
    new.sort(key=lambda x: (x["board"], x["id"]))
    q["postings"] = new
    return q


def canonical_text(p: dict) -> str:
    out: list[str] = []
    _emit(_prepare(p), out, "proposal")
    return "".join(out)


def fingerprint(p: dict) -> str:
    return hashlib.sha256(DOMAIN + canonical_text(p).encode("utf-8")).hexdigest()


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    expect = None
    if "--expect" in args:
        i = args.index("--expect")
        expect = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
    if len(args) != 1:
        print("usage: python3 -m js5.check_fingerprint PROPOSAL.json [--expect HEX]", file=sys.stderr)
        return 2
    try:
        digest = fingerprint(json.loads(Path(args[0]).read_text(encoding="utf-8")))
    except (OSError, ValueError, CheckError) as exc:
        print(f"INVALID {exc}", file=sys.stderr)
        return 2
    print(digest)
    if expect is not None:
        ok = digest == expect
        print("MATCH" if ok else f"MISMATCH expected {expect}")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
