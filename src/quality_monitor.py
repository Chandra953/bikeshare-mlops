"""Measure live quality once real outcomes arrive. This is
the check that catches concept drift.

Exit codes: 0 = within limits, 1 = below a limit (retrain
and open a ticket), 3 = could not measure (duplicate ids,
too few matches, or only one class in the outcomes).
"""
import argparse
import sys

from sklearn.metrics import roc_auc_score

from prediction_log import read_table

OK, BELOW, ERROR = 0, 1, 3


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--predictions", required=True,
                   help="prediction log, or CSV with request_id,"
                        " model_version, probability_empty")
    p.add_argument("--outcomes", required=True,
                   help="CSV with request_id, runs_empty")
    p.add_argument("--model-version", required=True)
    p.add_argument("--min-auc", type=float, default=0.80)
    p.add_argument("--max-calibration-gap", type=float,
                   default=0.03)
    p.add_argument("--min-rows", type=int, default=500)
    args = p.parse_args()

    preds = read_table(args.predictions)
    preds = preds[preds["model_version"].astype(str)
                  == args.model_version]
    outcomes = read_table(args.outcomes)
    for name, df in (("predictions", preds),
                     ("outcomes", outcomes)):
        dupes = df["request_id"].duplicated().sum()
        if dupes:
            print(f"ERROR: {dupes} duplicate ids in {name}")
            return ERROR

    joined = preds.merge(outcomes, on="request_id")
    print(f"matched {len(joined)} of {len(preds)} predictions"
          f" for model version {args.model_version}")
    if len(joined) < args.min_rows:
        print(f"ERROR: need at least {args.min_rows} matches")
        return ERROR
    if joined["runs_empty"].nunique() < 2:
        print("ERROR: outcomes contain only one class")
        return ERROR

    auc = roc_auc_score(joined["runs_empty"],
                        joined["probability_empty"])
    gap = (joined["probability_empty"].mean()
           - joined["runs_empty"].mean())
    print(f"live AUC {auc:.3f} (minimum {args.min_auc:.2f})")
    print(f"predicted minus actual empty rate {gap:+.3f} "
          f"(limit {args.max_calibration_gap:.2f} either way)")
    if auc < args.min_auc or abs(gap) > args.max_calibration_gap:
        print("BELOW LIMIT: retrain and open a ticket")
        return BELOW
    print("OK")
    return OK


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # a crash is a broken check, not 1
        name = type(exc).__name__
        print(f"ERROR: {name}: {exc}", file=sys.stderr)
        sys.exit(ERROR)
