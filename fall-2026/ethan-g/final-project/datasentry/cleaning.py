"""Version 2's cleaning rules: which rows count as good in every version 2 clean copy (Ethan's decision,
packet/version-2-decisions.md, 2026-12-18). The same rules for every table and every month; nothing per table.

Version 1's three rules first, then five that each describe a trip that can't be real. Each removal is counted in the
order applied. Kept as good on purpose: zero distance, zero passengers, trips under a minute, zero fares, and zero
duration with a distance above zero (Ethan's judgment call). The 10,000-row sample is drawn afterwards, with seed 7375.
"""
import pandas as pd

SEED = 7375
N = 10_000
RULES_TEXT = ("version 2 (packet/version-2-decisions.md): no missing value in the five columns; fare_amount >= 0; "
              "drop-off >= pick-up; pick-up inside the file's month; at most 24 hours; at most 200 miles; at most "
              "100 mph when the duration is above zero; exact duplicate rows on the five columns removed (first kept)")


def clean_v2(month, pickup, dropoff, period):
    """(the rows that count as good, {rule: rows it removed}). period is the file's month, 'YYYY-MM'."""
    removed = {}

    def keep(df, mask, name):
        removed[name] = int((~mask).sum())
        return df[mask]

    df = keep(month, month.notna().all(axis=1), "a missing value")
    df = keep(df, df.fare_amount >= 0, "fare_amount below 0")
    df = keep(df, df[dropoff] >= df[pickup], "drop-off before pick-up")
    df = keep(df, df[pickup].dt.to_period("M") == pd.Period(period, "M"), "pick-up outside the file's month")
    minutes = (df[dropoff] - df[pickup]).dt.total_seconds() / 60
    df = keep(df, minutes <= 24 * 60, "longer than 24 hours")
    df = keep(df, df.trip_distance <= 200, "over 200 miles")
    hours = (df[dropoff] - df[pickup]).dt.total_seconds() / 3600
    fast = (hours > 0) & (df.trip_distance / hours.where(hours > 0) > 100)
    df = keep(df, ~fast, "over 100 mph (duration above zero)")
    df = keep(df, ~df.duplicated(), "exact duplicate rows (copies after the first)")
    return df, removed


def sample(clean, n=N, seed=SEED):
    """The clean copy: n rows drawn with the seed, after the rules, renumbered from 0 (as in version 1)."""
    s = clean.sample(n=n, random_state=seed).reset_index(drop=True)
    s["passenger_count"] = s["passenger_count"].astype("int64")
    return s
