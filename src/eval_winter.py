"""Score the @champion on winter data and log it as a run."""
import os

import mlflow
import pandas as pd
from sklearn.metrics import roc_auc_score

from train import FEATURES, TARGET

if __name__ == "__main__":
    mlflow.set_tracking_uri(os.environ.get(
        "MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("station-empty-eval")
    model = mlflow.sklearn.load_model(
        "models:/station-empty-predictor@champion")
    df = pd.read_csv("data/winter.csv")
    scores = model.predict_proba(df[FEATURES])[:, 1]
    auc = roc_auc_score(df[TARGET], scores)
    with mlflow.start_run(tags={"eval_season": "winter"}):
        mlflow.log_metric("winter_auc", auc)
    runs = mlflow.search_runs(
        experiment_names=["station-empty-eval"],
        filter_string="tags.eval_season = 'winter'")
    print(f"@champion on winter data: AUC {auc:.3f}")
    print(f"{len(runs)} winter evaluation run(s) logged")
