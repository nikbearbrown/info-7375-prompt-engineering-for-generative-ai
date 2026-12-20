import pandas as pd
import pandera.pandas as pa

KEY = [
    "lpep_pickup_datetime",
    "lpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "fare_amount",
]


def _duplicate_rate_ok(df):
    # Share of rows that are exact repeats of an earlier row. Threshold from profile lpep_pickup_datetime:
    # distinct 9968 of 10000 rows -> at most 0.32% of good rows repeat a pickup time, and any full-row repeat must too.
    if len(df) == 0:
        return True
    return float(df.duplicated(subset=KEY, keep="first").mean()) <= 0.0032


schema = pa.DataFrameSchema(
    columns={
        # Wrong type / missing pickup time (dtype enforced, nulls disallowed)
        "lpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Dates far outside plausible range: lower bound green taxi start Aug 2013 (doc guide-06, guide-02); upper bound = profile lpep_pickup_datetime max (2026-09-30) plus margin
                pa.Check.in_range(pd.Timestamp("2013-08-01"), pd.Timestamp("2027-01-01")),
            ],
        ),
        # Wrong type / missing dropoff time (dtype enforced, nulls disallowed)
        "lpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Dates far outside plausible range: lower bound doc guide-06; upper bound = profile lpep_dropoff_datetime max (2026-10-01) plus margin
                pa.Check.in_range(pd.Timestamp("2013-08-01"), pd.Timestamp("2027-01-01")),
            ],
        ),
        # Wrong type / missing passenger count (dtype enforced, nulls disallowed)
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Negative passenger counts (a count cannot be negative; profile passenger_count min 0)
                pa.Check.ge(0),
                # Implausibly many passengers (profile passenger_count max 9)
                pa.Check.le(9),
            ],
        ),
        # Wrong type / missing trip distance (dtype enforced, nulls disallowed)
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Negative distances (miles from taximeter, doc green-dd-trip_distance; profile trip_distance min 0)
                pa.Check.ge(0),
                # Implausibly long trips (profile trip_distance max 62.84, p99 16.65; bound ~2.4x the max)
                pa.Check.le(150),
            ],
        ),
        # Wrong type / missing fare (dtype enforced, nulls disallowed)
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Negative fares (meter fare, doc green-dd-fare_amount; profile fare_amount min 0)
                pa.Check.ge(0),
                # Implausibly large fares (profile fare_amount max 800, p99 110; bound ~1.9x the max)
                pa.Check.le(1500),
            ],
        ),
    },
    checks=[
        # Dropoff recorded before pickup (time ordering)
        pa.Check(
            lambda df: df["lpep_dropoff_datetime"] >= df["lpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
        # Same row recorded more than once at an abnormal rate (one row = one trip, doc guide-01; rate from profile lpep_pickup_datetime distinct count)
        pa.Check(_duplicate_rate_ok, name="duplicate_row_rate"),
    ],
    strict=False,
    coerce=False,
)
