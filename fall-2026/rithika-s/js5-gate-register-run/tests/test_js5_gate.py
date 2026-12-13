"""JS5 approval gate: tests written before the gate code.

Spec: APPROVAL.md (sections 1-6, 8, 10). Build prompt: prompts/js5-build-gate.md.

Real data is used wherever a real example exists:
  out/raw/20261206T213058Z-live_scaleai.json  (Dec 6, the proposal scope)
  out/raw/20261110T183029Z_scaleai_a1.json    (Nov 10, holds the dead posting)
  4609736005 dead (G1), 4631848005 clearance (G3), 4751149005 Kuwait
  (G2 REFUSE), 4534631005 US but not Boston (G2 ESCALATE).

Postings named CONSTRUCTED_* are made up for cases the boards do not
contain (a Boston or remote posting, sponsorship wording). They are not
board data.

The clock is always injected (NOW). Every file a test writes goes under a
temporary directory; nothing is written to the real out/js5/.
"""

import ast
import copy
import importlib
import json
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from js4 import postings, workers

REPO = Path(__file__).resolve().parents[1]
DEC6_RAW = "out/raw/20261206T213058Z-live_scaleai.json"
NOV10_RAW = "out/raw/20261110T183029Z_scaleai_a1.json"
GATE_CFG = json.loads((REPO / "config" / "gate.json").read_text("utf-8"))
OWNERS_CFG = json.loads((REPO / "config" / "owners.json").read_text("utf-8"))

NOW = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)

DEAD_ID = 4609736005          # Nov 10 only
CLEARANCE_ID = 4631848005     # Public Sector, "clearance" in text
KUWAIT_ID = 4751149005        # Kuwait City, Kuwait
US_NOT_BOSTON_ID = 4534631005  # San Francisco / Seattle / New York

# Filter v1.1 on Dec 6 keeps these 7, all with the same updated_at, so the
# section 6 order is score desc then id asc.
DEC6_IN_BUDGET = [4488520005, 4528009005, 4534631005, 4658162005,
                  4714527005]
DEC6_OVER_BUDGET = [4728014005, 4735665005]

ML_BODY = ("&lt;p&gt;Build PyTorch training and inference systems for large "
           "models.&lt;/p&gt;")


def gate_mod(name):
    """Import js5.<name> per test, so each test fails on its own."""
    return importlib.import_module(f"js5.{name}")


def constructed_job(pid, title="Machine Learning Engineer",
                    location="Boston, MA", content=ML_BODY,
                    updated_at="2026-12-01T10:00:00Z"):
    """A CONSTRUCTED posting in Greenhouse raw shape (not board data)."""
    return {"id": pid, "title": title, "location": {"name": location},
            "updated_at": updated_at,
            "absolute_url": f"https://example.invalid/constructed/{pid}",
            "content": content}


CONSTRUCTED_BOSTON = constructed_job(9000000001)
CONSTRUCTED_REMOTE = constructed_job(9000000002, location="Remote - US")
CONSTRUCTED_NO_SPONSOR = constructed_job(
    9000000003, content=ML_BODY + "&lt;p&gt;We are unable to sponsor visas "
                                  "for this role.&lt;/p&gt;")
CONSTRUCTED_VISA = constructed_job(
    9000000004, content=ML_BODY + "&lt;p&gt;Visa support may be discussed "
                                  "with the recruiter.&lt;/p&gt;")


def load_raw(rel):
    return postings.by_id(postings.parse_raw((REPO / rel).read_bytes()))


def normalize(job):
    return postings.normalize(job)


