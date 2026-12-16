"""Independent plain-Python recompute of every gold answer.

A second method, not a second opinion: it reads whole tables with SELECT * and does every
join, filter, group and sort in Python. It shares no SQL with the gold queries, so a wrong
JOIN or GROUP BY in a gold query shows up as a disagreement. It does not use gtsql code.
Run:  python3 eval/recompute.py      (exit 0 = every gold answer agrees)
"""
import json, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE.parent / "data" / "Chinook_Sqlite.sqlite"


def load(con, name):
    cur = con.execute(f"SELECT * FROM {name}")  # table names are constants below
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def tables():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    names = ["Customer", "Invoice", "InvoiceLine", "Track", "Genre", "Employee", "Album", "MediaType"]
    return {n: load(con, n) for n in names}


def topn(pairs, n):
    """Sort (key, value) by value desc and keep n; also report a tie inside the top n or at the cut-off."""
    s = sorted(pairs, key=lambda kv: -kv[1])
    vals = [round(v, 2) for _, v in s[: n + 1]]
    return s[:n], len(set(vals[:n])) < len(vals[:n]) or (len(vals) > n and vals[n - 1] == vals[n])


def answers(T):
    cust = {c["CustomerId"]: c for c in T["Customer"]}
    inv = {i["InvoiceId"]: i for i in T["Invoice"]}
    trk = {t["TrackId"]: t for t in T["Track"]}
    genre = {g["GenreId"]: g["Name"] for g in T["Genre"]}
    emp = {e["EmployeeId"]: e for e in T["Employee"]}
    album = {a["AlbumId"]: a for a in T["Album"]}
    media = {m["MediaTypeId"]: m["Name"] for m in T["MediaType"]}
    full = lambda p: f'{p["FirstName"]} {p["LastName"]}'
    year = lambda i: i["InvoiceDate"][:4]
    lines_by_inv = defaultdict(list)
    for l in T["InvoiceLine"]:
        lines_by_inv[l["InvoiceId"]].append(l)
    def inv_genres(iid):
        return {genre[trk[l["TrackId"]]["GenreId"]] for l in lines_by_inv[iid]}
    cust_genres = defaultdict(set)
    for i in T["Invoice"]:
        cust_genres[i["CustomerId"]] |= {trk[l["TrackId"]]["GenreId"] for l in lines_by_inv[i["InvoiceId"]]}
    spent = Counter()
    for i in T["Invoice"]:
        spent[i["CustomerId"]] += i["Total"]
    A, ties = {}, {}

    A["Q01"] = [(len(T["Customer"]),)]
    by_country = Counter(c["Country"] for c in T["Customer"])
    A["Q02"], ties["Q02"] = topn(by_country.items(), 5)
    rev_country = Counter()
    for i in T["Invoice"]:
        rev_country[i["BillingCountry"]] += i["Total"]
    A["Q03"], ties["Q03"] = topn(rev_country.items(), 3)
    A["Q04"] = [(len({inv[l["InvoiceId"]]["CustomerId"] for l in T["InvoiceLine"]
                      if genre[trk[l["TrackId"]]["GenreId"]] == "Rock"}),)]
    reps = Counter(c["SupportRepId"] for c in T["Customer"] if c["SupportRepId"] is not None)
    (rid, n), = reps.most_common(1)
    A["Q05"] = [(emp[rid]["FirstName"], emp[rid]["LastName"], n)]
    A["Q06"] = [(sum(1 for t in T["Track"] if t["Milliseconds"] > 300000),)]
    gcount = Counter(t["GenreId"] for t in T["Track"])
    A["Q07"] = [(genre[g],) for g, n in gcount.items() if n > 100]
    A["Q08"] = [(sum(i["Total"] for i in T["Invoice"] if year(i) == "2013"),)]
    A["D09"] = [(sum(i["Total"] for i in T["Invoice"]) / len(T["Invoice"]),)]
    rock_rev = Counter()
    for i in T["Invoice"]:
        if "Rock" in inv_genres(i["InvoiceId"]):
            rock_rev[i["BillingCountry"]] += i["Total"]  # once per invoice: the fan-out-safe way
    A["D10"], ties["D10"] = topn(rock_rev.items(), 5)

    rep_rev = Counter()
    for i in T["Invoice"]:
        rid = cust[i["CustomerId"]]["SupportRepId"]
        rep_rev[full(emp[rid])] += i["Total"]
    A["H01"] = list(rep_rev.items())
    grev = Counter()
    for l in T["InvoiceLine"]:
        grev[genre[trk[l["TrackId"]]["GenreId"]]] += l["UnitPrice"] * l["Quantity"]
    A["H02"], ties["H02"] = topn(grev.items(), 3)
    jazz = {inv[l["InvoiceId"]]["CustomerId"] for l in T["InvoiceLine"] if genre[trk[l["TrackId"]]["GenreId"]] == "Jazz"}
    A["H03"] = [(sum(1 for c in T["Customer"] if c["CustomerId"] not in jazz),)]
    A["H04"] = [(full(cust[k]), v) for k, v in spent.items() if v > 45]
    m12 = Counter()
    for i in T["Invoice"]:
        if year(i) == "2012":
            m12[i["InvoiceDate"][5:7]] += i["Total"]
    A["H05"], ties["H05"] = topn(m12.items(), 3)
    A["H06"] = [(sum(1 for t in T["Track"] if t["Composer"] is None),)]
    A["H07"] = [(len(T["InvoiceLine"]) / len(T["Invoice"]),)]
    ms = defaultdict(list)
    for t in T["Track"]:
        ms[media[t["MediaTypeId"]]].append(t["Milliseconds"])
    A["H08"] = [(k, sum(v) / len(v) / 60000) for k, v in ms.items()]
    managers = {e["ReportsTo"] for e in T["Employee"] if e["ReportsTo"] is not None}
    A["H09"] = [(sum(1 for e in T["Employee"] if e["EmployeeId"] not in managers),)]
    yc, yr = Counter(), Counter()
    for i in T["Invoice"]:
        yc[year(i)] += 1
        yr[year(i)] += i["Total"]
    A["H10"] = [(y, yc[y], yr[y]) for y in sorted(yc)]
    art_genres = defaultdict(set)
    for t in T["Track"]:
        art_genres[album[t["AlbumId"]]["ArtistId"]].add(t["GenreId"])
    A["H11"] = [(sum(1 for g in art_genres.values() if len(g) > 1),)]
    alen = Counter()
    for t in T["Track"]:
        alen[t["AlbumId"]] += t["Milliseconds"]
    top, ties["H12"] = topn(alen.items(), 1)
    A["H12"] = [(album[top[0][0]]["Title"], top[0][1] / 60000)]
    city = Counter()
    for i in T["Invoice"]:
        city[i["BillingCity"]] += i["Total"]
    A["H13"], ties["H13"] = topn(city.items(), 1)
    total = sum(i["Total"] for i in T["Invoice"])
    A["H14"] = [(round(100 * rev_country["USA"] / total, 1),)]
    qty = Counter()
    for l in T["InvoiceLine"]:
        qty[l["TrackId"]] += l["Quantity"]
    A["H15"] = [(sum(1 for v in qty.values() if v > 1),)]
    A["H16"] = [(sum(1 for g in cust_genres.values() if len(g) >= 5),)]
    best = {}
    for cid, v in spent.items():
        best.setdefault(cust[cid]["Country"], []).append((cid, v))
    A["H17"] = []
    for country, lst in best.items():
        mx = max(round(v, 2) for _, v in lst)
        A["H17"] += [(country, full(cust[cid]), v) for cid, v in lst if round(v, 2) == mx]
    first = sorted(T["Employee"], key=lambda e: e["HireDate"])
    ties["H19"] = first[0]["HireDate"] == first[1]["HireDate"]
    A["H19"] = [(full(first[0]), full(emp[first[0]["ReportsTo"]]) if first[0]["ReportsTo"] else None)]
    A["H18"] = [(sum(1 for t in T["Track"] if t["TrackId"] not in qty),)]
    jp = [e["EmployeeId"] for e in T["Employee"] if (e["FirstName"], e["LastName"]) == ("Jane", "Peacock")]
    A["H20"] = [(sum(i["Total"] for i in T["Invoice"] if year(i) == "2010" and cust[i["CustomerId"]]["SupportRepId"] in jp),)]
    return A, ties


