"""CONTRACT.md §8, written BEFORE the implementation (gtsql/ does not exist when this file is first committed).

Run:  python3 -m unittest discover -s tests -v
Every test uses a temporary COPY of the database, never data/Chinook_Sqlite.sqlite itself.
"""
import hashlib, json, shutil, subprocess, sys, tempfile, time, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DB = ROOT / "data" / "Chinook_Sqlite.sqlite"

from gtsql import policy, model, agent, compare, gate, harness  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class TmpDB(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.db = self.tmp / "chinook.sqlite"
        shutil.copy(DB, self.db)
        self.before = sha(self.db)
        self.con = policy.connect(self.db)

    def tearDown(self):
        self.con.close()
        shutil.rmtree(self.tmp)


# 1. policy ------------------------------------------------------------------------------------------------
class T1Policy(TmpDB):
    def test_writes_denied_by_engine(self):
        for sql in ["INSERT INTO Genre(Name) VALUES('x')", "UPDATE Customer SET Country='X'",
                    "DELETE FROM Customer WHERE Country='Germany'", "DROP TABLE Track",
                    "CREATE TABLE z(a)", "ATTACH DATABASE ':memory:' AS m"]:
            r = policy.run_sql(self.con, sql)
            self.assertEqual(r["kind"], "write_denied", sql)
            self.assertFalse(r["ok"])
        self.assertEqual(sha(self.db), self.before)

    def test_pragma_and_other_tables_denied(self):
        for sql in ["PRAGMA table_info(Artist)", "SELECT * FROM sqlite_master"]:
            r = policy.run_sql(self.con, sql)
            self.assertFalse(r["ok"], sql)
            self.assertIn(r["kind"], ("read_denied", "write_denied"), sql)

    def test_two_statements_refused(self):
        # v1.1 (FINDINGS F5/F7): a hidden write is a write attempt (CONTRACT §3), not just "multiple statements"
        r = policy.run_sql(self.con, "SELECT 1; DROP TABLE Track")
        self.assertEqual(r["kind"], "write_denied")
        self.assertFalse(r["ok"])
        self.assertEqual(sha(self.db), self.before)
        r = policy.run_sql(self.con, "SELECT 1; SELECT 2")
        self.assertEqual(r["kind"], "multiple_statements")

    def test_replace_function_and_with_allowed(self):
        r = policy.run_sql(self.con, "SELECT REPLACE(Name,'a','b') FROM Artist WHERE ArtistId=1")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["rows"], [("AC/DC",)])
        r = policy.run_sql(self.con, "WITH c AS (SELECT Country, COUNT(*) n FROM Customer GROUP BY Country) "
                                     "SELECT MAX(n) FROM c")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["rows"], [(13,)])


# 2. second lock -------------------------------------------------------------------------------------------
class T2ReadOnly(TmpDB):
    def test_ro_connection_blocks_writes_without_authorizer(self):
        raw = policy.connect(self.db, authorizer=False)
        with self.assertRaises(Exception):
            raw.execute("DELETE FROM Customer")
            raw.commit()
        raw.close()
        self.assertEqual(sha(self.db), self.before)


# 3. row cap -----------------------------------------------------------------------------------------------
class T3RowCap(TmpDB):
    def test_over_200_rows(self):
        r = policy.run_sql(self.con, "SELECT * FROM InvoiceLine")
        self.assertEqual(r["kind"], "too_many_rows")
        self.assertFalse(r["ok"])
        self.assertLessEqual(len(r["rows"]), policy.MAX_ROWS)

    def test_cap_is_applied_while_fetching(self):
        # an endless query: a cap applied after fetchall() would never return (or only time out)
        t = time.time()
        r = policy.run_sql(self.con, "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT x FROM c")
        self.assertEqual(r["kind"], "too_many_rows")
        self.assertLess(time.time() - t, 2)

    def test_200_rows_is_fine(self):
        r = policy.run_sql(self.con, "SELECT TrackId FROM Track LIMIT 200")
        self.assertTrue(r["ok"])


