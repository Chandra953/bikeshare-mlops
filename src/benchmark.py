"""How batch size changes prediction latency per call and per row."""
import platform
import statistics
import time

import joblib
import sklearn

from data import make_station_data
from train import FEATURES

REPEATS = 50

if __name__ == "__main__":
    model = joblib.load("models/model.joblib")
    pool = make_station_data(20_000, "summer", seed=5)[FEATURES]
    print(f"{type(model).__name__}, {model.n_estimators} trees")
    print(f"scikit-learn {sklearn.__version__},"
          f" Python {platform.python_version()}")
    print(f"{'batch':>6} {'p50 ms':>8} {'p95 ms':>8}"
          f" {'us/row':>8}")
    for batch in [1, 10, 100, 1_000, 10_000]:
        model.predict_proba(pool.head(batch))  # warm-up
        timings = []
        for i in range(REPEATS):
            # fresh random rows each time, so no batch is
            # helped by reusing the same rows
            rows = pool.sample(batch, random_state=i)
            start = time.perf_counter()
            model.predict_proba(rows)
            timings.append((time.perf_counter() - start) * 1000)
        p50 = statistics.median(timings)
        p95 = statistics.quantiles(timings, n=20)[18]
        per_row = p50 * 1000 / batch
        print(f"{batch:>6} {p50:>8.2f} {p95:>8.2f} {per_row:>8.1f}")
