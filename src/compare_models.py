"""Champion vs. challenger: promote only on a clear gain.

Exit codes: 0 promote, 1 keep the champion, 2 or more means
the check itself failed (bad input, crash). A pipeline must
tell 1 apart from the others.
"""
import argparse
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from train import FEATURES, TARGET

PROMOTE, KEEP, ERROR = 0, 1, 3


def bootstrap_auc_gain(y, p_new, p_old, n_boot=2000, seed=0):
    """AUC(challenger) - AUC(champion) on bootstrap resamples.

    Resamples rows independently. Rows from the same station
    and hour are related, so the true spread is wider. The
    fixed seed makes the gate give the same answer every run.
    """
    rng = np.random.default_rng(seed)
    y, p_new, p_old = map(np.asarray, (y, p_new, p_old))
    gains = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue  # one class only: AUC undefined
        gains.append(roc_auc_score(y[idx], p_new[idx])
                     - roc_auc_score(y[idx], p_old[idx]))
    return np.array(gains)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--champion", required=True)
    ap.add_argument("--challenger", required=True)
    ap.add_argument("--recent-data", required=True,
                    help="labeled recent traffic, not used "
                         "to train either model")
    ap.add_argument("--min-gain", type=float, default=0.01,
                    help="smallest AUC gain worth a release")
    args = ap.parse_args()

    df = pd.read_csv(args.recent_data)
    y = df[TARGET]
    if len(df) < 200 or y.nunique() < 2:
        print("ERROR: need 200+ rows with both classes")
        return ERROR
    p_old = joblib.load(args.champion).predict_proba(
        df[FEATURES])[:, 1]
    p_new = joblib.load(args.challenger).predict_proba(
        df[FEATURES])[:, 1]
    gains = bootstrap_auc_gain(y, p_new, p_old)
    low, high = np.percentile(gains, [2.5, 97.5])
    print(f"champion AUC   {roc_auc_score(y, p_old):.3f}")
    print(f"challenger AUC {roc_auc_score(y, p_new):.3f}")
    print(f"gain, 95% bootstrap interval: "
          f"[{low:+.3f}, {high:+.3f}]")
    if low > args.min_gain:
        print(f"PROMOTE: whole interval above "
              f"{args.min_gain:+.3f}")
        return PROMOTE
    print("KEEP CHAMPION: no clear gain")
    return KEEP


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # a crash is a broken check, not 1
        name = type(exc).__name__
        print(f"ERROR: {name}: {exc}", file=sys.stderr)
        sys.exit(ERROR)
