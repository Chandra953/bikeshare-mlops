"""Train the station model and save it with its metrics."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import cross_val_score
from sklearn.model_selection import train_test_split

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining",
            "bikes_at_start"]
TARGET = "runs_empty"


def split(df: pd.DataFrame):
    """The one train/test split. Everything that needs the test
    rows calls this, so nobody copies the seed by hand."""
    return train_test_split(df, test_size=0.25, random_state=42)


def train(df: pd.DataFrame, n_estimators: int = 100,
          max_depth: int = 3, learning_rate: float = 0.1):
    train_df, test_df = split(df)
    model = GradientBoostingClassifier(
        n_estimators=n_estimators, max_depth=max_depth,
        learning_rate=learning_rate, random_state=42)
    # Validation score: 3-fold cross-validation on the training
    # rows only. Later chapters choose and promote models on it.
    val_auc = cross_val_score(
        model, train_df[FEATURES], train_df[TARGET],
        cv=3, scoring="roc_auc").mean()
    model.fit(train_df[FEATURES], train_df[TARGET])
    # Test score: rows the model never saw. Report it; don't
    # choose models with it.
    scores = model.predict_proba(test_df[FEATURES])[:, 1]
    test_auc = roc_auc_score(test_df[TARGET], scores)
    return model, {"val_auc": round(float(val_auc), 4),
                   "test_auc": round(float(test_auc), 4)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/stations.csv")
    parser.add_argument("--model-out",
                        default="models/model.joblib")
    parser.add_argument("--n-estimators", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=3)
    parser.add_argument("--learning-rate", type=float,
                        default=0.1)
    args = parser.parse_args()
    model, metrics = train(
        pd.read_csv(args.data),
        n_estimators=args.n_estimators,
        max_depth=args.max_depth,
        learning_rate=args.learning_rate)
    model_out = Path(args.model_out)
    model_out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_out)
    metrics_out = model_out.parent / "metrics.json"
    metrics_out.write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics))