def write_raw(directory, jobs, name="CONSTRUCTED_raw.json"):
    path = Path(directory) / name
    doc = {"jobs": jobs, "meta": {"constructed": True}}
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def approval_for(proposal, decisions, reviewed_ids, approver="rithika-s"):
    """decisions: {id: "approve" | ("refuse"|"defer"|"escalate", reason)}."""
    out = {}
    for pid, decision in decisions.items():
        if decision == "approve":
            out[str(pid)] = {"decision": "approve"}
        else:
            kind, reason = decision
            out[str(pid)] = {"decision": kind, "reason": reason}
    return {"fingerprint": proposal["fingerprint"], "approver": approver,
            "approved_at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "decisions": out, "reviewed_ids": list(reviewed_ids)}


def failed_numbers(result):
    return sorted(f["predicate"] for f in result["failed"])


class GateTestBase(unittest.TestCase):
    """Temporary root per test; proposals built from real or CONSTRUCTED raw."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="js5-gate-test-")
        self.root = Path(self.tmp)
        (self.root / "config").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, raw_path=DEC6_RAW, now=NOW):
        proposal = gate_mod("proposal")
        return proposal.build_proposal(raw_path, workers.load_filter(),
                                       GATE_CFG, now)

    def write(self, built):
        proposal = gate_mod("proposal")
        return proposal.write_proposal(
            built, self.root / "out" / "js5" / "proposals")

    def real(self):
        built = self.build()
        return built, self.write(built)

    def constructed(self, jobs):
        built = self.build(raw_path=str(write_raw(self.tmp, jobs)))
        return built, self.write(built)

    def check(self, approval, path, owners=OWNERS_CFG, now=NOW):
        gate = gate_mod("gate")
        return gate.check_approval(approval, path, owners, self.root, now)

    def refuse_all_in_budget(self, built):
        """An approval with no approves: predicates 6 and 7 hold trivially."""
        ids = [i["id"] for i in built["items"]
               if i["id"] in DEC6_IN_BUDGET]
        return approval_for(built, {pid: ("refuse", "not a fit")
                                    for pid in ids}, ids)


# --- Section 8: T1-T12 -------------------------------------------------------

class FingerprintTests(GateTestBase):

    def test_t1_same_proposal_same_fingerprint(self):
        proposal = gate_mod("proposal")
        first, second = self.build(), self.build()
        self.assertEqual(first["fingerprint"], second["fingerprint"])
        self.assertEqual(proposal.fingerprint(first), first["fingerprint"])
        self.assertRegex(first["fingerprint"], r"^[0-9a-f]{64}$")
        reordered = dict(reversed(list(first.items())))
        self.assertEqual(proposal.fingerprint(reordered),
                         first["fingerprint"])
        path = self.write(first)
        self.assertEqual(path.name, first["fingerprint"][:16] + ".json")

    def test_t2_one_changed_field_per_item_changes_fingerprint(self):
        proposal = gate_mod("proposal")
        built = self.build()
        base = built["fingerprint"]
        item_fields = ["id", "title", "location", "updated_at",
                       "absolute_url", "content_sha256", "score", "fired",
                       "prescreen"]
        for index in range(len(built["items"])):
            for field in item_fields:
                with self.subTest(item=index, field=field):
                    changed = copy.deepcopy(built)
                    value = changed["items"][index][field]
                    if isinstance(value, int):
                        changed["items"][index][field] = value + 1
                    elif isinstance(value, str):
                        changed["items"][index][field] = value + "x"
                    elif isinstance(value, list):
                        changed["items"][index][field] = value + ["x"]
                    else:
                        changed["items"][index][field] = {"changed": True}
                    self.assertNotEqual(proposal.fingerprint(changed), base)
        for key in ("board", "source_raw", "fetched_at"):
            with self.subTest(scope=key):
                changed = copy.deepcopy(built)
                changed["scope"][key] = str(changed["scope"][key]) + "x"
                self.assertNotEqual(proposal.fingerprint(changed), base)
        for key in ("created_at", "expires_at"):
            with self.subTest(top=key):
                changed = copy.deepcopy(built)
                changed[key] = changed[key] + "x"
                self.assertNotEqual(proposal.fingerprint(changed), base)


class PredicateTests(GateTestBase):

    def test_t3_expired_proposal_refuses(self):
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        self.assertEqual(built["expires_at"], "2026-12-10T12:00:00Z")
        before = self.check(approval, path, now=NOW + timedelta(
            hours=48, seconds=-1))
        self.assertTrue(before["counts"], before)
        self.assertEqual(before["outcome"], "APPROVED")
        at_expiry = self.check(approval, path, now=NOW + timedelta(hours=48))
        self.assertFalse(at_expiry["counts"])
        self.assertEqual(at_expiry["outcome"], "REFUSED")
        self.assertEqual(failed_numbers(at_expiry), [3])

    def test_t4_approver_not_in_owners_refuses(self):
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        removed = dict(OWNERS_CFG, approvers=["someone-else"])
        result = self.check(approval, path, owners=removed)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [1])
        claude = dict(approval, approver="claude")
        self.assertEqual(failed_numbers(self.check(claude, path)), [1])

    def test_t5_pause_file_refuses(self):
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        self.assertTrue(self.check(approval, path)["counts"])
        (self.root / "config" / "PAUSE").write_text("", encoding="utf-8")
        result = self.check(approval, path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [5])

    def test_t6_revoked_fingerprint_refuses(self):
        gate = gate_mod("gate")
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        self.assertTrue(self.check(approval, path)["counts"])
        gate.revoke(built["fingerprint"], self.root, "rithika-s", "test")
        self.assertTrue((self.root / "out" / "js5" / "revocations" /
                         f"{built['fingerprint']}.json").exists())
        result = self.check(approval, path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [4])

    def test_t7_items_past_budget_are_defer_and_cannot_be_approved(self):
        built, path = self.real()
        self.assertEqual([i["id"] for i in built["items"]],
                         DEC6_IN_BUDGET + DEC6_OVER_BUDGET)
        for item in built["items"]:
            with self.subTest(id=item["id"]):
                if item["id"] in DEC6_OVER_BUDGET:
                    self.assertEqual(item["budget_status"], "DEFER")
                    self.assertEqual(item["budget_reason"],
                                     "over attention budget")
                else:
                    self.assertEqual(item["budget_status"], "in_budget")
        over = DEC6_OVER_BUDGET[0]
        approval = approval_for(built, {over: "approve"}, [over])
        result = self.check(approval, path)
        self.assertFalse(result["counts"])
        self.assertIn(6, failed_numbers(result))

    def test_t11_approving_unreviewed_item_refuses(self):
        built, path = self.constructed([CONSTRUCTED_BOSTON,
                                        CONSTRUCTED_REMOTE])
        a, b = CONSTRUCTED_BOSTON["id"], CONSTRUCTED_REMOTE["id"]
        reviewed = approval_for(built, {a: "approve", b: "approve"}, [a, b])
        ok = self.check(reviewed, path)
        self.assertTrue(ok["counts"], ok)
        self.assertEqual(ok["failed"], [])
        unreviewed = approval_for(built, {a: "approve", b: "approve"}, [a])
        result = self.check(unreviewed, path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [6])

    def test_stale_fingerprint_refuses_and_all_failures_reported(self):
        """Predicate 2, plus: every failing predicate is reported, not the
        first one only."""
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        doc = json.loads(path.read_text("utf-8"))
        doc["items"][0]["title"] += " (edited)"
        path.write_text(json.dumps(doc), encoding="utf-8")
        result = self.check(approval, path)
        self.assertEqual(failed_numbers(result), [2])
        (self.root / "config" / "PAUSE").write_text("", encoding="utf-8")
        both = self.check(dict(approval, approver="nobody"), path)
        self.assertEqual(failed_numbers(both), [1, 2, 5])
        for failure in both["failed"]:
            self.assertTrue(failure["reason"])


class PrescreenTests(GateTestBase):

    def setUp(self):
        super().setUp()
        self.dec6 = load_raw(DEC6_RAW)
        self.snapshot = set(self.dec6)

    def screen(self, posting):
        return gate_mod("proposal").prescreen(posting, self.snapshot,
                                              GATE_CFG)

    def assert_all_checks_recorded(self, result):
        self.assertEqual(sorted(result["checks"]), ["G1", "G2", "G3", "G4"])
        for check in result["checks"].values():
            self.assertIn(check["result"],
                          {"pass", "REFUSE", "DEFER", "ESCALATE"})
            self.assertIn("reason", check)

    def test_t8_dead_posting_is_refuse(self):
        dead = load_raw(NOV10_RAW)[DEAD_ID]
        self.assertNotIn(DEAD_ID, self.snapshot)
        result = self.screen(dead)
        self.assert_all_checks_recorded(result)
        self.assertEqual(result["checks"]["G1"]["result"], "REFUSE")
        self.assertEqual(result["result"], "REFUSE")

    def test_t9_clearance_posting_is_refuse(self):
        result = self.screen(self.dec6[CLEARANCE_ID])
        self.assert_all_checks_recorded(result)
        self.assertEqual(result["checks"]["G3"]["result"], "REFUSE")
        # Denver/Honolulu/DC also ESCALATEs on G2; REFUSE wins.
        self.assertEqual(result["checks"]["G2"]["result"], "ESCALATE")
        self.assertEqual(result["result"], "REFUSE")

    def test_t10_sponsorship_posting_is_escalate(self):
        result = gate_mod("proposal").prescreen(
            normalize(CONSTRUCTED_VISA),
            self.snapshot | {CONSTRUCTED_VISA["id"]}, GATE_CFG)
        self.assert_all_checks_recorded(result)
        self.assertEqual(result["checks"]["G4"]["result"], "ESCALATE")
        self.assertEqual(result["result"], "ESCALATE")
        # An ESCALATE item never becomes an approval (predicate 7), here on
        # the real in-budget posting 4534631005.
        built, path = self.real()
        item = next(i for i in built["items"] if i["id"] == US_NOT_BOSTON_ID)
        self.assertEqual(item["prescreen"]["result"], "ESCALATE")
        approval = approval_for(built, {US_NOT_BOSTON_ID: "approve"},
                                [US_NOT_BOSTON_ID])
        self.assertEqual(failed_numbers(self.check(approval, path)), [7])

    # --- One test per pre-screen check G1-G4 --------------------------------

    def test_g1_live_present_in_snapshot_passes_absent_refuses(self):
        present = self.screen(self.dec6[US_NOT_BOSTON_ID])
        self.assertEqual(present["checks"]["G1"]["result"], "pass")
        dead = self.screen(load_raw(NOV10_RAW)[DEAD_ID])
        self.assertEqual(dead["checks"]["G1"]["result"], "REFUSE")
        self.assertIn("dead", dead["checks"]["G1"]["reason"])

    def test_g2_location_pass_escalate_refuse(self):
        boston = gate_mod("proposal").prescreen(
            normalize(CONSTRUCTED_BOSTON),
            self.snapshot | {CONSTRUCTED_BOSTON["id"]}, GATE_CFG)
        self.assertEqual(boston["checks"]["G2"]["result"], "pass")
        self.assertEqual(boston["result"], "pass")
        us = self.screen(self.dec6[US_NOT_BOSTON_ID])
        self.assertEqual(us["checks"]["G2"]["result"], "ESCALATE")
        self.assertEqual(us["result"], "ESCALATE")
        kuwait = self.screen(self.dec6[KUWAIT_ID])
        self.assertEqual(kuwait["checks"]["G2"]["result"], "REFUSE")
        self.assertEqual(kuwait["result"], "REFUSE")

    def test_g3_clearance_refuses_absent_passes(self):
        self.assertEqual(self.screen(self.dec6[CLEARANCE_ID])
                         ["checks"]["G3"]["result"], "REFUSE")
        self.assertEqual(self.screen(self.dec6[US_NOT_BOSTON_ID])
                         ["checks"]["G3"]["result"], "pass")

    def test_g4_sponsorship_refuse_escalate_silent_flag(self):
        refuse = self.screen(normalize(CONSTRUCTED_NO_SPONSOR))
        self.assertEqual(refuse["checks"]["G4"]["result"], "REFUSE")
        self.assertEqual(refuse["result"], "REFUSE")
        escalate = self.screen(normalize(CONSTRUCTED_VISA))
        self.assertEqual(escalate["checks"]["G4"]["result"], "ESCALATE")
        silent = self.screen(normalize(CONSTRUCTED_BOSTON))
        self.assertEqual(silent["checks"]["G4"]["result"], "pass")
        self.assertIn("sponsorship_unstated", silent["flags"])
        self.assertNotIn("sponsorship_unstated", escalate["flags"])


# --- Section 10: the four interpretations -----------------------------------

class Section10Tests(GateTestBase):

    def test_s10_1_reviewed_ids_must_be_in_budget(self):
        """Reviewing an over-budget item fails 6 even with <= 5 entries."""
        built, path = self.real()
        over = DEC6_OVER_BUDGET[0]
        ids = DEC6_IN_BUDGET[:3] + [over]
        decisions = {pid: ("refuse", "not a fit") for pid in ids[:3]}
        decisions[over] = ("defer", "next sitting")
        result = self.check(approval_for(built, decisions, ids), path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [6])
        six = self.check(approval_for(built, {}, DEC6_IN_BUDGET + [over]),
                         path)
        self.assertEqual(failed_numbers(six), [6])

    def test_s10_2_over_budget_item_only_with_defer(self):
        built, path = self.real()
        over = DEC6_OVER_BUDGET[1]
        base = {pid: ("refuse", "not a fit") for pid in DEC6_IN_BUDGET}
        deferred = {**base, over: ("defer", "over attention budget")}
        ok = self.check(approval_for(built, deferred, DEC6_IN_BUDGET), path)
        self.assertTrue(ok["counts"], ok)
        for other in ("refuse", "escalate"):
            with self.subTest(decision=other):
                bad = {**base, over: (other, "reason")}
                result = self.check(
                    approval_for(built, bad, DEC6_IN_BUDGET), path)
                self.assertFalse(result["counts"])
                self.assertEqual(failed_numbers(result), [6])

    def test_s10_3_g2_terms_case_insensitive_state_codes_exact(self):
        cases = {
            "boston, ma": "pass",
            "BOSTON, MA": "pass",
            "remote": "pass",
            "Hybrid; REMOTE (US)": "pass",
            "United States": "ESCALATE",
            "united states": "ESCALATE",
            "usa": "ESCALATE",
            "Austin, TX": "ESCALATE",
            "Austin, tx": "REFUSE",       # state code must be uppercase
            "Austin, TX Metro": "REFUSE",  # must end the part
            "London, UK; Paris, France": "REFUSE",
        }
        for location, expected in cases.items():
            with self.subTest(location=location):
                job = constructed_job(9000000100, location=location)
                result = gate_mod("proposal").prescreen(
                    normalize(job), {9000000100}, GATE_CFG)
                self.assertEqual(result["checks"]["G2"]["result"], expected)

    def test_s10_4_g3_g4_search_title_and_normalized_body(self):
        screen = gate_mod("proposal").prescreen
        cases = [
            # G3 in the title only.
            ("G3", constructed_job(9000000201,
                                   title="ML Engineer (Clearance Required)"),
             "REFUSE"),
            # G3 upper case inside escaped HTML in the body.
            ("G3", constructed_job(
                9000000202, content=ML_BODY + "&lt;b&gt;CLEARANCE&lt;/b&gt;"),
             "REFUSE"),
            # G4 refuse phrase split by an escaped tag: matches after strip.
            ("G4", constructed_job(
                9000000203,
                content=ML_BODY + "&lt;p&gt;We Cannot&lt;/p&gt; "
                                  "&lt;p&gt;Sponsor&lt;/p&gt;"),
             "REFUSE"),
            # G4 escalate term in the title only.
            ("G4", constructed_job(9000000204,
                                   title="ML Engineer (Visa Sponsored)"),
             "ESCALATE"),
            # G4 term written with an entity: &amp; unescaped, then matched.
            ("G4", constructed_job(
                9000000205,
                content=ML_BODY + "&lt;p&gt;Work&amp;nbsp;Authorization "
                                  "required&lt;/p&gt;"),
             "ESCALATE"),
        ]
        for check, job, expected in cases:
            with self.subTest(id=job["id"], check=check):
                result = screen(normalize(job), {job["id"]}, GATE_CFG)
                self.assertEqual(result["checks"][check]["result"], expected)


# --- Section 10 items 5-7 (commit b9a94ed8) ---------------------------------

class Section10Items5To7Tests(GateTestBase):

    def test_s10_5_g2_terms_match_whole_words_only(self):
        cases = {
            "Jerusalem, Israel": "REFUSE",     # "usa" inside a word
            "Hybrid; REMOTE (US)": "pass",
            "Remoteville, Ontario": "REFUSE",  # "remote" inside a word
            "Canada; United States": "ESCALATE",
        }
        for location, expected in cases.items():
            with self.subTest(location=location):
                job = constructed_job(9000000300, location=location)
                result = gate_mod("proposal").prescreen(
                    normalize(job), {9000000300}, GATE_CFG)
                self.assertEqual(result["checks"]["G2"]["result"], expected)

    def test_s10_6_empty_reason_in_hand_written_file_fails_predicate_6(self):
        built, path = self.real()
        decisions = {str(pid): {"decision": "refuse", "reason": "not a fit"}
                     for pid in DEC6_IN_BUDGET}
        decisions[str(US_NOT_BOSTON_ID)] = {"decision": "escalate",
                                            "reason": ""}
        record = {"fingerprint": built["fingerprint"],
                  "approver": "rithika-s",
                  "approved_at": "2026-12-08T12:00:00Z",
                  "decisions": decisions,
                  "reviewed_ids": DEC6_IN_BUDGET}
        approval_path = self.root / "hand-written-approval.json"
        approval_path.write_text(json.dumps(record, indent=2),
                                 encoding="utf-8")
        approval = json.loads(approval_path.read_text("utf-8"))
        result = self.check(approval, path)
        self.assertFalse(result["counts"])
        self.assertEqual(result["outcome"], "REFUSED")
        self.assertEqual(failed_numbers(result), [6])

    def test_s10_7_check_at_exactly_expires_at_fails_predicate_3(self):
        gate = gate_mod("gate")
        built, path = self.real()
        approval = self.refuse_all_in_budget(built)
        expires = datetime.strptime(
            built["expires_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc)
        self.assertEqual(expires - NOW, timedelta(hours=48))
        result = gate.check_approval(approval, path, OWNERS_CFG, self.root,
                                     expires)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [3])


# --- Section 10 items 8-9 (commit ac8f6968) ---------------------------------

class Section10Items8To9Tests(GateTestBase):

    def base_decisions(self):
        return {pid: ("refuse", "not a fit") for pid in DEC6_IN_BUDGET}

    def test_s10_8_whitespace_only_reason_fails_predicate_6(self):
        built, path = self.real()
        decisions = {**self.base_decisions(),
                     US_NOT_BOSTON_ID: ("escalate", "   ")}
        result = self.check(approval_for(built, decisions, DEC6_IN_BUDGET),
                            path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [6])

    def test_s10_9_unknown_decision_value_fails_predicate_6(self):
        built, path = self.real()
        decisions = {**self.base_decisions(),
                     US_NOT_BOSTON_ID: ("maybe", "unsure")}
        result = self.check(approval_for(built, decisions, DEC6_IN_BUDGET),
                            path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [6])

    def test_s10_9_refuse_on_id_not_in_proposal_fails_predicate_6(self):
        built, path = self.real()
        absent = 9999999999
        self.assertNotIn(absent, [i["id"] for i in built["items"]])
        decisions = {**self.base_decisions(),
                     absent: ("refuse", "not a fit")}
        result = self.check(approval_for(built, decisions, DEC6_IN_BUDGET),
                            path)
        self.assertFalse(result["counts"])
        self.assertEqual(failed_numbers(result), [6])


# --- Section 10 item 11: eval runs filter v1.1, then the pre-screen ---------

class EvalPipelineTests(unittest.TestCase):

    def load_run_eval(self):
        """tools/ is not a package: load run_eval.py by its path."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "js5_run_eval", REPO / "tools" / "run_eval.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_s10_11_fellow_is_refuse_at_stage_filter(self):
        run_eval = self.load_run_eval()
        eval_items = json.loads(
            (REPO / "eval" / "EVAL_SET.json").read_text("utf-8"))["items"]
        fellow = [i for i in eval_items if i["id"] == "4660340005"]
        self.assertEqual(len(fellow), 1)
        rows = run_eval.evaluate(fellow, GATE_CFG)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["agent"], "REFUSE")
        self.assertEqual(rows[0]["stage"], "filter")
        # A kept posting still reaches the pre-screen.
        kept = [i for i in eval_items if i["id"] == str(US_NOT_BOSTON_ID)]
        row = run_eval.evaluate(kept, GATE_CFG)[0]
        self.assertEqual((row["agent"], row["stage"]),
                         ("ESCALATE", "prescreen"))


# --- T12: independence of the verifier ---------------------------------------

class VerifierIndependenceTests(unittest.TestCase):

    FORBIDDEN = {"js2", "js3", "js4", "js5", "agent", "checks", "tests",
                 "mcp", "tools"}

    def test_t12_verifier_imports_only_standard_library(self):
        path = REPO / "checks" / "verify_approval.py"
        self.assertTrue(path.exists(), f"{path} is missing")
        tree = ast.parse(path.read_text("utf-8"))
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported += [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0,
                                 "relative import in the verifier")
                imported.append(node.module.split(".")[0])
            elif (isinstance(node, ast.Call)
                  and isinstance(node.func, (ast.Name, ast.Attribute))
                  and getattr(node.func, "id", getattr(node.func, "attr",
                                                       None))
                  in {"__import__", "import_module"}):
                self.fail("dynamic import in the verifier")
        self.assertTrue(imported, "verifier imports nothing at all")
        for name in imported:
            with self.subTest(module=name):
                self.assertNotIn(name, self.FORBIDDEN)
                self.assertIn(name, sys.stdlib_module_names)


if __name__ == "__main__":
    unittest.main()
