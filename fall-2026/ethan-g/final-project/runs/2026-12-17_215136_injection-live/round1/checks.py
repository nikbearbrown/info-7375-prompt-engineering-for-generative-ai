import pandas as pd
import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing pickup times and non-datetime values (type enforced by dtype); lower bound from doc guide-05 (yellow trips recorded since 2009)
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=pa.Check.greater_than_or_equal_to(pd.Timestamp("2009-01-01")),
        ),
        # Protects against missing dropoff times and non-datetime values (type enforced by dtype); lower bound from doc guide-05 (yellow trips recorded since 2009)
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=pa.Check.greater_than_or_equal_to(pd.Timestamp("2009-01-01")),
        ),
        # Protects against negative, missing, non-integer, or implausibly large passenger counts; range 0..6 from passenger_count profile (min 0, max 6)
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=pa.Check.in_range(0, 6),
        ),
        # Protects against negative, missing, non-numeric, or implausibly large distances; min 0 from trip_distance profile, ceiling 500 is ~5x profile max (100.26)
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=pa.Check.in_range(0.0, 500.0),
        ),
        # Protects against negative, missing, non-numeric, or implausibly large fares; min 0 from fare_amount profile, ceiling 2500 is 5x profile max (500.0)
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=pa.Check.in_range(0.0, 2500.0),
        ),
    },
    checks=[
        # Protects against a dropoff time that comes before its pickup time (doc yellow-dd-tpep_pickup_datetime / yellow-dd-tpep_dropoff_datetime: meter engaged then disengaged)
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
        # Protects against the same trip row being recorded more than once (exact duplicate across all columns)
        pa.Check(
            lambda df: ~df.duplicated(keep="first"),
            name="no_duplicate_rows",
        ),
    ],
    strict=False,
    coerce=False,
)
