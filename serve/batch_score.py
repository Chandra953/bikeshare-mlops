"""Batch scoring: read a file of readings, write a file of predictions."""
import argparse
from datetime import datetime, timezone

import joblib
import pandas as pd

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/model.joblib")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--chunk-size", type=int, default=50_000)
    args = parser.parse_args()

    model = joblib.load(args.model)
    scored_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    first = True
    for chunk in pd.read_csv(args.input, chunksize=args.chunk_size):
        chunk["probability_empty"] = model.predict_proba(chunk[FEATURES])[:, 1].round(4)
        chunk["scored_at"] = scored_at
        chunk.to_csv(args.output, mode="w" if first else "a", header=first, index=False)
        first = False
    print(f"wrote predictions to {args.output}")
