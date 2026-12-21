"""Fair Rate tests: no API key, no network. A fake client stands in for Claude."""
from __future__ import annotations

import datetime as dt
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from fairrate import ROOT, checks, explain, gates, generator, model, rates, reader
from fairrate.controller import Run
from fairrate.gates import Approval, Decision, accept_as_read, fingerprint
from fairrate.policy import Policy, Refused

ROWS = rates.load()


# ---------- a known bill (the film's example) ----------

SPEC = {"id": "X1", "zone": "national_grid", "kind": "regular", "utility": generator.UTILITY_LINE["national_grid"],
        "customer": "SAM PLE", "street": "12 Sample Street", "city": "Worcester, MA 01601", "account": "12345-67890",
        "start": "2026-07-17", "end": "2026-08-15", "kwh": 600, "supplier": "Example Energy",
        "supplier_phone": "1-800-555-0100", "price": "0.21000", "printed_charge": "126.00"}


def fields_for(spec=SPEC, **override):
    f = {
        "utility": spec["utility"], "rate_class": "R-1 Residential",
        "billing_start": "Jul 17, 2026", "billing_end": "Aug 15, 2026", "kwh": "600",
        "supplier_name": spec["supplier"], "supplier_phone": spec["supplier_phone"],
        "supplier_price": "$0.21000", "supply_charge": "$126.00", "on_basic_service": "no",
    }
    quotes = {"utility": spec["utility"], "rate_class": "Rate: R-1 Residential",
              "billing_start": "Billing period: Jul 17, 2026 to Aug 15, 2026",
              "billing_end": "Billing period: Jul 17, 2026 to Aug 15, 2026",
              "kwh": "Generation Charge 600 kWh x $0.21000", "supplier_name": "Supplier: Example Energy",
              "supplier_phone": "Supplier phone: 1-800-555-0100", "supplier_price": "Generation Charge 600 kWh x $0.21000",
              "supply_charge": "$126.00", "on_basic_service": ""}
    out = {k: {"value": v, "quote": quotes[k] if k != "on_basic_service" else ""} for k, v in f.items()}
    out["on_basic_service"] = {"value": "no", "quote": ""}
    for k, v in override.items():
        out[k] = v
    return out


@pytest.fixture
def bill(tmp_path):
    p = tmp_path / "X1.pdf"
    generator.draw_pdf(SPEC, p)
    return p


class FakeClient:
    """Returns scripted replies in order: dicts (JSON) or strings (raw text)."""

    def __init__(self, replies):
        self.replies, self.sent = list(replies), []

    def call(self, kind, system, user, schema):
        self.sent.append((kind, user))
        r = self.replies.pop(0) if self.replies else {}
        text = r if isinstance(r, str) else json.dumps(r)
        return model.Reply(text, "fake", 10, 10, "0", True, "fake-key", "end_turn")


def run_with(bill, replies, gate1=None, gate2=None, tmp=None, clock=None):
    fake = FakeClient(replies)
    g1 = gate1 or (lambda m, fp, pol: accept_as_read(pol))
    g2 = gate2 or (lambda v, fp, b, pol: accept_as_read(pol, v["flagged"]))
    kw = {"clock": clock} if clock else {}
    run = Run(bill, lambda pol: fake, g1, g2, eval_mode=True, runs_root=tmp, keep_bill=True, **kw)
    return run, run.execute(), fake


# ---------- calculator and answer keys ----------

def test_calculator_matches_the_hand_answer():
    basic, lines = rates.basic_cost(ROWS, "national_grid", date(2026, 7, 17), date(2026, 8, 15), Decimal(600))
    assert basic == Decimal("97.48")                       # 15 days at 0.15372 + 14 days at 0.17185, of 600 kWh / 29
    assert [l["days"] for l in lines] == [15, 14]


def test_exact_half_cent_rounds_up():
    # P008's case: exact 120.295 must round to 120.30 (one rounding, half-up, at the end)
    assert rates.cents(Decimal("120.295")) == Decimal("120.30")


def test_days_without_a_price_are_named():
    with pytest.raises(rates.NoPrice) as e:
        rates.basic_cost(ROWS, "unitil", date(2026, 1, 20), date(2026, 2, 18), Decimal(500))
    assert e.value.days[0] == date(2026, 1, 20)


