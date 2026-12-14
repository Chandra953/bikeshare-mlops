"""Validate raw station data with Great Expectations before it reaches training."""
import sys

import great_expectations as gx
import pandas as pd


def build_suite() -> gx.ExpectationSuite:
    suite = gx.ExpectationSuite(name="raw_station_data")
    expected = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start", "runs_empty"]
    suite.add_expectation(gx.expectations.ExpectTableColumnsToMatchSet(column_set=expected))
    suite.add_expectation(gx.expectations.ExpectTableRowCountToBeBetween(min_value=1000))
    for col in expected:
        suite.add_expectation(gx.expectations.ExpectColumnValuesToNotBeNull(column=col))
    suite.add_expectation(gx.expectations.ExpectColumnValuesToBeBetween(column="hour", min_value=0, max_value=23))
    suite.add_expectation(gx.expectations.ExpectColumnValuesToBeBetween(column="temp_c", min_value=-40, max_value=50))
    suite.add_expectation(gx.expectations.ExpectColumnValuesToBeBetween(column="bikes_at_start", min_value=0, max_value=40))
    for col in ["is_weekend", "is_raining", "runs_empty"]:
        suite.add_expectation(gx.expectations.ExpectColumnValuesToBeInSet(column=col, value_set=[0, 1]))
    # Label sanity: if the empty rate leaves this band, something upstream changed.
    suite.add_expectation(gx.expectations.ExpectColumnMeanToBeBetween(column="runs_empty", min_value=0.02, max_value=0.40))
    return suite


def validate(df: pd.DataFrame) -> bool:
    context = gx.get_context(mode="ephemeral")
    batch_def = (context.data_sources.add_pandas("stations")
                 .add_dataframe_asset("raw")
                 .add_batch_definition_whole_dataframe("all_rows"))
    batch = batch_def.get_batch(batch_parameters={"dataframe": df})
    result = batch.validate(build_suite())
    for r in result.results:
        if not r.success:
            cfg = r.expectation_config
            print(f"FAILED: {cfg.type} {cfg.kwargs.get('column', '')}")
    print("Validation passed." if result.success else "Validation FAILED.")
    return result.success


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/stations.csv"
    sys.exit(0 if validate(pd.read_csv(path)) else 1)
