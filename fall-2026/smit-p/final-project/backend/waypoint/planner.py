"""Turn gathered trip data + a selection into a plan whose every price and hour is a fact.

A *selection* is just {"days": [{"day": n, "blocks": [{"place_id", "slot", "start", "end"}]}],
"lodging_id": id|None, "transport_mode": str}. Claude produces selections through a tool;
`rules_selection` produces one deterministically (the baseline planner and the offline path).
Either way, facts come only from gathered records, so the planner cannot invent a price.
"""
import copy
import math
from datetime import date, timedelta

from .providers.geo import haversine_km
from .timeutil import minutes

CITY_KMH = 25.0  # estimate: average door-to-door city speed incl. waiting
SLOTS = {
    "relaxed": [("morning", "10:00", "12:00", "act"), ("lunch", "12:30", "13:30", "eat"),
                ("afternoon", "15:00", "17:00", "act"), ("dinner", "19:00", "20:30", "eat")],
    "moderate": [("morning", "09:30", "11:30", "act"), ("lunch", "12:00", "13:00", "eat"),
                 ("afternoon", "13:45", "15:45", "act"), ("late afternoon", "16:30", "18:00", "act"),
                 ("dinner", "19:00", "20:30", "eat")],
    "packed": [("morning", "09:00", "11:00", "act"), ("late morning", "11:15", "12:30", "act"),
               ("lunch", "12:45", "13:45", "eat"), ("afternoon", "14:00", "16:00", "act"),
               ("late afternoon", "16:30", "18:00", "act"), ("dinner", "19:00", "20:30", "eat"),
               ("evening", "21:00", "22:30", "night")],
}
KINDS = {"act": {"see", "do", "buy"}, "eat": {"eat"}, "night": {"drink", "do"}}


def trip_dates(trip):
    s, e = date.fromisoformat(trip["start_date"]), date.fromisoformat(trip["end_date"])
    return [s + timedelta(days=i) for i in range((e - s).days + 1)]


def travel_minutes(a, b):
    if None in (a.get("lat"), a.get("lon"), b.get("lat"), b.get("lon")):
        return None
    return round(haversine_km((a["lat"], a["lon"]), (b["lat"], b["lon"])) / CITY_KMH * 60 + 10)


ARRIVAL_BUFFER_MIN = 120  # landing -> bags, transfer, check-in


def flight_arrival(data):
    """(date, 'HH:MM') local arrival of the flight in the plan, from the chosen fare; None if no fare."""
    fl = next((t for t in data.get("transport", []) if t["mode"] == "flight"), None)
    a = (fl or {}).get("arrival_local")
    if not a or len(a) < 16:
        return None
    return date.fromisoformat(a[:10]), a[11:16]


def day_window(data, day_index, n_days, mode):
    """Earliest start / latest end per day. With a real fare, days before it lands are travel days
    (empty window) and the landing day starts 2 h after landing; otherwise the assumptions in notes."""
    lo, hi = "00:00", "23:59"
    arr = flight_arrival(data) if mode == "flight" else None
    if arr:
        d = date.fromisoformat(data["trip"]["start_date"]) + timedelta(days=day_index)
        if d < arr[0]:
            return "23:59", "23:59"  # in the air / in transit: no stops
        if d == arr[0]:
            m = min(minutes(arr[1]) + ARRIVAL_BUFFER_MIN, 23 * 60 + 59)
            lo = f"{m // 60:02d}:{m % 60:02d}"
    elif day_index == 0:
        lo = "15:00" if mode == "flight" else "13:00"
    if day_index == n_days - 1 and n_days > 1:
        hi = "13:30"
    return lo, hi


def choose_mode(data):
    want = data["trip"]["transport_mode"]
    opts = {t["mode"]: t for t in data["transport"]}
    if want in opts:
        return want
    d = opts.get("drive")
    if d and d["door_to_door_h"] <= 10:
        return "drive"
    return "flight" if "flight" in opts else (next(iter(opts)) if opts else "unknown")


# ---------- facts ----------