def test_answer_keys_agree_with_the_calculator_on_every_bill():
    n = 0
    for s in ("practice", "test"):
        for line in open(ROOT / "bills" / s / "keys.jsonl"):
            k = json.loads(line)
            if k["expect"]["outcome"] != "done":
                continue
            calc, _ = rates.basic_cost(ROWS, k["zone"], date.fromisoformat(k["start"]), date.fromisoformat(k["end"]),
                                       Decimal(k["kwh"]))
            assert str(calc) == k["expect"]["basic_cost"], k["id"]
            n += 1
    assert n >= 180


def test_test_set_matches_its_seal():
    assert generator.verify_seal() == []


def test_zone_from_the_utility_line():
    assert rates.zone_of("Eversource (NSTAR Electric Company)") == "eversource_east"
    assert rates.zone_of("Eversource (Western Massachusetts Electric Company)") == "eversource_west"
    assert rates.zone_of("Consolidated Edison Company of New York") is None


# ---------- masking ----------

def test_masking_removes_name_address_and_account_on_every_pdf_bill():
    leaks = []
    for s in ("practice", "test"):
        for line in open(ROOT / "bills" / s / "keys.jsonl"):
            k = json.loads(line)
            if not k["file"].endswith(".pdf"):
                continue
            text, _ = reader.extract_text(ROOT / "bills" / s / k["file"])
            masked, _ = reader.mask(text)
            leaks += [(k["id"], x) for x in (k["customer"], k["street"], k["city"], k["account"]) if x.lower() in masked.lower()]
    assert leaks == []


def test_masking_survives_ocr_debris():
    masked, applied = reader.mask("Unitil (Fitchburg Gas)\nSAM AVERY\n| 43 Birch Way\ni Lunenburg, MA 01462\n| Acct No. 5970-259105")
    assert "SAM AVERY" not in masked and "Birch" not in masked and "01462" not in masked and "5970" not in masked


# ---------- checks and Hemanth's C1 rules ----------

def test_clean_form_passes_all_checks(bill):
    text, _ = reader.extract_text(bill)
    parsed, failed = checks.run_checks(fields_for(), text)
    assert failed == [] and parsed.zone == "national_grid" and parsed.kwh == Decimal(600)


def test_rule_2_flags_a_charge_that_does_not_add_up(bill):
    text, _ = reader.extract_text(bill)
    f = fields_for(kwh={"value": "800", "quote": "Generation Charge 600 kWh x $0.21000"})
    _, failed = checks.run_checks(f, text)
    assert "2_kwh_times_price_not_charge" in failed
    assert checks.decide(failed, rereads_used=1)[0] == "gate2"


def test_rules_map_each_check_to_hemanths_action():
    assert checks.decide(["4_utility_not_massachusetts"], 0) == ("out_of_scope", [])
    assert checks.decide(["5_required_field_missing"], 0) == ("cant_verify", [])
    assert checks.decide(["6_no_supplier"], 0) == ("already_basic", [])
    assert checks.decide(["1_quote_not_in_text"], 0) == ("reread", [])           # rule 1: re-read once
    assert checks.decide(["1_quote_not_in_text"], 1) == ("gate2", ["quotes"])    # ...then flag it
    assert checks.decide(["3_date_problem"], 0) == ("reread", [])                # rule 3: re-read once
    assert checks.decide(["3_date_problem"], 1)[1] == ["billing_start", "billing_end"]


def test_cents_prices_are_normalized():
    assert checks.parse_price("21.000 cents/kWh") == Decimal("0.21")
    assert checks.parse_price("$0.21000") == Decimal("0.21000")


# ---------- the gates (the five tests Hemanth accepted on Dec 19) ----------

def test_gate1_change_one_character_after_approval_is_refused(tmp_path):
    pol = Policy(tmp_path)
    a = Approval("gate1", fingerprint("masked text"), Decision("approve", "person"))
    a.require(fingerprint("masked text"), pol)
    with pytest.raises(Refused):
        a.require(fingerprint("masked text!"), pol)


def test_gate2_change_one_number_after_approval_is_refused(tmp_path):
    pol = Policy(tmp_path)
    view = gates.gate2_view(fields_for(), [])
    a = Approval("gate2", fingerprint(view), Decision("approve", "person"))
    changed = gates.gate2_view(fields_for(kwh={"value": "601", "quote": "x"}), [])
    with pytest.raises(Refused):
        a.require(fingerprint(changed), pol)


