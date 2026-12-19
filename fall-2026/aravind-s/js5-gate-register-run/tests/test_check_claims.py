"""tools/check_claims.py, the independent checker of a JS4 run (PLAN.md, step S6), run as its own process with
python3 -I. Each test builds a run folder in a temporary folder: real saved answers copied byte for byte from
runs/2026-11-20T114036Z, plus small hand-made trace, summary, diff, verdicts and memory files in the formats of
js4/FORMATS.md. Everything marked "_fixture" is CONSTRUCTED for these tests; the answers are real."""

from __future__ import annotations

import ast
import copy
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "tools" / "check_claims.py"
REAL_RUN_ID = "2026-11-20T114036Z"
REAL_RUN = REPO / "runs" / REAL_RUN_ID
VERKADA, PALANTIR, MADE_UP, OPENAI = ("greenhouse-verkada", "lever-palantir", "greenhouse-no-such-board-js2-test",
                                      "ashby-openai")
W2_RUN, W1_RUN = "2026-11-26T150000.123456Z-W2", "2026-11-26T150500.654321Z-W1"
AUTO = "<filled in when written>"
FIXTURE = "CONSTRUCTED TEST FIXTURE for tests/test_check_claims.py, not a real memory"
EM = "—"
STANDARD_LIBRARY = {"__future__", "argparse", "gzip", "hashlib", "html", "json", "os", "re", "sys", "zlib", "pathlib"}

VERKADA_CLAIMED = ["5302623007", "4248001007", "5198695007", "5256796007"]
PALANTIR_CLAIMED = ["ab7e3425-81d5-4705-a7b5-cd60c8a45cdb", "0ccbe620-a3ef-41d1-a5c4-68e56b3c91d0",
                    "1345438c-ebfc-4fa5-b545-30c1414f317c"]
VERKADA_GONE = ["9100000001", "9100000002", "9100000003"]
PALANTIR_GONE = ["00000000-0000-4000-8000-00000000000a", "00000000-0000-4000-8000-00000000000b"]
US_NOT_AUTHORIZED = "You must be independently authorized to work in the U.S."
UNABLE_TO_SPONSOR = ("We are unable to sponsor or take over sponsorship of an employment visa for this role, at this "
                     "time.")
PALANTIR_PAY = "The estimated salary range for this position is estimated to be $135,000 - $200,000/year."
VALUATION = ("We’ve got serious momentum in the market: more than 30,000 customers (including 100+ of the Fortune "
             "500), a $5.8B valuation, more than $1 billion in annualized bookings, and backing from CapitalG, Sequoia "
             "Capital, General Catalyst, Felicis Ventures, Next47 and more.")

# One claim per new kept posting, as a correct producer would write them (checked by hand against the raw text).
W2_CLAIMS = [
    {"board": VERKADA, "posting_id": "5302623007", "title": "Senior Backend Engineer - Device Platform", "new": True,
     "live": True, "location": {"category": "preferred", "places": ["San Mateo, CA United States"]},
     "work_authorization": {"sentences": [
         "This role requires U.S. citizenship or permanent residency for FedRAMP compliance, and onsite presence five "
         "days per week.",
         "This role does not offer visa sponsorship.",
         "Verkada sponsors for many other engineering roles " + EM + " see open positions at "
         "https://www.verkada.com/careers/"], "r5_phrases_found": True},
     "pay": {"sentence": "Estimated Annual Pay Range $190,000" + EM + "$275,000 USD", "amounts": [190000, 275000],
             "currency": "USD"}},
    # One sentence where the checker's splitter finds two: each of its two is held by this one.
    {"board": VERKADA, "posting_id": "4248001007", "title": "Account Executive, Select, Austin", "new": True,
     "live": True, "location": {"category": "preferred", "places": ["Austin"]},
     "work_authorization": {"sentences": [US_NOT_AUTHORIZED + " " + UNABLE_TO_SPONSOR], "r5_phrases_found": True},
     "pay": {"sentence": "$170,000" + EM + "$200,000 USD", "amounts": [170000, 200000], "currency": "USD"}},
    {"board": VERKADA, "posting_id": "5198695007", "title": "Federal Enterprise Account Executive ", "new": True,
     "live": True, "location": {"category": "other US", "places": ["Washington, D.C."]},
     "work_authorization": {"sentences": [US_NOT_AUTHORIZED, UNABLE_TO_SPONSOR], "r5_phrases_found": True},
     "pay": {"sentence": "Estimated Annual Pay Range $225,000" + EM + "$320,000 USD", "amounts": [225000, 320000],
             "currency": "USD"}},
    {"board": VERKADA, "posting_id": "5256796007", "title": "Account Executive, Benelux", "new": True, "live": True,
     "location": {"category": "cannot tell", "places": ["London"]},
     "work_authorization": {"sentences": [
         "We do sponsor and take over sponsorship of employment visas for this role.",
         "If we make you an offer, we will make every reasonable effort to get you a visa."],
         "r5_phrases_found": False},
     "pay": None},
    {"board": PALANTIR, "posting_id": "ab7e3425-81d5-4705-a7b5-cd60c8a45cdb",
     "title": "Backend Software Engineer - Application Development", "new": True, "live": True,
     "location": {"category": "preferred", "places": ["New York, NY"]},
     "work_authorization": {"sentences": [
         "Active US Security clearance, or eligibility and willingness to obtain a US Security clearance is beneficial "
         "but not necessary"], "r5_phrases_found": False},
     "pay": {"sentence": PALANTIR_PAY, "amounts": [135000, 200000], "currency": "USD"}},
    {"board": PALANTIR, "posting_id": "0ccbe620-a3ef-41d1-a5c4-68e56b3c91d0", "title": "American Tech Fellowship",
     "new": True, "live": True, "location": {"category": "US remote", "places": ["North America"]},
     "work_authorization": {"sentences": [], "r5_phrases_found": False}, "pay": None},
    {"board": PALANTIR, "posting_id": "1345438c-ebfc-4fa5-b545-30c1414f317c",
     "title": "Backend Software Engineer - Defense", "new": True, "live": True,
     "location": {"category": "other US", "places": ["Washington, D.C."]},
     "work_authorization": {"sentences": ["Eligibility and willingness to obtain a US Security clearance"],
                            "r5_phrases_found": False},
     "pay": {"sentence": PALANTIR_PAY, "amounts": [135000, 200000], "currency": "USD"}},
]

