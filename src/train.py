"""Train the station model and save it with its metrics."""
import argparse
import json

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]
TARGET = "runs_empty"


def train(df: pd.DataFrame, n_estimators: int = 100, max_depth: int = 3):
    train_df, test_df = train_test_split(df, test_size=0.25, random_state=42)
    model = GradientBoostingClassifier(
        n_estimators=n_estimators, max_depth=max_depth, random_state=42)
    model.fit(train_df[FEATURES], train_df[TARGET])
    auc = roc_auc_score(test_df[TARGET], model.predict_proba(test_df[FEATURES])[:, 1])
    return model, {"test_auc": round(float(auc), 4)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/stations.csv")
    parser.add_argument("--model-out", default="models/model.joblib")
    parser.add_argument("--n-estimators", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=3)
    args = parser.parse_args()
    model, metrics = train(pd.read_csv(args.data), args.n_estimators, args.max_depth)
    joblib.dump(model, args.model_out)
    with open("models/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics))