def test_accept_as_read_outside_evaluation_is_refused(tmp_path):
    with pytest.raises(Refused):
        accept_as_read(Policy(tmp_path, eval_mode=False))


def test_deferred_run_older_than_12_hours_is_deleted_and_cannot_resume(bill, tmp_path):
    g1 = lambda m, fp, pol: Decision("defer", "person")
    run, res, fake = run_with(bill, [], gate1=g1, tmp=tmp_path)
    assert res.outcome == "deferred" and fake.sent == []
    later = dt.datetime.now() + dt.timedelta(hours=12, minutes=1)
    assert gates.purge_expired(tmp_path, now=later) == [res.run_id]
    with pytest.raises(Refused):
        gates.check_resumable(tmp_path, res.run_id, Policy(tmp_path / res.run_id), now=later)


def test_fix_at_gate2_rechecks_and_needs_a_new_approval(bill, tmp_path):
    calls = {"n": 0}

    def g2(view, fp, b, pol):
        calls["n"] += 1
        return Decision("fix", "person", "supply_charge", "$126.00") if calls["n"] == 1 else Decision("approve", "person")
    # the model picked the wrong line: delivery's total instead of supply's (the quote IS on the bill)
    wrong = fields_for(supply_charge={"value": "$104.80", "quote": "Total Delivery Services $104.80"})
    run, res, _ = run_with(bill, [wrong, {"explanation": "x"}], gate2=g2, tmp=tmp_path)
    recs = [json.loads(l) for l in open(tmp_path / res.run_id / "approvals.jsonl")]
    g2recs = [r for r in recs if r["gate"] == "gate2"]
    assert [r["choice"] for r in g2recs] == ["fix", "approve"]
    assert g2recs[0]["fingerprint"] != g2recs[1]["fingerprint"]
    assert res.outcome == "done" and res.claims["basic_cost"] == "97.48"


# ---------- the controller: exits and budgets ----------

def test_done_matches_the_hand_answer(bill, tmp_path):
    words = {"explanation": "Your supplier charged $126.00. Basic service would have cost $97.48. You paid $28.52 more."}
    run, res, fake = run_with(bill, [fields_for(), words], tmp=tmp_path)
    assert res.outcome == "done"
    assert (res.claims["supplier_cost"], res.claims["basic_cost"], res.claims["difference"]) == ("126.00", "97.48", "28.52")
    assert "How to switch back" in res.answer and "1-800-322-3223" in res.answer


def test_gate1_refusal_sends_nothing(bill, tmp_path):
    run, res, fake = run_with(bill, [fields_for()], gate1=lambda m, fp, pol: Decision("refuse", "person"), tmp=tmp_path)
    assert res.outcome == "refused" and fake.sent == []


def test_only_masked_text_is_sent(bill, tmp_path):
    run, res, fake = run_with(bill, [fields_for(), {"explanation": "ok"}], tmp=tmp_path)
    form_user = fake.sent[0][1]
    for secret in ("SAM PLE", "12 Sample Street", "Worcester, MA 01601", "12345-67890"):
        assert secret not in form_user
    words_user = fake.sent[1][1]
    assert "Sample" not in words_user and "Generation Charge" not in words_user   # wording gets numbers only


def test_unreadable_reply_rereads_once_then_cant_verify(bill, tmp_path):
    run, res, _ = run_with(bill, ["not json", "still not json"], tmp=tmp_path)
    assert res.outcome == "cant_verify" and res.calls == 2


def test_invented_number_is_redrafted_then_template(bill, tmp_path):
    lie = {"explanation": "You'd save $340 a year by switching."}
    run, res, _ = run_with(bill, [fields_for(), lie, lie, lie], tmp=tmp_path)
    assert res.outcome == "done" and res.calls == 4                 # 4-call cap: 1 form + 3 wording
    assert "$340" not in res.answer and "$97.48" in res.answer       # the template took over


def test_time_budget_stops_the_run(bill, tmp_path):
    t = {"now": 0.0}

    def clock():
        t["now"] += 20.0
        return t["now"]
    run, res, _ = run_with(bill, [fields_for(), {"explanation": "ok"}], tmp=tmp_path, clock=clock)
    assert res.outcome == "over_budget" and "time" in res.detail


