import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing or non-datetime pickup times (profile: tpep_pickup_datetime).
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False),
        # Protects against missing or non-datetime dropoff times (profile: tpep_dropoff_datetime).
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Protects against impossible passenger counts (profile: passenger_count, min=0, max=6).
                pa.Check.in_range(0, 6),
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
        # No fare rule: yellow-dd-fare_amount says negative and zero fares are always valid.
    },
    checks=[
        # Protects against trips that end before they start.
        pa.Check(lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"], name="dropoff_not_before_pickup"),
    ],
)