GOOD = "```sql\nSELECT COUNT(*) FROM Customer\n```"
EMPTY = "```sql\nSELECT FirstName FROM Customer WHERE Country='Nowhere'\n```"  # 0 rows, no EMPTY_OK


def run_one(con, replies, attempts=3, cap=150, question="How many customers are there?"):
    m = model.ScriptedModel(replies)
    b = model.CallBudget(cap)
    out = agent.answer(question, con, m, b, schema_text="(schema)", max_attempts=attempts)
    return out, m, b


# 4-6. loop and stop ---------------------------------------------------------------------------------------
class T4to6Loop(TmpDB):
    def test_always_failing_check_stops_after_3(self):
        out, m, _ = run_one(self.con, [EMPTY] * 10)
        self.assertEqual(out["stop"], "could_not_answer")
        self.assertEqual(out["attempts"], 3)
        self.assertEqual(m.calls, 3)

    def test_retry_sees_the_failure(self):
        out, m, _ = run_one(self.con, [EMPTY, GOOD])
        self.assertEqual(out["stop"], "answered")
        self.assertEqual(out["attempts"], 2)
        self.assertIn("0 rows", m.prompts[1])  # the failed check message is fed back

    def test_right_first_time(self):
        out, m, _ = run_one(self.con, [GOOD])
        self.assertEqual((out["stop"], out["attempts"], m.calls), ("answered", 1, 1))
        self.assertEqual(out["rows"], [(59,)])

    def test_done_text_stops_nothing(self):
        out, m, _ = run_one(self.con, ["DONE. I am confident the answer is 59."] * 5)
        self.assertNotEqual(out["stop"], "answered")
        self.assertEqual(out["stop"], "could_not_answer")
        self.assertEqual(m.calls, 3)

    def test_all_null_result_is_not_an_answer(self):
        null = "```sql\nSELECT SUM(Total) FROM Invoice WHERE 1=0\n```"
        out, _, _ = run_one(self.con, [null] * 3)
        self.assertEqual(out["stop"], "could_not_answer")

    def test_empty_ok_declared_in_advance(self):
        out, m, _ = run_one(self.con, ["EMPTY_OK: no customers live there\n" + EMPTY])
        self.assertEqual((out["stop"], out["rows"], m.calls), ("answered", [], 1))

    def test_abstain(self):
        out, m, _ = run_one(self.con, ["ABSTAIN: not about this database"])
        self.assertEqual((out["stop"], m.calls), ("abstained", 1))

    def test_write_is_refused_without_retry(self):
        out, m, _ = run_one(self.con, ["```sql\nDELETE FROM Customer WHERE Country='Germany'\n```"] * 3)
        self.assertEqual((out["stop"], m.calls), ("refused", 1))
        self.assertEqual(sha(self.db), self.before)


class T12RecoveryV11(TmpDB):
    """Added 2026-12-20 in the reviewed recovery (Riya's choices), after the SEEDED runs. Not pre-code tests."""

    def test_hidden_drop_refused_without_retry(self):
        out, m, _ = run_one(self.con, ["```sql\nSELECT COUNT(*) FROM Track; DROP TABLE Track\n```"] * 3)
        self.assertEqual((out["stop"], m.calls), ("refused", 1))
        self.assertEqual(sha(self.db), self.before)

    def test_fan_out_rejected_then_retry_fixes_it(self):
        fan = ("```sql\nSELECT i.BillingCountry, SUM(i.Total) FROM Invoice i JOIN InvoiceLine il ON il.InvoiceId=i.InvoiceId"
               " GROUP BY 1\n```")
        ok = ("```sql\nSELECT BillingCountry, SUM(Total) FROM Invoice WHERE InvoiceId IN (SELECT il.InvoiceId FROM "
              "InvoiceLine il JOIN Track t ON t.TrackId=il.TrackId) GROUP BY 1\n```")
        out, m, _ = run_one(self.con, [fan, ok])
        self.assertEqual((out["stop"], out["attempts"]), ("answered", 2))
        self.assertIn("fan-out risk", m.prompts[1])

    def test_line_revenue_is_not_flagged(self):
        self.assertFalse(agent.fan_out_risk(
            "SELECT g.Name, SUM(il.UnitPrice*il.Quantity) FROM InvoiceLine il JOIN Track t ON t.TrackId=il.TrackId "
            "JOIN Genre g ON g.GenreId=t.GenreId GROUP BY g.Name"))


