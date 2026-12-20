"""Backend tests that run with no network: parsers, planner, network guard, Claude agent loop.

The Claude tests use a SCRIPTED FAKE client (no model is called). They test our loop, policy,
budget and stop condition; they say nothing about how a real Claude run behaves.
"""
import os
import unittest
from datetime import date
from types import SimpleNamespace as NS

os.environ["WAYPOINT_NET"] = "0"

from waypoint.hours import parse_for_date
from waypoint.money import parse_price

MON, SAT = date(2027, 3, 8), date(2027, 3, 13)


class Hours(unittest.TestCase):
    def test_day_range(self):
        self.assertEqual(parse_for_date("Wed-Sun 10AM-5PM", SAT)["windows"], [["10:00", "17:00"]])
        self.assertEqual(parse_for_date("Wed-Sun 10AM-5PM", MON)["status"], "closed")

    def test_split_lunch_dinner(self):
        h = parse_for_date("Lunch: Mon-Fri noon-2:30PM; dinner: Mon-Sat 5:30PM-10PM", MON)
        self.assertEqual(h["windows"], [["12:00", "14:30"], ["17:30", "22:00"]])

    def test_bare_hours_and_osm(self):
        self.assertEqual(parse_for_date("9-5", MON)["status"], "unknown")
        self.assertEqual(parse_for_date("Mo-Fr 09:00-17:00; Sa 10:00-14:00", SAT)["windows"], [["10:00", "14:00"]])

    def test_past_midnight_is_capped(self):
        self.assertEqual(parse_for_date("Daily 10AM-midnight", MON)["close"], "23:59")

    def test_seasonal_hours_pick_the_season(self):
        t = "Mar-Nov: daily 08:00-17:00; Dec-Feb: 08:30-16:30"
        self.assertEqual(parse_for_date(t, date(2027, 1, 7))["windows"], [["08:30", "16:30"]])
        self.assertEqual(parse_for_date(t, date(2027, 6, 7))["windows"], [["08:00", "17:00"]])

    def test_vague_is_unknown_not_guessed(self):
        for s in ["", "Opens daily at 10AM; closing times vary by season", "Check schedule for tours"]:
            self.assertEqual(parse_for_date(s, MON)["status"], "unknown", s)


class Prices(unittest.TestCase):
    def test_first_price_and_currency(self):
        self.assertEqual(parse_price("Tours $19 adults, $15 seniors")["amount"], 19.0)
        self.assertEqual(parse_price("¥1,300 for adults")["currency"], "JPY")
        self.assertEqual(parse_price("1,200 yen")["amount"], 1200.0)
        self.assertEqual(parse_price("Free")["amount"], 0.0)

    def test_per_item_price_is_not_a_visit_price(self):
        self.assertIsNone(parse_price("¥100 per dish"))
        self.assertIsNone(parse_price("$3 each"))
        self.assertEqual(parse_price("$12 per person")["amount"], 12.0)

    def test_conditional_free_is_not_guessed(self):
        self.assertIsNone(parse_price("Grounds are free, except during cherry blossom season when there is a fee of ¥500"))

    def test_nothing_stated_is_none(self):
        for s in ["", "varies", "donation appreciated"]:
            self.assertIsNone(parse_price(s, "USD"), s)


class NetGuard(unittest.TestCase):
    def test_network_off_raises_named_error(self):
        from waypoint.net import ToolError, fetch_json
        with self.assertRaises(ToolError) as cm:
            fetch_json("https://api.open-meteo.com/v1/forecast", {"latitude": 1, "longitude": 2, "x": "never-cached"})
        self.assertEqual(cm.exception.kind, "offline")

    def test_host_not_allowlisted(self):
        from waypoint.net import ToolError, fetch_json
        with self.assertRaises(ToolError) as cm:
            fetch_json("https://evil.example.com/steal")
        self.assertEqual(cm.exception.kind, "not_allowed")


