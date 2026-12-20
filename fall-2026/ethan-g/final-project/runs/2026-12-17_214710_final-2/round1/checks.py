import pandas as pd
import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Protects against missing/wrong-type pickup times and times outside the sampled period (profile tpep_pickup_datetime: min 2026-09-01 00:27:37, max 2026-09-30 23:53:10)
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Protects against implausible pickup dates; window from profile tpep_pickup_datetime min/max (Sept 2026)
                pa.Check.in_range(pd.Timestamp("2026-09-01 00:00:00"), pd.Timestamp("2026-10-01 00:00:00")),
            ],
        ),
        # Protects against missing/wrong-type dropoff times (profile tpep_dropoff_datetime: no nulls, datetime64[us])
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Protects against implausible dropoff dates; window from profile tpep_dropoff_datetime min 2026-09-01 00:32:09, max 2026-10-01 00:03:16
                pa.Check.in_range(pd.Timestamp("2026-09-01 00:00:00"), pd.Timestamp("2026-10-02 00:00:00")),
            ],
        ),
        # Protects against missing/wrong-type passenger counts (profile passenger_count: int64, no nulls)
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Protects against negative or implausibly large counts; bounds from profile passenger_count min 0, max 6
                pa.Check.in_range(0, 6),
            ],
        ),
        # Protects against missing/wrong-type distances (profile trip_distance: float64, no nulls; doc yellow-dd-trip_distance says miles from taximeter)
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative or implausibly long distances; bounds from profile trip_distance min 0.0, max 100.26
                pa.Check.in_range(0.0, 100.26),
            ],
        ),
        # Protects against missing/wrong-type fares (profile fare_amount: float64, no nulls; doc yellow-dd-fare_amount)
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Protects against negative or implausibly large fares; bounds from profile fare_amount min 0.0, max 500.0
                pa.Check.in_range(0.0, 500.0),
            ],
        ),
    },
    checks=[
        # Protects against dropoff recorded before pickup (docs yellow-dd-tpep_pickup_datetime / yellow-dd-tpep_dropoff_datetime: meter engaged then disengaged)
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
        # Protects against the same trip row being recorded more than once (doc guide-01: one row represents a single trip)
        pa.Check(
            lambda df: ~df.duplicated(keep="first"),
            name="no_duplicate_rows",
        ),
    ],
    strict=True,
    coerce=False,
)
