"""Champion vs. challenger: promote only if the challenger is clearly better on recent data."""
import argparse
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from train import FEATURES, TARGET


def bootstrap_auc_gain(y, p_new, p_old, n_boot=500, seed=0):
    """Distribution of AUC(challenger) - AUC(champion) over bootstrap resamples."""
    rng = np.random.default_rng(seed)
    y, p_new, p_old = map(np.asarray, (y, p_new, p_old))
    gains = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue
        gains.append(roc_auc_score(y[idx], p_new[idx]) - roc_auc_score(y[idx], p_old[idx]))
    return np.array(gains)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--champion", required=True)
    parser.add_argument("--challenger", required=True)
    parser.add_argument("--recent-data", required=True, help="labeled data from recent traffic")
    args = parser.parse_args()

    df = pd.read_csv(args.recent_data)
    p_old = joblib.load(args.champion).predict_proba(df[FEATURES])[:, 1]
    p_new = joblib.load(args.challenger).predict_proba(df[FEATURES])[:, 1]
    gains = bootstrap_auc_gain(df[TARGET], p_new, p_old)
    low, high = np.percentile(gains, [2.5, 97.5])
    print(f"champion AUC   {roc_auc_score(df[TARGET], p_old):.3f}")
    print(f"challenger AUC {roc_auc_score(df[TARGET], p_new):.3f}")
    print(f"gain 95% interval: [{low:+.3f}, {high:+.3f}]")
    if low > 0:
        print("PROMOTE: challenger is better with 95% confidence.")
        sys.exit(0)
    print("KEEP CHAMPION: no clear improvement.")
    sys.exit(1)