def price_fact(place, travelers):
    base = {"kind": "price", "currency": "USD", "source": place.get("source_label") or f"Wikivoyage: {place['page']} (rev {place['revid']})",
            "url": place["page_url"], "retrieved_on": place["retrieved_on"], "raw": place["price_raw"] or None}
    p = place.get("price")
    if not p:
        return {**base, "amount": None, "status": "unavailable",
                "basis": ("ticket price not listed by Google Events; check the ticket page" if place["kind"] == "event" else
                          "no price in the guide listing" if not place["price_raw"] else "price text not understood; not guessed")}
    per = 1 if place["kind"] == "sleep" else travelers
    basis = f"{p['original']['basis']} x {per} traveler(s)" if per > 1 else p["original"]["basis"]
    if p["fx"]:
        basis += f"; {p['original']['currency']}->USD at {p['fx']['rate']} ({p['fx']['source']}, {p['fx']['date']})"
    return {**base, "amount": round(p["usd"] * per, 2), "status": "ok", "basis": basis}


def hours_fact(place, day_iso):
    h = place["hours"].get(day_iso, {"status": "unknown"})
    return {"kind": "hours", "date": day_iso, "status": h["status"], "open": h.get("open"), "close": h.get("close"),
            "windows": h.get("windows"), "caveat": h.get("caveat"), "reason": h.get("reason"),
            "raw": place["hours_raw"] or None, "source": place.get("source_label") or f"Wikivoyage: {place['page']} (rev {place['revid']})",
            "url": place["page_url"], "retrieved_on": place["retrieved_on"]}


def transport_fact(data, mode):
    t = next((t for t in data["transport"] if t["mode"] == mode), None)
    if not t:
        return {"kind": "price", "currency": "USD", "amount": None, "status": "unavailable", "source": "none",
                "retrieved_on": date.today().isoformat(), "basis": f"no {mode} option found"}
    p = t["price"]
    return {"kind": "price", "currency": "USD", "amount": p.get("usd"), "status": p["status"],
            "assumption": p.get("assumption", False), "basis": p.get("basis") or p.get("reason"),
            "source": t.get("source") or "estimate (no fare source)", "url": t.get("url"),
            "retrieved_on": t.get("retrieved_on") or date.today().isoformat()}


