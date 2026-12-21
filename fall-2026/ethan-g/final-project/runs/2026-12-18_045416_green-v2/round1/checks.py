import pandera.pandas as pa
import pandas as pd

# Thresholds: no doc passage gives numeric limits (green-dd-* passages only define the fields),
# so upper limits come from column profiles with >=25% headroom over the clean maximum.

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing pickup times and non-datetime values (doc: green-dd-lpep_pickup_datetime)
        "lpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Protects against implausibly early pickups; profile min 2026-09-01, limit >365 days earlier
                pa.Check.ge(pd.Timestamp("2025-08-31")),
                # Protects against implausibly late pickups; profile max 2026-09-30, limit >365 days later
                pa.Check.le(pd.Timestamp("2027-10-03")),
            ],
        ),
        # Protects against missing drop-off times and non-datetime values (doc: green-dd-lpep_dropoff_datetime)
        "lpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Protects against implausibly early drop-offs; profile min 2026-09-01, limit >365 days earlier
                pa.Check.ge(pd.Timestamp("2025-08-31")),
                # Protects against implausibly late drop-offs; profile max 2026-10-01 15:09, limit >365 days later
                pa.Check.le(pd.Timestamp("2027-10-03")),
            ],
        ),
        # Protects against missing / non-integer passenger counts (doc: green-dd-passenger_count)
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Protects against negative passenger counts (profile min 0)
                pa.Check.ge(0),
                # Protects against implausibly many passengers; profile max 9, limit 12 (>= 9*1.25=11.25)
                pa.Check.le(12),
            ],
        ),
        # Protects against missing / non-numeric distances (doc: green-dd-trip_distance, miles)
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative distances (profile min 0.0)
                pa.Check.ge(0.0),
                # Protects against implausibly long trips; profile max 80.1, limit 101 (>= 80.1*1.25=100.125)
                pa.Check.le(101.0),
            ],
        ),
        # Protects against missing / non-numeric fares (doc: green-dd-fare_amount)
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative fares (profile min 0.0)
                pa.Check.ge(0.0),
                # Protects against implausibly large fares; profile max 400.0, limit 500 (= 400*1.25)
                pa.Check.le(500.0),
            ],
        ),
    },
    checks=[
        # Protects against a drop-off recorded before its pick-up (meter disengaged before engaged; docs green-dd-lpep_*_datetime)
        pa.Check(
            lambda df: df["lpep_dropoff_datetime"] >= df["lpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
    # Protects against the same trip row being recorded more than once (guide-01: one row is a single trip)
    unique=[
        "lpep_pickup_datetime",
        "lpep_dropoff_datetime",
        "passenger_count",
        "trip_distance",
        "fare_amount",
    ],
    strict=True,  # Protects against unexpected extra columns
    coerce=False,
)
