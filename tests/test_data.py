"""Data tests: the gate passes good data and stops bad data."""
from validate_data import validate


def test_clean_data_passes(summer_df):
    assert validate(summer_df)["success"]


def test_out_of_range_hour_fails(summer_df):
    bad = summer_df.copy()
    bad.loc[:10, "hour"] = 30
    result = validate(bad)
    assert not result["success"]
    check = "expect_column_values_to_be_between hour"
    assert check in result["failed"]
