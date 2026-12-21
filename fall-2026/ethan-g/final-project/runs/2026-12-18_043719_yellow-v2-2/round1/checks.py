import pandas as pd
import pandera.pandas as pa

# Date bounds: profile min pickup 2026-09-01, max dropoff 2026-10-01 (profile_column); limits sit >365 days outside that range.
DATE_LOWER = pd.Timestamp("2025-01-01")
DATE_UPPER = pd.Timestamp("2027-12-31")

schema = pa.DataFrameSchema(
    columns={
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",  # protects against wrong type (e.g. text instead of datetimes); docs yellow-dd-tpep_pickup_datetime
            nullable=False,  # protects against missing pick-up times (profile: 0 nulls)
            checks=[
                # protects against implausibly early pick-up dates (e.g. epoch defaults); profile_column min 2026-09-01 minus >365 days
                pa.Check.ge(DATE_LOWER),
                # protects against implausibly far-future pick-up dates; profile_column max 2026-09-30 plus >365 days
                pa.Check.le(DATE_UPPER),
            ],
        ),
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",  # protects against wrong type (e.g. text instead of datetimes); docs yellow-dd-tpep_dropoff_datetime
            nullable=False,  # protects against missing drop-off times (profile: 0 nulls)
            checks=[
                # protects against implausibly early drop-off dates; profile_column min 2026-09-01 minus >365 days
                pa.Check.ge(DATE_LOWER),
                # protects against implausibly far-future drop-off dates; profile_column max 2026-10-01 plus >365 days
                pa.Check.le(DATE_UPPER),
            ],
        ),
        "passenger_count": pa.Column(
            "int64",  # protects against wrong type (e.g. text or floats instead of integer counts); docs yellow-dd-passenger_count
            nullable=False,  # protects against missing passenger counts (profile: 0 nulls)
            checks=[
                # protects against negative passenger counts; a count cannot be negative (docs yellow-dd-passenger_count, profile min 0)
                pa.Check.ge(0),
                # protects against implausibly large passenger counts; profile_column max 6, limit 9 is 50% above it
                pa.Check.le(9),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",  # protects against wrong type (e.g. text instead of numeric miles); docs yellow-dd-trip_distance
            nullable=False,  # protects against missing trip distances (profile: 0 nulls)
            checks=[
                # protects against negative distances; distance in miles cannot be negative (docs yellow-dd-trip_distance, profile min 0)
                pa.Check.ge(0),
                # protects against implausibly long trips; profile_column max 46.47, limit 100 is >2x above it
                pa.Check.le(100),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",  # protects against wrong type (e.g. text instead of numeric fares); docs yellow-dd-fare_amount
            nullable=False,  # protects against missing fares (profile: 0 nulls)
            checks=[
                # protects against negative fares; profile_column min 0 for the meter fare (docs yellow-dd-fare_amount)
                pa.Check.ge(0),
                # protects against implausibly large fares; profile_column max 300, limit 600 is 2x above it
                pa.Check.le(600),
            ],
        ),
    },
    checks=[
        # protects against drop-off recorded before pick-up (meter disengaged before engaged; docs yellow-dd-tpep_dropoff_datetime)
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
    # protects against the same trip row being recorded more than once (guide-01: one row represents a single trip)
    unique=[
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "passenger_count",
        "trip_distance",
        "fare_amount",
    ],
    strict=False,  # extra columns are not this schema's concern
)
