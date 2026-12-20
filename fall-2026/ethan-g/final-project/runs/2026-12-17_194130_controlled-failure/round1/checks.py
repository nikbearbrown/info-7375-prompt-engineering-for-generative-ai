import pandera.pandas as pa
import pandas as pd
import numpy as np

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing/unparseable pickup times; profile tpep_pickup_datetime shows 0 nulls.
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
        ),
        # Protects against missing/unparseable dropoff times; profile tpep_dropoff_datetime shows 0 nulls.
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
        ),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Protects against impossible/garbage passenger counts; range 0..6 from profile passenger_count (min 0, max 6), doc yellow-dd-passenger_count (number of passengers in vehicle).
                pa.Check.in_range(0, 6),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative distances; profile trip_distance min 0.0, doc yellow-dd-trip_distance (elapsed miles reported by taximeter cannot be negative).
                pa.Check.ge(0.0),
                # Protects against infinite corrupt meter readings; doc yellow-dd-trip_distance (a real distance in miles).
                pa.Check(lambda s: np.isfinite(s), element_wise=False),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against infinite corrupt fares; doc yellow-dd-fare_amount (meter-calculated fare). Negatives allowed per yellow-dd-payment_type (disputes/voided trips) and profile min -74.1.
                pa.Check(lambda s: np.isfinite(s), element_wise=False),
            ],
        ),
    },
    checks=[
        # Protects against dropoff recorded before pickup; docs yellow-dd-tpep_pickup_datetime (meter engaged) and yellow-dd-tpep_dropoff_datetime (meter disengaged).
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
        # Protects against stray records from other periods; profile tpep_pickup_datetime min/max both fall in one calendar month (monthly file).
        pa.Check(
            lambda df: (df["tpep_pickup_datetime"].dt.year * 12 + df["tpep_pickup_datetime"].dt.month).nunique() <= 1,
            name="pickups_within_single_month",
        ),
    ],
)
