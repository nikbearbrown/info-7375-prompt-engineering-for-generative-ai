import pandera.pandas as pa

# Thresholds come only from column profiles (search_docs was unavailable), so no passage ids are cited.

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing pickup times and non-datetime values (dtype enforced, no nulls; profile: 0 nulls, datetime64).
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False, coerce=False),
        # Protects against missing dropoff times and non-datetime values (dtype enforced, no nulls; profile: 0 nulls, datetime64).
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False, coerce=False),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative passenger counts (profile min 0).
                pa.Check.ge(0, error="passenger_count_non_negative"),
                # Protects against implausibly large passenger counts (profile max 6).
                pa.Check.le(6, error="passenger_count_plausible_max"),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative distances (profile min 0.0).
                pa.Check.ge(0.0, error="trip_distance_non_negative"),
                # Protects against implausibly long trips (profile max 100.26; bound set at ~2x that max for headroom).
                pa.Check.le(200.0, error="trip_distance_plausible_max"),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Protects against negative fares (profile min 0.0).
                pa.Check.ge(0.0, error="fare_amount_non_negative"),
                # Protects against implausibly large fares (profile max 500.0; bound set at 2x that max for headroom).
                pa.Check.le(1000.0, error="fare_amount_plausible_max"),
            ],
        ),
    },
    checks=[
        # Protects against a dropoff time recorded before its pickup time.
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            error="dropoff_not_before_pickup",
        ),
        # Protects against the same trip row being recorded more than once.
        pa.Check(
            lambda df: ~df.duplicated(keep=False),
            error="no_duplicate_rows",
        ),
    ],
    strict=True,
)