def lodging_choice(data, areas):
    sleeps = [p for p in data["places"] if p["kind"] == "sleep"]
    pool = [p for p in sleeps if p["price"] and p["price"]["usd"] > 0]
    near = [p for p in pool if p["area"] in areas] or pool
    if near:
        near.sort(key=lambda p: p["price"]["usd"])
        return near[len(near) // 2]  # median-priced listing: avoids hostels/capsules skewing the budget
    return sleeps[0] if sleeps else None


def lodging_fact(data, place, rooms):
    if place and place.get("price"):
        f = price_fact(place, 1)
        f["amount"] = round(f["amount"] * rooms, 2)
        f["basis"] = f"lodging listing in the guide ({f['basis']}) x {rooms} room(s); check availability"
        return f
    pd = data.get("perdiem")
    if pd and pd.get("lodging_per_night"):
        return {"kind": "price", "currency": "USD", "amount": float(pd["lodging_per_night"]) * rooms, "status": "estimate",
                "estimate": True, "basis": f"ESTIMATE: GSA federal lodging ceiling {pd['area']} "
                                           f"${pd['lodging_per_night']}/night x {rooms} room(s)",
                "source": pd["source"], "url": pd["url"], "retrieved_on": pd["retrieved_on"]}
    return {"kind": "price", "currency": "USD", "amount": None, "status": "unavailable",
            "basis": "no priced lodging in the guide and no estimate source for this country",
            "source": "none", "retrieved_on": date.today().isoformat()}


def choose_hotel(data, days):
    """A Google Hotels option, by a rule stated in the price basis: well rated (4.0+, 50+ reviews), within 3 km of
    the planned stops, 3-star or better when there is one, then the cheapest per night."""
    hot = data["hotels"]
    opts = hot["options"]
    pts = [(b["lat"], b["lon"]) for d in days for b in d["blocks"] if b.get("lat") is not None]
    dm = (data.get("destination") or {}).get("match") or {}
    center = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else (dm.get("lat"), dm.get("lon"))
    why = []
    pool = opts
    well = [h for h in pool if (h["rating"] or 0) >= 4.0 and (h["reviews"] or 0) >= 50]
    if well:
        pool, _ = well, why.append("rated 4.0+ with 50+ reviews")
    if center[0] is not None:
        for h in opts:
            h["km_to_stops"] = round(haversine_km(center, (h["lat"], h["lon"])), 1)
        near = [h for h in pool if h["km_to_stops"] <= 3]
        if near:
            pool, _ = near, why.append("within 3 km of the planned stops" if pts else "within 3 km of the city centre")
    starred = [h for h in pool if (h["stars"] or 0) >= 3]
    if starred:
        pool, _ = starred, why.append("3-star or better")
    best = min(pool, key=lambda h: h["per_night"])
    return best, ", ".join(why + ["cheapest of those"])


def hotel_fact(data, h, rooms, why):
    hot = data["hotels"]
    return {"kind": "price", "currency": "USD", "amount": round(h["per_night"] * rooms, 2), "status": "ok",
            "basis": f"Google Hotels: {h['name']} ${h['per_night']:.0f}/night for {hot['adults_per_room']} adult(s) "
                     f"per room x {rooms} room(s), taxes and fees where Google lists them ({why}); price at "
                     f"{hot['retrieved_at']} UTC, changes often; search only, not booked",
            "source": hot["source"], "url": h.get("link") or hot.get("google_hotels_url"), "retrieved_on": hot["retrieved_on"]}


# ---------- building ----------

def build_day(data, day_sel, day_date, facts):
    by_id = {p["id"]: p for p in data["places"]}
    tr = data["trip"]["travelers"]
    blocks = []
    for i, b in enumerate(sorted(day_sel["blocks"], key=lambda b: minutes(b["start"]))):
        p = by_id.get(b["place_id"])
        if p is None:
            blocks.append({"id": f"d{day_sel['day']}-{i}", "slot": b["slot"], "start": b["start"], "end": b["end"],
                           "place": f"UNKNOWN PLACE {b['place_id']}", "area": None, "place_id": b["place_id"],
                           "cost_fact": f"f-missing-{b['place_id']}", "hours_fact": f"f-missing-{b['place_id']}",
                           "fixed": bool(b.get("fixed")), "kind": None, "lat": None, "lon": None})
            continue
        pf, hf = f"f-price-{p['id']}", f"f-hours-{p['id']}-{day_date.isoformat()}"
        facts.setdefault(pf, price_fact(p, tr))
        facts.setdefault(hf, hours_fact(p, day_date.isoformat()))
        blocks.append({"id": f"d{day_sel['day']}-{p['id']}", "slot": b["slot"], "start": b["start"], "end": b["end"],
                       "place": p["name"], "area": p["area"], "place_id": p["id"], "kind": p["kind"],
                       "lat": p["lat"], "lon": p["lon"], "url": p["url"], "summary": p["content"][:240],
                       "cost_fact": pf, "hours_fact": hf, "fixed": bool(b.get("fixed"))})
    areas = sorted({b["area"] for b in blocks if b.get("area")})
    return {"day": day_sel["day"], "date": day_date.isoformat(), "area": ", ".join(areas) or None, "blocks": blocks}


def build_plan(data, selection, engine):
    trip = data["trip"]
    dates = trip_dates(trip)
    facts = {}
    mode = selection.get("transport_mode") or choose_mode(data)
    facts[f"f-transport-{mode}"] = transport_fact(data, mode)
    days = [build_day(data, ds, dates[ds["day"] - 1], facts) for ds in sorted(selection["days"], key=lambda d: d["day"])]
    used_areas = {b["area"] for d in days for b in d["blocks"]}
    by_id = {p["id"]: p for p in data["places"]}
    rooms = math.ceil(trip["travelers"] / 2)
    if (data.get("hotels") or {}).get("options"):
        h, why = choose_hotel(data, days)
        lodge = {"name": h["name"], "id": h["id"]}
        facts["f-lodging"] = hotel_fact(data, h, rooms, why)
    else:
        lodge = by_id.get(selection.get("lodging_id")) if selection.get("lodging_id") else lodging_choice(data, used_areas)
        if lodge and lodge.get("kind") != "sleep":
            raise ValueError("lodging_id must identify a sleep listing")
        facts["f-lodging"] = lodging_fact(data, lodge, rooms)
    arr = flight_arrival(data) if mode == "flight" else None
    # nights in a bed: from the landing date (not the trip start) to the last day
    nights = max(0, (dates[-1] - max(arr[0], dates[0])).days) if arr else max(0, len(dates) - 1)
    for i, d in enumerate(days):
        lo, hi = day_window(data, i, len(dates), mode)
        if arr and minutes(lo) >= 22 * 60:
            d["travel_note"] = (f"Travel day: the flight lands {arr[0].isoformat()} {arr[1]} local"
                                if dates[i] >= arr[0] else "Travel day: in transit")
    arrival_note = (f"The fare in the plan lands {arr[0].isoformat()} {arr[1]} local; that day starts "
                    f"{ARRIVAL_BUFFER_MIN // 60} h later" + (", and earlier days are travel days" if arr[0] > dates[0] else "")
                    + f". Departure day ends {day_window(data, len(dates) - 1, len(dates), mode)[1]} (assumption: "
                    "return flight times not looked up)." if arr else
                    f"Arrival day starts {day_window(data, 0, len(dates), mode)[0]}; departure day ends "
                    f"{day_window(data, len(dates) - 1, len(dates), mode)[1]} (assumptions).")
    notes = [arrival_note,
             f"Travel times between stops are estimates at {CITY_KMH:.0f} km/h + 10 min, not routed."]
    return {"trip_id": f"{trip['origin']}->{trip['destination']} {trip['start_date']}", "currency": "USD",
            "engine": engine, "origin": trip["origin"], "destination": trip["destination"],
            "transport": {"mode": mode, "cost_fact": f"f-transport-{mode}", "round_trip": True},
            "lodging": {"nights": nights, "nightly_fact": "f-lodging", "name": lodge["name"] if lodge else None,
                        "place_id": lodge["id"] if lodge else None, "rooms": rooms},
            "days": days, "facts": facts, "notes": notes}


# ---------- deterministic selection (baseline planner) ----------

def _score(p, interests, day_iso):
    s = 2.0 * len(set(p["tags"]) & set(interests)) + (1.0 if p["kind"] in {"see", "do"} else 0)
    h = p["hours"].get(day_iso, {}).get("status")
    s += {"open": 1.0, "unknown": -0.5, "closed": -99}.get(h, -0.5)
    s += 0.5 if p.get("price") else 0
    s -= 1.0 if p["lat"] is None else 0
    return s


def fits_hours(p, day_iso, start, end):
    h = p["hours"].get(day_iso, {"status": "unknown"})
    if h["status"] == "closed":
        return False
    if h["status"] != "open":
        return True  # unknown: allowed, flagged as a warning by the validator
    return any(minutes(a) <= minutes(start) and minutes(end) <= minutes(b) for a, b in h["windows"])


def pick_areas(data, n_days):
    interests = data["trip"]["interests"]
    totals = {}
    for p in data["places"]:
        if p["kind"] in {"see", "do"}:
            totals[p["area"]] = totals.get(p["area"], 0) + max(0, _score(p, interests, ""))
    ranked = sorted(totals, key=lambda a: -totals[a])
    return [ranked[i % len(ranked)] for i in range(n_days)] if ranked else [None] * n_days


def fill_day(data, day_no, day_date, area, used, slots, window, keep=()):
    """Greedy slot filling within one area: open at that time, reachable from the previous stop."""
    interests = data["trip"]["interests"]
    iso = day_date.isoformat()
    lo, hi = window
    blocks = list(keep)
    by_id = {p["id"]: p for p in data["places"]}
    for slot, s, e, need in slots:
        if minutes(s) < minutes(lo) or minutes(e) > minutes(hi):
            continue
        if any(minutes(b["start"]) < minutes(e) and minutes(s) < minutes(b["end"]) for b in blocks):
            continue
        # neighbours in time, fixed or filled: the stop before this slot and the one after it (e.g. an event)
        before = [b for b in blocks if minutes(b["end"]) <= minutes(s)]
        after = [b for b in blocks if minutes(b["start"]) >= minutes(e)]
        pb = max(before, key=lambda b: minutes(b["end"])) if before else None
        nb = min(after, key=lambda b: minutes(b["start"])) if after else None
        prev = {**by_id[pb["place_id"]], "_end": pb["end"]} if pb and pb["place_id"] in by_id else None
        nxt = {**by_id[nb["place_id"]], "_start": nb["start"]} if nb and nb["place_id"] in by_id else None
        best, best_v = None, -1e9
        for p in data["places"]:
            if p["id"] in used or p["kind"] not in KINDS[need] or (area and p["area"] != area):
                continue
            if not fits_hours(p, iso, s, e):
                continue
            v = _score(p, interests, iso)
            if prev is not None:
                t = travel_minutes(prev, p)
                if t is not None:
                    gap = minutes(s) - minutes(prev["_end"])
                    if t > gap:
                        continue
                    v -= t / 30
            if nxt is not None:
                t2 = travel_minutes(p, nxt)
                if t2 is not None and t2 > minutes(nxt["_start"]) - minutes(e):
                    continue
            if v > best_v:
                best, best_v = p, v
        if best:
            used.add(best["id"])
            blocks.append({"place_id": best["id"], "slot": slot, "start": s, "end": e})
    return sorted(blocks, key=lambda b: minutes(b["start"]))


def rules_selection(data):
    trip = data["trip"]
    dates = trip_dates(trip)
    mode = choose_mode(data)
    areas = pick_areas(data, len(dates))
    used, days = set(), []
    for i, d in enumerate(dates):
        win = day_window(data, i, len(dates), mode)
        ev = event_block(data, d, win, used)
        ev_area = next((p["area"] for p in data["places"] if ev and p["id"] == ev["place_id"]), None)
        if ev_area and ev_area in areas and ev_area != areas[i]:
            j = areas.index(ev_area)  # build the event's day in the event's neighbourhood; swap days
            areas[i], areas[j] = areas[j], areas[i]
        slots = SLOTS[trip["pace"]]
        if ev and minutes(ev["end"]) > minutes("18:30"):
            # evening event: dinner moves to 30 min after it ends (if the day allows)
            m = minutes(ev["end"]) + 30
            dn = (f"{m // 60:02d}:{m % 60:02d}", f"{(m + 90) // 60:02d}:{(m + 90) % 60:02d}") if m + 90 < 24 * 60 else None
            slots = [x for x in slots if x[0] != "dinner"] + ([("dinner", dn[0], dn[1], "eat")] if dn else [])
        blocks = fill_day(data, i + 1, d, areas[i], used, slots, win, keep=[ev] if ev else ())
        days.append({"day": i + 1, "blocks": blocks})
    return {"days": days, "transport_mode": mode, "lodging_id": None}


def event_block(data, day_date, window, used):
    """At most one notable event per day, placed first so the day is built around it."""
    iso, lo, hi = day_date.isoformat(), minutes(window[0]), minutes(window[1])
    for p in data["places"]:
        if p["kind"] != "event" or p["id"] in used:
            continue
        h = p["hours"].get(iso) or {}
        if h.get("status") != "open":
            continue
        s_, e_ = (h["open"], h["close"]) if p.get("event_time") else ("13:45", "15:45")
        if minutes(s_) >= lo and minutes(e_) <= hi:
            used.add(p["id"])
            return {"place_id": p["id"], "slot": "event", "start": s_, "end": e_}
    return None


def selection_of(plan):
    return {"days": [{"day": d["day"], "blocks": [{"place_id": b["place_id"], "slot": b["slot"], "start": b["start"],
                                                    "end": b["end"], "fixed": b.get("fixed", False)}
                                                   for b in d["blocks"]]} for d in plan["days"]],
            "transport_mode": plan["transport"]["mode"], "lodging_id": plan["lodging"].get("place_id")}


def replace_day(data, plan, day_no, day_blocks):
    """New plan where only `day_no` is rebuilt; every other day and shared item is copied as-is."""
    new = copy.deepcopy(plan)
    dates = trip_dates(data["trip"])
    day = build_day(data, {"day": day_no, "blocks": day_blocks}, dates[day_no - 1], new["facts"])
    new["days"] = [day if d["day"] == day_no else d for d in new["days"]]
    return new


def rules_relax(data, plan, day_no):
    """Offline edit: keep meals and fixed blocks plus the single best activity; add one relaxed stop."""
    day = next(d for d in plan["days"] if d["day"] == day_no)
    iso = day["date"]
    interests = data["trip"]["interests"]
    by_id = {p["id"]: p for p in data["places"]}
    keep = [b for b in day["blocks"] if b.get("fixed") or b["kind"] == "eat"]
    acts = [b for b in day["blocks"] if b not in keep and b["place_id"] in by_id]
    if acts:
        keep.append(max(acts, key=lambda b: _score(by_id[b["place_id"]], interests, iso)))
    used = {b["place_id"] for d in plan["days"] for b in d["blocks"]}
    sel = [{"place_id": b["place_id"], "slot": b["slot"], "start": b["start"], "end": b["end"], "fixed": b.get("fixed", False)}
           for b in keep]
    area = next((by_id[b["place_id"]]["area"] for b in keep if b["place_id"] in by_id), None)
    relaxed_data = {**data, "places": [p for p in data["places"] if p["relaxed"]]}
    slots = [("afternoon (relaxed)", "15:00", "17:00", "act")]
    sel = fill_day(relaxed_data, day_no, date.fromisoformat(iso), area, used, slots, ("00:00", "23:59"), keep=sel)
    return replace_day(data, plan, day_no, sel)
