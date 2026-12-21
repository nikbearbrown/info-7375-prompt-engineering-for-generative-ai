#!/usr/bin/env python3
"""Print the seed SQL for migration 0006 (bank fee schedules) from Money Map.

Usage: python3 scripts/money-map-banks.py <path to Money Map public/data/traditional.json>

Reads only the corridor entries (the ones with "corridors"). The 4 generic
entries (domestic wire, generic international wire, ACH, Zelle) are skipped.
Fee rules follow Money Map src/utils/costCalculator.ts extractFeeValues():
a missing min or max takes the value; a missing value is (min + max) / 2.
Numbers are read as exact decimals. Nothing is rounded.
"""
import json
import sys
from decimal import Decimal

# Money Map id prefix -> (bank slug, product)
PRODUCTS = [
    ("bank_of_america_wire_", "bank_of_america", "wire"),
    ("chase_wire_", "chase", "wire"),
    ("wells_fargo_expresssend_", "wells_fargo", "expresssend"),
    ("wells_fargo_wire_", "wells_fargo", "wire"),
    ("citi_standard_", "citi", "standard"),
]

DEST_CURRENCY = {
    "US-MX": "MXN", "US-IN": "INR", "US-PH": "PHP", "US-DO": "DOP", "US-GT": "GTQ",
    "US-BR": "BRL", "US-TR": "TRY", "US-AR": "ARS", "US-NG": "NGN", "US-ID": "IDR",
}


def trio(fee):
    """(min, typical, max) as Money Map extractFeeValues() reads them."""
    if fee is None:
        return None
    value = fee.get("value")
    lo = fee.get("min", value)
    hi = fee.get("max", value)
    if lo is None and hi is None:
        return None
    lo = lo if lo is not None else Decimal(0)
    hi = hi if hi is not None else Decimal(0)
    typ = value if value is not None else (lo + hi) / 2
    return (lo, typ, hi)


def sql(v):
    if v is None:
        return "NULL"
    if isinstance(v, Decimal):
        return format(v, "f")
    return "'" + str(v).replace("'", "''") + "'"


def product_of(method_id):
    for prefix, bank, product in PRODUCTS:
        if method_id.startswith(prefix):
            return bank, product
    raise SystemExit("unknown Money Map id: " + method_id)


def main(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f, parse_float=Decimal, parse_int=Decimal)

    rows, tiers = [], []
    for m in data["methods"]:
        if not m.get("corridors"):
            continue
        if len(m["corridors"]) != 1:
            raise SystemExit("expected one corridor: " + m["id"])
        corridor = m["corridors"][0]
        bank, product = product_of(m["id"])
        fees = m["fees"]
        unknown = set(fees) - {"sendFeeUSD", "receiveFeeUSD", "swiftFeeUSD", "fxSpreadPercent"}
        if unknown:
            raise SystemExit("fee field not handled in %s: %s" % (m["id"], sorted(unknown)))

        send = fees["sendFeeUSD"]
        send_trio = None if "tiers" in send else trio(send)
        for t in send.get("tiers", []):
            tiers.append((m["id"], t["maxAmount"]) + trio(t))
        if send_trio is None and "tiers" not in send:
            raise SystemExit("no send fee: " + m["id"])

        receive = trio(fees["receiveFeeUSD"])
        swift = trio(fees.get("swiftFeeUSD"))
        spread = trio(fees["fxSpreadPercent"])
        for name, t in (("send", send_trio), ("receive", receive), ("swift", swift), ("spread", spread)):
            if t is not None and not (t[0] <= t[1] <= t[2]):
                raise SystemExit("min <= typical <= max fails for %s %s: %s" % (m["id"], name, t))

        rc = m.get("receiveCurrency", "local")
        payout = DEST_CURRENCY[corridor] if rc == "local" else rc
        if payout not in ("USD", DEST_CURRENCY[corridor]):
            raise SystemExit("payout currency %s does not fit %s" % (payout, corridor))

        rows.append([
            m["id"], bank, product, m["name"], corridor, payout,
            *(send_trio or (None, None, None)),
            *receive,
            *(swift or (None, None, None)),
            *spread,
            m.get("minAmountUSD"), m.get("maxAmountUSD"),
            m.get("speed"), m.get("fxConversionPoint"), m["source"],
        ])

    rows.sort(key=lambda r: (r[4], r[0]))
    tiers.sort()

    out = []
    out.append("INSERT INTO bank_fees (method_id, bank, product, name, corridor_id, payout_currency,")
    out.append("  send_fee_min, send_fee_typ, send_fee_max, receive_fee_min, receive_fee_typ, receive_fee_max,")
    out.append("  swift_fee_min, swift_fee_typ, swift_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max,")
    out.append("  min_amount_usd, max_amount_usd, speed, fx_note, source)")
    out.append("SELECT v.method_id, v.bank, v.product, v.name, c.id, v.payout_currency,")
    out.append("  v.send_fee_min, v.send_fee_typ, v.send_fee_max, v.receive_fee_min, v.receive_fee_typ, v.receive_fee_max,")
    out.append("  v.swift_fee_min, v.swift_fee_typ, v.swift_fee_max, v.spread_pct_min, v.spread_pct_typ, v.spread_pct_max,")
    out.append("  v.min_amount_usd, v.max_amount_usd, v.speed, v.fx_note, v.source")
    out.append("FROM (VALUES")
    vals = []
    for i, r in enumerate(rows):
        cells = [sql(x) for x in r]
        if i == 0:  # type the NULL-able numeric columns once
            for k in (6, 7, 8, 12, 13, 14, 18, 19):
                cells[k] += "::numeric"
        vals.append("  (" + ", ".join(cells) + ")")
    out.append(",\n".join(vals))
    out.append(") AS v(method_id, bank, product, name, corridor, payout_currency,")
    out.append("  send_fee_min, send_fee_typ, send_fee_max, receive_fee_min, receive_fee_typ, receive_fee_max,")
    out.append("  swift_fee_min, swift_fee_typ, swift_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max,")
    out.append("  min_amount_usd, max_amount_usd, speed, fx_note, source)")
    out.append("JOIN corridors c ON c.code = v.corridor;")
    out.append("")
    out.append("INSERT INTO bank_send_fee_tiers (bank_fee_id, max_amount_usd, fee_min, fee_typ, fee_max)")
    out.append("SELECT b.id, v.max_amount_usd, v.fee_min, v.fee_typ, v.fee_max")
    out.append("FROM (VALUES")
    out.append(",\n".join("  (" + ", ".join(sql(x) for x in t) + ")" for t in tiers))
    out.append(") AS v(method_id, max_amount_usd, fee_min, fee_typ, fee_max)")
    out.append("JOIN bank_fees b ON b.method_id = v.method_id;")
    print("\n".join(out))
    print("-- rows: bank_fees %d, bank_send_fee_tiers %d" % (len(rows), len(tiers)), file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
