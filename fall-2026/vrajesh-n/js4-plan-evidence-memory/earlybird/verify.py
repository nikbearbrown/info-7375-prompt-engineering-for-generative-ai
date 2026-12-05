"""S10: the independent checker (PLAN.md v2 sections 4, 5 and the evidence matrix).

It re-derives every claim from the raw files on disk with its own small parsers. It imports nothing from boards.py,
rule.py, claims.py, summary.py or memdiff.py, so a bug in how the agent reads a posting is not repeated here. It checks
the summary (claims AND sentences) and the memory candidate that S11 would write. What it cannot do: it uses the same
understanding of the three ATS formats as the author; and "the posting says nothing about X" claims (label insufficient)
are not independently verified.
"""
import html
import json
import re
from pathlib import Path

_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_NUM = re.compile(r"(?<![\w.])\d+(?![\w])")
_PAY = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)\s*([kK])?\s*(?:-|–|—|to)\s*\$?\s*([\d,]+(?:\.\d+)?)\s*([kK])?")


def _norm(s):
    s = html.unescape(html.unescape(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def _squash(s):
    return re.sub(r"\s+", "", s or "")


def _pay_numbers(s):
    m = _PAY.search(s or "")
    if not m:
        return None
    lo = float(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1)
    hi = float(m.group(3).replace(",", "")) * (1000 if m.group(4) else 1)
    return {"low": int(lo), "high": int(hi)}


class Raw:
    """Raw files as the source sent them. Paths must stay inside the project."""

    def __init__(self, root):
        self.root, self.cache = Path(root).resolve(), {}

    def path(self, rel):
        p = (self.root / rel).resolve()
        if not p.is_relative_to(self.root):
            raise ValueError(f"evidence path {rel} points outside the project")
        return p

    def items(self, rel):
        if rel not in self.cache:
            p = self.path(rel)   # outside the project raises here and is reported, not swallowed as "missing"
            try:
                data = json.loads(p.read_bytes())
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict) and isinstance(data.get("jobs"), list):
                data = data["jobs"]
            self.cache[rel] = {str(i["id"]): i for i in data if isinstance(i, dict) and "id" in i} \
                if isinstance(data, list) else None
        return self.cache[rel]

    def first_line(self, rel):
        try:
            return self.path(rel).read_text(encoding="utf-8", errors="replace").splitlines()[0]
        except (OSError, IndexError, ValueError):
            return None


def _platform(board):
    return board.split(":", 1)[0]


def _location(platform, it):
    if platform == "greenhouse":
        loc = it.get("location")
        return loc.get("name") if isinstance(loc, dict) else None
    if platform == "lever":
        return (it.get("categories") or {}).get("location")
    return it.get("location")


def _title(platform, it):
    return it.get("text", "") if platform == "lever" else it.get("title", "")


def _text(platform, it):
    if platform == "greenhouse":
        return _norm(it.get("content"))
    if platform == "lever":
        parts = [it.get("descriptionPlain", "")] + [f"{li.get('text', '')} {li.get('content', '')}" for li in it.get("lists") or []]
        return _norm(" ".join(parts + [it.get("additionalPlain", "")]))
    return _norm(it.get("descriptionPlain"))


def _remote(platform, it):
    flag = bool(it.get("isRemote")) if platform == "ashby" else (it.get("workplaceType") == "remote" if platform == "lever" else False)
    return flag or "remote" in (_location(platform, it) or "").lower()


def _own_status(snap_board, ids):
    """The drop rule, re-implemented here on purpose."""
    live = {i for i, r in snap_board["postings"].items() if r["status"] == "live"}
    missing = live - ids
    if live and not ids:
        return "suspect"
    if len(live) >= 10 and len(missing) > 0.5 * len(live):
        return "suspect"
    return "ok"


def _quote_in(quote, hay):
    """Every piece of a quote (split on ' | ', ends trimmed of '...' and our own label prefixes) must occur in the source."""
    q = re.sub(r'^(?:title|location): "', "", quote.strip())
    q = q[:-1] if q.endswith('"') and q != quote.strip() else q
    for piece in q.split(" | "):
        piece = piece.strip(". ")
        if piece and _squash(piece) not in _squash(hay):
            return False
    return True


def check(summary, snapshot, candidate, root, expected_version, notes_entries=(), run_label=None):
    raw, disc, counts = Raw(root), [], {}
    claims = {}
    for c in summary["claims"]:
        if c["id"] in claims:
            disc.append(f"duplicate claim id {c['id']}")
        claims[c["id"]] = c
        counts[c["kind"]] = counts.get(c["kind"], 0) + 1

    board_file = {c["board"]: c["evidence"]["file"] for c in summary["claims"] if c["kind"] == "board_count"}
    snap_boards = snapshot.get("boards", {})
    kept = {}   # board -> ids kept live by a valid 200 lookup
    suspect = set()

    def fail(c, msg):
        disc.append(f"{c['id']} {c['kind']} {c['board']}" + (f" posting {c['posting']}" if c.get("posting") else "") + f": {msg}")

    for c in summary["claims"]:
        kind, board, pid, ev = c["kind"], c["board"], c.get("posting"), c.get("evidence") or {}
        plat = _platform(board)
        if pid is not None and not _SAFE_ID.match(str(pid)):
            fail(c, "posting id has characters outside [A-Za-z0-9_-]")
            continue
        try:
            items = raw.items(ev["file"]) if ev.get("file") else None
        except ValueError as e:
            fail(c, str(e))
            continue
        snap = snap_boards.get(board)
        if kind == "board_count":
            if items is None:
                fail(c, f"raw file {ev.get('file')} is missing or not a listing")
            elif len(items) != c["value"]:
                fail(c, f"claim {c['value']}, raw file has {len(items)}")
        elif kind == "board_error":
            if ev.get("file") and raw.items(ev["file"]) is not None:
                pass   # an error file is not JSON; nothing to recount
        elif kind in ("new_count", "absent_count"):
            if items is None or snap is None:
                fail(c, "cannot recompute: no raw listing or no remembered board")
            elif kind == "new_count" and len(set(items) - set(snap["postings"])) != c["value"]:
                fail(c, f"claim {c['value']} new, recomputed {len(set(items) - set(snap['postings']))}")
            elif kind == "absent_count":
                live = {i for i, r in snap["postings"].items() if r["status"] == "live"}
                if len(live - set(items)) != c["value"]:
                    fail(c, f"claim {c['value']} absent, recomputed {len(live - set(items))}")
        elif kind == "kept_live":
            if not ev.get("file") or not raw.path(ev["file"]).exists():
                fail(c, "no lookup file backs the 200")
            else:
                kept.setdefault(board, set()).add(pid)
        elif kind == "gone":
            if c["label"] == "lookup-404":
                if raw.first_line(ev.get("file") or "") != "HTTP 404":
                    fail(c, f"label lookup-404 but {ev.get('file')} does not start with 'HTTP 404'")
            elif c["label"].startswith("weak:"):
                if items is None or pid in items:
                    fail(c, "weak gone needs the posting to be absent from the listing")
                elif snap and _own_status(snap, set(items)) == "suspect":
                    fail(c, "marked gone on a board the drop rule calls suspect")
            else:
                fail(c, f"unknown gone label {c['label']!r}")
        elif kind in ("new", "live", "location", "remote", "sponsorship", "pay"):
            it = (items or {}).get(pid)
            if it is None:
                fail(c, "posting is not in the raw listing")
                continue
            if kind == "new" and snap and pid in snap["postings"]:
                fail(c, "claimed new but memory already holds it")
            elif kind == "location":
                if _squash(c["quote"]) != _squash(_norm(_location(plat, it) or "")):
                    fail(c, f"quote {c['quote']!r} differs from the source location {_location(plat, it)!r}")
            elif kind == "remote":
                if bool(c["value"]) != _remote(plat, it):
                    fail(c, f"claim remote={c['value']}, source says {_remote(plat, it)}")
            elif kind == "sponsorship" and c["label"] in ("supported", "contradicted"):
                if not c["quote"] or not _quote_in(c["quote"], _text(plat, it)):
                    fail(c, f"sponsorship quote not found in the posting text: {c['quote']!r}")
            elif kind == "pay":
                text = _text(plat, it)
                if c["label"] == "stated":
                    nums = _pay_numbers(c["quote"])
                    if not c["quote"] or _squash(c["quote"]) not in _squash(text):
                        fail(c, f"pay quote not found in the posting text: {c['quote']!r}")
                    elif nums != c["value"]:
                        fail(c, f"pay value {c['value']} differs from the numbers in its quote {nums}")
                elif _pay_numbers(text):
                    fail(c, "claim says pay not stated, but the posting text holds a range")
        elif kind != "board_suspect":
            fail(c, "unknown claim kind")

    for c in summary["claims"]:
        if c["kind"] == "board_suspect":
            snap, items = snap_boards.get(c["board"]), raw.items(c["evidence"]["file"]) if c["evidence"].get("file") else None
            own = snap is not None and items is not None and _own_status(snap, set(items)) == "suspect"
            if not own and not kept.get(c["board"]):
                fail(c, "claimed suspect, but neither the drop rule nor a 200 lookup supports it")
            suspect.add(c["board"])

    # sentences: each maps to a claim and states only that claim's number
    for t in summary["text"]:
        c = claims.get(t["claim"])
        if c is None:
            disc.append(f"sentence refers to unknown claim {t['claim']}")
            continue
        nums = [int(n) for n in _NUM.findall(t["sentence"])]
        want = [c["value"]] if isinstance(c["value"], int) and not isinstance(c["value"], bool) else []
        if nums != want:
            disc.append(f"sentence for {c['id']} states {nums} but the claim value is {c['value']!r}: {t['sentence']!r}")
    spoken = {t["claim"] for t in summary["text"]}
    for c in summary["claims"]:
        if c["kind"] in ("board_count", "new_count", "absent_count") and c["id"] not in spoken:
            disc.append(f"{c['id']} {c['kind']} has no sentence")

    # note quotes must occur in the posting they came from (S6, S7 -> S8 edge)
    for e in notes_entries:
        if e["kind"] != "quote" or (run_label and e["run"] != run_label) or e["board"] not in board_file:
            continue
        items = raw.items(board_file[e["board"]]) or {}
        it = items.get(e["posting"])
        if it is None:
            disc.append(f"note {e['id']} quotes posting {e['posting']}, which is not in the raw listing")
            continue
        plat = _platform(e["board"])
        hay = " ".join((_title(plat, it), _location(plat, it) or "", _text(plat, it)))
        if not _quote_in(e["text"], hay):
            disc.append(f"note {e['id']} quote not found in posting {e['posting']}: {e['text']!r}")

    disc += _check_memory(snapshot, candidate, raw, board_file, kept, expected_version)
    return {"result": "PASS" if not disc else "FAIL", "discrepancies": disc, "checks": counts}


def _check_memory(snapshot, cand, raw, board_file, kept, expected_version):
    disc = []
    if cand.get("version") != expected_version:
        disc.append(f"memory candidate version is {cand.get('version')}, expected {expected_version}")
    snap_boards, cand_boards = snapshot.get("boards", {}), cand.get("boards", {})
    for key in snap_boards:
        if key not in cand_boards:
            disc.append(f"board {key} was deleted from memory")
    for key, board in cand_boards.items():
        snap = snap_boards.get(key)
        posts = board["postings"]
        if key not in board_file:   # not fetched (error or not attempted): memory must be unchanged
            if snap != board:
                disc.append(f"board {key} changed in memory although no listing was recorded for it")
            continue
        items = raw.items(board_file[key])
        if items is None:
            disc.append(f"board {key}: raw listing missing")
            continue
        ids = set(items)
        old = snap["postings"] if snap else {}
        for pid in old:
            if pid not in posts:
                disc.append(f"posting {pid} on {key} was deleted from memory")
        is_suspect = snap is not None and (_own_status(snap, ids) == "suspect" or bool(kept.get(key)))
        for pid, rec in posts.items():
            for field in ("first_seen", "last_seen"):
                if not isinstance((rec.get(field) or {}).get("source"), str) or not rec[field]["source"]:
                    disc.append(f"posting {pid} on {key} has no source on {field}")
            if rec.get("status") not in ("live", "gone"):
                disc.append(f"posting {pid} on {key} has status {rec.get('status')!r}")
            before = old.get(pid)
            if is_suspect:
                if before is None:
                    disc.append(f"suspect board {key}: new posting {pid} was recorded")
                elif before["status"] != rec["status"]:
                    disc.append(f"suspect board {key}: posting {pid} changed status {before['status']} -> {rec['status']}")
                continue
            if before is None:
                if pid not in ids or rec["status"] != "live":
                    disc.append(f"posting {pid} on {key} is new in memory but not live in the raw listing")
            elif before["status"] == "live" and rec["status"] == "gone":
                disc += _gone_problems(key, pid, rec, ids, raw)
            elif rec["status"] == "live" and pid not in ids:
                disc.append(f"posting {pid} on {key} is live in memory but absent from the raw listing and not marked gone")
            elif before["status"] == "gone" and rec["status"] == "live" and pid not in ids:
                disc.append(f"posting {pid} on {key} revived without appearing in the listing")
    return disc


def _gone_problems(key, pid, rec, ids, raw):
    g = rec.get("gone") or {}
    ev, src = g.get("evidence"), g.get("source") or ""
    if ev == "lookup-404":
        plat, name = key.split(":", 1)
        if not (src.startswith("lookup:https://") and src.endswith(" HTTP 404")):
            return [f"gone posting {pid} on {key}: source {src!r} is not a lookup that returned HTTP 404"]
        f = f"data/raw/{g.get('day')}/lookups/{plat}_{name}_{pid}.error.txt"
        if raw.first_line(f) != "HTTP 404":
            return [f"gone posting {pid} on {key}: lookup file {f} does not start with 'HTTP 404'"]
        return []
    if isinstance(ev, str) and ev.startswith("listing-absent (weaker"):
        return [] if pid not in ids else [f"gone posting {pid} on {key}: labelled absent from the listing but it is in it"]
    return [f"gone posting {pid} on {key}: no valid evidence ({ev!r}, source {src!r})"]