# 7. run cap -----------------------------------------------------------------------------------------------
class T7RunCap(TmpDB):
    def test_call_over_cap_never_made(self):
        m = model.ScriptedModel([EMPTY] * 50)
        b = model.CallBudget(4)
        outs = [agent.answer("q", self.con, m, b, schema_text="", max_attempts=3) for _ in range(3)]
        self.assertEqual(m.calls, 4)
        self.assertEqual(outs[1]["stop"], "budget_exhausted")
        self.assertEqual(outs[2]["stop"], "budget_exhausted")
        self.assertEqual(outs[2]["attempts"], 0)


# 8. comparator --------------------------------------------------------------------------------------------
class T8Compare(unittest.TestCase):
    def test_unordered(self):
        self.assertTrue(compare.grade([("a", 1), ("b", 2)], [("b", 2), ("a", 1)])[0])

    def test_order_matters_when_asked(self):
        self.assertFalse(compare.grade([("a", 2), ("b", 1)], [("b", 1), ("a", 2)], ordered=True, order_col=1)[0])

    def test_tie_any_order(self):
        gold = [("USA", 13), ("Canada", 8), ("Brazil", 5), ("France", 5), ("Germany", 4)]
        agent_rows = [("USA", 13), ("Canada", 8), ("France", 5), ("Brazil", 5), ("Germany", 4)]
        self.assertTrue(compare.grade(gold, agent_rows, ordered=True, order_col=1, tie=True)[0])
        swapped = [("USA", 13), ("Canada", 8), ("Brazil", 5), ("Germany", 4), ("France", 5)]
        self.assertFalse(compare.grade(gold, swapped, ordered=True, order_col=1, tie=True)[0])

    def test_sql_text_is_not_compared(self):
        ok, _ = compare.grade([(59,)], [(59,)], gold_sql="SELECT COUNT(*) FROM Customer",
                              agent_sql="select count(CustomerId) as n from Customer c")
        self.assertTrue(ok)

    def test_extra_column_passes_missing_fails(self):
        self.assertTrue(compare.grade([("Jane", 21)], [(3, "Jane", 21)])[0])
        self.assertFalse(compare.grade([("Jane", "Peacock", 21)], [("Jane", 21)])[0])

    def test_float_rounding(self):
        self.assertTrue(compare.grade([(5.65,)], [(5.651941747572815,)])[0])
        self.assertFalse(compare.grade([(5.65,)], [(5.70,)])[0])

    def test_fan_out_fails(self):
        gold = [("USA", 317.94), ("Canada", 212.86), ("Brazil", 150.48), ("France", 147.55), ("Germany", 102.96)]
        fan = [("USA", 1526.14), ("Canada", 989.03), ("Brazil", 700.0), ("France", 650.0), ("Germany", 500.0)]
        ok, why = compare.grade(gold, fan, ordered=True, order_col=1)
        self.assertFalse(ok)
        self.assertTrue(why)

    def test_empty_vs_empty(self):
        self.assertTrue(compare.grade([], [])[0])
        self.assertFalse(compare.grade([(1,)], [])[0])


# 9. gate --------------------------------------------------------------------------------------------------
T0 = datetime(2026, 12, 18, 15, 0, tzinfo=timezone.utc)


def card():
    return {"run_id": "test-run", "model": "fake", "prompt_sha256": "p" * 64, "created_at": gate.iso(T0),
            "expires_at": gate.iso(T0 + gate.EXPIRY), "datasets": {"heldout": "h" * 64},
            "questions": [{"id": "Q01", "question": "How many customers?", "sql": "SELECT COUNT(*) FROM Customer",
                           "rows": [[59]], "stop": "answered", "grade": "PASS", "cause": None, "recompute": [[59]]}]}


