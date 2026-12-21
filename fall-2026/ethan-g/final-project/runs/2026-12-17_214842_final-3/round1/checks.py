import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Wrong type (e.g. text instead of dates) and missing pickup times; dtype per table spec, profile shows 0 nulls.
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False, coerce=False),
        # Wrong type (e.g. text instead of dates) and missing dropoff times; dtype per table spec, profile shows 0 nulls.
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False, coerce=False),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            coerce=False,
            checks=[
                # Negative passenger counts; a count can't be below 0 (profile min 0; passage yellow-dd-passenger_count: number of passengers).
                pa.Check.ge(0),
                # Implausibly many passengers; profile max is 6, bound of 9 leaves headroom for a large cab (profile, passage yellow-dd-passenger_count).
                pa.Check.le(9),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Negative distances; a metered distance in miles can't be below 0 (profile min 0.0; passage yellow-dd-trip_distance).
                pa.Check.ge(0),
                # Implausibly long trips; profile max 100.26 mi, 0.99 quantile 19.8, so 250 mi is far beyond normal (profile).
                pa.Check.le(250),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            coerce=False,
            checks=[
                # Negative fares; the meter's time-and-distance fare can't be below 0 (profile min 0.0; passage yellow-dd-fare_amount).
                pa.Check.ge(0),
                # Implausibly large fares; profile max 500.0, 0.99 quantile 84.9, so 1000 is far beyond normal (profile).
                pa.Check.le(1000),
            ],
        ),
    },
    checks=[
        # Dropoff before pickup; meter disengages after it engages (passages yellow-dd-tpep_pickup_datetime, yellow-dd-tpep_dropoff_datetime).
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
    # The same trip recorded more than once; one row represents a single trip (passage guide-01).
    unique=[
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "passenger_count",
        "trip_distance",
        "fare_amount",
    ],
    strict=False,
)
