"""Generate simulated bike-share station data for the book's running example."""
import argparse

import numpy as np
import pandas as pd

COMMUTE_HOURS = {"summer": [7, 8, 9, 17, 18], "winter": [6, 7, 15, 16]}
TEMP_MEAN = {"summer": 26, "winter": 3}
RAIN_RATE = {"summer": 0.10, "winter": 0.35}


def make_station_data(n_rows: int, season: str, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    hour = rng.integers(0, 24, n_rows)
    is_weekend = rng.random(n_rows) < 2 / 7
    temp_c = rng.normal(TEMP_MEAN[season], 4, n_rows)
    is_raining = rng.random(n_rows) < RAIN_RATE[season]
    bikes_at_start = rng.integers(0, 16, n_rows)
    commute_peak = np.isin(hour, COMMUTE_HOURS[season]) & ~is_weekend
    leisure_peak = (hour >= 11) & (hour <= 16) & is_weekend
    logit = (-1.0 + 2.5 * commute_peak + 1.2 * leisure_peak
             + 0.08 * (temp_c - 15) - 1.0 * is_raining - 0.35 * bikes_at_start)
    runs_empty = rng.random(n_rows) < 1 / (1 + np.exp(-logit))
    return pd.DataFrame({
        "hour": hour,
        "temp_c": temp_c.round(1),
        "is_weekend": is_weekend.astype(int),
        "is_raining": is_raining.astype(int),
        "bikes_at_start": bikes_at_start,
        "runs_empty": runs_empty.astype(int),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=20_000)
    parser.add_argument("--season", choices=["summer", "winter"], default="summer")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", default="data/stations.csv")
    args = parser.parse_args()
    make_station_data(args.rows, args.season, args.seed).to_csv(args.out, index=False)
    print(f"wrote {args.rows} rows to {args.out}")
