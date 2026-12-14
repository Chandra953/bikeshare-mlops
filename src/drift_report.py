"""Daily drift check: compare recent inputs with the training
data, using Evidently.

Exit codes: 0 = within the limit, 1 = too many columns
drifted, 3 = the check could not run (bad input, or an
Evidently version whose results are laid out differently).
"""
import argparse
import json
import sys

from evidently import Report
from evidently.presets import DataDriftPreset

from prediction_log import read_table

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining",
            "bikes_at_start"]
OK, DRIFT, ERROR = 0, 1, 3


def column_results(result: dict) -> dict:
    """Method, score, threshold and verdict per column, read
    from the structured config Evidently 0.7 stores with each
    ValueDrift metric."""
    columns = {}
    for metric in result["metrics"]:
        cfg = metric.get("config", {})
        if not cfg.get("type", "").endswith("ValueDrift"):
            continue
        method, limit = cfg["method"], cfg["threshold"]
        score = float(metric["value"])
        # Tests that return a p-value ("K-S p_value") flag
        # drift BELOW the threshold; distances flag it ABOVE.
        drift = (score < limit if "p_value" in method
                 else score > limit)
        columns[cfg["column"]] = {
            "method": method, "score": round(score, 3),
            "threshold": limit, "drift": drift}
    return columns


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--reference", required=True,
                   help="training data (CSV)")
    p.add_argument("--current", required=True,
                   help="recent inputs: CSV or prediction log")
    p.add_argument("--html", default="drift_report.html")
    p.add_argument("--json", default="drift_report.json")
    p.add_argument("--max-drift-share", type=float, default=0.3)
    p.add_argument("--threshold", action="append", default=[],
                   metavar="COLUMN=VALUE",
                   help="override one column, e.g. temp_c=8")
    args = p.parse_args()

    try:
        per_column = {c: float(v) for c, v in
                      (t.split("=") for t in args.threshold)}
        reference = read_table(args.reference)[FEATURES]
        current = read_table(args.current)[FEATURES]
    except (ValueError, KeyError, OSError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return ERROR
    if len(current) < 100:
        print("ERROR: fewer than 100 current rows",
              file=sys.stderr)
        return ERROR
    # Compare equal-sized samples. Evidently picks its method
    # partly by sample size, and a fair test should too.
    n = min(len(reference), len(current))
    reference = reference.sample(n, random_state=0)
    current = current.sample(n, random_state=0)

    preset = DataDriftPreset(per_column_threshold=per_column)
    snapshot = Report([preset]).run(reference_data=reference,
                                    current_data=current)
    snapshot.save_html(args.html)
    try:
        columns = column_results(snapshot.dict())
    except (KeyError, TypeError, ValueError):
        columns = {}
    if set(columns) != set(FEATURES):
        print("ERROR: unexpected result layout; print "
              "snapshot.dict() and adjust column_results()",
              file=sys.stderr)
        return ERROR

    share = sum(c["drift"] for c in columns.values()) / len(columns)
    with open(args.json, "w") as f:
        json.dump({"drifted_share": share, "columns": columns},
                  f, indent=2)
    print(f"{'column':<15}{'method':<31}{'score':>7}"
          f"{'limit':>7}  drift")
    for name, c in columns.items():
        print(f"{name:<15}{c['method']:<31}{c['score']:>7.3f}"
              f"{c['threshold']:>7.2f}  "
              f"{'YES' if c['drift'] else 'no'}")
    print(f"drifted share {share:.2f} "
          f"(limit {args.max_drift_share:.2f})")
    return DRIFT if share > args.max_drift_share else OK


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # a crash is a broken check, not 1
        name = type(exc).__name__
        print(f"ERROR: {name}: {exc}", file=sys.stderr)
        sys.exit(ERROR)