class WikivoyageParse(unittest.TestCase):
    TEXT = """==See==
{{see
| name=Hilltop Museum | lat=34.1 | long=-118.3 | hours=Tue-Sun 10AM-5PM | price=$12 adults
| content=A museum with [[Some Link|great views]] and {{km|2}} of trails.
}}
==Eat==
* {{eat | name=Taco Spot | lat=34.11 | long=-118.31 | hours=Daily 11AM-10PM | price=Mains $9-14 | content=Tacos.}}
"""

    def test_listing_fields(self):
        from waypoint.providers.wikivoyage import listings
        ls = listings({"title": "Testville", "revid": 1, "wikitext": self.TEXT, "url": "u", "retrieved_on": "2026-12-07"})
        self.assertEqual([l["name"] for l in ls], ["Hilltop Museum", "Taco Spot"])
        self.assertEqual(ls[0]["kind"], "see")
        self.assertEqual(ls[0]["content"], "A museum with great views and of trails.")
        self.assertEqual(ls[1]["price_raw"], "Mains $9-14")

    def test_district_section_prefers_regionlist(self):
        from waypoint.providers.wikivoyage import district_titles
        wt = ("==Districts==\nSee the [[UNESCO World Heritage List]].\n{{Regionlist\n|region1name=[[Kyoto/North|North]]\n"
              "|region2name=[[Arashiyama]]\n}}\n==Understand==\n")
        self.assertEqual(district_titles({"title": "Kyoto", "wikitext": wt}), ["Kyoto/North", "Arashiyama"])

    def test_booking_regex_ignores_advance_warning(self):
        from waypoint.before_you_go import BOOK
        self.assertIsNone(BOOK.search("floors squeak to give advance warning of intruders"))
        self.assertIsNotNone(BOOK.search("Reservations are required for the garden tour"))

    def test_html_entities_decoded(self):
        from waypoint.providers.wikivoyage import clean
        self.assertEqual(clean("Daily 09:00&ndash;17:00"), "Daily 09:00–17:00")


def synthetic_data():
    """A tiny SYNTHETIC trip record in the shape tripdata.gather() returns."""
    from waypoint.tripdata import normalize_trip

    def place(pid, kind, name, area, lat, lon, hours, usd, relaxed=False, tags=("museums",)):
        days = {f"2027-03-{d:02d}": parse_for_date(hours, date(2027, 3, d)) for d in (8, 9)}
        return {"id": pid, "kind": kind, "name": name, "area": area, "lat": lat, "lon": lon, "hours_raw": hours,
                "price_raw": f"${usd}" if usd is not None else "", "content": name, "address": "", "url": None,
                "page": f"Testville/{area}", "revid": 7, "page_url": "https://example/rev7", "retrieved_on": "2026-12-07",
                "tags": list(tags), "relaxed": relaxed, "hours": days,
                "price": {"usd": float(usd), "original": {"amount": float(usd), "currency": "USD",
                                                          "basis": f"first price in listing text: ${usd}"}, "fx": None}
                if usd is not None else None}
    trip = normalize_trip({"origin": "A", "destination": "Testville", "start_date": "2027-03-08",
                           "end_date": "2027-03-09", "travelers": 2, "budget": 1000, "pace": "relaxed"})
    places = [
        place("p-m1", "see", "Museum One", "North", 34.10, -118.30, "Daily 9AM-6PM", 10),
        place("p-m2", "see", "Museum Two", "North", 34.101, -118.301, "Daily 9AM-6PM", None),
        place("p-pk", "see", "Quiet Garden", "North", 34.102, -118.302, "Daily 6AM-8PM", 0, relaxed=True, tags=("outdoors",)),
        place("p-e1", "eat", "Lunch Place", "North", 34.1005, -118.3005, "Daily 11AM-10PM", 15, tags=("food",)),
        place("p-e2", "eat", "Dinner Place", "North", 34.1006, -118.3006, "Daily 5PM-11PM", 30, tags=("food",)),
        place("p-h", "sleep", "Hotel", "North", 34.1, -118.3, "", 120, tags=()),
    ]
    return {"trip": trip, "places": places, "sections": [{"heading": "Get around", "text": "Take the metro bus.",
                                                          "page": "Testville", "revid": 7, "url": "u", "retrieved_on": "2026-12-07"}],
            "transport": [{"mode": "drive", "door_to_door_h": 3, "price": {"status": "ok", "usd": 80.0, "assumption": True,
                                                                          "basis": "fuel"}, "source": "OSRM", "retrieved_on": "2026-12-07"}],
            "weather": None, "perdiem": None, "errors": [], "sources": []}