W1_CLAIMS = [
    {"board": OPENAI, "posting_id": "1327d083-c932-4aed-aadc-57586521ee60", "title": "Software Engineer, Presence ",
     "new": True, "listed_on": "2026-11-20", "location": {"category": "preferred", "places": ["San Francisco"]},
     "work_authorization": {"sentences": [], "r5_phrases_found": False}, "pay": None},
    {"board": OPENAI, "posting_id": "6cc80c7c-c4ec-41e8-bbdd-a66be512106b",
     "title": "Incident Commander, Detection & Response - US", "new": True, "listed_on": "2026-11-20",
     "location": {"category": "US remote", "places": ["US - Remote"]},
     "work_authorization": {"sentences": [], "r5_phrases_found": False}, "pay": None},
    {"board": OPENAI, "posting_id": "343d9176-1bd5-48cf-a771-dd4ecf726b77", "title": "Thermal Engineer", "new": True,
     "listed_on": "2026-11-20", "location": {"category": "preferred", "places": ["San Francisco"]},
     "work_authorization": {"sentences": [
         "To comply with U.S. export control laws and regulations, candidates for this role may need to meet certain "
         "legal status requirements as provided in those laws and regulations."], "r5_phrases_found": False},
     "pay": None},
]

_REAL = {}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def real_answer(board):
    """(gzip bytes, body bytes, parsed JSON) of a real saved answer, read once."""
    if board not in _REAL:
        packed = (REAL_RUN / "boards" / board / "attempt-1.json.gz").read_bytes()
        body = gzip.decompress(packed)
        _REAL[board] = (packed, body, json.loads(body.decode("utf-8")))
    return _REAL[board]


def real_ids(board) -> list:
    data = real_answer(board)[2]
    jobs = data if board.startswith("lever-") else data["jobs"]
    return [str(job["id"]) for job in jobs]


class Fixture:
    """One hand-made run folder (and state folder) around real saved answers, consistent until a test changes it."""

    def __init__(self, root: Path, run_id: str, worker: str, source: str):
        self.root, self.run_id, self.worker, self.source = root, run_id, worker, source
        self.run_dir, self.state = root / "runs" / run_id, root / "state"
        self.answers, self.status, self.memories = {}, {}, {}
        self.summary = {"run_id": run_id, "worker": worker, "source": source, "boards": [], "claims": [], "gone": []}
        self.records, self.diff = [], {"boards": {}}

    def real(self, board):
        packed, body, _ = real_answer(board)
        meta = json.loads((REAL_RUN / "boards" / board / "attempt-1.meta.json").read_text(encoding="utf-8"))
        self.answers[board] = {"packed": packed, "body": body, "status": meta["status"], "url": meta["url"],
                               "received_at": meta["received_at"]}

    def board(self, board, status, **fields):
        entry = {"board": board, "status": status, "reason": fields.pop("reason", ""), "answer_sha256": AUTO,
                 "memory_version_read": fields.pop("version", None), "memory_sha256_read": AUTO, "counts": None}
        entry.update(fields)
        self.summary["boards"].append(entry)
        return entry

    def entry(self, board):
        return next(b for b in self.summary["boards"] if b["board"] == board)

    def claim(self, posting_id):
        return next(c for c in self.summary["claims"] if c["posting_id"] == posting_id)

    def write(self):
        lines = []

        def add(kind, **fields):
            lines.append(dict({"step": len(lines) + 1, "at": "2026-11-26T15:00:00Z", "kind": kind}, **fields))

        add("run_start", run_id=self.run_id, worker=self.worker, source=self.source, plan_version="1.0",
            budgets={"boards": 5, "requests": 10, "seconds": 600}, code_sha256="0" * 64, git_head="0" * 40)
        self.state.mkdir(parents=True, exist_ok=True)
        memory_sha = {}
        for board, (version, data) in self.memories.items():
            name = f"{board}.json" if version == 0 else f"{board}.v{version}.json"
            raw = data if isinstance(data, bytes) else (json.dumps(data, indent=2) + "\n").encode("utf-8")
            (self.state / name).write_bytes(raw)
            memory_sha[board] = sha(raw)
            add("memory_read", board=board, version=version, file=f"state/{name}", sha256=sha(raw))
        answer_sha = {}
        for board, answer in self.answers.items():
            folder = self.run_dir / "boards" / board
            folder.mkdir(parents=True, exist_ok=True)
            packed = answer["packed"] if answer["packed"] is not None else gzip.compress(answer["body"], 1)
            (folder / "attempt-1.json.gz").write_bytes(packed)
            answer_sha[board] = sha(answer["body"])
            meta = {"url": answer["url"], "status": answer["status"], "received_at": answer["received_at"],
                    "bytes": len(answer["body"]), "sha256": answer_sha[board], "retry": False, "source": "live",
                    "body_file": "attempt-1.json.gz"}
            (folder / "attempt-1.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            add("answer", board=board, attempt=1, status=answer["status"], bytes=len(answer["body"]),
                sha256=answer_sha[board], file=f"runs/{self.run_id}/boards/{board}/attempt-1.json.gz")
        for board, status in self.status.items():
            add("board_status", board=board, **status)
        add("filter", filter_version="1.1", section7_sha256="0" * 64)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "trace.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        summary = copy.deepcopy(self.summary)
        for entry in summary["boards"]:
            if entry["answer_sha256"] == AUTO:
                entry["answer_sha256"] = answer_sha.get(entry["board"])
            if entry["memory_sha256_read"] == AUTO:
                entry["memory_sha256_read"] = memory_sha.get(entry["board"])
        files = {"summary.json": summary, "diff.json": self.diff,
                 "verdicts.json": {"filter_version": "1.1", "section7_sha256": "0" * 64, "records": self.records}}
        for name, data in files.items():
            (self.run_dir / name).write_text(json.dumps(data, indent=2), encoding="utf-8")
        return self

    def run(self):
        """(exit code, the printed JSON, seconds), the checker run as its own process from the repo root."""
        started = time.monotonic()
        done = subprocess.run([sys.executable, "-I", str(CHECKER), str(self.run_dir), "--state", str(self.state)],
                              cwd=str(REPO), capture_output=True, text=True, timeout=120)
        seconds = time.monotonic() - started
        try:
            output = json.loads(done.stdout)
        except ValueError:
            raise AssertionError(f"the checker printed no JSON (exit {done.returncode}): {done.stderr[-2000:]}")
        return done.returncode, output, seconds


