"""Validate raw station data with Great Expectations before
it reaches training."""
import argparse
import json
import sys

import great_expectations as gx
import pandas as pd

E = gx.expectations
COLUMNS = ["hour", "temp_c", "is_weekend", "is_raining",
           "bikes_at_start", "runs_empty"]


def build_suite() -> gx.ExpectationSuite:
    suite = gx.ExpectationSuite(name="raw_station_data")
    checks = [
        E.ExpectTableColumnsToMatchSet(column_set=COLUMNS),
        # Fewer rows means a broken extract; far more means
        # a join that duplicated rows.
        E.ExpectTableRowCountToBeBetween(min_value=1_000,
                                         max_value=1_000_000),
    ]
    checks += [E.ExpectColumnValuesToNotBeNull(column=c)
               for c in COLUMNS]
    checks += [
        E.ExpectColumnValuesToBeBetween(
            column="hour", min_value=0, max_value=23),
        # Coldest and hottest plausible readings for the city.
        E.ExpectColumnValuesToBeBetween(
            column="temp_c", min_value=-40, max_value=50),
        # The biggest station has 40 docks.
        E.ExpectColumnValuesToBeBetween(
            column="bikes_at_start", min_value=0, max_value=40),
    ]
    checks += [E.ExpectColumnValuesToBeInSet(
                   column=c, value_set=[0, 1])
               for c in ["is_weekend", "is_raining", "runs_empty"]]
    # Label sanity: winter runs about 4% empty, summer about
    # 19%. Outside this band, something upstream changed.
    checks.append(E.ExpectColumnMeanToBeBetween(
        column="runs_empty", min_value=0.02, max_value=0.40))
    for check in checks:
        suite.add_expectation(check)
    return suite


def validate(df: pd.DataFrame) -> dict:
    context = gx.get_context(mode="ephemeral")
    batch_def = (context.data_sources.add_pandas("stations")
                 .add_dataframe_asset("raw")
                 .add_batch_definition_whole_dataframe("all"))
    batch = batch_def.get_batch(batch_parameters={"dataframe": df})
    result = batch.validate(build_suite())
    failed = []
    for r in result.results:
        if not r.success:
            cfg = r.expectation_config
            column = cfg.kwargs.get("column", "")
            failed.append(f"{cfg.type} {column}".strip())
    return {"success": result.success, "rows": len(df),
            "failed": failed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", nargs="?",
                        default="data/stations.csv")
    parser.add_argument("--report",
                        help="write a JSON summary here on success")
    args = parser.parse_args()
    summary = validate(pd.read_csv(args.data))
    for line in summary["failed"]:
        print("FAILED:", line)
    if not summary["success"]:
        print("Validation FAILED.")
        sys.exit(1)
    print("Validation passed.")
    if args.report:
        with open(args.report, "w") as f:
            json.dump(summary, f, indent=2)