class Planner(unittest.TestCase):
    def test_rules_plan_is_grounded_and_valid(self):
        from waypoint.planner import build_plan, rules_selection
        from waypoint.validator import validate
        data = synthetic_data()
        plan = build_plan(data, rules_selection(data), "rules")
        errors = [i for i in validate(plan, data["trip"]) if i["level"] == "error"]
        self.assertEqual(errors, [])
        for d in plan["days"]:
            for b in d["blocks"]:
                self.assertIn(b["cost_fact"], plan["facts"])
                self.assertTrue(plan["facts"][b["cost_fact"]]["retrieved_on"])

    def test_price_is_per_party_and_missing_stays_missing(self):
        from waypoint.planner import price_fact
        data = synthetic_data()
        by = {p["id"]: p for p in data["places"]}
        self.assertEqual(price_fact(by["p-m1"], 2)["amount"], 20.0)
        self.assertEqual(price_fact(by["p-m2"], 2)["status"], "unavailable")
        self.assertIsNone(price_fact(by["p-m2"], 2)["amount"])

    def test_rules_relax_only_touches_that_day(self):
        from waypoint.edit import check_edit
        from waypoint.planner import build_plan, rules_relax, rules_selection
        data = synthetic_data()
        plan = build_plan(data, rules_selection(data), "rules")
        new = rules_relax(data, plan, 1)
        self.assertEqual([i for i in check_edit(plan, new, 1, data["trip"]) if i["level"] == "error"], [])
        self.assertEqual(plan["days"][1], new["days"][1])


# ---------- Claude agent with a scripted fake client ----------

def tool_use(i, name, inp):
    return NS(type="tool_use", id=f"tu{i}", name=name, input=inp)


def resp(*blocks, stop="tool_use"):
    return NS(content=list(blocks), stop_reason=stop, usage=NS(input_tokens=100, output_tokens=20))


class FakeClient:
    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        if not self.script:
            return resp(tool_use(99, "search_places", {"area": None, "kind": None, "interest": None, "day": None}))
        return self.script.pop(0)


GOOD_DAYS = [{"day": 1, "blocks": [{"place_id": "p-m1", "slot": "afternoon", "start": "15:00", "end": "17:00"},
                                   {"place_id": "p-e2", "slot": "dinner", "start": "19:00", "end": "20:30"}]},
             {"day": 2, "blocks": [{"place_id": "p-m2", "slot": "morning", "start": "10:00", "end": "12:00"},
                                   {"place_id": "p-e1", "slot": "lunch", "start": "12:30", "end": "13:30"}]}]


