import pandas as pd
import pandera.pandas as pa

schema = pa.DataFrameSchema(
    columns={
        # Missing/wrong-type pickup times (dtype datetime64, non-null); lower bound from doc guide-02 (TLC taxi data begins 2009); upper bound >365 days past profile max 2026-09-30
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Implausibly early pickup: before TLC taxi records began in 2009 (doc guide-02)
                pa.Check.ge(pd.Timestamp("2009-01-01")),
                # Implausibly far-future pickup: more than a year after profile max (2026-09-30)
                pa.Check.le(pd.Timestamp("2028-01-01")),
            ],
        ),
        # Missing/wrong-type dropoff times (dtype datetime64, non-null)
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,
            checks=[
                # Implausibly early dropoff: before TLC taxi records began in 2009 (doc guide-02)
                pa.Check.ge(pd.Timestamp("2009-01-01")),
                # Implausibly far-future dropoff: more than a year after profile max (2026-10-01)
                pa.Check.le(pd.Timestamp("2028-01-01")),
            ],
        ),
        # Missing/wrong-type passenger counts (int64, non-null)
        "passenger_count": pa.Column(
            "int64",
            nullable=False,
            checks=[
                # Negative passenger counts (profile min 0; doc yellow-dd-passenger_count: number of passengers)
                pa.Check.ge(0),
                # Implausibly many passengers: profile max 6, limit 9 is >25% above it
                pa.Check.le(9),
            ],
        ),
        # Missing/wrong-type trip distances (float64, non-null)
        "trip_distance": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Negative distances (profile min 0.0; doc yellow-dd-trip_distance: elapsed miles)
                pa.Check.ge(0.0),
                # Implausibly long trips: profile max 46.47 miles, limit 200 is far above it
                pa.Check.le(200.0),
            ],
        ),
        # Missing/wrong-type fares (float64, non-null)
        "fare_amount": pa.Column(
            "float64",
            nullable=False,
            checks=[
                # Negative fares (profile min 0.0; doc yellow-dd-fare_amount: metered fare)
                pa.Check.ge(0.0),
                # Implausibly large fares: profile max 300.0, limit 1000 is far above it
                pa.Check.le(1000.0),
            ],
        ),
    },
    checks=[
        # Dropoff recorded before pickup (time order violation)
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
        # Same trip row recorded more than once (exact full-row duplicates)
        pa.Check(
            lambda df: ~df.duplicated(keep=False),
            name="no_duplicate_rows",
        ),
    ],
    strict=False,
)
