"""Measure live model quality once real outcomes arrive (catches concept drift)."""
import argparse
import sys

import pandas as pd
from sklearn.metrics import roc_auc_score

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", required=True, help="CSV with request_id, probability_empty")
    parser.add_argument("--outcomes", required=True, help="CSV with request_id, runs_empty")
    parser.add_argument("--min-auc", type=float, default=0.80)
    args = parser.parse_args()

    joined = pd.read_csv(args.predictions).merge(pd.read_csv(args.outcomes), on="request_id")
    auc = roc_auc_score(joined["runs_empty"], joined["probability_empty"])
    calibration_gap = joined["probability_empty"].mean() - joined["runs_empty"].mean()
    print(f"matched {len(joined)} predictions to outcomes")
    print(f"live AUC {auc:.3f} (minimum {args.min_auc})")
    print(f"predicted minus actual empty rate: {calibration_gap:+.3f}")
    sys.exit(0 if auc >= args.min_auc else 1)
