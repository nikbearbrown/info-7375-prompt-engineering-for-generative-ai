import pandera.pandas as pa
import pandas as pd

COLS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "fare_amount",
]

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing or non-datetime (e.g. text) pickup times; dtype from profile of tpep_pickup_datetime (datetime64[us], 0 nulls); meaning per doc yellow-dd-tpep_pickup_datetime.
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            coerce=False,
        ),
        # Protects against missing or non-datetime (e.g. text) dropoff times; dtype from profile of tpep_dropoff_datetime (datetime64[us], 0 nulls); meaning per doc yellow-dd-tpep_dropoff_datetime.
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            coerce=False,
        ),
        # Protects against missing / non-integer passenger counts; dtype from profile of passenger_count (int64, 0 nulls).
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative passenger counts (a count can't be negative; profile min = 0).
                pa.Check.ge(0, error="passenger_count_non_negative"),
                # Protects against implausibly large passenger counts; threshold 9 = profile max 6 plus 50% headroom (profile of passenger_count).
                pa.Check.le(9, error="passenger_count_plausible_max"),
            ],
        ),
        # Protects against missing / non-numeric trip distances; dtype from profile of trip_distance (float64, 0 nulls).
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative distances (miles from the taximeter, doc yellow-dd-trip_distance; profile min = 0).
                pa.Check.ge(0.0, error="trip_distance_non_negative"),
                # Protects against implausibly long trips; threshold 500 miles ~= 5x profile max 100.26 (profile of trip_distance).
                pa.Check.le(500.0, error="trip_distance_plausible_max"),
            ],
        ),
        # Protects against missing / non-numeric fares; dtype from profile of fare_amount (float64, 0 nulls).
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative fares (meter time-and-distance fare, doc yellow-dd-fare_amount; profile min = 0).
                pa.Check.ge(0.0, error="fare_amount_non_negative"),
                # Protects against implausibly large fares; threshold 2500 = 5x profile max 500 (profile of fare_amount).
                pa.Check.le(2500.0, error="fare_amount_plausible_max"),
            ],
        ),
    },
    checks=[
        # Protects against a dropoff recorded before its pickup (meter disengaged after engaged, docs yellow-dd-tpep_pickup_datetime / yellow-dd-tpep_dropoff_datetime).
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            element_wise=False,
            error="dropoff_not_before_pickup",
        ),
    ],
    # Protects against the same trip row being recorded more than once (one row = one trip, doc guide-01).
    unique=COLS,
    report_duplicates="all",
    strict=False,
)