def test_flagged_form_without_a_person_ends_cant_verify(bill, tmp_path):
    wrong = fields_for(supply_charge={"value": "$104.80", "quote": "Total Delivery Services $104.80"})
    run, res, _ = run_with(bill, [wrong], tmp=tmp_path)
    assert res.outcome == "cant_verify" and "supply_charge" in res.flagged


def test_other_state_is_out_of_scope(bill, tmp_path):
    f = fields_for(utility={"value": "Consolidated Edison Company of New York", "quote": "x"})
    run, res, _ = run_with(bill, [f], tmp=tmp_path)
    assert res.outcome == "out_of_scope"


def test_no_supplier_is_already_basic(bill, tmp_path):
    f = fields_for(supplier_name={"value": "", "quote": ""}, supplier_price={"value": "", "quote": ""},
                   on_basic_service={"value": "yes", "quote": "Basic Service"})
    run, res, _ = run_with(bill, [f], tmp=tmp_path)
    assert res.outcome == "already_basic"


# ---------- policy, verifier, replay ----------

def test_policy_refuses_writes_outside_the_run_and_other_hosts(tmp_path):
    pol = Policy(tmp_path / "run1")
    with pytest.raises(Refused):
        pol.check_write(tmp_path / "elsewhere.txt")
    with pytest.raises(Refused):
        pol.check_host("example.com")
    assert pol.check_host("api.anthropic.com") == "api.anthropic.com"


def test_verifier_catches_invented_numbers_and_percentages():
    claims = {"supplier_cost": "126.00", "basic_cost": "97.48", "difference": "28.52", "kwh": "600", "days": 29}
    assert explain.verify_numbers("You paid $28.52 more over 29 days for 600 kWh.", claims) == []
    assert explain.verify_numbers("You'd save $340 a year, 23% less.", claims) == ["$340", "23%"]
    full = dict(claims, start="2026-07-17", end="2026-08-15")
    assert explain.verify_numbers(explain.template(full), claims) == []


def test_replay_without_a_saved_answer_needs_live(tmp_path):
    c = model.ClaudeClient(Policy(tmp_path), live=False, model="claude-opus-5-5")
    with pytest.raises(model.NoReplay):
        c.call("form", "system", "a request nobody saved " + str(tmp_path), model.FORM_SCHEMA)


def test_no_switch_back_advice_when_the_supplier_was_cheaper(bill, tmp_path):
    cheap = fields_for(supplier_price={"value": "$0.15000", "quote": "Generation Charge 600 kWh x $0.21000"},
                       supply_charge={"value": "$90.00", "quote": "x"})
    # quotes no longer match, so give the rules a person who approves after the flag
    run, res, _ = run_with(bill, [cheap, cheap, {"explanation": "ok"}], tmp=tmp_path,
                           gate2=lambda v, fp, b, pol: Decision("approve", "person"))
    assert res.outcome == "done" and Decimal(res.claims["difference"]) < 0
    assert "How to switch back" not in res.answer and "would not save money" in res.answer


def test_minus_sign_before_a_dollar_amount_is_rejected():
    claims = {"supplier_cost": "114.63", "basic_cost": "124.22", "difference": "-9.59", "kwh": "772", "days": 33}
    assert explain.verify_numbers("The difference is -$9.59.", claims) == ["-$9.59"]
    assert explain.verify_numbers("Your supplier charged $9.59 less than basic service.", claims) == []


# ---------- practice-run fixes, Dec 19: "yes fix the dates and blank utility ... for C I do not recommend it
# and for D fair rate say cant read the utility, please check it" (Hemanth) ----------

def test_ocr_space_inside_a_date_is_read_as_one_date():
    assert checks.parse_date("12/1 4/2026") == date(2026, 12, 14)
    assert checks.parse_date("09/1 8/26") == date(2026, 9, 18)
    assert checks.parse_date("Jul 17 2026") == date(2026, 7, 17)   # a normal space before the year still reads


@pytest.mark.parametrize("value", ["07/17/2026", "07/1 7/2026"])   # Haiku fixed the date / Haiku copied it
def test_split_date_on_a_photo_passes_the_quote_and_date_checks(bill, value):
    text, _ = reader.extract_text(bill)
    text += "\nService period 07/1 7/2026 - 08/15/2026"
    f = fields_for(billing_start={"value": value, "quote": "07/1 7/2026"},
                   billing_end={"value": "08/15/2026", "quote": "Service period 07/1 7/2026 - 08/15/2026"})
    parsed, failed = checks.run_checks(f, text)
    assert failed == [] and parsed.start == date(2026, 7, 17)