class ClaudeLoop(unittest.TestCase):
    def test_denied_tool_then_rejected_then_accepted(self):
        from waypoint.claude_agent import Agent
        bad = [{"day": 1, "blocks": [{"place_id": "p-m1", "slot": "x", "start": "07:00", "end": "08:00"}]},
               GOOD_DAYS[1]]  # museum opens 9AM -> closed_at_time
        client = FakeClient([
            resp(tool_use(1, "book_hotel", {"id": "p-h"}), tool_use(2, "search_places",
                 {"area": "North", "kind": "see", "interest": None, "day": 1})),
            resp(tool_use(3, "submit_plan", {"days": bad, "lodging_id": "p-h"})),
            resp(tool_use(4, "submit_plan", {"days": GOOD_DAYS, "lodging_id": "p-h"})),
        ])
        a = Agent(synthetic_data(), client=client, max_steps=5)
        r = a.plan()
        self.assertEqual(r["status"], "done")
        self.assertEqual([t["status"] for t in a.trace], ["denied", "acted", "rejected_submission", "accepted"])
        self.assertIn("closed_at_time", [e["code"] for e in a.trace[2]["errors"]])
        results = [c for m in client.calls[-1]["messages"] if m["role"] == "user" and isinstance(m["content"], list)
                   for c in m["content"] if isinstance(c, dict) and c.get("tool_use_id") == "tu3"]
        self.assertTrue(results and results[0]["is_error"])  # the checker's errors went back to the model
        self.assertEqual(client.calls[0]["model"], os.environ.get("WAYPOINT_MODEL") or "claude-haiku-5-5")

    def test_model_setting_and_server_fallback_only_where_supported(self):
        from unittest import mock
        from waypoint.claude_agent import Agent
        for model, has_fallback in [("", False), ("claude-haiku-5-5", False), ("claude-sonnet-5-5", True), ("claude-opus-5-5", True)]:
            with mock.patch.dict(os.environ, {"WAYPOINT_MODEL": model}):
                client = FakeClient([resp(tool_use(1, "submit_plan", {"days": GOOD_DAYS, "lodging_id": "p-h"}))])
                a = Agent(synthetic_data(), client=client, max_steps=2)
                self.assertEqual(a.plan()["status"], "done")
                call = client.calls[0]
                self.assertEqual(call["model"], model or "claude-haiku-5-5")
                self.assertEqual("fallbacks" in call, has_fallback, model)
                self.assertEqual(a.usage["model"], model or "claude-haiku-5-5")

    def test_notable_event_that_fits_is_sent_back_twice(self):
        from waypoint.claude_agent import Agent
        data = synthetic_data()
        ev = dict(data["places"][0], id="p-ev", kind="event", name="Lantern Festival", event_time="17:00", price=None,
                  price_raw="", hours={"2027-03-08": {"status": "open", "open": "17:00", "close": "19:00"},
                                       "2027-03-09": {"status": "closed"}})
        data["places"].append(ev)
        with_event = [{"day": 1, "blocks": [
            {"place_id": "p-m1", "slot": "afternoon", "start": "14:00", "end": "16:00"},
            {"place_id": "p-ev", "slot": "event", "start": "17:00", "end": "19:00"},
            {"place_id": "p-e2", "slot": "dinner", "start": "19:30", "end": "21:00"}]}, GOOD_DAYS[1]]
        sub = lambda i, days: resp(tool_use(i, "submit_plan", {"days": days, "lodging_id": "p-h"}))
        # skipped -> sent back twice; skipped a third time -> accepted, the miss kept as a warning
        a = Agent(data, client=FakeClient([sub(1, GOOD_DAYS), sub(2, GOOD_DAYS), sub(3, GOOD_DAYS)]), max_steps=4)
        self.assertEqual(a.plan()["status"], "done")
        self.assertEqual([t["status"] for t in a.trace], ["rejected_submission", "rejected_submission", "accepted"])
        self.assertIn("notable_event_missing", [e["code"] for e in a.trace[0]["errors"]])
        # scheduled -> accepted on the first submission
        a = Agent(data, client=FakeClient([sub(1, with_event)]), max_steps=2)
        self.assertEqual(a.plan()["status"], "done")
        self.assertEqual([t["status"] for t in a.trace], ["accepted"])

    def test_over_budget_is_accepted_only_when_transport_and_lodging_alone_exceed_it(self):
        from waypoint.claude_agent import Agent
        sub = lambda: resp(tool_use(1, "submit_plan", {"days": GOOD_DAYS, "lodging_id": "p-h"}))
        data = synthetic_data()
        data["trip"]["budget"]["amount"] = 150.0  # drive $80 + hotel $120 already exceed it: unfixable by stops
        a = Agent(data, client=FakeClient([sub()]), max_steps=2)
        self.assertEqual(a.plan()["status"], "done")
        data = synthetic_data()
        data["trip"]["budget"]["amount"] = 250.0  # fixed $200 fits; the stops push it over: the agent must fix it
        a = Agent(data, client=FakeClient([sub(), sub()]), max_steps=2)
        self.assertEqual(a.plan()["status"], "budget_exhausted")
        self.assertIn("over_budget", [e["code"] for e in a.trace[0]["errors"]])

    def test_saying_done_without_submitting_is_not_done(self):
        from waypoint.claude_agent import Agent
        client = FakeClient([resp(NS(type="text", text="All done!"), stop="end_turn")] * 3)
        a = Agent(synthetic_data(), client=client, max_steps=3)
        r = a.plan()
        self.assertEqual(r["status"], "budget_exhausted")
        self.assertEqual(len(client.calls), 3)

    def test_step_budget_stops_endless_tool_calls(self):
        from waypoint.claude_agent import Agent
        a = Agent(synthetic_data(), client=FakeClient([]), max_steps=4)
        self.assertEqual(a.plan()["status"], "budget_exhausted")
        self.assertEqual(a.usage["calls"], 4)

    def test_refusal_stops(self):
        from waypoint.claude_agent import Agent
        a = Agent(synthetic_data(), client=FakeClient([resp(stop="refusal")]), max_steps=4)
        self.assertEqual(a.plan()["status"], "refused")

    def test_edit_cannot_target_another_day(self):
        from waypoint.claude_agent import Agent
        from waypoint.planner import build_plan
        data = synthetic_data()
        plan = build_plan(data, {"days": GOOD_DAYS, "lodging_id": None, "transport_mode": "drive"}, "test")
        client = FakeClient([
            resp(tool_use(1, "submit_day", {"day": 2, "blocks": [], "explanation": "sneaky"})),
            resp(tool_use(2, "submit_day", {"day": 1, "blocks": [GOOD_DAYS[0]["blocks"][1]], "explanation": "fewer stops"})),
        ])
        a = Agent(data, client=client, max_steps=4)
        r = a.edit(plan, 1, "make day 1 more relaxed")
        self.assertEqual(r["status"], "done")
        self.assertEqual(a.trace[0]["status"], "rejected_submission")
        self.assertEqual(r["plan"]["days"][1], plan["days"][1])



