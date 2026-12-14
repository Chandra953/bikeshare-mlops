"""Simulate traffic for Steps 3 and 4: score generated rows
with a saved model, then write a prediction log in the
service's format and the outcomes that arrive later."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd

from data import make_station_data
from train import FEATURES

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--season", required=True,
                   choices=["summer", "winter"])
    p.add_argument("--rows", type=int, default=4000)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--model", default="models/champion.joblib")
    p.add_argument("--model-version", default="1")
    p.add_argument("--out-dir", default="logs")
    args = p.parse_args()

    df = make_station_data(args.rows, args.season, args.seed)
    model = joblib.load(args.model)
    col = list(model.classes_).index(1)
    probs = model.predict_proba(df[FEATURES])[:, col]
    ids = [f"{args.season}-{args.seed}-{i}" for i in df.index]

    out = Path(args.out_dir)
    out.mkdir(exist_ok=True)
    log = out / f"predictions_{args.season}.jsonl"
    rows = df[FEATURES].to_dict("records")
    lines = [json.dumps({
        "request_id": rid, "model_version": args.model_version,
        **row, "probability_empty": round(prob, 4)}) + "\n"
        for rid, row, prob in zip(ids, rows, probs)]
    log.write_text("".join(lines))
    outcomes = out / f"outcomes_{args.season}.csv"
    pd.DataFrame({"request_id": ids,
                  "runs_empty": df["runs_empty"]}).to_csv(
        outcomes, index=False)
    print(f"wrote {len(df)} predictions to {log}")
    print(f"wrote {len(df)} outcomes to {outcomes}")
