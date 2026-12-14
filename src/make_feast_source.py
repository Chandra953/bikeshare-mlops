"""Turn the simulated readings into a small Feast source:
10 stations, one reading per station per hour for 3 days."""
from pathlib import Path

import pandas as pd

from data import make_station_data

df = make_station_data(720, "summer", 1)
df["station_id"] = [i % 10 for i in range(len(df))]
df["event_timestamp"] = pd.date_range(
    "2026-12-01", periods=len(df) // 10, freq="h", tz="UTC"
).repeat(10)
Path("feature_repo/data").mkdir(parents=True, exist_ok=True)
df.to_parquet("feature_repo/data/station_readings.parquet")
print(df[["station_id", "event_timestamp", "bikes_at_start"]]
      .tail(3).to_string(index=False))