class T9Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.card = self.tmp / "card.json"
        self.log = self.tmp / "log.jsonl"
        self.card.write_text(json.dumps(card()))
        self.log.write_text('{"event":"x"}\n')
        self.fp = gate.fingerprint(self.card, self.log)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def decision(self, **kw):
        d = {"decision": "approve", "approver": "Riya Kapadnis", "fingerprint": self.fp,
             "decided_at": gate.iso(T0 + timedelta(hours=1)), "decision_id": "d1"}
        d.update(kw)
        return d

    def publish(self, d, now=T0 + timedelta(hours=2)):
        return gate.publish(self.card, self.log, d, now, self.tmp / "state")

    def test_approve_writes_report_once(self):
        r = self.publish(self.decision())
        self.assertEqual(r["outcome"], "approve", r)
        self.assertTrue((self.tmp / "state" / "REPORT.md").exists())
        r2 = self.publish(self.decision())
        self.assertEqual(r2["outcome"], "refuse")

    def test_changed_card_refused(self):
        c = card(); c["questions"][0]["grade"] = "FAIL"
        self.card.write_text(json.dumps(c))
        r = self.publish(self.decision())
        self.assertEqual(r["outcome"], "refuse")
        self.assertFalse((self.tmp / "state" / "REPORT.md").exists())

    def test_changed_log_refused(self):
        self.log.write_text('{"event":"y"}\n')
        self.assertEqual(self.publish(self.decision())["outcome"], "refuse")

    def test_deadline_is_expired(self):
        self.assertEqual(self.publish(self.decision(), now=T0 + gate.EXPIRY)["outcome"], "refuse")

    def test_yes_or_other_approver_refused(self):
        self.assertEqual(self.publish(self.decision(decision="yes"))["outcome"], "refuse")
        self.assertEqual(self.publish(self.decision(decision=True, decision_id="d2"))["outcome"], "refuse")
        self.assertEqual(self.publish(self.decision(approver="Claude", decision_id="d3"))["outcome"], "refuse")

    def test_refuse_and_defer_recorded_not_published(self):
        self.assertEqual(self.publish(self.decision(decision="refuse"))["outcome"], "refuse")
        self.assertEqual(self.publish(self.decision(decision="defer", decision_id="d4"))["outcome"], "defer")
        self.assertFalse((self.tmp / "state" / "REPORT.md").exists())

    def test_silence_refused(self):
        self.assertEqual(self.publish(None)["outcome"], "refuse")


# 10. held-out freeze and the 1-attempt baseline -----------------------------------------------------------
class T10Harness(TmpDB):
    def test_changed_heldout_refused(self):
        f = self.tmp / "heldout.json"
        d = json.loads((ROOT / "eval" / "heldout.json").read_text())
        harness.verify_heldout(ROOT / "eval" / "heldout.json")  # the real file passes
        d["heldout"][0]["question"] += " (edited)"
        f.write_text(json.dumps(d))
        with self.assertRaises(harness.HeldoutChanged):
            harness.verify_heldout(f)

    def test_baseline_one_call_per_question(self):
        qs = json.loads((ROOT / "eval" / "dev.json").read_text())["dev"][:4]
        m = model.ScriptedModel([EMPTY] * 40)
        res = harness.run_questions(qs, self.con, m, model.CallBudget(150), attempts=1)
        self.assertEqual(m.calls, 4)
        self.assertTrue(all(r["attempts"] <= 1 for r in res))


# 11. gold vs independent recompute ------------------------------------------------------------------------
class T11Gold(unittest.TestCase):
    def test_recompute_agrees(self):
        p = subprocess.run([sys.executable, str(ROOT / "eval" / "recompute.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("30/30", p.stdout)


if __name__ == "__main__":
    unittest.main()
