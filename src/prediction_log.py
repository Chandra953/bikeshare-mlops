"""Read predictions into a table: a CSV, or the JSON lines
the service writes (one record per prediction)."""
import json
from pathlib import Path

import pandas as pd


def read_table(path: str) -> pd.DataFrame:
    if Path(path).suffix == ".csv":
        return pd.read_csv(path)
    records = []
    with open(path) as f:
        for line in f:
            # kubectl logs mixes uvicorn's own lines in with
            # ours; keep only the prediction records.
            if line.startswith("{") and "probability_empty" in line:
                records.append(json.loads(line))
    if not records:
        raise ValueError(f"no prediction records in {path}")
    return pd.DataFrame(records)
