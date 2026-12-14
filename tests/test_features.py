"""Code tests: the feature function does what it says."""
import numpy as np
import pandas as pd
import pytest

from features import FEATURE_COLUMNS, build_features


def row(**overrides):
    base = {"hour": 8, "temp_c": 20.0, "is_weekend": 0,
            "is_raining": 0, "bikes_at_start": 5}
    base.update(overrides)
    return pd.DataFrame([base])


def test_output_columns_are_exact():
    columns = list(build_features(row()).columns)
    assert columns == FEATURE_COLUMNS


def test_midnight_and_23h_are_neighbors():
    a = build_features(row(hour=0)).iloc[0]
    b = build_features(row(hour=23)).iloc[0]
    distance = np.hypot(a.hour_sin - b.hour_sin,
                        a.hour_cos - b.hour_cos)
    assert distance < 0.3


@pytest.mark.parametrize("bikes,expected",
                         [(0, 1), (3, 1), (4, 0), (15, 0)])
def test_low_stock_threshold(bikes, expected):
    out = build_features(row(bikes_at_start=bikes)).iloc[0]
    assert out.low_stock == expected


def test_extra_columns_are_ignored():
    df = row()
    df["unexpected"] = 42
    assert "unexpected" not in build_features(df).columns