def add_verdicts(fixture, board, ids, kept, cannot_tell):
    for posting in ids:
        fate = "kept" if posting in kept else ("cannot_tell" if posting in cannot_tell else "rejected")
        fixture.records.append({"board": board, "id": posting, "title": "(not needed by the checker)", "fate": fate,
                                "failed_rules": [], "score": 0, "rules": []})


def w2_fixture(root: Path) -> Fixture:
    """W2: Verkada (memory version 0, schema 2), Palantir (memory version 1, schema 3) and the made-up board."""
    f = Fixture(root, W2_RUN, "W2", "live")
    for board in (VERKADA, PALANTIR, MADE_UP):
        f.real(board)
    f.status = {VERKADA: {"status": "read", "reason": "", "attempt": 1},
                PALANTIR: {"status": "read", "reason": "", "attempt": 1},
                MADE_UP: {"status": "unverified", "reason": "HTTP 404: a retry cannot fix this answer (GATE.md)"}}
    verkada, palantir = real_ids(VERKADA), real_ids(PALANTIR)
    v_new = VERKADA_CLAIMED + [i for i in sorted(verkada) if i not in VERKADA_CLAIMED][:38]
    v_listed = sorted((set(verkada) - set(v_new)) | set(VERKADA_GONE))
    f.memories[VERKADA] = (0, {
        "_fixture": FIXTURE, "schema": 2, "system": "greenhouse", "name": "verkada",
        "url": "https://boards-api.greenhouse.io/v1/boards/verkada/jobs?content=true", "seen_ids": v_listed,
        "last_run": {"run_id": REAL_RUN_ID, "source": "live", "started_at": "2026-11-20T11:40:36Z",
                     "answer_sha256": "0" * 64, "postings": len(v_listed), "new": 0, "gone": 0,
                     "posting_ids": v_listed, "titles": {}},
        "runs": [{"run_id": REAL_RUN_ID, "source": "live", "postings": len(v_listed), "new": 0, "gone": 0}],
        "pending_claude": []})
    p_new = PALANTIR_CLAIMED + [i for i in sorted(palantir) if i not in PALANTIR_CLAIMED][:2]
    p_listed = sorted((set(palantir) - set(p_new)) | set(PALANTIR_GONE))
    carried = {"first_seen_run": "2026-11-08T221447Z", "first_seen_answer_sha256": None,
               "label": "carried over from schema 2"}
    f.memories[PALANTIR] = (1, {
        "_fixture": FIXTURE, "schema": 3, "system": "lever", "name": "palantir", "version": 1,
        "written_by": "2026-11-25T120000.000000Z-W2", "written_at": "2026-11-25T12:00:00Z", "previous_version": 0,
        "previous_sha256": "0" * 64, "source": "live", "seen": {i: dict(carried) for i in p_listed},
        "runs": [{"run_id": "2026-11-08T221447Z", "source": "live", "started_at": "2026-11-08T22:14:47Z",
                  "answer_sha256": "0" * 64, "postings": 305},
                 {"run_id": REAL_RUN_ID, "source": "live", "started_at": "2026-11-20T11:40:36Z",
                  "answer_sha256": "0" * 64, "postings": len(p_listed), "listed_ids": p_listed, "titles": {}}]})
    v_cannot, p_cannot = v_new[4:6], p_new[3:5]
    add_verdicts(f, VERKADA, verkada, VERKADA_CLAIMED, v_cannot)
    add_verdicts(f, PALANTIR, palantir, PALANTIR_CLAIMED, p_cannot)
    f.board(VERKADA, "read", version=0, counts={"postings": 348, "new": 42, "gone": 3, "kept": 4, "rejected": 342,
                                                 "cannot_tell": 2})
    f.board(PALANTIR, "read", version=1, counts={"postings": 307, "new": 5, "gone": 2, "kept": 3, "rejected": 302,
                                                  "cannot_tell": 2})
    f.board(MADE_UP, "unverified", reason="HTTP 404: a retry cannot fix this answer (GATE.md)",
            memory_sha256_read=None)
    f.summary["claims"] = copy.deepcopy(W2_CLAIMS)
    f.summary["gone"] = ([{"board": VERKADA, "posting_id": i, "title": "(constructed)", "last_seen_run": REAL_RUN_ID}
                          for i in VERKADA_GONE] +
                         [{"board": PALANTIR, "posting_id": i, "title": "(constructed)", "last_seen_run": REAL_RUN_ID}
                          for i in PALANTIR_GONE])
    f.diff["boards"] = {VERKADA: {"memory_version": 0, "new": v_new, "gone": VERKADA_GONE, "listed": verkada},
                        PALANTIR: {"memory_version": 1, "new": p_new, "gone": PALANTIR_GONE, "listed": palantir}}
    return f


