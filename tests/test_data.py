"""Data tests: generated data passes the same gate production data must pass."""
from validate_data import validate


def test_clean_data_passes(summer_df):
    assert validate(summer_df)


def test_out_of_range_hour_fails(summer_df):
    bad = summer_df.copy()
    bad.loc[:10, "hour"] = 30
    assert not validate(bad)