# SYNTHETIC: shaped like SerpApi's documented google_flights response, values invented for the test.
SERP_SAMPLE = {
    "search_metadata": {"id": "x1", "google_flights_url": "https://www.google.com/travel/flights?x"},
    "best_flights": [{"price": 780, "total_duration": 900, "flights": [
        {"departure_airport": {"id": "BOS", "time": "2027-01-06 10:00"}, "arrival_airport": {"id": "HND", "time": "2027-01-07 14:00"},
         "duration": 840, "airline": "Japan Airlines", "flight_number": "JL 7"}], "layovers": []}],
    "other_flights": [
        {"price": 640, "total_duration": 1300, "flights": [
            {"departure_airport": {"id": "BOS", "time": "2027-01-06 06:00"}, "arrival_airport": {"id": "SFO", "time": "2027-01-06 09:30"},
             "duration": 390, "airline": "United", "flight_number": "UA 1"},
            {"departure_airport": {"id": "SFO", "time": "2027-01-06 13:00"}, "arrival_airport": {"id": "KIX", "time": "2027-01-07 17:00"},
             "duration": 700, "airline": "United", "flight_number": "UA 33"}],
         "layovers": [{"id": "SFO", "duration": 210}]},
        {"total_duration": 800, "flights": [{"airline": "No price Air"}]}],
    "price_insights": {"lowest_price": 640, "price_level": "typical", "typical_price_range": [600, 900]},
}


class Flights(unittest.TestCase):
    def test_options_cheapest_first_and_unpriced_dropped(self):
        from waypoint.providers.flights import parse_options
        o = parse_options(SERP_SAMPLE)
        self.assertEqual([x["price"] for x in o], [640.0, 780.0])
        self.assertEqual(o[0]["stops"], 1)
        self.assertEqual(o[0]["layovers"][0]["airport"], "SFO")
        self.assertEqual((o[0]["from"], o[0]["to"]), ("BOS", "KIX"))

    def test_no_key_is_reported_not_guessed(self):
        import os
        from waypoint.net import ToolError
        from waypoint.providers import flights
        old = os.environ.pop("SERPAPI_KEY", None)
        try:
            with self.assertRaises(ToolError) as c:
                flights.fares((42.36, -71.06), (35.01, 135.77), date(2027, 1, 6), date(2027, 1, 9), 2, date(2026, 12, 7))
            self.assertEqual(c.exception.kind, "no_key")
        finally:
            if old is not None:
                os.environ["SERPAPI_KEY"] = old

    def test_nearest_airports(self):
        from waypoint.providers.airports import nearest
        self.assertEqual(nearest(42.36, -71.06)[0]["iata"], "BOS")
        self.assertIn("KIX", [a["iata"] for a in nearest(35.01, 135.77)])
        self.assertEqual(nearest(39.80, -89.64)[0]["iata"], "SPI")  # Springfield IL: its own medium airport
        self.assertEqual(nearest(0.0, -140.0), [])  # mid-Pacific


