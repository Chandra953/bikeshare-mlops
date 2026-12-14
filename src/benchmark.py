"""Measure how batch size changes prediction latency and per-row cost."""
import statistics
import time

import joblib

from data import make_station_data
from train import FEATURES

if __name__ == "__main__":
    model = joblib.load("models/model.joblib")
    pool = make_station_data(20_000, "summer", seed=5)[FEATURES]
    print(f"{'batch':>6} {'p50 ms/call':>12} {'p95 ms/call':>12} {'us per row':>11}")
    for batch in [1, 10, 100, 1_000, 10_000]:
        rows = pool.head(batch)
        model.predict_proba(rows)                       # warm-up
        timings = []
        for _ in range(30):
            start = time.perf_counter()
            model.predict_proba(rows)
            timings.append((time.perf_counter() - start) * 1000)
        p50 = statistics.median(timings)
        p95 = statistics.quantiles(timings, n=20)[18]
        print(f"{batch:>6} {p50:>12.2f} {p95:>12.2f} {p50 * 1000 / batch:>11.1f}")
