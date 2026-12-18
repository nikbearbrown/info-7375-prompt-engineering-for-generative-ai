import pandas as pd
import pandera.pandas as pa

# Date bounds: profile min pickup 2026-09-01, max dropoff 2026-10-01; limits are >365 days outside that range (rule 9).
EARLIEST_OK = pd.Timestamp("2025-01-01")
LATEST_OK = pd.Timestamp("2028-01-01")

schema = pa.DataFrameSchema(
    columns={
        "tpep_pickup_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,  # protects against missing pick-up times (profile: 0 nulls; doc yellow-dd-tpep_pickup_datetime)
            checks=[
                # protects against corrupt/epoch-like pick-up dates far in the past (profile min 2026-09-01, limit >365 days earlier)
                pa.Check.ge(EARLIEST_OK),
                # protects against corrupt far-future pick-up dates (profile max 2026-09-30, limit >365 days later)
                pa.Check.le(LATEST_OK),
            ],
        ),
        "tpep_dropoff_datetime": pa.Column(
            "datetime64[us]",
            nullable=False,  # protects against missing drop-off times (profile: 0 nulls; doc yellow-dd-tpep_dropoff_datetime)
            checks=[
                # protects against corrupt/epoch-like drop-off dates far in the past (profile min 2026-09-01, limit >365 days earlier)
                pa.Check.ge(EARLIEST_OK),
                # protects against corrupt far-future drop-off dates (profile max 2026-10-01, limit >365 days later)
                pa.Check.le(LATEST_OK),
            ],
        ),
        "passenger_count": pa.Column(
            "int64",
            nullable=False,  # protects against missing passenger counts (profile: 0 nulls; doc yellow-dd-passenger_count)
            checks=[
                # protects against impossible passenger counts: negative, or above vehicle capacity (profile min 0, max 6 -> upper 8 is >=25% above)
                pa.Check.in_range(0, 8),
            ],
        ),
        "trip_distance": pa.Column(
            "float64",
            nullable=False,  # protects against missing distances (profile: 0 nulls; doc yellow-dd-trip_distance)
            checks=[
                # protects against negative distances and odometer glitches (profile min 0.0, max 46.47 -> upper 60 is >=25% above)
                pa.Check.in_range(0.0, 60.0),
            ],
        ),
        "fare_amount": pa.Column(
            "float64",
            nullable=False,  # protects against missing fares (profile: 0 nulls; doc yellow-dd-fare_amount)
            checks=[
                # protects against negative fares and meter glitches (profile min 0.0, max 300.0 -> upper 400 is >=25% above)
                pa.Check.in_range(0.0, 400.0),
            ],
        ),
    },
    checks=[
        # protects against trips whose drop-off precedes pick-up (docs yellow-dd-tpep_pickup_datetime / yellow-dd-tpep_dropoff_datetime: meter engaged then disengaged)
        pa.Check(
            lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"],
            name="dropoff_not_before_pickup",
        ),
    ],
    strict=False,
    coerce=False,
)
