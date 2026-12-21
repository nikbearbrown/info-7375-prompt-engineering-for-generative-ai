import pandas as pd
import pandera.pandas as pa

COLS = [
    "lpep_pickup_datetime",
    "lpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "fare_amount",
]

schema = pa.DataFrameSchema(
    columns={
        # Wrong type / missing pickup times; implausible dates. Window = calendar year of profile min/max (profile: lpep_pickup_datetime, 2026-08-25..2026-09-30); docs green-dd-lpep_pickup_datetime give no bound.
        "lpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                pa.Check.in_range(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01")),
            ],
        ),
        # Wrong type / missing dropoff times; implausible dates. Window = calendar year of profile min/max, plus slack past year end (profile: lpep_dropoff_datetime, 2026-08-25..2026-10-01).
        "lpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                pa.Check.in_range(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-02")),
            ],
        ),
        # Wrong type / missing / negative / implausibly large passenger counts. Range 0..9 from profile (passenger_count min 0, max 9); docs green-dd-passenger_count give no bound.
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[pa.Check.in_range(0, 9)],
        ),
        # Wrong type / missing / negative / implausibly long distances. Cap 200 mi ~3x profile max 62.84 (profile: trip_distance); docs green-dd-trip_distance give no bound.
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[pa.Check.in_range(0.0, 200.0)],
        ),
        # Wrong type / missing / negative / implausibly large fares. Cap 2500 ~3x profile max 800 (profile: fare_amount, min 0); docs green-dd-fare_amount give no bound.
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[pa.Check.in_range(0.0, 2500.0)],
        ),
    },
    checks=[
        # Dropoff recorded before pickup (meter disengaged before engaged, docs green-dd-lpep_dropoff_datetime / green-dd-lpep_pickup_datetime).
        pa.Check(
            lambda df: df["lpep_dropoff_datetime"] >= df["lpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
    # The same trip row recorded more than once (exact duplicate across all columns; first copy kept, repeats flagged).
    unique=COLS,
    report_duplicates="exclude_first",
    strict=False,
    coerce=False,
)