def test_split_digits_outside_dates_still_fail_the_quote_check(bill):
    # C was not taken: a value broken across a line break still needs the person at Gate 2
    text, _ = reader.extract_text(bill)
    f = fields_for(supplier_phone={"value": "1-800-555-0100", "quote": "-800-555-0100"})
    _, failed = checks.run_checks(f, text)
    assert "1_quote_not_in_text" in failed


def test_blank_utility_is_a_missing_field_not_another_state(bill, tmp_path):
    f = fields_for(utility={"value": "", "quote": ""})
    run, res, _ = run_with(bill, [f], tmp=tmp_path)
    assert res.outcome == "cant_verify" and res.detail == "missing field(s): utility"


def test_garbled_utility_name_asks_the_person_to_check_it(bill, tmp_path):
    f = fields_for(utility={"value": "Matora Grd (Messactunets Sucre Company)", "quote": "x"})
    run, res, _ = run_with(bill, [f], tmp=tmp_path)
    assert res.outcome == "cant_verify" and res.detail == "can't read the utility, please check it"


@pytest.mark.parametrize("name", ["Consolidated Edison Company of New York (Con Edison)",
                                  "Narragansett Electric Company (Rhode Island Energy)",
                                  "Central Hudson Gas & Electric", "Connecticut Light and Power (Eversource)"])
def test_real_utilities_in_other_states_stay_out_of_scope(name):
    assert checks.decide(checks.run_checks(fields_for(utility={"value": name, "quote": name}), "")[1], 0)[0] == "out_of_scope"


# ---------- Gate 2 shows which field failed (CF1 finding, Dec 19; Hemanth: "yes fix the gate 2 flags") ----------

def test_rules_flag_only_the_fields_whose_quote_failed():
    assert checks.decide(["1_quote_not_in_text"], 1, quote_fields=["kwh"]) == ("gate2", ["kwh"])
    both = checks.decide(["1_quote_not_in_text", "2_kwh_times_price_not_charge"], 1, quote_fields=["kwh"])
    assert both == ("gate2", ["kwh", "supplier_price", "supply_charge"])          # kwh listed once


def test_gate2_marks_only_the_unconfirmed_kwh(bill, tmp_path):
    f = fields_for(kwh={"value": "600", "quote": "Generation Charge §J00 kWh x $0.21000"})   # like CF1
    run, res, _ = run_with(bill, [f, f], tmp=tmp_path)
    assert res.outcome == "cant_verify" and res.flagged == ["kwh"]


# ---------- switch-back timing matches mass.gov (SOURCES.md; Hemanth: "yes change step 4 to that wording") ----------

def test_switch_back_timing_names_both_routes():
    step = explain.switch_back("national_grid", "Example Energy", "1-800-555-0100")[3]
    assert step == ("If you cancel through your supplier, you go back to basic service at your next meter reading, "
                    "as long as you ask at least 2 business days before it. If you ask your utility instead, "
                    "the switch happens within 2 business days.")


# ---------- closing the window deletes the bill copy (Hemanth: "yes fix the closed window bill delete") ----------

def stopped_run(bill, tmp_path, gate1, gate2, replies):
    fake = FakeClient(replies)
    run = Run(bill, lambda pol: fake, gate1, gate2, runs_root=tmp_path)      # keep_bill=False, as in `check`
    return run, run.execute()


def test_ctrl_c_at_gate1_ends_stopped_and_deletes_the_bill_copy(bill, tmp_path):
    def gate1(m, fp, pol):
        raise KeyboardInterrupt
    run, res = stopped_run(bill, tmp_path, gate1, None, [])
    state = json.loads((run.dir / "state.json").read_text())
    assert res.outcome == state["status"] == "stopped" and "Gate 1" in res.detail
    assert not list(run.dir.glob("bill.*")) and bill.exists()        # the copy goes, the original stays
    assert run.client.sent == []                                     # nothing was sent


def test_lost_input_at_gate2_ends_stopped_and_deletes_the_bill_copy(bill, tmp_path):
    def gate2(v, fp, b, pol):
        raise EOFError                                               # input() after the window is gone
    run, res = stopped_run(bill, tmp_path, lambda m, fp, pol: Decision("approve", "person"), gate2, [fields_for()])
    assert res.outcome == "stopped" and "Gate 2" in res.detail
    assert not list(run.dir.glob("bill.*"))