class ArrivalDay(unittest.TestCase):
    def test_days_before_landing_are_empty_and_landing_day_starts_late(self):
        from waypoint.planner import day_window
        data = {"trip": {"start_date": "2027-01-06"},
                "transport": [{"mode": "flight", "arrival_local": "2027-01-07 19:10"}]}
        self.assertEqual(day_window(data, 0, 4, "flight"), ("23:59", "23:59"))
        self.assertEqual(day_window(data, 1, 4, "flight"), ("21:10", "23:59"))
        self.assertEqual(day_window(data, 2, 4, "flight"), ("00:00", "23:59"))
        self.assertEqual(day_window(data, 3, 4, "flight"), ("00:00", "13:30"))

    def test_without_a_fare_the_assumption_stays(self):
        from waypoint.planner import day_window
        data = {"trip": {"start_date": "2027-01-06"}, "transport": [{"mode": "flight"}]}
        self.assertEqual(day_window(data, 0, 4, "flight")[0], "15:00")


class Events(unittest.TestCase):
    def test_when_parsing(self):
        from waypoint.providers.events import parse_when
        s, e, today = date(2027, 1, 6), date(2027, 1, 9), date(2026, 12, 7)
        self.assertEqual(parse_when("Jan 7, 7:30 PM", s, e, today), (date(2027, 1, 7), date(2027, 1, 7), "19:30"))
        self.assertEqual(parse_when("Sat, Dec 27 – Sun, Jan 11", s, e, today)[:2], (date(2026, 12, 27), date(2027, 1, 11)))
        self.assertEqual(parse_when("Jan 8", s, e, today), (date(2027, 1, 8), date(2027, 1, 8), None))
        self.assertEqual(parse_when("TBA", s, e, today), (None, None, None))

    def test_routine_formats_never_notable(self):
        from waypoint.notable import classify
        for n in ("Kirie Paper Cutting Class", "Stand-up Comedy Open Mic Night", "Kyoto Voyager All U Can Drink Meetup"):
            self.assertFalse(classify({"name": n}, "", "JP")[0], n)

    def test_guide_mention_is_notable_without_network(self):
        from waypoint.notable import classify, norm
        ok, why = classify({"name": "Aoi Matsuri"}, norm("In May the Aoi Matsuri parade crosses the city"), "JP")
        self.assertTrue(ok)
        self.assertIn("Wikivoyage", why)

    def test_event_block_only_on_its_date_and_inside_the_window(self):
        from waypoint.planner import event_block
        p = {"id": "e-1", "kind": "event", "event_time": "17:00",
             "hours": {"2026-12-11": {"status": "open", "open": "17:00", "close": "19:00"},
                       "2026-12-12": {"status": "closed"}}}
        data = {"places": [p]}
        self.assertEqual(event_block(data, date(2026, 12, 11), ("00:00", "23:59"), set())["start"], "17:00")
        self.assertIsNone(event_block(data, date(2026, 12, 12), ("00:00", "23:59"), set()))
        self.assertIsNone(event_block(data, date(2026, 12, 11), ("00:00", "13:30"), set()))  # departure day


class ToolSchemas(unittest.TestCase):
    def test_no_enum_on_a_type_list(self):
        """The live API rejected {"type": ["string","null"], "enum": [...]} with a 400 (2026-12-07); use anyOf."""
        from waypoint.claude_agent import READ_TOOLS, SUBMIT_PLAN, SUBMIT_DAY

        def walk(node, path):
            if isinstance(node, dict):
                if "enum" in node and isinstance(node.get("type"), list):
                    self.fail(f"enum next to a type list at {path}")
                for k, v in node.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")
        for t in READ_TOOLS + [SUBMIT_PLAN, SUBMIT_DAY]:
            walk(t["input_schema"], t["name"])


if __name__ == "__main__":
    unittest.main()


