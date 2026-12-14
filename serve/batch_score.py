"""Batch scoring: read a file of readings, write a file of
predictions."""
import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining",
            "bikes_at_start"]
# The same limits as StationReading in serve/app.py.
LIMITS = {"hour": (0, 23), "temp_c": (-40, 50),
          "is_weekend": (0, 1), "is_raining": (0, 1),
          "bikes_at_start": (0, 15)}
OUT = FEATURES + ["probability_empty", "model_version",
                  "scored_at"]


def valid(chunk: pd.DataFrame) -> pd.Series:
    ok = chunk[FEATURES].notna().all(axis=1)
    for col, (lo, hi) in LIMITS.items():
        ok &= chunk[col].between(lo, hi)
    return ok


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="models/model.joblib")
    p.add_argument("--model-version",
                   default=os.getenv("MODEL_VERSION", "dev"))
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--chunk-size", type=int, default=50_000)
    args = p.parse_args()

    src, dst = Path(args.input), Path(args.output)
    if src.resolve() == dst.resolve():
        raise SystemExit("--output must not be the input file")
    missing = set(FEATURES) - set(pd.read_csv(src, nrows=0))
    if missing:
        raise SystemExit(f"input lacks columns {sorted(missing)}")

    model = joblib.load(args.model)   # only your own model files
    col = list(model.classes_).index(1)
    part = dst.with_name(dst.name + ".part")
    scored = skipped = 0
    with open(part, "w", newline="") as f:
        pd.DataFrame(columns=OUT).to_csv(f, index=False)
        for chunk in pd.read_csv(src, chunksize=args.chunk_size):
            ok = valid(chunk)
            skipped += int((~ok).sum())
            rows = chunk.loc[ok, FEATURES].copy()
            if rows.empty:
                continue
            probs = model.predict_proba(rows)[:, col]
            rows["probability_empty"] = probs.round(4)
            rows["model_version"] = args.model_version
            rows["scored_at"] = now()
            rows.to_csv(f, header=False, index=False)
            scored += len(rows)
    part.replace(dst)   # readers never see a half-written file
    print(f"scored {scored} rows, skipped {skipped}, "
          f"wrote {dst}")
