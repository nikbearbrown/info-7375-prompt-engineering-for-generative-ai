import pandas as pd
import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",  # wrong type (e.g. text instead of datetime); nullable=False guards missing values
            nullable=False,
            checks=[
                # implausible pickup dates; bounds >=365 days outside clean profile range (min 2026-09-01, max 2026-09-30), doc yellow-dd-tpep_pickup_datetime
                pa.Check.in_range(pd.Timestamp("2025-01-01"), pd.Timestamp("2028-01-01")),
            ],
        ),
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",  # wrong type (e.g. text instead of datetime); nullable=False guards missing values
            nullable=False,
            checks=[
                # implausible dropoff dates; bounds >=365 days outside clean profile range (min 2026-09-01, max 2026-10-01), doc yellow-dd-tpep_dropoff_datetime
                pa.Check.in_range(pd.Timestamp("2025-01-01"), pd.Timestamp("2028-01-01")),
            ],
        ),
        "passenger_count": pa.Column(
            "int64",  # wrong type (e.g. text instead of integers); nullable=False guards missing values
            nullable=False,
            checks=[
                # negative passenger counts (count can't be negative), doc yellow-dd-passenger_count
                pa.Check.ge(0),
                # implausibly many passengers; profile max is 6, limit 9 is >25% above it
                pa.Check.le(9),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",  # wrong type (e.g. text instead of numbers); nullable=False guards missing values
            nullable=False,
            checks=[
                # negative distances (miles from taximeter can't be negative), doc yellow-dd-trip_distance
                pa.Check.ge(0),
                # implausibly long trips; profile max is 46.47 miles, limit 100 is >25% above it
                pa.Check.le(100),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",  # wrong type (e.g. text instead of numbers); nullable=False guards missing values
            nullable=False,
            checks=[
                # negative fares (meter fare can't be negative), doc yellow-dd-fare_amount; profile min is 0
                pa.Check.ge(0),
                # implausibly large fares; profile max is 300, limit 500 is >25% above it
                pa.Check.le(500),
            ],
        ),
    },
    checks=[
        # dropoff before pickup (meter disengaged before engaged), docs yellow-dd-tpep_pickup_datetime / yellow-dd-tpep_dropoff_datetime
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_at_or_after_pickup",
        ),
    ],
    # same row recorded more than once (full-row duplicates)
    unique=[
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "passenger_count",
        "trip_distance",
        "fare_amount",
    ],
    strict=False,
    coerce=False,
)
