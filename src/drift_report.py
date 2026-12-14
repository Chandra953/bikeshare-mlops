"""Daily drift check with Evidently: compare recent inputs to the training reference."""
import argparse
import json
import re
import sys

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True)
    parser.add_argument("--current", required=True)
    parser.add_argument("--html", default="drift_report.html")
    parser.add_argument("--max-drift-share", type=float, default=0.3)
    args = parser.parse_args()

    reference = pd.read_csv(args.reference)[FEATURES]
    current = pd.read_csv(args.current)[FEATURES]
    snapshot = Report([DataDriftPreset()]).run(reference_data=reference, current_data=current)
    snapshot.save_html(args.html)

    columns = {}
    for m in snapshot.dict()["metrics"]:
        name = m["metric_name"]
        if name.startswith("DriftedColumnsCount"):
            share = m["value"]["share"]
        elif name.startswith("ValueDrift"):
            column = re.search(r"column=([^,]+)", name).group(1)
            method = re.search(r"method=([^,]+)", name).group(1)
            threshold = float(re.search(r"threshold=([0-9.]+)", name).group(1))
            # Distance methods flag drift when the score is ABOVE the threshold;
            # p-value tests (e.g. K-S) flag drift when it is BELOW.
            is_pvalue = "p_value" in method or "test" in method.lower()
            score = float(m["value"])
            columns[column] = {"method": method, "score": round(score, 3),
                               "drift": score < threshold if is_pvalue else score > threshold}
    print(json.dumps({"drifted_share": round(share, 2), "columns": columns}, indent=2))
    sys.exit(1 if share > args.max_drift_share else 0)
