"""Run a tracked grid sweep, choose on validation, report test."""
import itertools
import os

import mlflow
import pandas as pd

from register import data_md5, git_commit
from train import train

GRID = {"n_estimators": [50, 100, 200],
        "max_depth": [2, 3, 4],
        "learning_rate": [0.05, 0.1]}
NAMES = {"params.n_estimators": "n", "params.max_depth": "depth",
         "params.learning_rate": "lr", "metrics.val_auc": "val_auc"}

if __name__ == "__main__":
    mlflow.set_tracking_uri(os.environ.get(
        "MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("station-empty-sweep")
    df = pd.read_csv("data/stations.csv")
    tags = {"git_commit": git_commit(), "data_version": data_md5()}
    test_auc = {}

    with mlflow.start_run(run_name="grid-sweep", tags=tags) as parent:
        mlflow.log_param("data_rows", len(df))
        for n, depth, lr in itertools.product(*GRID.values()):
            params = {"n_estimators": n, "max_depth": depth,
                      "learning_rate": lr}
            name = f"n{n}-d{depth}-lr{lr}"
            with mlflow.start_run(run_name=name, nested=True,
                                  tags=tags):
                _, metrics = train(df, **params)
                mlflow.log_params(params)
                # Choose on validation only. Keep the test score
                # aside until the winner is picked.
                mlflow.log_metric("val_auc", metrics["val_auc"])
                test_auc[name] = metrics["test_auc"]

        runs = mlflow.search_runs(
            filter_string="tags.mlflow.parentRunId = "
                          f"'{parent.info.run_id}'",
            order_by=["metrics.val_auc DESC"])
        best = runs.iloc[0]
        win = best["tags.mlflow.runName"]
        winner = {k: best[f"params.{k}"] for k in GRID}
        mlflow.log_dict(winner, "best_params.json")
        mlflow.log_metric("val_auc", best["metrics.val_auc"])
        mlflow.log_metric("test_auc", test_auc[win])

    table = runs[list(NAMES)].rename(columns=NAMES)
    print(table.head(5).to_string(index=False))
    print(f"Winner {win}: test_auc {test_auc[win]}")
