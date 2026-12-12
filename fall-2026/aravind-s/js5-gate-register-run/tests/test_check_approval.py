"""The independent check of the approval gate (tools/check_approval.py, APPROVAL.md Section 8).

Every fixture here is built by hand from APPROVAL.md's file formats: a proposal folder, a fresh run with gzipped raw
answers in Ashby, Greenhouse and Lever shapes, and a queue folder. Every posting is labeled FIXTURE and none is real.
Nothing here imports job_agent/: the checker must agree with APPROVAL.md, not with the gate's code.

Run from the repo root:  python3 -m unittest tests.test_check_approval -v
"""

from __future__ import annotations

import ast
import copy
import gzip
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "tools" / "check_approval.py"
_spec = importlib.util.spec_from_file_location("check_approval", CHECKER)
check_approval = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_approval)
norm = check_approval.norm_text

AUTO = "<filled in by Fixture.write>"
PROFILE = b'{"name": "Jane Doe", "note": "FIXTURE profile of a fictional person"}\n'
FILTER_MD = ("# FILTER.md (FIXTURE)\n\n## Section 6: Older\n\n```json\n{\"version\": \"0.9\"}\n```\n\n"
             "## Section 7: Machine-readable copy\n\n```json\n{\n  \"version\": \"1.1\",\n"
             "  \"date\": \"2026-11-22\"\n}\n```\n\n## Section 8: Later\n\n```json\n{\"version\": \"9.9\"}\n```\n")
EFFECTS = "one new local file. Nothing is sent, no account is touched, no posting link is opened"
ROLLBACK = ("partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the laptop "
            "changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, the "
            "agent cannot undo that")
STARTED_WORK = "none: a revocation wins only if the decision has not been used"
NO_FACTS = {"addresses": [], "country": None, "workplace_type": None}

ASHBY_ID = "0f1e2d3c-0000-4000-8000-00000000a001"
GH_ID = 4012345007
LEVER_ID = "7a6b5c4d-0000-4000-8000-00000000c003"
ASHBY_KEY = f"ashby:fixture-ashby:{ASHBY_ID}"
GH_KEY = f"greenhouse:fixture-gh:{GH_ID}"
LEVER_KEY = f"lever:fixture-lever:{LEVER_ID}"

# The raw answers, in each board's shape (GATE.md's requests), with one posting each that is not proposed.
ASHBY_ANSWER = {"apiVersion": "1", "jobs": [
    {"id": ASHBY_ID, "title": "Software Engineer, Payments (FIXTURE)", "department": "FIXTURE",
     "employmentType": "FullTime", "location": "San Francisco", "workplaceType": "Hybrid",
     "address": {"postalAddress": {"addressCountry": "United States", "addressRegion": "California",
                                   "addressLocality": " San Francisco "}},
     "secondaryLocations": [{"location": "New York City", "address": {"postalAddress": {"addressRegion": "NY"}}},
                            {"location": "   "}, {"location": None}],
     "isListed": True, "publishedAt": "2026-12-01T10:00:00.000+00:00",
     "jobUrl": f"https://jobs.ashbyhq.com/fixture-ashby/{ASHBY_ID}",
     "descriptionPlain": "FIXTURE posting, not a real job.\n\nYou will build payment APIs in Python."},
    {"id": "0f1e2d3c-0000-4000-8000-00000000a002", "title": "Data Engineer (FIXTURE, not proposed)",
     "employmentType": "FullTime", "location": "Seattle", "secondaryLocations": [],
     "jobUrl": "https://jobs.ashbyhq.com/fixture-ashby/0f1e2d3c-0000-4000-8000-00000000a002",
     "descriptionPlain": "FIXTURE."},
]}
GH_ANSWER = {"jobs": [
    {"id": GH_ID, "internal_job_id": 99, "title": "Backend Engineer (FIXTURE)",
     "absolute_url": f"https://job-boards.greenhouse.io/fixture-gh/jobs/{GH_ID}",
     "location": {"name": "Boston, MA; Remote - US;  "},
     "metadata": [{"id": 1, "name": "Published Pay Range", "value": None, "value_type": "currency_range"},
                  {"id": 2, "name": "Employment Type", "value": "FULL-TIME", "value_type": "single_select"}],
     "updated_at": "2026-12-01T10:00:00-05:00",
     "content": ("&lt;h3&gt;&lt;strong&gt;FIXTURE role&lt;/strong&gt;&lt;/h3&gt;\n&lt;p&gt;Build&amp;nbsp;APIs "
                 "&amp;amp; services.&lt;/p&gt;&lt;ul&gt;&lt;li&gt;Python&lt;/li&gt;&lt;li&gt;Explain the "
                 "&amp;lt;br&amp;gt; tag&lt;/li&gt;&lt;/ul&gt;")},
    {"id": 4012345008, "title": "Account Executive (FIXTURE, not proposed)",
     "absolute_url": "https://job-boards.greenhouse.io/fixture-gh/jobs/4012345008", "location": {"name": "London"},
     "metadata": [], "content": "&lt;p&gt;FIXTURE&lt;/p&gt;"},
], "meta": {"total": 2}}
LEVER_ANSWER = [
    {"id": LEVER_ID, "text": "Platform Engineer - FIXTURE",
     "hostedUrl": f"https://jobs.lever.co/fixture-lever/{LEVER_ID}",
     "categories": {"commitment": "full-time", "location": "Seattle, WA", "allLocations": ["Seattle, WA", "Austin, TX"],
                    "team": "FIXTURE"},
     "descriptionPlain": "FIXTURE intro, not a real job.",
     "lists": [{"text": "What you will do", "content": "<li>Run services</li><li>Write Go &amp; Python</li>"},
               {"text": "What we need", "content": "\n<li>Three years of backend work</li>\n"}],
     "additionalPlain": "FIXTURE closing.", "createdAt": 1796000000000, "workplaceType": "hybrid", "country": "US"},
    {"id": "7a6b5c4d-0000-4000-8000-00000000c004", "text": "Intern (FIXTURE, not proposed)",
     "hostedUrl": "https://jobs.lever.co/fixture-lever/7a6b5c4d-0000-4000-8000-00000000c004",
     "categories": {"commitment": "Internship", "location": "Denver, CO", "allLocations": []},
     "descriptionPlain": "FIXTURE.", "lists": [], "additionalPlain": ""},
]

# The same postings as the gate would bind them, worked out by hand from Section 2's field table.
ASHBY_BOUND = {"system": "ashby", "board": "fixture-ashby", "id": ASHBY_ID,
               "url": f"https://jobs.ashbyhq.com/fixture-ashby/{ASHBY_ID}",
               "title": "Software Engineer, Payments (FIXTURE)", "locations": ["San Francisco", "New York City"],
               "employment_type": "FullTime",
               "description": "FIXTURE posting, not a real job.\n\nYou will build payment APIs in Python.",
               "location_facts": {"addresses": [
                   {"country": "United States", "region": "California", "locality": "San Francisco"},
                   {"country": None, "region": "NY", "locality": None}], "country": None, "workplace_type": "Hybrid"}}
GH_BOUND = {"system": "greenhouse", "board": "fixture-gh", "id": str(GH_ID),
            "url": f"https://job-boards.greenhouse.io/fixture-gh/jobs/{GH_ID}", "title": "Backend Engineer (FIXTURE)",
            "locations": ["Boston, MA", "Remote - US"], "employment_type": "FullTime",
            "description": "FIXTURE role\nBuild APIs & services.\nPython\nExplain the <br> tag",
            "location_facts": NO_FACTS}
LEVER_BOUND = {"system": "lever", "board": "fixture-lever", "id": LEVER_ID,
               "url": f"https://jobs.lever.co/fixture-lever/{LEVER_ID}", "title": "Platform Engineer - FIXTURE",
               "locations": ["Seattle, WA", "Austin, TX"], "employment_type": "FullTime",
               "description": ("FIXTURE intro, not a real job.\nWhat you will do\nRun services\nWrite Go & Python\n"
                               "What we need\nThree years of backend work\nFIXTURE closing."),
               "location_facts": {"addresses": [], "country": "US", "workplace_type": "hybrid"}}
BOARD_URL = {"ashby:fixture-ashby": "https://api.ashbyhq.com/posting-api/job-board/fixture-ashby",
             "greenhouse:fixture-gh": "https://boards-api.greenhouse.io/v1/boards/fixture-gh/jobs?content=true",
             "lever:fixture-lever": "https://api.lever.co/v0/postings/fixture-lever?mode=json"}


