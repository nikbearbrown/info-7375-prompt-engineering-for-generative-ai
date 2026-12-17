import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing or non-datetime pickup times (profile: tpep_pickup_datetime, nulls=0, type datetime64[us]).
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False),
        # Protects against missing or non-datetime dropoff times (profile: tpep_dropoff_datetime, nulls=0, type datetime64[us]).
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Protects against impossible passenger counts outside 0..6 (profile: passenger_count, min=0, max=6).
                pa.Check.in_range(1, 6),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative trip distances (profile: trip_distance, min=0.0).
                pa.Check.ge(0.0),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative fares (profile: fare_amount, min=0.0).
                pa.Check.ge(0.0),
            ],
        ),
    },
    checks=[
        # Protects against trips that end before they start (profiles: dropoff min/quantiles each sit at or after pickup's; no threshold needed).
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
)