class ControlledFailure(unittest.TestCase):
    """WAYPOINT_FAULT=edit_touches_other_day makes the editor leak into a neighbouring day; the check must catch it."""

    def setUp(self):
        from waypoint import trips
        from waypoint.planner import build_plan, rules_selection
        self.trips = trips
        data = synthetic_data()
        trips.TRIPS["cf"] = {"data": data, "plan": build_plan(data, rules_selection(data), "rules"),
                             "version": 1, "history": [], "runs": []}

    def test_fault_is_caught_before_any_gate_opens(self):
        from unittest import mock
        before = len(self.trips.GATES)
        with mock.patch.dict(os.environ, {"WAYPOINT_FAULT": "edit_touches_other_day"}):
            r = self.trips.propose_edit("cf", 1, "make day 1 more relaxed", engine="rules")
        self.assertEqual(r["status"], "rejected_by_checks")
        self.assertIn("immutable_day_changed", {e["code"] for e in r["errors"]})
        self.assertNotIn("gate_id", r)
        self.assertEqual(len(self.trips.GATES), before)
        self.assertEqual(self.trips.TRIPS["cf"]["version"], 1)  # recovered: the trip is untouched
        self.assertTrue(self.trips.TRIPS["cf"]["runs"][-1]["fault_injected"].startswith("dropped "))

    def test_approval_rechecks_the_proposal(self):
        import copy
        from waypoint.gate import open_gate
        t = self.trips.TRIPS["cf"]
        bad = copy.deepcopy(t["plan"])
        bad["days"][1]["blocks"] = []  # proposal "for day 1" that actually changes day 2
        g = open_gate({"trip_id": "cf", "base_version": 1, "day": 1, "request": "x", "diff": {}, "plan": bad})
        self.trips.GATES[g["gate_id"]] = g
        from unittest import mock
        with mock.patch.object(self.trips, "view", lambda tid: {}):  # the SYNTHETIC record lacks view-only fields
            r = self.trips.decide_gate(g["gate_id"], "approve", g["sha256"], "test")
        self.assertEqual(r["decision"]["status"], "blocked_by_checks")
        self.assertEqual(t["version"], 1)

    def test_edit_of_an_already_over_budget_trip_is_not_blocked_unless_it_costs_more(self):
        import copy
        from waypoint.edit import check_edit
        t = self.trips.TRIPS["cf"]
        trip = copy.deepcopy(t["data"]["trip"])
        trip["budget"]["amount"] = 10.0  # the base plan is far over budget already
        cheaper = copy.deepcopy(t["plan"])
        cheaper["days"][0]["blocks"] = cheaper["days"][0]["blocks"][:1]
        codes = {(i["code"], i["level"]) for i in check_edit(t["plan"], cheaper, 1, trip)}
        self.assertIn(("over_budget", "warning"), codes)
        self.assertNotIn(("over_budget", "error"), codes)


class DriveRoute(unittest.TestCase):
    def test_a_road_shorter_than_the_straight_line_is_rejected(self):
        from unittest import mock
        from waypoint.net import ToolError
        from waypoint.providers import route
        fake = lambda km: NS(data={"code": "Ok", "routes": [{"distance": km * 1000, "duration": 3600}]},
                             url="u", retrieved_on="2026-12-10")
        boston, lisbon, nyc = (42.36, -71.06), (38.72, -9.14), (40.71, -74.01)
        with mock.patch.object(route, "fetch_json", return_value=fake(41)):  # what the demo server really returned
            with self.assertRaises(ToolError):
                route.drive(boston, lisbon)
        with mock.patch.object(route, "fetch_json", return_value=fake(344)):
            self.assertEqual(route.drive(boston, nyc)["distance_km"], 344.0)


HOTELS_SAMPLE = {"properties": [  # SYNTHETIC, in the shape SerpApi's google_hotels engine returned live on 2026-12-10
    {"name": "Cheap Capsule", "type": "hotel", "property_token": "a", "rate_per_night": {"extracted_lowest": 30},
     "total_rate": {"extracted_lowest": 90}, "gps_coordinates": {"latitude": 34.1003, "longitude": -118.3003},
     "overall_rating": 3.6, "reviews": 900, "extracted_hotel_class": 2},
    {"name": "Good Near", "type": "hotel", "property_token": "b", "rate_per_night": {"extracted_lowest": 120},
     "total_rate": {"extracted_lowest": 360}, "gps_coordinates": {"latitude": 34.1004, "longitude": -118.3004},
     "overall_rating": 4.5, "reviews": 800, "extracted_hotel_class": 4, "images": [{"thumbnail": "t.jpg"}]},
    {"name": "Good Far", "type": "hotel", "property_token": "c", "rate_per_night": {"extracted_lowest": 80},
     "total_rate": {"extracted_lowest": 240}, "gps_coordinates": {"latitude": 34.30, "longitude": -118.50},
     "overall_rating": 4.6, "reviews": 500, "extracted_hotel_class": 4},
    {"name": "No Price", "type": "hotel", "property_token": "d", "gps_coordinates": {"latitude": 34.1, "longitude": -118.3}},
]}