def utc(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def key_of(posting: dict) -> str:
    return f"{posting['system']}:{posting['board']}:{posting['id']}"


def run_checker(*argv):
    """(exit code, printed report) of one run of the checker's main()."""
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        try:
            code = check_approval.main([str(arg) for arg in argv])
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue()


class Fixture:
    """One temporary repo with a consistent decision used once: three postings (approve, refuse, escalate), the
    answers saved at use, and queue.v1.json holding the approved posting. Tests change the dicts, then write()."""

    def __init__(self, test, repo: Path = None, start: datetime = datetime(2026, 12, 7, 4, 0, 0)):
        if repo is None:
            tmp = tempfile.TemporaryDirectory()
            test.addCleanup(tmp.cleanup)
            repo = Path(tmp.name)
            (repo / "persona").mkdir()
            (repo / "persona" / "jane-doe.json").write_bytes(PROFILE)
            (repo / "FILTER.md").write_text(FILTER_MD, encoding="utf-8")
        self.repo = repo
        self.pid = "p-" + start.strftime("%Y-%m-%dT%H%M%SZ")
        self.did = "d-" + self.pid
        self.folder = repo / "js5" / "approvals" / self.pid
        decided = start + timedelta(minutes=30)
        used = start + timedelta(hours=1)
        self.fresh_run = "js5/runs/" + used.strftime("%Y-%m-%dT%H%M%SZ") + "-gate-use"
        self.answers = {"ashby:fixture-ashby": copy.deepcopy(ASHBY_ANSWER),
                        "greenhouse:fixture-gh": copy.deepcopy(GH_ANSWER),
                        "lever:fixture-lever": copy.deepcopy(LEVER_ANSWER)}
        self.meta_changes = {}
        self.write_answers = True
        self.written = False
        self.bound = {
            "action": "write-apply-queue",
            "target": {"queue": "js5/queue", "postings": []},
            "reason": "kept by FILTER.md 1.1 for Jane Doe (FIXTURE), within the top 5 postings not yet decided",
            "effects": EFFECTS,
            "evidence": {"filter_version": "1.1", "profile_sha256": hashlib.sha256(PROFILE).hexdigest()},
            "rollback": ROLLBACK,
            "scope": {"boards": [], "answers_from": {}},
        }
        self.proposal = {"format": "job-agent-proposal/1", "proposal_id": self.pid, "created_at": utc(start),
                         "bound": self.bound, "display": {"ranks": {}, "scores": {}, "cautions": {}, "waiting": []},
                         "fingerprint": AUTO, "posting_hashes": AUTO}
        self.review_page = f"# Review of {self.pid} (FIXTURE)\n\nAction: write-apply-queue\n".encode("utf-8")
        self.review = {"proposal_id": self.pid, "fingerprint": AUTO, "review_page_sha256": AUTO,
                       "review_started_at": utc(start + timedelta(minutes=5))}
        self.decision = {"format": "job-agent-decision/1", "decision_id": self.did, "proposal_id": self.pid,
                         "fingerprint": AUTO, "review_page_sha256": AUTO, "approver": "aravind",
                         "authority": "runs the agent and answers for what it writes (rule 2)",
                         "confirmation": AUTO, "outcomes": [],
                         "review_started_at": utc(start + timedelta(minutes=5)), "decided_at": utc(decided),
                         "expires_at": utc(decided + timedelta(hours=24))}
        self.set_postings([ASHBY_BOUND, GH_BOUND, LEVER_BOUND],
                          {ASHBY_KEY: "approve", GH_KEY: "refuse", LEVER_KEY: "escalate"})
        self.closed = {"by": "use", "decision_id": self.did, "proposal_id": self.pid, "used_at": utc(used),
                       "fingerprint": AUTO, "fresh_run": self.fresh_run, "fresh_sources": AUTO,
                       "fresh_filter_version": "1.1", "fresh_profile_sha256": hashlib.sha256(PROFILE).hexdigest()}
        self.queue_written = {"decision_id": self.did, "queue_file": "queue.v1.json",
                              "written_at": utc(used + timedelta(seconds=1))}
        self.queue = [self.queue_version(1)]

    def set_postings(self, postings, outcomes: dict):
        """The proposal's postings, its scope, and one outcome per posting."""
        self.bound["target"]["postings"] = copy.deepcopy(list(postings))
        boards = sorted({f"{p['system']}:{p['board']}" for p in postings})
        self.bound["scope"] = {"boards": boards, "answers_from": {b: "runs/FIXTURE-run" for b in boards}}
        self.decision["outcomes"] = []
        for posting in postings:
            entry = {"system": posting["system"], "board": posting["board"], "id": posting["id"],
                     "outcome": outcomes[key_of(posting)], "reason": f"FIXTURE reason for {posting['title']}"}
            if entry["outcome"] == "escalate":
                entry["escalated_to"] = "the employer's recruiting team (FIXTURE)"
            self.decision["outcomes"].append(entry)

    def queue_version(self, number: int, prior=()):
        """A queue version written by this decision: the prior postings, then the approved ones (filled in)."""
        return {"format": "job-agent-queue/1", "version": number,
                "previous": None if number == 1 else f"queue.v{number - 1}.json",
                "written_at": self.queue_written["written_at"], "decision_id": self.did, "proposal_id": self.pid,
                "fingerprint": AUTO, "added": AUTO, "postings": AUTO, "_prior": copy.deepcopy(list(prior))}

    def approved(self):
        approve = {key_of(o) for o in self.decision["outcomes"] if o["outcome"] == "approve"}
        return [p for p in self.bound["target"]["postings"] if key_of(p) in approve]

    def write(self):
        """Fill in the derived values still marked AUTO, then write every file."""
        fp = check_approval.fingerprint(self.bound)
        page_sha = hashlib.sha256(self.review_page).hexdigest()
        fill(self.proposal, fingerprint=fp, posting_hashes={
            key_of(p): check_approval.posting_hash(p) for p in self.bound["target"]["postings"]})
        fill(self.review, fingerprint=self.proposal["fingerprint"], review_page_sha256=page_sha)
        fill(self.decision, fingerprint=self.proposal["fingerprint"], review_page_sha256=page_sha,
             confirmation=self.proposal["fingerprint"][:8])
        self.folder.mkdir(parents=True, exist_ok=True)
        dump(self.folder / "proposal.json", self.proposal)
        (self.folder / "REVIEW.md").write_bytes(self.review_page)
        dump(self.folder / "review.json", self.review)
        dump(self.folder / "decision.json", self.decision)
        if self.closed is not None:
            fill(self.closed, fingerprint=self.decision["fingerprint"], fresh_sources=self.sources())
            dump(self.folder / "closed.json", self.closed)
        if self.queue_written is not None:
            dump(self.folder / "queue-written.json", self.queue_written)
        queue_dir = self.repo / "js5" / "queue"
        queue_dir.mkdir(parents=True, exist_ok=True)
        for version in self.queue:
            version = dict(version)
            prior = version.pop("_prior", [])
            fill(version, fingerprint=self.decision["fingerprint"], added=[key_of(p) for p in self.approved()],
                 postings=prior + copy.deepcopy(self.approved()))
            dump(queue_dir / f"queue.v{version['version']}.json", version)
        if self.write_answers:
            for board, answer in self.answers.items():
                system, name = board.split(":")
                folder = self.repo / self.fresh_run / "boards" / f"{system}-{name}"
                folder.mkdir(parents=True, exist_ok=True)
                raw = answer if isinstance(answer, bytes) else json.dumps(answer).encode("utf-8")
                (folder / "attempt-1.json.gz").write_bytes(gzip.compress(raw))
                meta = {"body_file": "attempt-1.json.gz", "bytes": len(raw), "headers": {},
                        "note": "the SHA-256 is of the uncompressed answer", "received_at": self.closed_used_at(),
                        "retry": False, "sha256": hashlib.sha256(raw).hexdigest(), "source": "live", "status": 200,
                        "url": BOARD_URL[board]}
                meta.update(self.meta_changes.get(board, {}))
                dump(folder / "attempt-1.meta.json", meta)
        self.written = True
        return self

    def raw(self, board: str) -> bytes:
        answer = self.answers[board]
        return answer if isinstance(answer, bytes) else json.dumps(answer).encode("utf-8")

    def sources(self):
        """closed.json's fresh_sources for the saved answers: board, status, sha256 and file."""
        out = []
        for board in sorted(set(self.answers) & set(self.bound["scope"]["boards"])):
            system, name = board.split(":")
            out.append({"board": board, "status": self.meta_changes.get(board, {}).get("status", 200),
                        "sha256": hashlib.sha256(self.raw(board)).hexdigest(),
                        "file": f"{self.fresh_run}/boards/{system}-{name}/attempt-1.json.gz"})
        return out

    def closed_used_at(self):
        return self.closed.get("used_at", "2026-12-07T05:00:00Z") if isinstance(self.closed, dict) else None

    def edit(self, name: str, change):
        """Change one written file of the proposal folder in place (after write)."""
        path = self.folder / name
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        dump(path, data)

    def check(self, *extra):
        """Run the checker on this proposal by its bare id."""
        return run_checker(self.pid, "--repo", self.repo, *extra)


def fill(record: dict, **values):
    """Replace each top-level value still marked AUTO."""
    for key, value in values.items():
        if record.get(key) == AUTO:
            record[key] = value


def dump(path: Path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def failures(output: str) -> str:
    """The report's FAIL lines and their problems, for messages and searching."""
    keep, inside = [], False
    for line in output.splitlines():
        if line.startswith("  FAIL") or line.startswith("  ERROR"):
            inside = True
            keep.append(line)
        elif line.startswith("          - ") and inside:
            keep.append(line)
        else:
            inside = False
    return "\n".join(keep)


# ---------------------------------------------------------------------------------------------------------------


class CanonicalFormTest(unittest.TestCase):
    """Section 2's canonical form, pinned by bytes written out by hand from its rules (not by the checker's code)."""

    BOUND = {
        "action": " write-apply-queue ",
        "target": {"queue": "js5/queue", "postings": [
            {"system": "lever", "board": "fixture-lever", "id": "L-1", "url": None,
             "title": "  Platform\tEngineer  (FIXTURE) ", "locations": ["Seattle, WA", "Austin, TX"],
             "employment_type": "FullTime", "description": "Line one.\n\n  Line two."},
            {"system": "greenhouse", "board": "fixture-gh", "id": "42", "url": "https://example.test/42",
             "title": "Cafe\N{COMBINING ACUTE ACCENT} Engineer FIXTURE", "locations": [], "employment_type": None,
             "description": ""},
        ]},
        "reason": "kept by FILTER.md 1.1",
        "effects": "one new local file",
        "evidence": {"filter_version": "1.1", "profile_sha256": "fixture-profile-sha"},
        "rollback": "partial",
        "limits": {"max": 5, "strict": True},
        "scope": {"boards": ["lever:fixture-lever", "greenhouse:fixture-gh"],
                  "answers_from": {"lever:fixture-lever": "run-a", "greenhouse:fixture-gh": "run-b"}},
    }
    # Worked out by hand from Section 2: NFC turns "e" + U+0301 into U+00E9, which ensure_ascii writes as an escape
    # (a backslash, then u00e9); every whitespace run becomes one space and the ends are trimmed; each posting's
    # locations, the postings (by system, board, id) and the scope's boards are sorted; keys are sorted.
    LITERAL = (rb'{"action":"write-apply-queue","effects":"one new local file","evidence":{"filter_version":"1.1",'
               rb'"profile_sha256":"fixture-profile-sha"},"limits":{"max":5,"strict":true},'
               rb'"reason":"kept by FILTER.md 1.1","rollback":"partial","scope":{"answers_from":'
               rb'{"greenhouse:fixture-gh":"run-b","lever:fixture-lever":"run-a"},"boards":["greenhouse:fixture-gh",'
               rb'"lever:fixture-lever"]},"target":{"postings":[{"board":"fixture-gh","description":"",'
               rb'"employment_type":null,"id":"42","locations":[],"system":"greenhouse",'
               rb'"title":"Caf' b"\x5cu00e9" rb' Engineer FIXTURE","url":"https://example.test/42"},'
               rb'{"board":"fixture-lever","description":"Line one. Line two.","employment_type":"FullTime",'
               rb'"id":"L-1","locations":["Austin, TX","Seattle, WA"],"system":"lever",'
               rb'"title":"Platform Engineer (FIXTURE)","url":null}],'
               rb'"queue":"js5/queue"}}')
    LEVER_LITERAL = (rb'{"board":"fixture-lever","description":"Line one. Line two.","employment_type":"FullTime",'
                     rb'"id":"L-1","locations":["Austin, TX","Seattle, WA"],"system":"lever",'
                     rb'"title":"Platform Engineer (FIXTURE)","url":null}')

    def test_canonical_bytes_and_fingerprint_match_the_hand_written_literal(self):
        self.assertEqual(check_approval.canonical_bytes(check_approval.canonical_bound(self.BOUND)), self.LITERAL)
        self.assertEqual(check_approval.fingerprint(self.BOUND), hashlib.sha256(self.LITERAL).hexdigest())
        self.assertRegex(check_approval.fingerprint(self.BOUND), r"\A[0-9a-f]{64}\Z")

    def test_posting_hash_matches_the_hand_written_literal(self):
        lever = self.BOUND["target"]["postings"][0]
        self.assertEqual(check_approval.posting_hash(lever), hashlib.sha256(self.LEVER_LITERAL).hexdigest())

    def test_key_order_does_not_change_the_fingerprint(self):  # G2
        reordered = json.loads(json.dumps(self.BOUND), object_pairs_hook=lambda pairs: dict(reversed(pairs)))
        self.assertNotEqual(list(reordered), list(self.BOUND))
        self.assertEqual(check_approval.fingerprint(reordered), check_approval.fingerprint(self.BOUND))

    def test_an_extra_key_in_bound_changes_the_fingerprint(self):  # G6, wrong version 1
        extra = copy.deepcopy(self.BOUND)
        extra["environment"] = "production"
        self.assertNotEqual(check_approval.fingerprint(extra), check_approval.fingerprint(self.BOUND))

    def test_formatting_and_order_do_not_change_the_fingerprint(self):  # G20, wrong versions 10 and 12
        moved = copy.deepcopy(self.BOUND)
        moved["target"]["postings"].reverse()
        moved["target"]["postings"][1]["locations"].reverse()
        moved["target"]["postings"][1]["description"] = "  Line   one.\r\n\tLine two.\n"
        moved["scope"]["boards"].reverse()
        self.assertEqual(check_approval.fingerprint(moved), check_approval.fingerprint(self.BOUND))

    def test_a_float_is_refused(self):
        with self.assertRaises(check_approval.NotCanonical):
            check_approval.fingerprint(dict(self.BOUND, limits={"max": 5.0}))


class FieldTableTest(unittest.TestCase):
    """Section 2's field table, tag handling and missing values, on each system's raw shape."""

    def test_ashby_fields(self):
        posting = check_approval.ashby_posting(ASHBY_ANSWER["jobs"][0], "fixture-ashby")
        self.assertEqual(posting, ASHBY_BOUND)  # location first, then secondaryLocations; blank and null left out

    def test_greenhouse_fields(self):
        posting = check_approval.greenhouse_posting(GH_ANSWER["jobs"][0], "fixture-gh")
        self.assertEqual(posting["id"], "4012345007")  # an integer written as text
        self.assertEqual(posting["locations"], ["Boston, MA", "Remote - US"])
        self.assertEqual(posting["employment_type"], "FullTime")
        self.assertEqual(norm(posting["description"]), norm(GH_BOUND["description"]))
        self.assertEqual({k: v for k, v in posting.items() if k != "description"},
                         {k: v for k, v in GH_BOUND.items() if k != "description"})

    def test_greenhouse_content_decodes_entities_before_the_tag_handling(self):
        job = {"id": 1, "title": "FIXTURE", "content": (
            "&lt;p&gt;Explain the &amp;lt;br&amp;gt; tag&lt;/p&gt;&lt;ul&gt;&lt;li&gt;one&lt;/li&gt;&lt;li&gt;two"
            "&lt;/li&gt;&lt;/ul&gt;&lt;p&gt;&lt;strong&gt;Bold&lt;/strong&gt;text and R&amp;amp;D&lt;/p&gt;")}
        description = check_approval.greenhouse_posting(job, "fixture-gh")["description"]
        self.assertEqual(norm(description), "Explain the <br> tag one two Boldtext and R&D")
        self.assertIn("one\n", description)  # li, ul and p are block tags: line breaks
        self.assertNotIn("<p>", description)

    def test_tag_handling_block_tags_other_tags_and_entities(self):
        text = check_approval.tag_handling("a<br>b<br/>c<span>d</span>e<hr>f<td>g</td><h4>h</h4>i &lt;p&gt; j")
        self.assertEqual(text, "a\nb\ncdefg\nh\ni <p> j")  # span, hr and td are not block tags: removed, no space
        self.assertEqual(check_approval.tag_handling("a<hr>b"), "ab")  # Section 2, step 3's own example

    def test_tag_handling_follows_the_five_steps_exactly(self):  # Section 2, tag handling 1 to 5
        th = check_approval.tag_handling
        self.assertEqual(th("a< / P class='x' >b<BLOCKQUOTE>c"), "a\nb\nc")  # any case, spaces, attributes
        self.assertEqual(th("a<pre>b</pre>c<section>d"), "abc\nd")  # pre is not p: the pattern's \\b
        self.assertEqual(th("a<!-- x > y -->b"), "a y -->b")  # step 3 is <[^>]*>, nothing more
        self.assertEqual(th("&amp;lt;p&amp;gt;", greenhouse=True), "<p>")  # decoded twice, never a tag
        self.assertEqual(th("&lt;p&gt;x", greenhouse=True), "x")  # Greenhouse's escaped HTML is a tag after step 1
        self.assertEqual(th("&lt;p&gt;x"), "<p>x")  # not Greenhouse: the entity decodes after the tags
        self.assertEqual(th("&amp R&ampD"), "& R&D")  # old entities without a semicolon (html.unescape)
        self.assertEqual(th("  a \t\u00a0 b  <p>\n\n   <p> c\u2003d "), "a b\nc\u2003d")  # step 5's set only

    def test_greenhouse_locations_split_at_semicolons(self):
        job = {"id": 1, "title": "FIXTURE", "location": {"name": "San Francisco, CA; Remote - US ;  ;New York, NY"}}
        self.assertEqual(check_approval.greenhouse_posting(job, "b")["locations"],
                         ["San Francisco, CA", "Remote - US", "New York, NY"])
        for location in ("Boston", {"name": None}, None, {"name": "  "}):
            self.assertEqual(check_approval.greenhouse_posting({"id": 1, "location": location}, "b")["locations"], [])

    def test_greenhouse_employment_type(self):
        fixed_term = "Full Time - Fixed Term Employment"
        cases = [("full-time", "FullTime"), ("Full-Time", "FullTime"), ("FULL-TIME", "FullTime"),
                 (" Full-Time ", "FullTime"), (fixed_term, fixed_term), ("Intern/Co-op", "Intern/Co-op"), ("", None),
                 ("   ", None), (None, None), (["Full-Time"], None)]
        for value, expected in cases:
            with self.subTest(value=value):
                job = {"id": 1, "metadata": [{"name": "Published Pay Range", "value": None},
                                             {"name": "Employment Type", "value": value}]}
                self.assertEqual(check_approval.greenhouse_posting(job, "b")["employment_type"], expected)
        # the first item named exactly Employment Type WHOSE VALUE IS TEXT
        job = {"id": 1, "metadata": [{"name": "Employment Type", "value": None},
                                     {"name": "Employment Type", "value": "full-time"}]}
        self.assertEqual(check_approval.greenhouse_posting(job, "b")["employment_type"], "FullTime")
        job = {"id": 1, "metadata": [{"name": "employment type", "value": "Full-Time"}]}
        self.assertIsNone(check_approval.greenhouse_posting(job, "b")["employment_type"])  # named exactly
        for metadata in ([], None, [{"name": "Pay", "value": "Full-Time"}]):
            posting = check_approval.greenhouse_posting({"id": 1, "metadata": metadata}, "b")
            self.assertIsNone(posting["employment_type"])

    def test_lever_fields_and_description_order(self):
        posting = check_approval.lever_posting(LEVER_ANSWER[0], "fixture-lever")
        self.assertEqual(norm(posting.pop("description")), norm(LEVER_BOUND["description"]))
        self.assertEqual(posting, {k: v for k, v in LEVER_BOUND.items() if k != "description"})
        job = {"id": "x", "text": "FIXTURE", "descriptionPlain": "First.",
               "lists": [{"text": "Heading A", "content": "<li>a1</li><li>a2</li>"},
                         {"text": "Heading B", "content": "<p>b1 &amp; b2</p>"}], "additionalPlain": "Last."}
        lines = [line for line in check_approval.lever_posting(job, "b")["description"].split("\n") if line.strip()]
        self.assertEqual(lines, ["First.", "Heading A", "a1", "a2", "Heading B", "b1 & b2", "Last."])

    def test_lever_locations(self):
        def locations(categories):
            return check_approval.lever_posting({"id": "x", "categories": categories}, "b")["locations"]
        self.assertEqual(locations({"allLocations": ["Seattle, WA", " ", 5, "Austin, TX"], "location": "Denver, CO"}),
                         ["Seattle, WA", "Austin, TX"])
        self.assertEqual(locations({"allLocations": [], "location": "Denver, CO"}), ["Denver, CO"])
        self.assertEqual(locations({"location": " Denver, CO "}), ["Denver, CO"])
        self.assertEqual(locations({}), [])
        # allLocations is read only when it is a list, and falls back when it gives no non-blank text
        self.assertEqual(locations({"allLocations": "Seattle, WA", "location": "Denver, CO"}), ["Denver, CO"])
        self.assertEqual(locations({"allLocations": [" ", None, 3], "location": "Denver, CO"}), ["Denver, CO"])
        self.assertEqual(locations({"allLocations": {"a": "Seattle"}, "location": None}), [])

    def test_lever_commitment(self):
        cases = [("full-time", "FullTime"), ("internship", "Intern"), (" INTERNSHIP ", "Intern"),
                 (" Full-Time\n", "FullTime"), (" Contract ", "Contract"), ("Contract", "Contract"),
                 ("Fixed-Term", "Fixed-Term"), ("", None), (None, None), (3, None)]
        for value, expected in cases:
            with self.subTest(value=value):
                posting = check_approval.lever_posting({"id": "x", "categories": {"commitment": value}}, "b")
                self.assertEqual(posting["employment_type"], expected)

    def test_missing_values(self):
        jobs = {"ashby": {"id": "x", "jobUrl": 5, "title": None, "employmentType": " ", "descriptionPlain": 7,
                          "location": 3, "secondaryLocations": "Boston"},
                "greenhouse": {"id": 9, "absolute_url": "  ", "title": 1, "content": None},
                "lever": {"id": "x", "hostedUrl": None, "text": ["FIXTURE"], "categories": "full-time",
                          "descriptionPlain": None, "lists": "none", "additionalPlain": 2}}
        for system, job in jobs.items():
            with self.subTest(system=system):
                posting = check_approval.ADAPTERS[system](job, "b")
                self.assertIsNone(posting["url"])
                self.assertEqual(posting["title"], "")
                self.assertEqual(posting["description"], "")
                self.assertIsNone(posting["employment_type"])
                self.assertEqual(posting["locations"], [])
                self.assertEqual(posting["location_facts"], {"addresses": [], "country": None,
                                                             "workplace_type": None})

    def test_text_values_are_trimmed(self):
        job = {"id": "  x  ", "title": "  FIXTURE title  ", "jobUrl": " https://example.test/x ",
               "employmentType": " FullTime ", "descriptionPlain": "\n FIXTURE \n", "location": " Austin "}
        posting = check_approval.ashby_posting(job, "b")
        self.assertEqual((posting["id"], posting["title"], posting["url"], posting["employment_type"],
                          posting["description"], posting["locations"]),
                         ("x", "FIXTURE title", "https://example.test/x", "FullTime", "FIXTURE", ["Austin"]))

    def test_readings_settled_by_1_1(self):
        """Questions APPROVAL.md 1.1 answered (Section 2, step 2 and the field table)."""
        self.assertEqual(norm("a\N{NO-BREAK SPACE} b"), "a b")  # a no-break space is whitespace (Python's str.split)
        self.assertEqual(norm("a\u2028b\u001cc\u001fd"), "a b c d")  # U+2028 and U+001C to U+001F are too
        self.assertEqual(norm("a\u200bb\ufeff"), "a\u200bb\ufeff")  # U+200B and U+FEFF are not
        lever = check_approval.lever_posting({"id": "x", "categories": {"commitment": "Full-time"}}, "b")
        self.assertEqual(lever["employment_type"], "FullTime")  # Lever's mapping ignores case, like Greenhouse's
        self.assertEqual(check_approval.tag_handling("a<BR>b"), "a\nb")  # tag names in any case
        self.assertEqual(check_approval.normalize({" a ": 1}), {"a": 1})  # object keys are strings, so normalized


class CheckerTest(unittest.TestCase):
    """The whole check on hand-built folders: a consistent one passes; each listed failure fails (exit 1)."""

    def assertFails(self, fx, *phrases, code=1):
        """Write the fixture if a test has not, run the check, and expect the exit code and each phrase."""
        if not fx.written:
            fx.write()
        exit_code, output = fx.check()
        self.assertEqual(exit_code, code, output)
        for phrase in phrases:
            self.assertIn(phrase, failures(output), output)
        return output

    def test_a_consistent_folder_passes(self):
        code, output = Fixture(self).write().check()
        self.assertEqual(code, 0, output)
        for line in ("PASS  1 proposal", "PASS  2 decision", "PASS  3 closing", "PASS  4 fresh content",
                     "PASS  5 queue", "INFO  6 evidence now", "PASS  5g all queue versions"):
            self.assertIn(line, output)
        self.assertIn("Summary: 5 passed, 0 failed, 1 informational", output)
        self.assertIn("FILTER.md version now '1.1', bound '1.1': same", output)

    def test_the_folder_path_works_like_the_bare_id(self):
        fx = Fixture(self).write()
        code, output = run_checker(fx.folder, "--repo", fx.repo)
        self.assertEqual(code, 0, output)

    def test_formatting_only_changes_in_the_fresh_answers_pass(self):  # rule 3, G20 and G21
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"]["jobs"][0]["descriptionPlain"] = (
            "  FIXTURE posting,   not a real job.\n\n\n\tYou will build payment APIs in Python.  ")
        gh = fx.answers["greenhouse:fixture-gh"]["jobs"][0]
        gh["content"] = ("&lt;div&gt;&lt;h2&gt;FIXTURE role&lt;/h2&gt;&lt;/div&gt;&lt;div&gt;Build&amp;nbsp;APIs "
                         "&amp;amp;   services.&lt;/div&gt;&lt;ol&gt;&lt;li&gt;&lt;em&gt;Python&lt;/em&gt;&lt;/li&gt;"
                         "&lt;li&gt;Explain the &amp;lt;br&amp;gt; tag&lt;/li&gt;&lt;/ol&gt;")
        gh["updated_at"] = "2026-12-07T04:59:00-05:00"
        gh["location"]["name"] = "Remote - US;Boston, MA"
        lever = fx.answers["lever:fixture-lever"][0]
        lever["categories"]["allLocations"].reverse()
        lever["lists"][0]["content"] = "<ul>\n  <li>Run services</li>\n  <li>Write Go &amp; Python</li>\n</ul>"
        code, output = fx.write().check()
        self.assertEqual(code, 0, output)

    def test_a_display_change_after_the_decision_passes(self):  # G19: scores and ranks are not bound
        fx = Fixture(self).write()
        fx.edit("proposal.json", lambda p: p["display"].update(ranks={ASHBY_KEY: 3}, scores={ASHBY_KEY: 55}))
        code, output = fx.check()
        self.assertEqual(code, 0, output)

    def test_a_queued_posting_that_was_not_approved_fails(self):
        fx = Fixture(self)
        fx.queue[0].update(added=[ASHBY_KEY, GH_KEY], postings=[ASHBY_BOUND, GH_BOUND])
        self.assertFails(fx, f"{GH_KEY} is in queue.v1.json's added list but was not approved in this decision",
                         f"queue.v1.json queues {GH_KEY}, which was not approved in {fx.did}")

    def test_a_revoked_decision_whose_postings_are_queued_fails(self):  # G13, wrong version 6
        fx = Fixture(self)
        fx.closed = {"by": "revoke", "revoked_by": "aravind", "authority": "rule 2", "reason": "FIXTURE",
                     "revoked_at": "2026-12-07T04:45:00Z", "decision_id": fx.did, "proposal_id": fx.pid,
                     "started_work": STARTED_WORK}
        fx.queue_written = None
        self.assertFails(fx, "closed by revoke, yet queue.v1.json names this decision",
                         f"queue.v1.json names {fx.did}, which fails check(s): 3 closing")

    def test_a_cancelled_decision_whose_postings_are_queued_fails(self):
        fx = Fixture(self)
        fx.closed = {"by": "cancel", "decision_id": fx.did, "proposal_id": fx.pid,
                     "cancelled_at": "2026-12-07T05:00:00Z", "changes": [{"posting": ASHBY_KEY,
                                                                          "fields": ["description"]}],
                     "fresh_run": fx.fresh_run}
        fx.queue_written = None
        self.assertFails(fx, "closed by cancel, yet queue.v1.json names this decision")

    def test_a_revoked_decision_with_nothing_queued_passes(self):
        fx = Fixture(self)
        fx.closed = {"by": "revoke", "revoked_by": "aravind", "authority": "rule 2", "reason": "FIXTURE",
                     "revoked_at": "2026-12-07T04:45:00Z", "decision_id": fx.did, "proposal_id": fx.pid,
                     "started_work": STARTED_WORK}
        fx.queue_written, fx.queue, fx.write_answers = None, [], False
        code, output = fx.write().check()
        self.assertEqual(code, 0, output)
        self.assertIn("closed by revoke, not used; the queue holds nothing from it", output)

    def test_use_at_expires_at_fails_and_one_second_before_passes(self):  # G10, wrong version 5
        fx = Fixture(self)
        fx.closed["used_at"] = "2026-12-08T04:30:00Z"
        self.assertFails(fx, "used at 2026-12-08T04:30:00Z, not before expires_at: the yes had expired")
        fx = Fixture(self)
        fx.closed["used_at"] = "2026-12-08T04:29:59Z"
        code, output = fx.write().check()
        self.assertEqual(code, 0, output)

    def test_use_before_the_decision_fails(self):
        fx = Fixture(self)
        fx.closed["used_at"] = "2026-12-07T04:29:59Z"
        self.assertFails(fx, "used at 2026-12-07T04:29:59Z, before decided_at")

    def test_a_changed_description_fails_and_names_the_posting_and_field(self):  # G3, wrong version 4
        fx = Fixture(self)
        fx.answers["lever:fixture-lever"][0]["additionalPlain"] = "FIXTURE closing. Now requires a clearance."
        output = self.assertFails(fx, f"{LEVER_KEY} changed: description")
        self.assertNotIn(f"{LEVER_KEY} changed: description,", output)  # only that field
        self.assertIn("the fingerprint recomputed with the rebuilt postings", failures(output))

    def test_other_changed_fields_are_named(self):  # rule 3: title, locations, employment type, link
        fx = Fixture(self)
        gh = fx.answers["greenhouse:fixture-gh"]["jobs"][0]
        gh["title"] = "Senior Backend Engineer (FIXTURE)"
        gh["location"]["name"] = "Boston, MA"
        gh["metadata"][1]["value"] = "Contract"
        gh["absolute_url"] = "https://job-boards.greenhouse.io/fixture-gh/jobs/4012345099"
        self.assertFails(fx, f"{GH_KEY} changed: url, title, locations, employment_type")

    def test_a_posting_gone_from_the_fresh_answer_fails(self):  # G4
        fx = Fixture(self)
        del fx.answers["ashby:fixture-ashby"]["jobs"][0]
        self.assertFails(fx, f"{ASHBY_KEY} is gone from the fresh answer")

    def test_a_posting_back_under_a_new_id_fails(self):  # G5
        fx = Fixture(self)
        fx.answers["greenhouse:fixture-gh"]["jobs"][0]["id"] = 4012345099
        self.assertFails(fx, f"{GH_KEY} is gone from the fresh answer")

    def test_a_wrong_confirmation_code_fails(self):  # G9, wrong version 9
        fx = Fixture(self).write()
        fingerprint = fx.decision["fingerprint"]
        fx.edit("decision.json", lambda d: d.update(confirmation=fingerprint[1:9]))
        self.assertFails(fx, f"the confirmation '{fingerprint[1:9]}' is not the first 8 characters of the "
                             "fingerprint")

    def test_an_outcome_that_is_not_exactly_one_of_the_four_fails(self):  # G7, wrong version 2
        for value in ("Approve", "yes", "approved", "true", "", " approve", True, None):
            with self.subTest(outcome=value):
                fx = Fixture(self)
                fx.decision["outcomes"][0]["outcome"] = value
                self.assertFails(fx, f"the outcome for {ASHBY_KEY}: outcome {value!r} is not exactly one of")

    def test_an_approver_other_than_aravind_fails(self):  # G8, wrong version 8
        for value in ("jane", "", "Aravind", None):
            with self.subTest(approver=value):
                fx = Fixture(self)
                fx.decision["approver"] = value
                self.assertFails(fx, f"the approver is {value!r}; only 'aravind' may approve")
        fx = Fixture(self)
        del fx.decision["approver"]
        self.assertFails(fx, "missing ['approver']", "the approver is None")

    def test_a_meta_sha256_that_does_not_match_fails(self):
        fx = Fixture(self)
        fx.meta_changes["greenhouse:fixture-gh"] = {"sha256": "0" * 64}
        self.assertFails(fx, "greenhouse:fixture-gh: the meta's SHA-256 000000000000... is not the SHA-256 of the "
                             "uncompressed answer")

    def test_a_board_that_could_not_be_verified_at_use_fails(self):  # G22: use should have been "not yet"
        fx = Fixture(self)
        fx.meta_changes["lever:fixture-lever"] = {"status": 503}
        fx.answers["lever:fixture-lever"] = b"<html><body>Service Unavailable</body></html>"
        self.assertFails(fx, "lever:fixture-lever: the saved answer is HTTP 503, not 200",
                         f"{LEVER_KEY} cannot be compared: its board's saved answer holds no postings to read")
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"] = {"apiVersion": "1"}
        self.assertFails(fx, "ashby:fixture-ashby: the saved answer has no list of postings")

    def test_a_retry_at_use_fails(self):
        fx = Fixture(self).write()
        board = fx.repo / fx.fresh_run / "boards" / "ashby-fixture-ashby"
        (board / "attempt-2.meta.json").write_text("{}", encoding="utf-8")
        self.assertFails(fx, "more than one request was saved (attempt-2.meta.json)")

    def test_a_time_without_a_zone_fails(self):  # G23, wrong version 5
        for value in ("2026-12-07T04:30:00", "2026-12-07T04:30:00+00:00", "2026-12-07 04:30:00Z"):
            with self.subTest(decided_at=value):
                fx = Fixture(self)
                fx.decision["decided_at"] = value
                self.assertFails(fx, f"decided_at {value!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")

    def test_expires_at_must_be_exactly_24_hours_after_decided_at(self):
        fx = Fixture(self)
        fx.decision["expires_at"] = "2026-12-08T05:30:00Z"
        self.assertFails(fx, "expires_at is not exactly 24 hours after decided_at")

    def test_five_postings_pass_and_six_fail(self):  # G14, wrong version 7
        extra = []
        for n in range(3):
            job = copy.deepcopy(ASHBY_ANSWER["jobs"][0])
            job.update(id=f"0f1e2d3c-0000-4000-8000-00000000b00{n}", title=f"Software Engineer {n} (FIXTURE)",
                       jobUrl=f"https://jobs.ashbyhq.com/fixture-ashby/0f1e2d3c-0000-4000-8000-00000000b00{n}")
            extra.append(job)
        for count, expected in ((5, 0), (6, 1)):
            with self.subTest(postings=count):
                fx = Fixture(self)
                jobs = extra[:count - 3]
                fx.answers["ashby:fixture-ashby"]["jobs"] += jobs
                postings = [ASHBY_BOUND, GH_BOUND, LEVER_BOUND] + [
                    check_approval.ashby_posting(job, "fixture-ashby") for job in jobs]
                outcomes = {ASHBY_KEY: "approve", GH_KEY: "refuse", LEVER_KEY: "escalate"}
                outcomes.update({key_of(p): "defer" for p in postings[3:]})
                fx.set_postings(postings, outcomes)
                fx.write()
                code, output = fx.check()
                self.assertEqual(code, expected, output)
                if expected:
                    self.assertIn("6 postings; a proposal created then holds at most 5 (rule 5)", failures(output))

    def test_from_version_1_3_a_proposal_holds_at_most_3(self):  # G14, rule 5 as revised in 1.3
        self.assertEqual(check_approval.max_postings(check_approval.parse_time("2026-12-09T11:59:59Z")), 5)
        self.assertEqual(check_approval.max_postings(check_approval.parse_time("2026-12-09T12:00:00Z")), 3)
        self.assertEqual(check_approval.max_postings(None), 3)

    def test_an_empty_or_missing_field_fails(self):  # G15
        fx = Fixture(self)
        del fx.bound["rollback"]
        self.assertFails(fx, "bound has no rollback")
        fx = Fixture(self)
        fx.bound["effects"] = "   "
        self.assertFails(fx, "bound's effects is empty")

    def test_an_extra_key_added_to_bound_after_the_decision_fails(self):  # G6
        fx = Fixture(self).write()
        fx.edit("proposal.json", lambda p: p["bound"].update(environment="production"))
        self.assertFails(fx, "the fingerprint recomputed from bound is")

    def test_a_tampered_posting_hash_fails(self):
        fx = Fixture(self).write()
        fx.edit("proposal.json", lambda p: p["posting_hashes"].update({GH_KEY: "f" * 64}))
        self.assertFails(fx, f"posting_hashes[{GH_KEY}] is ffffffffffff..., not that posting's own hash")

    def test_a_changed_review_page_fails(self):
        fx = Fixture(self).write()
        (fx.folder / "REVIEW.md").write_bytes(fx.review_page + b"\nedited later\n")
        self.assertFails(fx, "REVIEW.md's SHA-256 is")

    def test_a_decision_used_twice_fails(self):  # G11
        fx = Fixture(self)
        second = fx.queue_version(2, prior=[ASHBY_BOUND])
        second.update(added=[], postings=[ASHBY_BOUND])
        fx.queue.append(second)
        self.assertFails(fx, "2 queue versions name this decision (queue.v1.json, queue.v2.json): used more than "
                             "once", f"{fx.did} is named by 2 queue versions")

    def test_two_decisions_chain_their_queue_versions(self):
        fx = Fixture(self).write()
        later = Fixture(self, repo=fx.repo, start=datetime(2026, 12, 7, 5, 30, 0))
        later.set_postings([LEVER_BOUND], {LEVER_KEY: "approve"})
        later.queue_written["queue_file"] = "queue.v2.json"
        later.queue = [later.queue_version(2, prior=[ASHBY_BOUND])]
        later.write()
        code, output = run_checker(fx.pid, later.pid, "--repo", fx.repo)
        self.assertEqual(code, 0, output)
        self.assertIn("2 version(s) numbered 1 to 2", output)
        later.queue = [later.queue_version(2, prior=[])]  # drops queue.v1.json's posting
        later.write()
        check_approval_run = run_checker(fx.pid, later.pid, "--repo", fx.repo)
        self.assertEqual(check_approval_run[0], 1, check_approval_run[1])
        self.assertIn("queue.v2.json does not keep queue.v1.json's postings, in order, at its start",
                      failures(check_approval_run[1]))

    def test_a_queue_version_naming_no_decision_fails(self):
        fx = Fixture(self)
        fx.queue[0].update(decision_id="d-p-2026-12-07T030000Z", proposal_id="p-2026-12-07T030000Z")
        self.assertFails(fx, "queue.v1.json names 'd-p-2026-12-07T030000Z', which has no proposal folder")

    def test_evidence_that_changed_after_the_use_is_informational(self):
        fx = Fixture(self).write()
        (fx.repo / "persona" / "jane-doe.json").write_bytes(PROFILE + b" ")
        code, output = fx.check()
        self.assertEqual(code, 0, output)
        self.assertIn("persona/jane-doe.json SHA-256 now", output)
        self.assertIn("different from bound", output)

    def test_all_checks_only_the_folders_closed_by_use(self):
        fx = Fixture(self).write()
        revoked = Fixture(self, repo=fx.repo, start=datetime(2026, 12, 7, 4, 15, 0))
        revoked.closed = {"by": "revoke", "revoked_by": "aravind", "authority": "rule 2", "reason": "FIXTURE",
                          "revoked_at": "2026-12-07T04:50:00Z", "decision_id": revoked.did,
                          "proposal_id": revoked.pid, "started_work": STARTED_WORK}
        revoked.queue_written, revoked.queue, revoked.write_answers = None, [], False
        revoked.write()
        code, output = run_checker("--all", "--repo", fx.repo)
        self.assertEqual(code, 0, output)
        self.assertIn(f"Proposal js5/approvals/{fx.pid}", output)
        self.assertNotIn(f"Proposal js5/approvals/{revoked.pid}", output)

    def test_bad_json_is_broken_input(self):
        fx = Fixture(self).write()
        (fx.folder / "decision.json").write_text('{"format": ', encoding="utf-8")
        code, output = fx.check()
        self.assertEqual(code, 2, output)
        self.assertIn("decision.json: not valid JSON", output)

    def test_a_duplicate_key_is_broken_input(self):
        fx = Fixture(self).write()
        text = (fx.folder / "proposal.json").read_text(encoding="utf-8")
        (fx.folder / "proposal.json").write_text(text.replace('{\n', '{\n  "format": "job-agent-proposal/1",\n', 1),
                                                 encoding="utf-8")
        code, output = fx.check()
        self.assertEqual(code, 2, output)
        self.assertIn("duplicate key 'format'", output)

    def test_a_duplicate_key_in_a_saved_answer_leaves_the_board_unverified(self):  # Section 2 step 4, Section 4
        fx = Fixture(self).write()
        board = fx.repo / fx.fresh_run / "boards" / "lever-fixture-lever"
        raw = b'[{"id": "a", "id": "b"}]'
        (board / "attempt-1.json.gz").write_bytes(gzip.compress(raw))
        fx_meta = json.loads((board / "attempt-1.meta.json").read_text(encoding="utf-8"))
        fx_meta["sha256"] = hashlib.sha256(raw).hexdigest()
        dump(board / "attempt-1.meta.json", fx_meta)
        code, output = fx.check()
        self.assertEqual(code, 1, output)
        self.assertIn("not valid JSON (duplicate key 'id'), so the board was unverified", failures(output))

    def test_a_missing_proposal_folder_is_broken_input(self):
        fx = Fixture(self).write()
        code, output = run_checker("p-2026-12-07T090000Z", "--repo", fx.repo)
        self.assertEqual(code, 2, output)
        code, output = run_checker("--repo", fx.repo)
        self.assertEqual(code, 2, output)  # nothing named and no --all


class SpecOneOneUnitTest(unittest.TestCase):
    """APPROVAL.md 1.1's Section 2 rules, function by function."""

    def test_ashby_location_facts(self):  # Section 2, the field table's location_facts row
        job = {"id": "x", "title": "FIXTURE", "workplaceType": " Remote ",
               "address": {"postalAddress": {"addressCountry": "United States", "addressRegion": "  ",
                                             "addressLocality": 5}},
               "secondaryLocations": [{"location": "A"}, "not an object",
                                      {"location": "B", "address": {"postalAddress": {"addressCountry": "Canada"}}},
                                      {"location": "C", "address": {"postalAddress": None}}]}
        facts = check_approval.ashby_posting(job, "b")["location_facts"]
        self.assertEqual(facts, {"addresses": [{"country": "United States", "region": None, "locality": None},
                                               {"country": "Canada", "region": None, "locality": None}],
                                 "country": None, "workplace_type": "Remote"})

    def test_lever_and_greenhouse_location_facts(self):
        lever = check_approval.lever_posting({"id": "x", "country": " US ", "workplaceType": "onsite"}, "b")
        self.assertEqual(lever["location_facts"], {"addresses": [], "country": "US", "workplace_type": "onsite"})
        gh = check_approval.greenhouse_posting({"id": 1, "country": "US", "workplaceType": "onsite"}, "b")
        self.assertEqual(gh["location_facts"], NO_FACTS)  # Greenhouse: none

    def test_ids(self):  # Section 2: a Greenhouse integer id is written as text; elsewhere it is no id
        self.assertEqual(check_approval.greenhouse_posting({"id": 7}, "b")["id"], "7")
        self.assertIsNone(check_approval.greenhouse_posting({"id": True}, "b")["id"])
        self.assertIsNone(check_approval.ashby_posting({"id": 7}, "b")["id"])
        self.assertIsNone(check_approval.lever_posting({"id": 7}, "b")["id"])
        self.assertIsNone(check_approval.lever_posting({"id": "  "}, "b")["id"])

    def test_lone_surrogates_become_the_replacement_character(self):  # Section 2, C3
        data = json.loads('{"jobs": [{"id": "x", "title": "a\\ud800b", "\\udfffkey": ["\\udc00"], '
                          '"ok": "\\ud83d\\ude00"}]}')
        cleaned = check_approval.clean_answer(data)
        job = cleaned["jobs"][0]
        self.assertEqual(job["title"], "a�b")
        self.assertEqual(job["�key"], ["�"])
        self.assertEqual(job["ok"], "\U0001F600")  # a proper pair is one character, kept

    def test_two_keys_that_become_the_same_are_refused(self):  # Section 2, step 2
        with self.assertRaises(check_approval.NotCanonical):
            check_approval.normalize({"a b": 1, "a  b": 2})
        with self.assertRaises(check_approval.NotCanonical):
            check_approval.normalize({"Cafe\N{COMBINING ACUTE ACCENT}": 1, "Caf\N{LATIN SMALL LETTER E WITH ACUTE}": 2})

    def test_addresses_sort_by_their_serialized_form(self):  # Section 2, step 3
        posting = {"system": "ashby", "board": "b", "id": "1", "locations": ["Z", "A", "A"],
                   "location_facts": {"addresses": [{"country": "US", "locality": None, "region": "NY"},
                                                    {"country": None, "locality": "X", "region": None}],
                                      "country": None, "workplace_type": None}}
        literal = (rb'{"board":"b","id":"1","location_facts":{"addresses":[{"country":"US","locality":null,'
                   rb'"region":"NY"},{"country":null,"locality":"X","region":null}],"country":null,'
                   rb'"workplace_type":null},"locations":["A","A","Z"],"system":"ashby"}')
        # '{"country":"US"' sorts before '{"country":null' because '"' (0x22) is below 'n' (0x6e)
        self.assertEqual(check_approval.posting_hash(posting), hashlib.sha256(literal).hexdigest())
        swapped = copy.deepcopy(posting)
        swapped["location_facts"]["addresses"].reverse()
        self.assertEqual(check_approval.posting_hash(swapped), check_approval.posting_hash(posting))

    def test_posting_keys_are_nfc(self):  # Section 2: an id that changes only from NFD to NFC is the same posting
        nfd = {"system": "lever", "board": "b", "id": "Cafe\N{COMBINING ACUTE ACCENT}"}
        nfc = {"system": "lever", "board": "b", "id": "Caf\N{LATIN SMALL LETTER E WITH ACUTE}"}
        self.assertEqual(check_approval.posting_key(nfd), check_approval.posting_key(nfc))

    def test_filter_version_comes_from_the_newest_section_7_heading(self):  # Section 2, evidence
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "FILTER.md"
            path.write_text(FILTER_MD, encoding="utf-8")
            self.assertEqual(check_approval.filter_version_now(path), "1.1")  # not Section 6's or Section 8's
            path.write_text(FILTER_MD + "\n## Section 7 (v1.2)\n\nText.\n\n```json\n{\"version\": \"1.2\"}\n```\n",
                            encoding="utf-8")
            self.assertEqual(check_approval.filter_version_now(path), "1.2")
            path.write_text("# FILTER\n\n```json\n{\"version\": \"1.1\"}\n```\n", encoding="utf-8")
            self.assertIsNone(check_approval.filter_version_now(path))  # no Section 7 heading


def revoked(fx, **changes):
    """A revocation's closed.json (Section 5), with changes."""
    record = {"by": "revoke", "revoked_by": "aravind", "authority": "rule 2: only Aravind revokes",
              "reason": "FIXTURE reason", "revoked_at": "2026-12-07T04:45:00Z", "decision_id": fx.did,
              "proposal_id": fx.pid, "started_work": STARTED_WORK}
    record.update(changes)
    return record


def cancelled(fx, changes):
    return {"by": "cancel", "decision_id": fx.did, "proposal_id": fx.pid, "cancelled_at": "2026-12-07T05:00:00Z",
            "changes": changes, "fresh_run": fx.fresh_run}


class SpecOneOneCheckerTest(unittest.TestCase):
    """APPROVAL.md 1.1's new rules on whole folders: a pass case and a fail case each."""

    assertFails = CheckerTest.assertFails

    def assertPasses(self, fx, *phrases):
        if not fx.written:
            fx.write()
        code, output = fx.check()
        self.assertEqual(code, 0, output)
        for phrase in phrases:
            self.assertIn(phrase, output)
        return output

    # Section 2: nine keys and location facts

    def test_a_posting_without_location_facts_fails(self):
        fx = Fixture(self)
        del fx.bound["target"]["postings"][1]["location_facts"]
        self.assertFails(fx, "posting 2 has keys missing ['location_facts'] and extra []")

    def test_a_location_facts_of_the_wrong_shape_fails(self):
        fx = Fixture(self)
        fx.bound["target"]["postings"][0]["location_facts"]["addresses"][0]["zip"] = "94103"
        fx.bound["target"]["postings"][2]["location_facts"]["country"] = 1
        self.assertFails(fx, "posting 1's address 1's keys are not exactly", "posting 3: location_facts.country is")

    def test_the_same_location_text_in_another_country_fails(self):  # H4
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"]["jobs"][0]["address"]["postalAddress"]["addressCountry"] = "Canada"
        self.assertFails(fx, f"{ASHBY_KEY} changed: location_facts")
        fx = Fixture(self)
        fx.answers["lever:fixture-lever"][0]["country"] = "CA"
        self.assertFails(fx, f"{LEVER_KEY} changed: location_facts")

    def test_address_order_and_formatting_do_not_count(self):  # Section 2 step 3, G20
        fx = Fixture(self)
        fx.bound["target"]["postings"][0]["location_facts"]["addresses"].reverse()
        fx.answers["ashby:fixture-ashby"]["jobs"][0]["address"]["postalAddress"]["addressLocality"] = "San  Francisco"
        self.assertPasses(fx)

    def test_a_lone_surrogate_in_board_text_is_bound_as_the_replacement_character(self):  # C3
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"]["jobs"][0]["title"] = "Software Engineer \ud800 (FIXTURE)"
        fx.bound["target"]["postings"][0]["title"] = "Software Engineer � (FIXTURE)"
        self.assertPasses(fx)

    # Section 2: the proposal's fixed values, id and scope

    def test_the_fixed_texts_pass_with_other_spacing_and_fail_with_other_words(self):
        fx = Fixture(self)
        fx.bound["effects"] = ("  one new local file.\n Nothing is sent, no account is touched, no posting link is "
                               "opened")
        self.assertPasses(fx)
        for field, value in (("action", "write-apply-queue-and-email"), ("effects", "one new local file"),
                             ("rollback", "full")):
            with self.subTest(field=field):
                fx = Fixture(self)
                fx.bound[field] = value
                self.assertFails(fx, f"the {field} is {value!r}, not APPROVAL.md's fixed text")
        fx = Fixture(self)
        fx.bound["target"]["queue"] = "js5/queue-other"
        self.assertFails(fx, "the target's queue folder is 'js5/queue-other', not 'js5/queue'")

    def test_the_proposal_id_comes_from_created_at(self):
        fx = Fixture(self)
        fx.proposal["created_at"] = "2026-12-07T04:00:01Z"
        self.assertFails(fx, f"proposal_id {fx.pid} is not p- followed by created_at (2026-12-07T04:00:01Z)")

    def test_an_extra_key_in_proposal_json_fails(self):
        fx = Fixture(self)
        fx.proposal["approved"] = True
        self.assertFails(fx, "proposal.json's keys are not exactly APPROVAL.md's: missing [], extra ['approved']")

    def test_the_scope_must_name_each_board_in_lower_case_with_its_run(self):
        fx = Fixture(self)
        fx.bound["scope"]["boards"][0] = "Ashby:fixture-ashby"
        self.assertFails(fx, "the scope's board 'Ashby:fixture-ashby' is not written system:name in lower case")
        fx = Fixture(self)
        del fx.bound["scope"]["answers_from"]["lever:fixture-lever"]
        self.assertFails(fx, "answers_from names ['ashby:fixture-ashby', 'greenhouse:fixture-gh'], not exactly")
        fx = Fixture(self)
        fx.bound["scope"]["answers_from"]["lever:fixture-lever"] = " "
        self.assertFails(fx, "answers_from['lever:fixture-lever'] is not a run's name")

    # Section 3: the decision record and review.json

    def test_review_json_holds_exactly_the_decisions_four_keys(self):
        fx = Fixture(self)
        fx.review["note"] = "FIXTURE"
        self.assertFails(fx, "review.json's keys are not exactly APPROVAL.md's: missing [], extra ['note']")
        fx = Fixture(self)
        fx.review["review_started_at"] = "2026-12-07T04:06:00Z"
        self.assertFails(fx, "review.json's review_started_at '2026-12-07T04:06:00Z' is not the decision's")

    def test_reasons_and_names_need_a_letter_or_digit(self):  # H11
        for field, value in (("reason", "​"), ("reason", "--- !"), ("escalated_to", "﻿​")):
            with self.subTest(field=field, value=value):
                fx = Fixture(self)
                fx.decision["outcomes"][2][field] = value
                self.assertFails(fx, f"the outcome for {LEVER_KEY}:")
        fx = Fixture(self)
        fx.decision["authority"] = "​"
        self.assertFails(fx, "authority is not text holding a letter or digit")
        fx = Fixture(self)
        fx.decision["outcomes"][2]["reason"] = "7"
        self.assertPasses(fx)

    def test_escalated_to_appears_only_on_an_escalation(self):
        fx = Fixture(self)
        fx.decision["outcomes"][1]["escalated_to"] = "the employer's recruiting team (FIXTURE)"
        self.assertFails(fx, f"the outcome for {GH_KEY} has keys missing [] and extra ['escalated_to']")

    def test_approver_and_confirmation_are_compared_exactly(self):
        fx = Fixture(self)
        fx.decision["approver"] = "aravind "
        self.assertFails(fx, "the approver is 'aravind '")
        fx = Fixture(self).write()
        upper = fx.decision["fingerprint"][:8].upper() + " "
        fx.edit("decision.json", lambda d: d.update(confirmation=upper))
        self.assertFails(fx, f"the confirmation {upper!r} is not the first 8 characters")

    def test_times_need_ascii_digits_and_must_be_real(self):  # H10, C1
        for value in ("２０２６-12-07T04:30:00Z", "2026-12-07T04:3٠:00Z", "2026-12-07T24:00:00Z",
                      "2026-02-30T04:30:00Z", "2026-12-07T04:30:60Z"):
            with self.subTest(decided_at=value):
                fx = Fixture(self)
                fx.decision["decided_at"] = value
                self.assertFails(fx, f"decided_at {value!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")

    def test_the_review_cannot_start_before_the_proposal(self):  # Section 4 step 6
        fx = Fixture(self)
        fx.review["review_started_at"] = fx.decision["review_started_at"] = "2026-12-07T03:59:59Z"
        self.assertFails(fx, "review_started_at is before the proposal's created_at")

    # Section 4 step 7: a later decision says otherwise

    def later_decision(self, fx, start, outcome):
        later = Fixture(self, repo=fx.repo, start=start)
        later.set_postings([ASHBY_BOUND], {ASHBY_KEY: outcome})
        later.closed, later.queue_written, later.queue, later.write_answers = None, None, [], False
        return later.write()

    def test_a_newer_no_beats_an_older_yes(self):  # H8
        fx = Fixture(self).write()
        self.later_decision(fx, datetime(2026, 12, 7, 4, 10, 0), "refuse")  # decided 04:40, before the use at 05:00
        self.assertFails(fx, f"{ASHBY_KEY} was approved here, but the later decision d-p-2026-12-07T041000Z")

    def test_a_decision_made_after_the_use_or_agreeing_does_not_count(self):
        fx = Fixture(self).write()
        self.later_decision(fx, datetime(2026, 12, 7, 4, 40, 0), "refuse")  # decided 05:10, after the use
        self.later_decision(fx, datetime(2026, 12, 7, 4, 5, 0), "approve")  # decided 04:35, agrees
        self.assertPasses(fx)

    def test_an_invalid_later_decision_counts_as_no_decision(self):  # Section 6
        fx = Fixture(self).write()
        later = self.later_decision(fx, datetime(2026, 12, 7, 4, 10, 0), "refuse")
        later.edit("decision.json", lambda d: d.update(approver="jane"))
        self.assertPasses(fx)

    # Section 4 step 8: the queue folder

    def test_an_odd_file_in_the_queue_folder_fails(self):  # H9, C2
        fx = Fixture(self).write()
        (fx.repo / "js5" / "queue" / "notes.txt").write_text("FIXTURE", encoding="utf-8")
        self.assertFails(fx, "notes.txt is in the queue folder but not named queue.v<N>.json")

    def test_previous_and_queue_file_are_file_names(self):
        fx = Fixture(self)
        fx.queue_written["queue_file"] = "js5/queue/queue.v1.json"
        self.assertFails(fx, "queue-written.json's queue_file is 'js5/queue/queue.v1.json', not the file name")
        fx = Fixture(self).write()
        later = Fixture(self, repo=fx.repo, start=datetime(2026, 12, 7, 5, 30, 0))
        later.set_postings([LEVER_BOUND], {LEVER_KEY: "approve"})
        later.queue_written["queue_file"] = "queue.v2.json"
        later.queue = [later.queue_version(2, prior=[ASHBY_BOUND])]
        later.queue[0]["previous"] = "js5/queue/queue.v1.json"
        later.write()
        code, output = run_checker(fx.pid, later.pid, "--repo", fx.repo)
        self.assertEqual(code, 1, output)
        self.assertIn("queue.v2.json's previous is 'js5/queue/queue.v1.json', not the file name 'queue.v1.json'",
                      failures(output))

    def test_an_extra_key_in_a_queue_version_fails(self):
        fx = Fixture(self)
        fx.queue[0]["applied"] = False
        self.assertFails(fx, "queue.v1.json's keys are not exactly APPROVAL.md's: missing [], extra ['applied']")

    def test_added_follows_the_proposals_order(self):
        fx = Fixture(self)
        fx.decision["outcomes"][2].update(outcome="approve")
        del fx.decision["outcomes"][2]["escalated_to"]
        self.assertPasses(fx)  # added is [Ashby, Lever], the proposal's order
        fx = Fixture(self)
        fx.decision["outcomes"][2].update(outcome="approve")
        del fx.decision["outcomes"][2]["escalated_to"]
        fx.queue[0].update(added=[LEVER_KEY, ASHBY_KEY], postings=[LEVER_BOUND, ASHBY_BOUND])
        self.assertFails(fx, "queue.v1.json's added is")

    def chained(self, fx, later_ashby):
        later = Fixture(self, repo=fx.repo, start=datetime(2026, 12, 7, 5, 30, 0))
        later.set_postings([later_ashby, LEVER_BOUND], {ASHBY_KEY: "approve", LEVER_KEY: "approve"})
        later.queue_written["queue_file"] = "queue.v2.json"
        later.queue = [later.queue_version(2, prior=[ASHBY_BOUND])]
        later.queue[0].update(added=[LEVER_KEY], postings=[ASHBY_BOUND, LEVER_BOUND])
        return later

    def test_a_posting_already_queued_with_the_same_content_is_not_added_again(self):
        fx = Fixture(self).write()
        later = self.chained(fx, ASHBY_BOUND).write()
        code, output = run_checker(fx.pid, later.pid, "--repo", fx.repo)
        self.assertEqual(code, 0, output)

    def test_a_posting_already_queued_with_other_content_fails(self):  # Section 4 step 8
        fx = Fixture(self).write()
        changed = dict(ASHBY_BOUND, title="Senior Software Engineer, Payments (FIXTURE)")
        later = self.chained(fx, changed)
        later.answers["ashby:fixture-ashby"]["jobs"][0]["title"] = changed["title"]
        later.write()
        code, output = run_checker(fx.pid, later.pid, "--repo", fx.repo)
        self.assertEqual(code, 1, output)
        self.assertIn(f"{ASHBY_KEY} was approved but is already queued with other content", failures(output))

    # Section 4 step 11: nothing approved, and unwritten

    def test_a_decision_that_approves_nothing_writes_no_queue_version(self):
        fx = Fixture(self)
        fx.decision["outcomes"][0].update(outcome="defer")
        fx.queue_written, fx.queue = None, []
        self.assertPasses(fx, "it approves nothing, so no queue version was written")
        fx = Fixture(self)
        fx.decision["outcomes"][0].update(outcome="defer")
        fx.queue[0].update(added=[], postings=[])
        self.assertFails(fx, "the decision approves nothing, yet queue.v1.json names it")

    def test_a_queue_write_that_failed_after_closing_leaves_the_postings_unwritten(self):
        fx = Fixture(self)
        fx.queue_written, fx.queue = None, []
        self.assertPasses(fx, "its approved postings are unwritten", "1 approved posting(s) unwritten")
        fx = Fixture(self)
        fx.queue = []  # queue-written.json names a file that is not there
        self.assertFails(fx, "no queue version names this decision")

    # Section 4 step 9 and closing by use

    def test_closed_by_use_records_what_step_9_read(self):
        fx = Fixture(self)
        del fx.closed["fresh_filter_version"]
        self.assertFails(fx, "closed.json (by use)'s keys are not exactly APPROVAL.md's: missing "
                             "['fresh_filter_version']")
        fx = Fixture(self)
        fx.closed["fresh_filter_version"] = "1.2"
        self.assertFails(fx, "FILTER.md's version at use ('1.2') is not the bound '1.1' (rule 3)",
                         "the fingerprint recomputed with the rebuilt postings and the evidence read at use")
        fx = Fixture(self)
        fx.closed["fresh_profile_sha256"] = "0" * 64
        self.assertFails(fx, "Jane's profile SHA-256 at use")

    def test_fresh_sources_must_match_the_saved_answers(self):
        fx = Fixture(self).write()
        fx.edit("closed.json", lambda c: c["fresh_sources"][0].update(sha256="a" * 64))
        self.assertFails(fx, "fresh_sources[ashby:fixture-ashby]'s sha256 aaaaaaaaaaaa... is not the SHA-256")
        fx = Fixture(self).write()
        fx.edit("closed.json", lambda c: c["fresh_sources"].pop())
        self.assertFails(fx, "fresh_sources has no entry for lever:fixture-lever")
        fx = Fixture(self).write()
        fx.edit("closed.json", lambda c: c["fresh_sources"][1].update(file="elsewhere.json.gz"))
        self.assertFails(fx, "fresh_sources[greenhouse:fixture-gh]'s file 'elsewhere.json.gz' is not the saved answer")

    def test_a_second_use_in_the_same_second_gets_its_own_run_folder(self):
        fx = Fixture(self)
        fx.fresh_run = fx.closed["fresh_run"] = fx.fresh_run + "-2"
        self.assertPasses(fx)
        fx = Fixture(self)
        fx.fresh_run = fx.closed["fresh_run"] = "js5/runs/latest"
        self.assertFails(fx, "fresh_run 'js5/runs/latest' is not js5/runs/<UTC time>-gate-use")

    def test_identical_copies_are_one_posting_and_different_copies_are_listed_twice(self):  # H5
        fx = Fixture(self)
        fx.answers["lever:fixture-lever"].append(copy.deepcopy(LEVER_ANSWER[0]))
        self.assertPasses(fx)
        fx = Fixture(self)
        twin = copy.deepcopy(LEVER_ANSWER[0])
        twin["text"] = "Platform Engineer - FIXTURE (copy)"
        fx.answers["lever:fixture-lever"].append(twin)
        self.assertFails(fx, f"{LEVER_KEY} is listed twice in the fresh answer, with different content")

    def test_unverified_boards_fail_a_use(self):  # Section 4 step 9, "Unverified boards"
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"]["jobs"].append({"id": 5, "title": "Integer id (FIXTURE)"})
        self.assertFails(fx, "ashby:fixture-ashby: 1 saved job(s) are not an object or have no text id")
        fx = Fixture(self)
        fx.answers["ashby:fixture-ashby"]["jobs"].append("not an object")
        self.assertFails(fx, "ashby:fixture-ashby: 1 saved job(s) are not an object or have no text id")
        fx = Fixture(self)
        for job in fx.answers["greenhouse:fixture-gh"]["jobs"]:
            job["title"] = "  "
        self.assertFails(fx, "greenhouse:fixture-gh: no saved posting has a title, so the board was unverified")
        fx = Fixture(self)
        fx.answers["lever:fixture-lever"] = b"<html>FIXTURE</html>"
        self.assertFails(fx, "lever:fixture-lever: the saved answer: not valid JSON")
        fx = Fixture(self)
        fx.answers["lever:fixture-lever"] = b"\xff\xfe[]"
        self.assertFails(fx, "lever:fixture-lever: the saved answer: not valid JSON")

    # Section 4 cancel and Section 5 revoke

    def test_a_cancel_records_its_changes_in_shape(self):
        fx = Fixture(self)
        fx.closed = cancelled(fx, [{"posting": ASHBY_KEY, "board": "ashby:fixture-ashby", "change": "changed",
                                    "fields": ["description"]},
                                   {"posting": LEVER_KEY, "board": "lever:fixture-lever", "change": "gone"}])
        fx.queue_written, fx.queue = None, []
        self.assertPasses(fx, "closed by cancel at 2026-12-07T05:00:00Z")
        fx = Fixture(self)
        fx.closed = cancelled(fx, [{"posting": ASHBY_KEY, "board": "ashby:fixture-ashby", "change": "edited"},
                                   {"posting": GH_KEY, "board": "greenhouse:fixture-gh", "change": "changed"}])
        fx.queue_written, fx.queue = None, []
        self.assertFails(fx, "change 1: change 'edited' is not one of", "change 2: a change without the fields")

    def test_a_revocation_holds_section_5s_keys(self):
        for changes, phrase in (({"started_work": None}, "started_work is None"),
                                ({"revoked_by": "jane"}, "revoked_by is 'jane'; only 'aravind' may revoke"),
                                ({"reason": " FIXTURE "}, "the revocation's reason is not trimmed"),
                                ({"reason": "​"}, "the revocation's reason is not text holding a letter"),
                                ({"revoked_at": "2026-12-07T04:45:00"}, "closed.json's revoked_at"),
                                ({"extra": 1}, "closed.json (by revoke)'s keys are not exactly")):
            with self.subTest(changes=changes):
                fx = Fixture(self)
                fx.closed = revoked(fx, **changes)
                fx.queue_written, fx.queue, fx.write_answers = None, [], False
                self.assertFails(fx, phrase)


class IndependenceTest(unittest.TestCase):
    """APPROVAL.md Section 8: the checker imports nothing from job_agent/ (and neither do these tests)."""

    STDLIB = {"__future__", "argparse", "copy", "gzip", "hashlib", "html", "json", "re", "sys", "unicodedata",
              "zlib", "collections", "datetime", "pathlib"}

    def imports(self, path: Path) -> set:
        names = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add("." if node.level else node.module.split(".")[0])
        return names

    def test_the_checker_imports_only_the_standard_library(self):
        self.assertLessEqual(self.imports(CHECKER), self.STDLIB)

    def test_these_tests_import_nothing_from_job_agent(self):
        self.assertNotIn("job_agent", self.imports(Path(__file__)))
        self.assertNotIn(".", self.imports(Path(__file__)))

    def test_the_checker_runs_as_a_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "persona").mkdir()
            (repo / "persona" / "jane-doe.json").write_bytes(PROFILE)
            (repo / "FILTER.md").write_text(FILTER_MD, encoding="utf-8")
            done = subprocess.run([sys.executable, str(CHECKER), "--all", "--repo", str(repo)],
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("no queue versions yet", done.stdout)


if __name__ == "__main__":
    unittest.main()