def w1_replay_fixture(root: Path, not_listed=None) -> Fixture:
    """W1: the real 2026-11-20 OpenAI answer replayed against the real state/ashby-openai.json as version 0."""
    f = Fixture(root, W1_RUN, "W1", f"replay of runs/{REAL_RUN_ID}")
    f.real(OPENAI)
    if not_listed:
        data = copy.deepcopy(real_answer(OPENAI)[2])
        next(j for j in data["jobs"] if j["id"] == not_listed)["isListed"] = False
        f.answers[OPENAI].update(packed=None, body=json.dumps(data).encode("utf-8"))
    f.status = {OPENAI: {"status": "read", "reason": "", "attempt": 1}}
    raw = (REPO / "state" / "ashby-openai.json").read_bytes()
    f.memories[OPENAI] = (0, raw)
    memory = json.loads(raw.decode("utf-8"))
    ids = real_ids(OPENAI)
    gone = sorted(set(memory["last_run"]["posting_ids"]) - set(ids))
    kept = [c["posting_id"] for c in W1_CLAIMS]
    add_verdicts(f, OPENAI, ids, kept, ["1ae64ddb-505f-4ad2-a731-3a857e94edee"])
    f.board(OPENAI, "read", version=0, counts={"postings": 854, "new": 136, "gone": 99, "kept": 3, "rejected": 850,
                                                "cannot_tell": 1})
    f.summary["claims"] = copy.deepcopy(W1_CLAIMS)
    f.summary["gone"] = [{"board": OPENAI, "posting_id": i, "title": memory["last_run"]["titles"].get(i, ""),
                          "last_seen_run": memory["last_run"]["run_id"]} for i in gone]
    return f


def results_for(output, claim, board=None, posting_id=None) -> list:
    return [r for r in output["results"] if r["claim"] == claim and (board is None or r["board"] == board)
            and (posting_id is None or r["posting_id"] == posting_id)]


def one(output, claim, board=None, posting_id=None) -> dict:
    found = results_for(output, claim, board, posting_id)
    if len(found) != 1:
        raise AssertionError(f"{len(found)} results for {claim} {board} {posting_id}")
    return found[0]


class CheckClaimsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="check-claims-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def w2(self):
        return w2_fixture(self.tmp)

    # The checker's independence

    def test_the_checker_imports_only_the_standard_library(self):
        source = CHECKER.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        self.assertTrue(imported, "no imports found")
        self.assertEqual(imported - STANDARD_LIBRARY, set())
        self.assertFalse([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level])
        for word in ("job_agent", "importlib", "__import__", "sys.path"):
            self.assertNotIn(word, source)

    # A consistent run

    def test_a_consistent_run_passes_every_check_and_writes_nothing(self):
        f = self.w2().write()
        before = sorted((str(p), p.stat().st_mtime_ns) for p in self.tmp.rglob("*"))
        code, output, _ = f.run()
        after = sorted((str(p), p.stat().st_mtime_ns) for p in self.tmp.rglob("*"))
        self.assertEqual(before, after)
        self.assertEqual(set(output), {"checker", "run_id", "results", "blocking_failed", "blocking_not_checked"})
        self.assertEqual((output["checker"], output["run_id"]), ("tools/check_claims.py", W2_RUN))
        failing = [(r["claim"], r["board"], r["posting_id"], r["why"]) for r in output["results"]
                   if r["result"] != "pass"]
        self.assertEqual(failing, [])
        self.assertEqual((code, output["blocking_failed"], output["blocking_not_checked"]), (0, 0, 0))
        names = {r["claim"] for r in output["results"]}
        self.assertEqual(names, {"board status", "counts.postings", "counts.new", "counts.gone",
                                 "counts.kept+rejected+cannot_tell", "new", "gone", "live", "location",
                                 "work authorization", "pay"})
        for r in output["results"]:
            self.assertEqual(set(r), {"claim", "board", "posting_id", "claimed", "found", "result", "blocking", "why",
                                      "source"})
            self.assertEqual(r["blocking"], r["claim"] not in ("location", "work authorization", "pay"))
        self.assertEqual(one(output, "counts.new", VERKADA)["found"], 42)
        self.assertEqual(one(output, "counts.gone", VERKADA)["found"], 3)
        self.assertEqual(one(output, "counts.new", PALANTIR)["found"], 5)
        self.assertEqual(one(output, "counts.gone", PALANTIR)["found"], 2)
        self.assertEqual(one(output, "counts.postings", VERKADA)["found"], 348)
        self.assertIn("copying check only", one(output, "counts.kept+rejected+cannot_tell", PALANTIR)["why"])
        self.assertEqual(one(output, "board status", MADE_UP)["result"], "pass")
        self.assertEqual(results_for(output, "counts.postings", MADE_UP), [])
        self.assertEqual(len(results_for(output, "gone")), 5)

    # The counts line

    def test_the_planted_99_in_the_claim_against_42_in_the_sources_fails(self):
        f = self.w2()
        f.entry(VERKADA)["counts"]["new"] = 99
        code, output, _ = f.write().run()
        r = one(output, "counts.new", VERKADA)
        self.assertEqual((r["claimed"], r["found"], r["result"], r["blocking"]), (99, 42, "fail", True))
        self.assertEqual(code, 1)
        self.assertEqual(output["blocking_failed"], 1)

    def test_counts_are_recounted_from_the_sources_not_from_diff_json(self):
        f = self.w2()
        f.diff["boards"][VERKADA]["new"] = ["5302623007"]
        f.entry(PALANTIR)["counts"].update(gone=0)
        code, output, _ = f.write().run()
        self.assertEqual(one(output, "counts.new", VERKADA)["result"], "pass")
        r = one(output, "counts.gone", PALANTIR)
        self.assertEqual((r["claimed"], r["found"], r["result"]), (0, 2, "fail"))
        self.assertEqual(code, 1)

    def test_a_gone_posting_missing_from_the_gone_list_fails_counts_gone(self):
        f = self.w2()
        f.summary["gone"].pop(1)
        code, output, _ = f.write().run()
        r = one(output, "counts.gone", VERKADA)
        self.assertEqual((r["claimed"], r["found"], r["result"]), (3, 3, "fail"))
        self.assertIn("the summary's gone list has 2 entries for this board", r["why"])
        self.assertEqual(code, 1)

    def test_a_summary_naming_another_memory_version_fails_its_counts(self):
        f = self.w2()
        f.entry(VERKADA)["memory_version_read"] = 1
        code, output, _ = f.write().run()
        self.assertEqual(one(output, "counts.new", VERKADA)["result"], "fail")
        self.assertIn("the summary names memory version 1", one(output, "counts.new", VERKADA)["why"])
        self.assertEqual(code, 1)

    def test_the_copying_check_catches_a_lost_cannot_tell_posting(self):
        f = self.w2()
        lost = next(r for r in f.records if r["board"] == PALANTIR and r["fate"] == "cannot_tell")
        f.records.remove(lost)
        f.entry(PALANTIR)["counts"]["cannot_tell"] = 1
        code, output, _ = f.write().run()
        r = one(output, "counts.kept+rejected+cannot_tell", PALANTIR)
        self.assertEqual(r["result"], "fail")
        self.assertIn("copying check only", r["why"])
        self.assertIn("kept+rejected+cannot_tell is 306, counts.postings is 307", r["why"])
        self.assertEqual(code, 1)
        f.entry(PALANTIR)["counts"]["cannot_tell"] = 2
        code, output, _ = f.write().run()
        self.assertIn("cannot_tell 2 in the summary, 1 in verdicts.json",
                      one(output, "counts.kept+rejected+cannot_tell", PALANTIR)["why"])

    def test_counts_for_an_unverified_board_fail(self):
        f = self.w2()
        f.entry(MADE_UP)["counts"] = {"postings": 0, "new": 0, "gone": 0, "kept": 0, "rejected": 0, "cannot_tell": 0}
        code, output, _ = f.write().run()
        self.assertEqual(one(output, "counts.new", MADE_UP)["result"], "fail")
        self.assertEqual(code, 1)

    # Board status

    def test_a_board_reported_read_whose_answer_is_http_404_fails(self):
        f = self.w2()
        f.status[MADE_UP] = {"status": "read", "reason": "", "attempt": 1}
        entry = f.entry(MADE_UP)
        entry.update(status="read", counts={"postings": 0, "new": 0, "gone": 0, "kept": 0, "rejected": 0,
                                            "cannot_tell": 0})
        code, output, _ = f.write().run()
        r = one(output, "board status", MADE_UP)
        self.assertEqual(r["result"], "fail")
        self.assertIn("HTTP 404", r["why"])
        self.assertEqual(one(output, "counts.postings", MADE_UP)["result"], "fail")
        self.assertEqual(code, 1)

    def test_a_board_reported_read_whose_answer_is_an_empty_list_fails(self):
        f = self.w2()
        f.answers[VERKADA].update(packed=None, body=b'{"jobs": [], "meta": {"total": 0}}')
        code, output, _ = f.write().run()
        r = one(output, "board status", VERKADA)
        self.assertEqual(r["result"], "fail")
        self.assertIn("empty", r["why"])
        self.assertEqual(one(output, "new", VERKADA, "5302623007")["result"], "fail")
        self.assertEqual(code, 1)

    def test_a_board_the_trace_calls_unverified_but_the_summary_calls_read_fails(self):
        f = self.w2()
        f.status[PALANTIR] = {"status": "unverified", "reason": "planted"}
        code, output, _ = f.write().run()
        self.assertIn("the trace says unverified", one(output, "board status", PALANTIR)["why"])
        self.assertEqual(one(output, "new", PALANTIR, PALANTIR_CLAIMED[0])["result"], "fail")
        self.assertEqual(code, 1)

    def test_a_missing_answer_file_is_not_checked(self):
        f = self.w2().write()
        (f.run_dir / "boards" / PALANTIR / "attempt-1.json.gz").unlink()
        code, output, _ = f.run()
        r = one(output, "board status", PALANTIR)
        self.assertEqual(r["result"], "not checked")
        self.assertIn("missing", r["why"])
        for name in ("counts.postings", "counts.new", "counts.gone"):
            self.assertEqual(one(output, name, PALANTIR)["result"], "not checked")
        self.assertEqual(one(output, "live", PALANTIR, PALANTIR_CLAIMED[0])["result"], "not checked")
        self.assertEqual(one(output, "board status", VERKADA)["result"], "pass")
        self.assertEqual(code, 1)
        self.assertGreater(output["blocking_not_checked"], 0)

    def test_an_answer_whose_sha256_differs_from_the_trace_is_not_checked(self):
        f = self.w2()
        f.answers[PALANTIR].update(packed=gzip.compress(real_answer(PALANTIR)[1] + b"\n", 1))
        code, output, _ = f.write().run()
        r = one(output, "board status", PALANTIR)
        self.assertEqual(r["result"], "not checked")
        self.assertIn("the saved answer's SHA-256", r["why"])
        self.assertEqual(code, 1)

    def test_a_meta_file_that_contradicts_the_trace_is_not_checked(self):
        f = self.w2().write()
        path = f.run_dir / "boards" / VERKADA / "attempt-1.meta.json"
        meta = json.loads(path.read_text(encoding="utf-8"))
        meta["status"] = 404
        path.write_text(json.dumps(meta), encoding="utf-8")
        code, output, _ = f.run()
        r = one(output, "board status", VERKADA)
        self.assertEqual(r["result"], "not checked")
        self.assertIn("the meta file says HTTP 404, the trace says HTTP 200", r["why"])
        self.assertEqual(code, 1)

    # The memory version

    def test_a_memory_file_whose_sha256_differs_from_the_trace_is_not_checked(self):
        f = self.w2().write()
        path = f.state / f"{VERKADA}.json"
        path.write_bytes(path.read_bytes() + b"\n")
        code, output, _ = f.run()
        for name in ("counts.new", "counts.gone"):
            r = one(output, name, VERKADA)
            self.assertEqual(r["result"], "not checked")
            self.assertIn("SHA-256", r["why"])
        self.assertEqual(one(output, "new", VERKADA, "5302623007")["result"], "not checked")
        self.assertEqual(one(output, "gone", VERKADA, VERKADA_GONE[0])["result"], "not checked")
        self.assertEqual(one(output, "counts.postings", VERKADA)["result"], "pass")
        self.assertEqual(one(output, "live", VERKADA, "5302623007")["result"], "pass")
        self.assertEqual(code, 1)
        self.assertEqual(output["blocking_failed"], 0)
        self.assertGreater(output["blocking_not_checked"], 0)

    # new, live, gone

    def test_a_live_claim_for_an_id_not_in_the_answer_fails(self):
        f = self.w2()
        invented = copy.deepcopy(f.claim("5302623007"))
        invented.update(posting_id="9999999999", title="(not on the board)")
        f.summary["claims"].append(invented)
        code, output, _ = f.write().run()
        r = one(output, "live", VERKADA, "9999999999")
        self.assertEqual((r["result"], r["found"]["in_answer"]), ("fail", False))
        self.assertIn("not in the counted answer", r["why"])
        self.assertEqual(one(output, "location", VERKADA, "9999999999")["result"], "not checked")
        self.assertEqual(code, 1)

    def test_a_new_claim_for_an_id_the_memory_has_seen_fails(self):
        f = self.w2()
        seen = next(i for i in real_ids(VERKADA) if i not in f.diff["boards"][VERKADA]["new"])
        f.claim("5256796007")["posting_id"] = seen
        code, output, _ = f.write().run()
        r = one(output, "new", VERKADA, seen)
        self.assertEqual(r["result"], "fail")
        self.assertEqual(r["found"], {"in_answer": True, "seen_in_memory": True})
        self.assertIn("has already seen this id", r["why"])
        self.assertEqual(one(output, "live", VERKADA, seen)["result"], "pass")
        self.assertEqual(code, 1)

    def test_a_posting_claimed_twice_fails(self):
        f = self.w2()
        f.summary["claims"].append(copy.deepcopy(f.claim("5302623007")))
        code, output, _ = f.write().run()
        self.assertEqual([r["result"] for r in results_for(output, "new", VERKADA, "5302623007")], ["pass", "fail"])
        self.assertEqual(code, 1)

    def test_gone_entries_are_checked_against_the_memory_and_the_answer(self):
        f = self.w2()
        still_listed = next(i for i in real_ids(PALANTIR) if i not in f.diff["boards"][PALANTIR]["new"])
        f.summary["gone"][3]["posting_id"] = still_listed
        f.summary["gone"][0]["last_seen_run"] = "2026-11-09T210704Z"
        code, output, _ = f.write().run()
        r = one(output, "gone", PALANTIR, still_listed)
        self.assertEqual(r["result"], "fail")
        self.assertIn("still in the counted answer", r["why"])
        self.assertIn("the last run that listed it is 2026-11-20T114036Z",
                      one(output, "gone", VERKADA, VERKADA_GONE[0])["why"])
        self.assertEqual(code, 1)

    def test_a_gone_or_new_claim_on_an_unverified_board_fails(self):
        f = self.w2()
        f.summary["gone"].append({"board": MADE_UP, "posting_id": "123", "title": "x", "last_seen_run": REAL_RUN_ID})
        code, output, _ = f.write().run()
        r = one(output, "gone", MADE_UP, "123")
        self.assertEqual(r["result"], "fail")
        self.assertIn("unverified", r["why"])
        self.assertEqual(code, 1)

    # Location (not blocking)

    def test_location_categories_from_real_places(self):
        _, output, _ = self.w2().write().run()
        seen = {r["posting_id"]: r["found"]["category"] for r in results_for(output, "location")}
        self.assertEqual(seen, {"5302623007": "preferred", "4248001007": "preferred", "5198695007": "other US",
                                "5256796007": "cannot tell", PALANTIR_CLAIMED[0]: "preferred",
                                PALANTIR_CLAIMED[1]: "US remote", PALANTIR_CLAIMED[2]: "other US"})

    def test_a_location_category_mismatch_or_an_invented_place_fails(self):
        f = self.w2()
        f.claim("5302623007")["location"]["category"] = "other US"
        f.claim("5198695007")["location"]["places"] = ["Boston"]
        code, output, _ = f.write().run()
        r = one(output, "location", VERKADA, "5302623007")
        self.assertEqual((r["result"], r["blocking"], r["found"]["category"]), ("fail", False, "preferred"))
        self.assertIn("the checker reads 'preferred'", r["why"])
        self.assertIn("no listed place names 'Boston'", one(output, "location", VERKADA, "5198695007")["why"])
        self.assertEqual(code, 0)

    # Work authorization (not blocking)

    def test_work_authorization_with_no_sentences_on_verkada_5302623007_fails(self):
        f = self.w2()
        f.claim("5302623007")["work_authorization"] = {"sentences": [], "r5_phrases_found": False}
        code, output, _ = f.write().run()
        r = one(output, "work authorization", VERKADA, "5302623007")
        self.assertEqual((r["result"], r["blocking"]), ("fail", False))
        self.assertIn("This role does not offer visa sponsorship.", r["found"]["not_on_the_line"])
        self.assertEqual(code, 0)

    def test_work_authorization_quotes_must_be_in_the_text_and_splitters_may_differ(self):
        f = self.w2()
        f.claim("5198695007")["work_authorization"]["sentences"].append(
            "Candidates must hold a green card, which this posting never says.")
        code, output, _ = f.write().run()
        r = one(output, "work authorization", VERKADA, "5198695007")
        self.assertEqual(r["result"], "fail")
        self.assertEqual(len(r["found"]["claimed_not_in_text"]), 1)
        # One claimed sentence that holds the checker's two (4248001007) passes.
        self.assertEqual(one(output, "work authorization", VERKADA, "4248001007")["result"], "pass")
        self.assertEqual(code, 0)

    def test_a_claimed_sentence_longer_than_the_found_one_passes(self):
        f = self.w2()
        whole_item = ("This role does not offer visa sponsorship. Verkada sponsors for many other engineering roles "
                      + EM + " see open positions at https://www.verkada.com/careers/")
        wa = f.claim("5302623007")["work_authorization"]
        wa["sentences"] = [wa["sentences"][0], whole_item]
        code, output, _ = f.write().run()
        r = one(output, "work authorization", VERKADA, "5302623007")
        self.assertEqual(r["result"], "pass")
        self.assertEqual(len(r["found"]["sentences"]), 3)
        self.assertEqual(r["found"]["not_on_the_line"], [])
        self.assertEqual(code, 0)

    # Pay (not blocking)

    def test_the_valuation_sentence_as_pay_fails_and_the_real_pay_line_passes(self):
        f = self.w2()
        f.claim("4248001007")["pay"] = {"sentence": VALUATION, "amounts": [5800000000, 1000000000], "currency": "USD"}
        f.claim("5198695007")["pay"] = {"sentence": "a $5.8B valuation", "amounts": [5800000000], "currency": "USD"}
        code, output, _ = f.write().run()
        r = one(output, "pay", VERKADA, "4248001007")
        self.assertEqual((r["result"], r["blocking"]), ("fail", False))
        self.assertIn("not pay", r["why"])
        self.assertEqual(one(output, "pay", VERKADA, "5198695007")["result"], "fail")
        good = one(output, "pay", VERKADA, "5302623007")
        self.assertEqual(good["result"], "pass")
        self.assertEqual(good["found"]["amounts"], [[190000.0, 275000.0]])
        self.assertEqual(code, 0)

    def test_the_amounts_line_alone_passes_under_its_heading_and_a_wrong_amount_fails(self):
        f = self.w2()
        f.claim("5302623007")["pay"].update(sentence="$190,000" + EM + "$275,000 USD", amounts=[190000, 270000])
        code, output, _ = f.write().run()
        self.assertEqual(one(output, "pay", VERKADA, "4248001007")["result"], "pass")
        r = one(output, "pay", VERKADA, "5302623007")
        self.assertEqual(r["result"], "fail")
        self.assertIn("[190000, 270000]", r["why"])

    def test_no_pay_claimed_when_the_text_has_pay_fails(self):
        f = self.w2()
        f.claim(PALANTIR_CLAIMED[0])["pay"] = None
        f.claim("5302623007")["pay"].update(currency="EUR")
        code, output, _ = f.write().run()
        r = one(output, "pay", PALANTIR, PALANTIR_CLAIMED[0])
        self.assertEqual(r["result"], "fail")
        self.assertIn("$135,000 - $200,000/year", r["why"])
        self.assertIn("the claim says EUR", one(output, "pay", VERKADA, "5302623007")["why"])
        self.assertEqual(code, 0)

    # The run folder

    def test_an_unreadable_run_folder_exits_2(self):
        missing = self.tmp / "runs" / "no-such-run"
        done = subprocess.run([sys.executable, "-I", str(CHECKER), str(missing)], cwd=str(REPO),
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(json.loads(done.stdout)["results"], [])
        f = self.w2().write()
        (f.run_dir / "summary.json").write_text("{not json", encoding="utf-8")
        code, output, _ = f.run()
        self.assertEqual(code, 2)
        self.assertIn("summary", output["error"])
        (f.run_dir / "summary.json").unlink()
        self.assertEqual(f.run()[0], 2)
        f.write()
        (f.run_dir / "trace.jsonl").unlink()
        self.assertEqual(f.run()[0], 2)
        f.summary["run_id"] = "2026-11-26T090000.000000Z-W2"
        code, output, _ = f.write().run()
        self.assertEqual(code, 2)
        self.assertIn("names run 2026-11-26T090000.000000Z-W2", output["error"])

    def test_a_source_that_is_not_one_of_the_four_kinds_fails_the_live_claims(self):
        f = self.w2()
        f.summary["source"] = "a run of some kind"
        code, output, _ = f.write().run()
        self.assertTrue(all(r["result"] == "fail" for r in results_for(output, "live")))
        self.assertIn("is not live, a replay, seeded or staged", one(output, "live", VERKADA, "5302623007")["why"])
        self.assertEqual(code, 1)

    # A replay of the real OpenAI answer against the real memory

    def test_the_openai_replay_is_recounted_from_version_0_and_passes(self):
        f = w1_replay_fixture(self.tmp).write()
        code, output, seconds = f.run()
        failing = [(r["claim"], r["posting_id"], r["why"]) for r in output["results"] if r["result"] != "pass"]
        self.assertEqual(failing, [])
        self.assertEqual(code, 0)
        self.assertEqual(one(output, "counts.postings", OPENAI)["found"], 854)
        self.assertEqual(one(output, "counts.new", OPENAI)["found"], 136)
        self.assertEqual(one(output, "counts.gone", OPENAI)["found"], 99)
        self.assertEqual(len(results_for(output, "gone", OPENAI)), 99)
        self.assertEqual(one(output, "location", OPENAI, W1_CLAIMS[1]["posting_id"])["found"]["category"], "US remote")
        self.assertLess(seconds, 60)

    def test_a_quote_cut_short_fails_and_the_full_sentence_passes(self):
        posting = W1_CLAIMS[2]["posting_id"]
        full = W1_CLAIMS[2]["work_authorization"]["sentences"][0]
        f = w1_replay_fixture(self.tmp)
        _, output, _ = f.write().run()
        r = one(output, "work authorization", OPENAI, posting)
        self.assertEqual((r["result"], r["found"]["sentences"]), ("pass", [full]))
        f.claim(posting)["work_authorization"]["sentences"] = ["To comply with U.S."]
        code, output, _ = f.write().run()
        r = one(output, "work authorization", OPENAI, posting)
        self.assertEqual(r["result"], "fail")
        self.assertEqual(r["found"]["not_on_the_line"], [full])
        self.assertEqual(r["found"]["claimed_not_in_text"], [])
        self.assertEqual(code, 0)

    def test_pay_units_are_normalized_on_openai_compensation_lines(self):
        f = w1_replay_fixture(self.tmp)
        base = copy.deepcopy(W1_CLAIMS[0])
        heading = dict(copy.deepcopy(base), posting_id="e14fc37c-7ae5-4a6b-ba0d-a36860cf9bb2",
                       pay={"sentence": "$230K – $490K + Offers Equity", "amounts": [230000, 490000],
                            "currency": "USD"})
        units = dict(copy.deepcopy(base), posting_id="2796d32a-9f7c-4008-a2c5-50dd53b0f2fe",
                     pay={"sentence": "Compensation Range: $293K - $325K USD", "amounts": [293, 325],
                          "currency": "USD"})
        f.summary["claims"] += [heading, units]
        _, output, _ = f.write().run()
        r = one(output, "pay", OPENAI, heading["posting_id"])
        self.assertEqual((r["result"], r["found"]["amounts"]), ("pass", [[230000.0, 490000.0]]))
        r = one(output, "pay", OPENAI, units["posting_id"])
        self.assertEqual(r["result"], "fail")
        self.assertIn("the sentence holds 293,000.00 to 325,000.00", r["why"])

    def test_in_the_replay_live_needs_listed_on_and_isListed_true(self):
        f = w1_replay_fixture(self.tmp, not_listed=W1_CLAIMS[0]["posting_id"])
        claim = f.claim(W1_CLAIMS[2]["posting_id"])
        del claim["listed_on"]
        claim["live"] = True
        code, output, _ = f.write().run()
        r = one(output, "live", OPENAI, W1_CLAIMS[0]["posting_id"])
        self.assertEqual((r["result"], r["found"]["isListed"]), ("fail", False))
        self.assertIn("in a replay the claim must say listed_on", one(output, "live", OPENAI,
                                                                        W1_CLAIMS[2]["posting_id"])["why"])
        self.assertEqual(one(output, "live", OPENAI, W1_CLAIMS[1]["posting_id"])["result"], "pass")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