class Hotels(unittest.TestCase):
    def test_parse_drops_unpriced_and_keeps_fields(self):
        from waypoint.providers.hotels import parse_options
        opts = parse_options(HOTELS_SAMPLE)
        self.assertEqual([o["name"] for o in opts], ["Cheap Capsule", "Good Near", "Good Far"])
        self.assertEqual(opts[1]["per_night"], 120.0)
        self.assertEqual(opts[1]["image"], "t.jpg")

    def test_plan_uses_the_rule_and_prices_rooms_times_nights(self):
        from waypoint.budget import compute
        from waypoint.planner import build_plan, rules_selection
        from waypoint.providers.hotels import parse_options
        data = synthetic_data()
        data["hotels"] = {"options": parse_options(HOTELS_SAMPLE), "adults_per_room": 2, "source": "Google Hotels via SerpApi",
                          "retrieved_on": "2026-12-10", "retrieved_at": "2026-12-10 12:00", "google_hotels_url": "g"}
        plan = build_plan(data, rules_selection(data), "rules")
        self.assertEqual(plan["lodging"]["name"], "Good Near")  # capsule: rated < 4; far one: > 3 km from the stops
        self.assertIn("cheapest of those", plan["facts"]["f-lodging"]["basis"])
        line = next(l for l in compute(plan, data["trip"])["lines"] if l["label"].startswith("Lodging"))
        self.assertEqual(line["amount"], 120.0 * 1 * plan["lodging"]["nights"])  # 2 travelers -> 1 room

    def test_no_key_is_unavailable_not_guessed(self):
        from unittest import mock
        from waypoint.net import ToolError
        from waypoint.providers import hotels
        with mock.patch.dict(os.environ, {"SERPAPI_KEY": ""}):
            with self.assertRaises(ToolError):
                hotels.search("Testville", date(2027, 3, 8), date(2027, 3, 9), 2)


class BudgetCurrency(unittest.TestCase):
    """A budget typed in another currency is converted once to USD, and the rate is kept (ECB rate is mocked here)."""

    def base(self, **kw):
        return {"origin": "A", "destination": "B", "start_date": "2027-03-08", "end_date": "2027-03-09",
                "travelers": 2, "budget": 80000, **kw}

    def test_inr_budget_converted_and_recorded(self):
        from unittest import mock
        from waypoint import tripdata
        rate = {"rate": 0.0118, "date": "2026-12-14", "source": "ECB reference rate via Frankfurter",
                "url": "https://api.frankfurter.dev/v1/latest?base=INR&symbols=USD", "retrieved_on": "2026-12-15"}
        with mock.patch.object(tripdata.fx, "rate", return_value=rate) as m:
            t = tripdata.normalize_trip(self.base(currency="inr"))
        m.assert_called_once_with("INR", "USD")
        self.assertEqual(t["budget"]["currency"], "USD")
        self.assertAlmostEqual(t["budget"]["amount"], 944.0)
        self.assertEqual(t["budget"]["entered"]["amount"], 80000)
        self.assertEqual(t["budget"]["entered"]["currency"], "INR")
        self.assertEqual(t["budget"]["entered"]["rate_date"], "2026-12-14")

    def test_usd_needs_no_rate(self):
        from unittest import mock
        from waypoint import tripdata
        with mock.patch.object(tripdata.fx, "rate") as m:
            t = tripdata.normalize_trip(self.base(budget=1500))
        m.assert_not_called()
        self.assertEqual(t["budget"]["amount"], 1500)
        self.assertIsNone(t["budget"]["entered"])

    def test_unknown_currency_and_nonpositive_budget_refused(self):
        from waypoint.tripdata import normalize_trip
        with self.assertRaises(ValueError):
            normalize_trip(self.base(currency="XYZ"))
        with self.assertRaises(ValueError):
            normalize_trip(self.base(budget=0))

