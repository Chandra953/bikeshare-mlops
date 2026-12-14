"""Feature engineering shared by training AND serving.
One function, one truth."""
import numpy as np
import pandas as pd

RAW_COLUMNS = ["hour", "temp_c", "is_weekend", "is_raining",
               "bikes_at_start"]
FEATURE_COLUMNS = RAW_COLUMNS + ["hour_sin", "hour_cos",
                                 "low_stock", "temp_x_weekend"]


def build_features(raw: pd.DataFrame) -> pd.DataFrame:
    """Turn raw station readings into model features.
    Pure: no I/O, no clock."""
    missing = set(RAW_COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"missing raw columns: {sorted(missing)}")
    df = raw[RAW_COLUMNS].copy()
    # Hour is cyclical: 23:00 is next to 00:00.
    # Encode it on a circle.
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["low_stock"] = (df["bikes_at_start"] <= 3).astype(int)
    df["temp_x_weekend"] = df["temp_c"] * df["is_weekend"]
    return df[FEATURE_COLUMNS]