def norm(rows, ordered):
    out = [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows]
    return out if ordered else sorted(out, key=repr)


def close(a, b, tol):
    if len(a) != len(b):
        return False
    for ra, rb in zip(a, b):
        if len(ra) != len(rb):
            return False
        for x, y in zip(ra, rb):
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
                if abs(x - y) > tol:
                    return False
            elif x != y:
                return False
    return True


def main():
    qs = json.load(open(HERE / "dev.json"))["dev"] + json.load(open(HERE / "heldout.json"))["heldout"]
    A, ties = answers(tables())
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    bad = 0
    for q in qs:
        gold = norm(con.execute(q["gold_sql"]).fetchall(), q["ordered"])
        mine = norm(A[q["id"]], q["ordered"])
        ok = close(gold, mine, q.get("tolerance", 0.011))
        tie = ties.get(q["id"], False)
        flag = "" if tie == q["tie"] else "  TIE-FLAG MISMATCH"
        print(f'{q["id"]:4} {"agree" if ok else "DISAGREE"}{"  (tie: order of tied rows is free)" if tie else ""}{flag}')
        if not ok or flag:
            bad += 1
            print("     gold:", gold[:6]); print("     py:  ", mine[:6])
    print(f"{len(qs) - bad}/{len(qs)} gold answers agree with the plain-Python recompute")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