def test_closing_the_terminal_at_gate1_deletes_the_bill_copy():
    """A real hang-up: run `check` in a pseudo-terminal, wait for Gate 1, then close the terminal,
    as closing the Terminal window does. Replay mode, P001 (synthetic), nothing is sent."""
    import os, pty, select, shutil, signal, sys, time
    runs = ROOT / "runs"
    before = {p.name for p in runs.iterdir()} if runs.exists() else set()
    pid, fd = pty.fork()
    if pid == 0:                                                     # the child becomes the app in the window
        os.chdir(ROOT)
        os.execv(sys.executable, [sys.executable, "-m", "fairrate", "check", "bills/practice/P001.pdf"])
    out, end = b"", time.monotonic() + 30
    while b"Approve sending it" not in out and time.monotonic() < end:
        if select.select([fd], [], [], 1)[0]:
            try:
                out += os.read(fd, 4096)
            except OSError:
                break
    assert b"Approve sending it" in out, out[-400:]
    os.close(fd)                                                     # the window closes
    for _ in range(100):
        if os.waitpid(pid, os.WNOHANG)[0]:
            break
        time.sleep(0.1)
    else:
        os.kill(pid, signal.SIGKILL)
        pytest.fail("the run did not end after the hang-up")
    new = [runs / n for n in {p.name for p in runs.iterdir()} - before]
    try:
        assert len(new) == 1
        state = json.loads((new[0] / "state.json").read_text())
        assert state["status"] == "stopped" and "Gate 1" in state["detail"]
        assert not list(new[0].glob("bill.*"))
        assert (ROOT / "bills/practice/P001.pdf").exists()
    finally:
        for d in new:
            shutil.rmtree(d, ignore_errors=True)


# ---------- review fixes, Dec 20 (Hemanth: "all real, agree with your suggestions") ----------

def test_basic_service_yes_on_a_supplier_bill_goes_to_gate2_not_already_basic(bill, tmp_path):   # review #3
    text, _ = reader.extract_text(bill)
    f = fields_for(on_basic_service={"value": "yes", "quote": ""})       # the bill names Example Energy at $0.21
    _, failed = checks.run_checks(f, text)
    assert "6_basic_service_conflict" in failed and "6_no_supplier" not in failed
    assert checks.decide(failed, 0) == ("gate2", ["on_basic_service", "supplier_name", "supplier_price"])
    run, res, _ = run_with(bill, [f], tmp=tmp_path)
    assert res.outcome == "cant_verify" and "on_basic_service" in res.flagged     # no person to resolve it
    # a basic bill where the model put the basic price in supplier_price but named no supplier stays "already basic"
    basic = fields_for(supplier_name={"value": "", "quote": ""}, on_basic_service={"value": "yes", "quote": ""})
    assert "6_no_supplier" in checks.run_checks(basic, text)[1]


def test_fixing_one_flagged_field_leaves_the_other_flagged(bill, tmp_path):                      # review #4
    f = fields_for(kwh={"value": "600", "quote": "Generation Charge §J00 kWh x $0.21000"},
                   supply_charge={"value": "$126.00", "quote": "Supply charge §126.00"})
    seen = []

    def g2(view, fp, b, pol):
        seen.append(view["flagged"])
        if len(seen) == 1:
            return Decision("fix", "person", "kwh", "600")
        if len(seen) == 2:
            return Decision("fix", "person", "supply_charge", "$126.00")
        return Decision("refuse", "person")
    run, res, _ = run_with(bill, [f, f], gate2=g2, tmp=tmp_path)
    assert seen == [["kwh", "supply_charge"], ["supply_charge"], []]   # each fix clears only its own field
    assert res.outcome == "refused"


def test_fix_to_a_field_not_on_the_form_changes_nothing(bill, tmp_path):                          # review #4
    fps = []

    def g2(view, fp, b, pol):
        fps.append(fp)
        return Decision("fix", "person", "kwhh", "900") if len(fps) == 1 else Decision("approve", "person")
    run, res, _ = run_with(bill, [fields_for(), {"explanation": "x"}], gate2=g2, tmp=tmp_path)
    assert fps[0] == fps[1] and "fix_ignored" in [s["step"] for s in run.steps]
    assert res.outcome == "done" and res.claims["kwh"] == "600"
